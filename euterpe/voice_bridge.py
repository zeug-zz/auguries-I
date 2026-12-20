"""Loopback-only HTTP bridge for bounded browser speech requests.

The browser is the only speech synthesizer. This module owns admission,
session/request fencing, queue deadlines, and the post-completion gap; it does
not choose a replacement voice or launch a server when imported.

Wire protocol (all command bodies are UTF-8 JSON objects):

* ``POST /browser/connect`` with ``{}`` creates a fresh, unready session.
* ``POST /browser/ready`` accepts ``sessionId``, ``ready``, and, when ready,
  the explicitly selected ``voiceId``.
* ``POST /browser/poll`` accepts ``sessionId`` and an optional event ``after``
  cursor. It returns lifecycle events and at most one ``speak`` or ``cancel``
  command. A ``speak`` command contains ``sessionId``, ``requestId``, ``text``,
  ``voiceId``, and finite absolute Unix-millisecond ``expiresAt``; the page
  must recheck that deadline immediately before invoking speech. The bridge
  independently enforces the same deadline with its monotonic clock before
  dispatch. Polling also renews the browser-session lease.
* ``POST /browser/event`` accepts ``sessionId``, ``requestId``, and ``event``
  (``started``, ``finished``, ``failed``, or ``canceled``).
* ``POST /browser/disconnect`` accepts ``sessionId`` and discards the session.
* Shell ``GET /status`` returns the current session ID and readiness. Shell
  ``POST /speak`` accepts ``sessionId``, one-line ``text``, and optional
  absolute Unix-millisecond ``expiresAt``. It immediately returns
  ``accepted``, ``queued``, ``busy``, ``expired``, ``disconnected``,
  ``unready``, or ``stale``.
* ``POST /stop`` clears active/waiting work. If the browser has received the
  active command, it must acknowledge ``canceled`` before another speak
  command can be delivered.

Browser endpoints require the exact same-origin Origin. Every request requires
the exact loopback Host. Shell requests may omit Origin. Only fixed asset names
are eligible for static serving; assets are not created by this module.
"""

import argparse
import json
import math
import re
import secrets
import threading
import time
import unicodedata
from collections import deque
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


LOOPBACK_HOST = "127.0.0.1"
DEFAULT_PORT = 8765
DEFAULT_DEADLINE_SECONDS = 30.0
POST_COMPLETION_GAP_SECONDS = 1.0
SESSION_LEASE_SECONDS = 15.0
START_TIMEOUT_SECONDS = 10.0
MAX_BODY_BYTES = 8_192
MAX_TEXT_CHARS = 2_000
MAX_TEXT_BYTES = 4_096
MAX_VOICE_ID_BYTES = 256
MAX_REQUEST_LIFETIME_SECONDS = 24 * 60 * 60
MAX_EVENT_CURSOR = (1 << 63) - 1
MAX_RETAINED_EVENTS = 128
MAX_STATIC_ASSET_BYTES = 256 * 1024

_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{16,64}\Z")
_STATIC_ASSETS = {
    "/": ("browser_voice_bridge.html", "text/html; charset=utf-8"),
    "/voice-bridge.js": ("browser_voice_bridge.js", "text/javascript; charset=utf-8"),
    "/voice-bridge.css": ("browser_voice_bridge.css", "text/css; charset=utf-8"),
}


class BridgeError(Exception):
    """An expected, sanitized bridge rejection."""

    def __init__(self, http_status, reason):
        super().__init__(reason)
        self.http_status = http_status
        self.reason = reason


@dataclass
class _Line:
    request_id: str
    text: str
    expires_at: float
    expires_at_unix_ms: float
    voice_id: str
    dispatched: bool = False
    started: bool = False
    start_deadline: float | None = None


@dataclass
class _Session:
    session_id: str
    last_seen: float
    ready: bool = False
    voice_id: str | None = None
    active: _Line | None = None
    waiting: _Line | None = None
    gap_due: float | None = None
    cancel_pending_id: str | None = None
    event_sequence: int = 0
    events: deque = field(default_factory=lambda: deque(maxlen=MAX_RETAINED_EVENTS))


def _valid_identifier(value):
    return isinstance(value, str) and _ID_PATTERN.fullmatch(value) is not None


def _finite_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, ValueError):
        return False


def _valid_text(value):
    if not isinstance(value, str) or not value.strip():
        return False
    if len(value) > MAX_TEXT_CHARS:
        return False
    try:
        if len(value.encode("utf-8")) > MAX_TEXT_BYTES:
            return False
    except UnicodeEncodeError:
        return False
    return not any(unicodedata.category(character) == "Cc" for character in value)


def _valid_voice_id(value):
    if not isinstance(value, str) or not value:
        return False
    try:
        if len(value.encode("utf-8")) > MAX_VOICE_ID_BYTES:
            return False
    except UnicodeEncodeError:
        return False
    return not any(unicodedata.category(character) == "Cc" for character in value)


def _reject_json_constant(_value):
    raise ValueError("non-finite JSON number")


def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


class BridgeState:
    """Thread-safe session and bounded speech-queue state."""

    def __init__(self, *, monotonic_clock=time.monotonic, wall_clock=time.time):
        self._monotonic_clock = monotonic_clock
        self._wall_clock = wall_clock
        self._lock = threading.RLock()
        self._session = None

    def _now(self):
        return float(self._monotonic_clock())

    def _wall_now(self):
        return float(self._wall_clock())

    def _emit(self, session, line, state):
        session.event_sequence += 1
        session.events.append(
            {
                "sequence": session.event_sequence,
                "sessionId": session.session_id,
                "requestId": line.request_id,
                "state": state,
            }
        )

    def _drop_session_if_expired(self, now):
        session = self._session
        if session is not None and now - session.last_seen >= SESSION_LEASE_SECONDS:
            # A disconnected browser owns no replayable work or event history.
            self._session = None

    def _promote_waiting(self, session):
        line = session.waiting
        if line is None:
            session.gap_due = None
            return
        session.waiting = None
        session.gap_due = None
        session.active = line
        line.dispatched = False
        line.started = False
        line.start_deadline = None

    def _advance(self, now):
        self._drop_session_if_expired(now)
        session = self._session
        if session is None:
            return

        if session.waiting is not None and now >= session.waiting.expires_at:
            expired = session.waiting
            session.waiting = None
            session.gap_due = None
            self._emit(session, expired, "expired")

        line = session.active
        if (
            line is not None
            and not line.dispatched
            and now >= line.expires_at
        ):
            session.active = None
            self._emit(session, line, "expired")
            if session.waiting is not None:
                # The expired line never reached the browser, so its fresh
                # waiter becomes the idle request without a completion gap.
                self._promote_waiting(session)

        if (
            session.gap_due is not None
            and now >= session.gap_due
            and session.waiting is not None
        ):
            # Freshness was checked above at the dispatch boundary.
            self._promote_waiting(session)

        line = session.active
        if (
            line is not None
            and line.dispatched
            and not line.started
            and line.start_deadline is not None
            and now >= line.start_deadline
        ):
            session.active = None
            self._emit(session, line, "failed")
            if line.dispatched:
                session.cancel_pending_id = line.request_id
            session.ready = False
            session.voice_id = None
            if session.waiting is not None:
                self._emit(session, session.waiting, "canceled")
                session.waiting = None
            session.gap_due = None

    @staticmethod
    def _check_session_id(session_id):
        if not _valid_identifier(session_id):
            raise BridgeError(400, "invalid")

    def _require_session(self, session_id, *, browser_activity=False):
        self._check_session_id(session_id)
        now = self._now()
        self._advance(now)
        session = self._session
        if session is None:
            raise BridgeError(409, "disconnected")
        if session_id != session.session_id:
            raise BridgeError(409, "stale")
        if browser_activity:
            session.last_seen = now
        return session, now

    def connect(self):
        with self._lock:
            now = self._now()
            self._advance(now)
            session_id = secrets.token_urlsafe(24)
            self._session = _Session(session_id=session_id, last_seen=now)
            return {"status": "connected", "sessionId": session_id, "ready": False}

    def status(self):
        with self._lock:
            self._advance(self._now())
            session = self._session
            if session is None:
                return {
                    "status": "disconnected",
                    "sessionId": None,
                    "ready": False,
                    "active": None,
                    "waiting": None,
                    "gapPending": False,
                    "cancelPending": False,
                }
            active = None
            if session.active is not None:
                active = {
                    "requestId": session.active.request_id,
                    "state": "started" if session.active.started else "accepted",
                }
            waiting = None
            if session.waiting is not None:
                waiting = {
                    "requestId": session.waiting.request_id,
                    "state": "queued",
                }
            return {
                "status": "ready" if session.ready else "unready",
                "sessionId": session.session_id,
                "ready": session.ready,
                "active": active,
                "waiting": waiting,
                "gapPending": session.gap_due is not None,
                "cancelPending": session.cancel_pending_id is not None,
            }

    def set_ready(self, session_id, ready, voice_id=None):
        with self._lock:
            session, _ = self._require_session(session_id, browser_activity=True)
            if type(ready) is not bool:
                raise BridgeError(400, "invalid")
            if ready:
                if not _valid_voice_id(voice_id):
                    raise BridgeError(400, "invalid")
                session.ready = True
                session.voice_id = voice_id
            else:
                self._stop_locked(session)
                session.ready = False
                session.voice_id = None
            return {
                "status": "ready" if session.ready else "unready",
                "sessionId": session.session_id,
                "ready": session.ready,
            }

    def disconnect(self, session_id):
        with self._lock:
            self._require_session(session_id)
            self._session = None
            return {"status": "disconnected"}

    def _deadline(self, expires_at):
        now_mono = self._now()
        wall_now = self._wall_now()
        if not _finite_number(wall_now):
            raise BridgeError(503, "clock")
        if expires_at is None:
            absolute_deadline = (wall_now + DEFAULT_DEADLINE_SECONDS) * 1000.0
            if not _finite_number(absolute_deadline):
                raise BridgeError(503, "clock")
            return (
                now_mono + DEFAULT_DEADLINE_SECONDS,
                absolute_deadline,
            )
        if not _finite_number(expires_at):
            raise BridgeError(400, "invalid")
        expires_seconds = float(expires_at) / 1000.0
        if expires_seconds <= wall_now:
            raise BridgeError(410, "expired")
        remaining = expires_seconds - wall_now
        if remaining > MAX_REQUEST_LIFETIME_SECONDS:
            raise BridgeError(400, "invalid")
        return now_mono + remaining, float(expires_at)

    def admit(self, session_id, text, expires_at=None):
        with self._lock:
            if not _valid_text(text):
                raise BridgeError(400, "invalid")
            session, _ = self._require_session(session_id)
            if not session.ready:
                raise BridgeError(409, "unready")
            deadline, deadline_unix_ms = self._deadline(expires_at)
            if deadline <= self._now():
                raise BridgeError(410, "expired")
            if (
                session.active is None
                and session.waiting is None
                and session.gap_due is None
            ):
                line = _Line(
                    request_id=secrets.token_urlsafe(18),
                    text=text,
                    expires_at=deadline,
                    expires_at_unix_ms=deadline_unix_ms,
                    voice_id=session.voice_id,
                )
                session.active = line
                return {"status": "accepted", "requestId": line.request_id}, 202
            if session.active is not None and session.waiting is None:
                line = _Line(
                    request_id=secrets.token_urlsafe(18),
                    text=text,
                    expires_at=deadline,
                    expires_at_unix_ms=deadline_unix_ms,
                    voice_id=session.voice_id,
                )
                session.waiting = line
                self._emit(session, line, "queued")
                return {"status": "queued", "requestId": line.request_id}, 202
            raise BridgeError(429, "busy")

    def _stop_locked(self, session):
        active = session.active
        waiting = session.waiting
        if active is not None:
            self._emit(session, active, "canceled")
            if active.dispatched:
                # This barrier stays until the current browser session confirms
                # it has canceled this exact request.
                session.cancel_pending_id = active.request_id
        if waiting is not None:
            self._emit(session, waiting, "canceled")
        session.active = None
        session.waiting = None
        session.gap_due = None

    def stop(self, session_id=None, *, browser_origin=False):
        with self._lock:
            now = self._now()
            self._advance(now)
            session = self._session
            if browser_origin and session_id is None:
                raise BridgeError(400, "invalid")
            if session_id is not None:
                self._check_session_id(session_id)
                if session is None:
                    raise BridgeError(409, "disconnected")
                if session_id != session.session_id:
                    raise BridgeError(409, "stale")
                if browser_origin:
                    session.last_seen = now
            if session is not None:
                self._stop_locked(session)
            return {
                "status": "stopped",
                "cancelPending": (
                    session is not None and session.cancel_pending_id is not None
                ),
                "cancel": self._cancel_command(session) if session is not None else None,
            }

    def _cancel_command(self, session):
        if session is None or session.cancel_pending_id is None:
            return None
        return {
            "type": "cancel",
            "sessionId": session.session_id,
            "requestId": session.cancel_pending_id,
        }

    def poll(self, session_id, after=0):
        with self._lock:
            session, now = self._require_session(session_id, browser_activity=True)
            if (
                not isinstance(after, int)
                or isinstance(after, bool)
                or not 0 <= after <= MAX_EVENT_CURSOR
                or after > session.event_sequence
            ):
                raise BridgeError(400, "invalid")
            oldest = session.events[0]["sequence"] if session.events else 0
            events_lost = bool(oldest and after < oldest - 1)
            events = [event for event in session.events if event["sequence"] > after]
            command = self._cancel_command(session)
            if command is None and session.ready and session.active is not None:
                line = session.active
                if not line.dispatched:
                    # A request is dispatched once. If the browser never
                    # reports start, _advance fails it and fences the ID.
                    line.dispatched = True
                    line.start_deadline = now + START_TIMEOUT_SECONDS
                    command = {
                        "type": "speak",
                        "sessionId": session.session_id,
                        "requestId": line.request_id,
                        "text": line.text,
                        "voiceId": line.voice_id,
                        "expiresAt": line.expires_at_unix_ms,
                    }
            active = None
            if session.active is not None:
                active = {
                    "requestId": session.active.request_id,
                    "state": "started" if session.active.started else "accepted",
                }
            waiting = None
            if session.waiting is not None:
                waiting = {
                    "requestId": session.waiting.request_id,
                    "state": "queued",
                }
            return {
                "sessionId": session.session_id,
                "command": command,
                "events": events,
                "eventsLost": events_lost,
                "eventSequence": session.event_sequence,
                "active": active,
                "waiting": waiting,
                "gapPending": session.gap_due is not None,
            }

    def report_event(self, session_id, request_id, event_name):
        with self._lock:
            session, now = self._require_session(session_id, browser_activity=True)
            if not _valid_identifier(request_id):
                raise BridgeError(400, "invalid")
            if event_name not in {"started", "finished", "failed", "canceled"}:
                raise BridgeError(400, "invalid")

            if event_name == "canceled" and session.cancel_pending_id == request_id:
                session.cancel_pending_id = None
                return {"status": "cancellation_acknowledged"}

            line = session.active
            if line is None or line.request_id != request_id:
                raise BridgeError(409, "stale")
            if event_name == "started":
                if not line.dispatched or line.started:
                    raise BridgeError(409, "stale")
                line.started = True
                line.start_deadline = None
                self._emit(session, line, "started")
                return {"status": "started"}
            if not line.started:
                raise BridgeError(409, "stale")

            session.active = None
            self._emit(session, line, event_name)
            if event_name == "finished" and session.waiting is not None:
                # The gap is measured from this matched completion event, not
                # from admission, poll cadence, or the end of a timer callback.
                session.gap_due = now + POST_COMPLETION_GAP_SECONDS
            elif session.waiting is not None:
                # A failed line is no longer speaking; do not add a completion
                # gap that the browser did not report.
                self._promote_waiting(session)
            return {"status": event_name}


class VoiceBridgeHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, handler, *, state):
        self.state = state
        super().__init__(address, handler)

    def get_request(self):
        request, address = super().get_request()
        request.settimeout(2.0)
        return request, address

    def handle_error(self, _request, _client_address):
        # The request may contain performance text; never log request context.
        return


class VoiceBridgeRequestHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "EuterpeVoiceBridge"
    sys_version = ""

    @property
    def _expected_host(self):
        return f"{LOOPBACK_HOST}:{self.server.server_address[1]}"

    @property
    def _expected_origin(self):
        return f"http://{self._expected_host}"

    def log_message(self, _format, *_args):
        # Do not log request paths, headers, session IDs, or spoken text.
        return

    def send_error(self, code, message=None, explain=None):
        del message, explain
        self._send_json(code, {"status": "rejected", "reason": "invalid"})

    def _send_json(self, status, value, *, extra_headers=()):
        try:
            body = json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode(
                "utf-8"
            )
        except (TypeError, UnicodeEncodeError):
            status = 500
            body = b'{"status":"rejected","reason":"internal"}'
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for name, value in extra_headers:
            self.send_header(name, value)
        if self.close_connection:
            self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def _send_bridge_error(self, error):
        if error.reason in {"busy", "expired", "disconnected", "unready", "stale"}:
            body = {"status": error.reason}
        else:
            body = {"status": "rejected", "reason": error.reason}
        self._send_json(
            error.http_status,
            body,
        )

    def _request_path(self):
        try:
            parsed = urlsplit(self.path)
        except ValueError:
            raise BridgeError(400, "invalid") from None
        if parsed.scheme or parsed.netloc or parsed.fragment:
            raise BridgeError(400, "invalid")
        return parsed.path, parsed.query

    def _check_headers(self, *, browser_required=False):
        hosts = self.headers.get_all("Host", [])
        if len(hosts) != 1 or hosts[0] != self._expected_host:
            raise BridgeError(403, "host")
        origins = self.headers.get_all("Origin", [])
        if len(origins) > 1:
            raise BridgeError(403, "origin")
        if origins and origins[0] != self._expected_origin:
            raise BridgeError(403, "origin")
        if browser_required and not origins:
            raise BridgeError(403, "origin")
        return bool(origins)

    def _read_json(self):
        transfer_encoding = self.headers.get_all("Transfer-Encoding", [])
        content_lengths = self.headers.get_all("Content-Length", [])
        content_types = self.headers.get_all("Content-Type", [])
        if transfer_encoding or len(content_lengths) != 1 or len(content_types) != 1:
            self.close_connection = True
            raise BridgeError(400, "invalid")
        if content_types[0].strip().lower() != "application/json":
            self.close_connection = True
            raise BridgeError(415, "content_type")
        raw_length = content_lengths[0]
        if not raw_length.isascii() or not raw_length.isdecimal():
            self.close_connection = True
            raise BridgeError(400, "invalid")
        significant_length = raw_length.lstrip("0") or "0"
        if len(significant_length) > len(str(MAX_BODY_BYTES)):
            self.close_connection = True
            raise BridgeError(413, "too_large")
        length = int(significant_length)
        if length == 0:
            raise BridgeError(400, "invalid")
        if length > MAX_BODY_BYTES:
            self.close_connection = True
            raise BridgeError(413, "too_large")
        body = self.rfile.read(length)
        if len(body) != length:
            self.close_connection = True
            raise BridgeError(400, "invalid")
        try:
            value = json.loads(
                body.decode("utf-8"),
                object_pairs_hook=_unique_json_object,
                parse_constant=_reject_json_constant,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError, RecursionError):
            raise BridgeError(400, "invalid") from None
        if not isinstance(value, dict):
            raise BridgeError(400, "invalid")
        return value

    @staticmethod
    def _require_keys(value, required, optional=()):
        keys = set(value)
        required = set(required)
        optional = set(optional)
        if not required <= keys or not keys <= required | optional:
            raise BridgeError(400, "invalid")

    def _handle_get(self):
        path, query = self._request_path()
        browser_required = path.startswith("/browser/")
        self._check_headers(browser_required=browser_required)
        lengths = self.headers.get_all("Content-Length", [])
        transfer_encoding = self.headers.get_all("Transfer-Encoding", [])
        if (
            transfer_encoding
            or len(lengths) > 1
            or (
                lengths
                and (
                    not lengths[0].isascii()
                    or not lengths[0].isdecimal()
                    or (lengths[0].lstrip("0") or "0") != "0"
                )
            )
        ):
            self.close_connection = True
            raise BridgeError(400, "invalid")
        if query:
            raise BridgeError(400, "invalid")
        if path == "/status":
            self._send_json(200, self.server.state.status())
            return
        if path in _STATIC_ASSETS:
            filename, content_type = _STATIC_ASSETS[path]
            assets_root = Path(__file__).resolve().parent.parent / "assets"
            asset_path = assets_root / filename
            try:
                resolved_root = assets_root.resolve()
                resolved_path = asset_path.resolve(strict=True)
                if not resolved_path.is_relative_to(resolved_root):
                    raise FileNotFoundError
                data = resolved_path.read_bytes()
            except (OSError, RuntimeError, ValueError):
                raise BridgeError(404, "not_found") from None
            if len(data) > MAX_STATIC_ASSET_BYTES:
                raise BridgeError(413, "too_large")
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)
            return
        raise BridgeError(404, "not_found")

    def _handle_post(self):
        path, query = self._request_path()
        if query:
            raise BridgeError(400, "invalid")
        browser_required = path.startswith("/browser/")
        browser_origin = self._check_headers(browser_required=browser_required)
        value = self._read_json()

        if path == "/browser/connect":
            self._require_keys(value, ())
            self._send_json(201, self.server.state.connect())
            return
        if path == "/browser/ready":
            self._require_keys(value, ("sessionId", "ready"), ("voiceId",))
            if type(value["ready"]) is not bool:
                raise BridgeError(400, "invalid")
            if value["ready"]:
                self._require_keys(value, ("sessionId", "ready", "voiceId"))
            else:
                self._require_keys(value, ("sessionId", "ready"))
            self._send_json(
                200,
                self.server.state.set_ready(
                    value["sessionId"], value["ready"], value.get("voiceId")
                ),
            )
            return
        if path == "/browser/disconnect":
            self._require_keys(value, ("sessionId",))
            self._send_json(200, self.server.state.disconnect(value["sessionId"]))
            return
        if path == "/browser/poll":
            self._require_keys(value, ("sessionId",), ("after",))
            after = value.get("after", 0)
            self._send_json(200, self.server.state.poll(value["sessionId"], after))
            return
        if path == "/browser/event":
            self._require_keys(value, ("sessionId", "requestId", "event"))
            self._send_json(
                200,
                self.server.state.report_event(
                    value["sessionId"], value["requestId"], value["event"]
                ),
            )
            return
        if path == "/speak":
            self._require_keys(value, ("sessionId", "text"), ("expiresAt",))
            response, status = self.server.state.admit(
                value["sessionId"], value["text"], value.get("expiresAt")
            )
            self._send_json(status, response)
            return
        if path == "/stop":
            self._require_keys(value, (), ("sessionId",))
            if browser_origin and "sessionId" not in value:
                raise BridgeError(400, "invalid")
            self._send_json(
                200,
                self.server.state.stop(
                    value.get("sessionId"), browser_origin=browser_origin
                ),
            )
            return
        raise BridgeError(404, "not_found")

    def do_GET(self):
        try:
            self._handle_get()
        except BridgeError as error:
            self._send_bridge_error(error)

    def do_POST(self):
        try:
            self._handle_post()
        except BridgeError as error:
            # Some authorization failures are detected before consuming a
            # request body. Close that connection rather than parsing leftover
            # JSON as the next HTTP request on a keep-alive socket.
            self.close_connection = True
            self._send_bridge_error(error)

    def _method_not_allowed(self):
        self.close_connection = True
        try:
            self._check_headers()
        except BridgeError as error:
            self._send_bridge_error(error)
            return
        self._send_json(
            405,
            {"status": "rejected", "reason": "method"},
            extra_headers=(("Allow", "GET, POST"),),
        )

    do_HEAD = _method_not_allowed
    do_PUT = _method_not_allowed
    do_PATCH = _method_not_allowed
    do_DELETE = _method_not_allowed
    do_OPTIONS = _method_not_allowed


def create_server(
    host=LOOPBACK_HOST,
    port=DEFAULT_PORT,
    *,
    monotonic_clock=time.monotonic,
    wall_clock=time.time,
):
    """Create, but do not start, the loopback HTTP server."""
    if host != LOOPBACK_HOST:
        raise ValueError("voice bridge must bind to 127.0.0.1")
    if not isinstance(port, int) or isinstance(port, bool) or not 0 <= port <= 65_535:
        raise ValueError("port must be an integer from 0 to 65535")
    state = BridgeState(monotonic_clock=monotonic_clock, wall_clock=wall_clock)
    return VoiceBridgeHTTPServer(
        (LOOPBACK_HOST, port), VoiceBridgeRequestHandler, state=state
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run the Euterpe browser voice bridge")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args(argv)
    server = create_server(port=args.port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
