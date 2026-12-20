"""Foreground TTY client and bridge-side operator authority for mac-say.

The console is the only supported interactive operator client. Its TTY check
is a local usability/safety gate, not a defense against arbitrary code running
as the same macOS user. Operator state is injected; this module does not own a
speech queue, renderer, installed inventory, or audio readiness.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
import math
import os
import re
import secrets
import sys
import threading
import time
from typing import Protocol, TextIO

from euterpe.mac_say_bridge import (
    BridgeClient,
    BridgeError,
    BridgeRequest,
    BridgeRole,
    MAX_OPERATOR_CHALLENGE_SECONDS,
)
from euterpe.mac_say_contracts import (
    ContractError,
    HostDraft,
    InstalledVoice,
    RouteKind,
    SpeechRoute,
    VoiceClassification,
)
from euterpe.mac_say_context import (
    PerformanceContextSnapshot,
    PerformanceContextSource,
    bind_current_context,
    require_current_context,
)


CHALLENGE_TTL_SECONDS = 15.0
PRESENCE_TTL_SECONDS = 60.0
MAX_OPERATOR_LINE_CHARS = 1_024
_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")


class OperatorConsoleError(RuntimeError):
    """A safe local-console error code."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class HostReview:
    """One immutable Host request exactly as it is eligible for operator review.

    ``expires_at`` is a monotonic deadline supplied by the future bounded
    request/queue implementation. The controller always applies an earlier
    review-challenge deadline.
    """

    request_id: str
    text: str
    voice: InstalledVoice
    route: SpeechRoute
    context: PerformanceContextSnapshot
    expires_at: float

    def __post_init__(self):
        if (
            type(self.request_id) is not str
            or not self.request_id.isascii()
            or not _IDENTIFIER.fullmatch(self.request_id)
        ):
            raise ContractError("invalid_request_id")
        HostDraft(self.text)
        if (
            type(self.voice) is not InstalledVoice
            or self.voice.host_classification
            not in {VoiceClassification.PREMIUM, VoiceClassification.ENHANCED}
        ):
            raise ContractError("host_voice_unverified")
        if type(self.route) is not SpeechRoute:
            raise ContractError("invalid_route")
        if type(self.context) is not PerformanceContextSnapshot:
            raise ContractError("invalid_context")
        if type(self.expires_at) not in (int, float):
            raise ContractError("invalid_deadline")
        try:
            deadline = float(self.expires_at)
        except (OverflowError, ValueError):
            raise ContractError("invalid_deadline") from None
        if not math.isfinite(deadline) or deadline <= 0:
            raise ContractError("invalid_deadline")


class OperatorState(Protocol):
    """Narrow injected interface implemented by the bridge/queue integration.

    ``consume_host_approval`` and ``deny_host_review`` MUST atomically compare
    the review with current request state and consume/discard it once. In
    particular, approval must re-check the full HostReview, current context,
    selected voice, route, deadline, and request ID before changing queue state.
    ``configure_route`` must check installed-device inventory and must not
    create route-verification evidence. ``arm_mode`` must re-check its exact
    context and route at the state-change boundary. ``disarm_mode`` and
    ``stop`` invalidate matching active and waiting work.

    Every method must be local and bounded. No method may render speech or
    block on an audio process.
    """

    def current_host_review(self) -> HostReview | None: ...

    def is_mode_ready(self, mode: str) -> bool: ...

    def current_route(self, mode: str) -> SpeechRoute | None: ...

    def consume_host_approval(self, review: HostReview) -> bool: ...

    def deny_host_review(self, review: HostReview) -> bool: ...

    def configure_route(self, mode: str, route: SpeechRoute) -> bool: ...

    def arm_mode(
        self, mode: str, route: SpeechRoute, context: PerformanceContextSnapshot
    ) -> bool: ...

    def disarm_mode(self, mode: str) -> bool: ...

    def stop(self) -> bool: ...


@dataclass(frozen=True)
class _Presence:
    token: str
    expires_at: float


@dataclass(frozen=True)
class _Challenge:
    token: str
    presence_token: str
    review: HostReview
    expires_at: float


class OperatorController:
    """Bridge-side validation and one-use consumption for operator actions.

    Install ``handlers`` on ``MacSayBridge(operator_handlers=...)``. Readiness
    is never created here: Host review requires the injected state to report
    Host ready, and arming requires a current trusted context plus a separately
    injected owner-route verifier. Missing integrations fail closed.
    """

    def __init__(
        self,
        state: OperatorState,
        *,
        context_source: PerformanceContextSource | None = None,
        route_verified: Callable[[str, SpeechRoute], bool] | None = None,
        clock: Callable[[], float] = time.monotonic,
        challenge_ttl: float = CHALLENGE_TTL_SECONDS,
        presence_ttl: float = PRESENCE_TTL_SECONDS,
    ):
        if state is None:
            raise ValueError("operator state is required")
        if not callable(clock):
            raise ValueError("invalid operator clock")
        if (
            type(challenge_ttl) not in (int, float)
            or not math.isfinite(float(challenge_ttl))
            or challenge_ttl <= 0
            or challenge_ttl > MAX_OPERATOR_CHALLENGE_SECONDS
        ):
            raise ValueError("invalid challenge lifetime")
        if (
            type(presence_ttl) not in (int, float)
            or not math.isfinite(float(presence_ttl))
            or presence_ttl <= 0
        ):
            raise ValueError("invalid operator presence lifetime")
        if route_verified is not None and not callable(route_verified):
            raise ValueError("invalid route verifier")
        self._state = state
        self._context_source = context_source
        self._route_verified = route_verified
        self._clock = clock
        self._challenge_ttl = float(challenge_ttl)
        self._presence_ttl = float(presence_ttl)
        self._lock = threading.RLock()
        self._presence: _Presence | None = None
        self._challenge: _Challenge | None = None

    @property
    def handlers(self) -> Mapping[str, Callable[[BridgeRequest], Mapping[str, object]]]:
        """Return the fixed operator-only handler table for ``MacSayBridge``."""
        return {
            "console_open": self._console_open,
            "console_close": self._console_close,
            "review": self._review,
            "approve": self._approve,
            "deny": self._deny,
            "arm": self._arm,
            "disarm": self._disarm,
            "set_route": self._set_route,
            "stop": self._stop,
        }

    def _now(self) -> float:
        try:
            value = self._clock()
        except Exception:
            return float("nan")
        if type(value) not in (int, float):
            return float("nan")
        result = float(value)
        return result if math.isfinite(result) else float("nan")

    def _expire_locked(self, now: float) -> None:
        if self._presence is not None and now >= self._presence.expires_at:
            self._presence = None
            self._challenge = None
        elif self._challenge is not None and now >= self._challenge.expires_at:
            self._challenge = None

    def _presence_is_current(self, token: str | None) -> bool:
        now = self._now()
        if not math.isfinite(now):
            return False
        with self._lock:
            self._expire_locked(now)
            if (
                self._presence is None
                or type(token) is not str
                or token != self._presence.token
            ):
                return False
            self._presence = _Presence(token, now + self._presence_ttl)
            return True

    def _console_open(self, _request: BridgeRequest) -> Mapping[str, object]:
        now = self._now()
        if not math.isfinite(now):
            return {"status": "unavailable", "code": "operator_clock_unavailable"}
        with self._lock:
            self._expire_locked(now)
            if self._presence is not None:
                return {"status": "unavailable", "code": "console_already_active"}
            token = secrets.token_hex(16)
            self._presence = _Presence(token, now + self._presence_ttl)
            self._challenge = None
        return {"status": "active", "presenceId": token}

    def _console_close(self, request: BridgeRequest) -> Mapping[str, object]:
        now = self._now()
        with self._lock:
            if not math.isfinite(now):
                self._presence = None
                self._challenge = None
                return {"status": "closed"}
            self._expire_locked(now)
            if (
                self._presence is None
                or request.presence_id != self._presence.token
            ):
                return {"status": "unavailable", "code": "operator_presence_required"}
            self._presence = None
            self._challenge = None
        return {"status": "closed"}

    def _host_review_is_current(self, review: HostReview) -> bool:
        source = self._context_source
        verifier = self._route_verified
        if source is None or verifier is None:
            return False
        try:
            require_current_context(source, review.context)
            current_route = self._state.current_route("host")
            if type(current_route) is not SpeechRoute or current_route != review.route:
                return False
            if verifier("host", review.route) is not True:
                return False
            if self._state.is_mode_ready("host") is not True:
                return False
        except Exception:
            return False
        return True

    def _read_review(self) -> HostReview | None:
        try:
            review = self._state.current_host_review()
        except Exception:
            return None
        if type(review) is not HostReview or not self._host_review_is_current(review):
            return None
        if self._now() >= float(review.expires_at):
            return None
        return review

    @staticmethod
    def _review_payload(review: HostReview) -> dict[str, object]:
        route: dict[str, object] = {"kind": review.route.kind.value}
        if review.route.kind is RouteKind.DIRECT:
            route["intendedDevice"] = review.route.intended_device
        else:
            route["renderDirectory"] = review.route.render_directory
        return {
            "requestId": review.request_id,
            "text": review.text,
            "voice": {
                "id": review.voice.voice_id,
                "classification": review.voice.host_classification.value,
            },
            "route": route,
            "context": {
                "sessionId": review.context.session_id,
                "cueId": review.context.cue_id,
                "sequence": review.context.sequence,
                "stateRevision": review.context.state_revision,
                "epoch": review.context.epoch,
            },
        }

    def _review(self, request: BridgeRequest) -> Mapping[str, object]:
        if not self._presence_is_current(request.presence_id):
            return {"status": "unavailable", "code": "operator_presence_required"}
        now = self._now()
        review = self._read_review()
        if review is None or not math.isfinite(now):
            with self._lock:
                self._challenge = None
            return {"status": "unavailable", "code": "no_current_host_review"}
        expires_at = min(float(review.expires_at), now + self._challenge_ttl)
        seconds_left = math.ceil(expires_at - now)
        if seconds_left <= 0:
            with self._lock:
                self._challenge = None
            return {"status": "unavailable", "code": "review_expired"}
        challenge_token = secrets.token_hex(16)
        with self._lock:
            if self._presence is None or self._presence.token != request.presence_id:
                self._challenge = None
                return {"status": "unavailable", "code": "operator_presence_required"}
            self._challenge = _Challenge(
                challenge_token,
                request.presence_id,
                review,
                expires_at,
            )
        return {
            "status": "awaiting_approval",
            "challengeId": challenge_token,
            "expiresInSeconds": min(
                seconds_left, MAX_OPERATOR_CHALLENGE_SECONDS
            ),
            "review": self._review_payload(review),
        }

    def _take_challenge(
        self, request: BridgeRequest
    ) -> _Challenge | None:
        now = self._now()
        with self._lock:
            self._expire_locked(now)
            challenge = self._challenge
            if (
                not math.isfinite(now)
                or self._presence is None
                or request.presence_id != self._presence.token
                or challenge is None
                or request.presence_id != challenge.presence_token
                or request.challenge_id != challenge.token
                or request.request_id != challenge.review.request_id
                or now >= challenge.expires_at
            ):
                return None
            # Consume the capability before calling any injected queue code.
            # Even a failing callback cannot make this challenge replayable.
            self._challenge = None
            self._presence = _Presence(
                self._presence.token, now + self._presence_ttl
            )
            return challenge

    def _approve(self, request: BridgeRequest) -> Mapping[str, object]:
        if not self._presence_is_current(request.presence_id):
            return {"status": "unavailable", "code": "operator_presence_required"}
        challenge = self._take_challenge(request)
        if challenge is None:
            return {"status": "rejected", "code": "approval_challenge_invalid"}
        if self._read_review() != challenge.review:
            return {"status": "rejected", "code": "review_changed"}
        try:
            consumed = self._state.consume_host_approval(challenge.review) is True
        except Exception:
            consumed = False
        if not consumed:
            return {"status": "rejected", "code": "review_not_consumed"}
        return {"status": "approved", "requestId": challenge.review.request_id}

    def _deny(self, request: BridgeRequest) -> Mapping[str, object]:
        if not self._presence_is_current(request.presence_id):
            return {"status": "unavailable", "code": "operator_presence_required"}
        challenge = self._take_challenge(request)
        if challenge is None:
            return {"status": "rejected", "code": "approval_challenge_invalid"}
        try:
            denied = self._state.deny_host_review(challenge.review) is True
        except Exception:
            denied = False
        if not denied:
            return {"status": "rejected", "code": "review_not_denied"}
        return {"status": "denied", "requestId": challenge.review.request_id}

    def _current_route_and_context(
        self, mode: str
    ) -> tuple[SpeechRoute, PerformanceContextSnapshot] | None:
        if self._context_source is None or self._route_verified is None:
            return None
        try:
            context = bind_current_context(self._context_source)
            route = self._state.current_route(mode)
            if type(route) is not SpeechRoute:
                return None
            if self._route_verified(mode, route) is not True:
                return None
            return route, context
        except Exception:
            return None

    def _arm(self, request: BridgeRequest) -> Mapping[str, object]:
        if not self._presence_is_current(request.presence_id):
            return {"status": "unavailable", "code": "operator_presence_required"}
        if request.mode not in {"host", "instrument"}:
            return {"status": "rejected", "code": "invalid_mode"}
        bound = self._current_route_and_context(request.mode)
        if bound is None:
            return {"status": "unavailable", "code": "route_or_context_unverified"}
        route, context = bound
        try:
            armed = (
                self._state.arm_mode(request.mode, route, context) is True
            )
        except Exception:
            armed = False
        if not armed:
            return {"status": "unavailable", "code": "arm_not_available"}
        return {"status": "armed", "state": request.mode}

    def _disarm_one(self, mode: str) -> bool:
        try:
            return self._state.disarm_mode(mode) is True
        except Exception:
            return False

    def _disarm(self, request: BridgeRequest) -> Mapping[str, object]:
        if not self._presence_is_current(request.presence_id):
            return {"status": "unavailable", "code": "operator_presence_required"}
        with self._lock:
            self._challenge = None
        modes = ("host", "instrument") if request.mode == "all" else (request.mode,)
        results = [self._disarm_one(mode) for mode in modes]
        if not all(results):
            return {"status": "unavailable", "code": "disarm_not_available"}
        return {"status": "disarmed", "state": request.mode or "all"}

    def _set_route(self, request: BridgeRequest) -> Mapping[str, object]:
        if not self._presence_is_current(request.presence_id):
            return {"status": "unavailable", "code": "operator_presence_required"}
        if request.mode not in {"host", "instrument"} or type(request.route) is not SpeechRoute:
            return {"status": "rejected", "code": "invalid_route"}
        with self._lock:
            self._challenge = None
        # Route changes cannot leave the prior mode armed if configuration
        # fails partway through.
        if not self._disarm_one(request.mode):
            return {"status": "unavailable", "code": "disarm_not_available"}
        try:
            configured = (
                self._state.configure_route(request.mode, request.route) is True
            )
        except Exception:
            configured = False
        if not configured:
            return {"status": "rejected", "code": "route_not_configured"}
        return {"status": "route_configured", "state": request.mode}

    def _stop(self, request: BridgeRequest) -> Mapping[str, object]:
        if not self._presence_is_current(request.presence_id):
            return {"status": "unavailable", "code": "operator_presence_required"}
        with self._lock:
            self._challenge = None
        try:
            stopped = self._state.stop() is True
        except Exception:
            stopped = False
        if not stopped:
            return {"status": "unavailable", "code": "stop_not_available"}
        return {"status": "stopped"}


class _ControllingTTY:
    """Read/write the real controlling terminal, not process stdin/stdout."""

    def __init__(self):
        self._fd: int | None = None
        self._reader: TextIO | None = None
        self._writer: TextIO | None = None

    def __enter__(self) -> _ControllingTTY:
        flags = os.O_RDWR | getattr(os, "O_CLOEXEC", 0)
        try:
            fd = os.open("/dev/tty", flags)
        except OSError:
            raise OperatorConsoleError("controlling_tty_required") from None
        self._fd = fd
        if not os.isatty(fd) or not self.is_foreground():
            self.close()
            raise OperatorConsoleError("foreground_tty_required")
        try:
            self._reader = os.fdopen(
                os.dup(fd), "r", encoding="utf-8", errors="strict", newline=""
            )
            self._writer = os.fdopen(
                os.dup(fd),
                "w",
                encoding="utf-8",
                errors="strict",
                newline="",
                buffering=1,
            )
        except OSError:
            self.close()
            raise OperatorConsoleError("controlling_tty_unavailable") from None
        return self

    def is_foreground(self) -> bool:
        fd = self._fd
        if fd is None:
            return False
        try:
            return os.isatty(fd) and os.tcgetpgrp(fd) == os.getpgrp()
        except OSError:
            return False

    def readline(self, limit: int) -> str:
        if not self.is_foreground() or self._reader is None:
            raise OperatorConsoleError("foreground_tty_required")
        return self._reader.readline(limit)

    def write(self, value: str) -> None:
        if not self.is_foreground() or self._writer is None:
            raise OperatorConsoleError("foreground_tty_required")
        self._writer.write(value)
        self._writer.flush()

    def close(self) -> None:
        for stream in (self._reader, self._writer):
            if stream is not None:
                try:
                    stream.close()
                except OSError:
                    pass
        self._reader = None
        self._writer = None
        if self._fd is not None:
            try:
                os.close(self._fd)
            except OSError:
                pass
            self._fd = None

    def __exit__(self, _exc_type, _exc, _traceback) -> None:
        self.close()


class OperatorConsole:
    """Synchronous foreground console that sends controls only to operator.sock."""

    def __init__(
        self,
        *,
        client: object | None = None,
        tty_factory: Callable[[], object] = _ControllingTTY,
    ):
        self._client = client or BridgeClient(BridgeRole.OPERATOR)
        self._tty_factory = tty_factory
        self.error_code: str | None = None

    def run(self) -> int:
        """Run until quit, EOF, loss of foreground TTY, or a safe transport error."""
        try:
            with self._tty_factory() as tty:
                if not self._is_foreground(tty):
                    raise OperatorConsoleError("foreground_tty_required")
                presence_id: str | None = None
                try:
                    opened = self._request({"op": "console_open"}, tty)
                    if opened.get("status") != "active":
                        self._print_status(tty, opened)
                        return 1
                    presence_id = opened.get("presenceId")
                    if type(presence_id) is not str:
                        raise OperatorConsoleError("invalid_presence_response")
                    tty.write(
                        "mac-say operator console. Commands: review, arm MODE, "
                        "disarm MODE|all, route, stop, quit.\n"
                    )
                    while True:
                        command = self._readline(tty, "operator> ")
                        if command is None:
                            return 0
                        if command == "quit":
                            return 0
                        if command == "review":
                            self._review(tty, presence_id)
                        elif command in {"arm host", "arm instrument"}:
                            mode = command.split(" ", 1)[1]
                            response = self._request(
                                {"op": "arm", "presenceId": presence_id, "mode": mode},
                                tty,
                            )
                            self._print_status(tty, response)
                        elif command in {
                            "disarm host",
                            "disarm instrument",
                            "disarm all",
                        }:
                            mode = command.split(" ", 1)[1]
                            response = self._request(
                                {
                                    "op": "disarm",
                                    "presenceId": presence_id,
                                    "mode": mode,
                                },
                                tty,
                            )
                            self._print_status(tty, response)
                        elif command == "route":
                            self._configure_route(tty, presence_id)
                        elif command == "stop":
                            self._local_stop(tty, presence_id)
                        else:
                            tty.write(
                                "Unknown command. Use review, arm MODE, disarm MODE|all, "
                                "route, stop, or quit.\n"
                            )
                finally:
                    if presence_id is not None and self._is_foreground(tty):
                        try:
                            self._request(
                                {"op": "console_close", "presenceId": presence_id},
                                tty,
                            )
                        except (BridgeError, OperatorConsoleError):
                            pass
        except OperatorConsoleError as exc:
            self.error_code = exc.code
            return 1
        except BridgeError as exc:
            self.error_code = exc.code
            return 1
        except (OSError, UnicodeError):
            self.error_code = "operator_console_io_failed"
            return 1

    @staticmethod
    def _is_foreground(tty: object) -> bool:
        checker = getattr(tty, "is_foreground", None)
        if not callable(checker):
            return False
        try:
            return checker() is True
        except Exception:
            return False

    def _request(self, message: dict[str, object], tty: object) -> dict[str, object]:
        if not self._is_foreground(tty):
            raise OperatorConsoleError("foreground_tty_required")
        response = self._client.request(message)
        if type(response) is not dict:
            raise OperatorConsoleError("invalid_operator_response")
        return response

    def _readline(self, tty: object, prompt: str) -> str | None:
        if not self._is_foreground(tty):
            raise OperatorConsoleError("foreground_tty_required")
        tty.write(prompt)
        line = tty.readline(MAX_OPERATOR_LINE_CHARS + 2)
        if line == "":
            return None
        if len(line) > MAX_OPERATOR_LINE_CHARS + 1 or not line.endswith("\n"):
            raise OperatorConsoleError("operator_line_too_long")
        line = line[:-1]
        if line.endswith("\r"):
            line = line[:-1]
        return line

    @staticmethod
    def _print_status(tty: object, response: Mapping[str, object]) -> None:
        status = response.get("status", "unavailable")
        code = response.get("code")
        if type(status) is not str:
            status = "unavailable"
        if type(code) is str:
            tty.write(f"{status}: {code}\n")
        else:
            tty.write(f"{status}\n")

    def _review(self, tty: object, presence_id: str) -> None:
        response = self._request(
            {"op": "review", "presenceId": presence_id},
            tty,
        )
        if response.get("status") != "awaiting_approval":
            self._print_status(tty, response)
            return
        review = response.get("review")
        challenge_id = response.get("challengeId")
        if (
            type(review) is not dict
            or type(challenge_id) is not str
            or type(response.get("expiresInSeconds")) is not int
        ):
            raise OperatorConsoleError("invalid_review_response")
        self._display_review(tty, review, response["expiresInSeconds"])
        confirmation = self._readline(
            tty,
            f"Type APPROVE {review['requestId']} or DENY {review['requestId']}; "
            "anything else cancels: ",
        )
        if confirmation == f"APPROVE {review['requestId']}":
            result = self._request(
                {
                    "op": "approve",
                    "presenceId": presence_id,
                    "challengeId": challenge_id,
                    "requestId": review["requestId"],
                },
                tty,
            )
            self._print_status(tty, result)
        elif confirmation == f"DENY {review['requestId']}":
            result = self._request(
                {
                    "op": "deny",
                    "presenceId": presence_id,
                    "challengeId": challenge_id,
                    "requestId": review["requestId"],
                },
                tty,
            )
            self._print_status(tty, result)
        else:
            tty.write("No approval or denial sent.\n")

    @staticmethod
    def _display_review(
        tty: object, review: Mapping[str, object], expires_in_seconds: int
    ) -> None:
        text = review["text"]
        voice = review["voice"]
        route = review["route"]
        context = review["context"]
        if (
            type(text) is not str
            or type(voice) is not dict
            or type(route) is not dict
            or type(context) is not dict
        ):
            raise OperatorConsoleError("invalid_review_response")
        encoded = text.encode("utf-8")
        tty.write(
            f"\nHost request {review['requestId']} — review expires in "
            f"{expires_in_seconds} seconds.\n"
        )
        tty.write(
            f"Exact Host text ({len(text)} code points, {len(encoded)} UTF-8 bytes):\n"
            "----- BEGIN EXACT HOST TEXT -----\n"
        )
        tty.write(text)
        tty.write(
            "\n----- END EXACT HOST TEXT -----\n"
            f"Exact representation: {text!r}\n"
            f"Selected voice: {voice['id']} ({voice['classification']})\n"
        )
        if route["kind"] == RouteKind.DIRECT.value:
            tty.write(f"Route: direct; intended device: {route['intendedDevice']}\n")
        else:
            tty.write(
                f"Route: render; project-local directory: {route['renderDirectory']}\n"
            )
        tty.write(
            "Trusted context: "
            f"session={context['sessionId']}; cue={context['cueId']}; "
            f"sequence={context['sequence']}; revision={context['stateRevision']}; "
            f"epoch={context['epoch']}\n"
        )

    def _configure_route(self, tty: object, presence_id: str) -> None:
        mode = self._readline(tty, "mode (host/instrument): ")
        if mode not in {"host", "instrument"}:
            tty.write("Route configuration canceled: invalid mode.\n")
            return
        kind = self._readline(tty, "route kind (direct/render): ")
        if kind == "direct":
            device = self._readline(tty, "exact installed output device: ")
            if device is None:
                return
            route_input: dict[str, object] = {
                "kind": "direct",
                "intendedDevice": device,
            }
        elif kind == "render":
            directory = self._readline(
                tty, "project-relative render directory (tmp/mac-say/...): "
            )
            if directory is None:
                return
            route_input = {
                "kind": "render",
                "renderDirectory": directory,
            }
        else:
            tty.write("Route configuration canceled: invalid route kind.\n")
            return
        try:
            if kind == "direct":
                SpeechRoute(
                    RouteKind.DIRECT,
                    intended_device=route_input["intendedDevice"],
                )
            else:
                SpeechRoute(
                    RouteKind.RENDER,
                    render_directory=route_input["renderDirectory"],
                )
        except ContractError as exc:
            tty.write(f"route rejected: {exc.code}\n")
            return
        response = self._request(
            {
                "op": "set_route",
                "presenceId": presence_id,
                "mode": mode,
                "route": route_input,
            },
            tty,
        )
        self._print_status(tty, response)

    def _local_stop(self, tty: object, presence_id: str) -> None:
        confirmation = self._readline(
            tty, "Type STOP to clear bridge speech work: "
        )
        if confirmation != "STOP":
            tty.write("Stop canceled.\n")
            return
        response = self._request(
            {"op": "stop", "presenceId": presence_id},
            tty,
        )
        self._print_status(tty, response)


def main() -> int:
    """Run the operator-only foreground console; never start a bridge implicitly."""
    console = OperatorConsole()
    result = console.run()
    if result and console.error_code:
        sys.stderr.write(
            f"mac-say operator console unavailable: {console.error_code}\n"
        )
    return result


if __name__ == "__main__":
    raise SystemExit(main())
