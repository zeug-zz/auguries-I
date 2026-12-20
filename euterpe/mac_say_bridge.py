"""Headless, role-separated Unix-socket transport for the native ``say`` path.

The bridge is intentionally a transport boundary only: it does not approve
Host text, arm a mode, configure a route, queue a request, or start speech.
Importing this module has no runtime side effects.

Wire protocol
-------------
Each connection carries exactly one frame: a four-byte unsigned big-endian
payload length followed by that many UTF-8 bytes containing one JSON object.
Frames are capped at :data:`MAX_FRAME_BYTES` (requests) and
:data:`MAX_RESPONSE_BYTES` (responses). Duplicate JSON keys, non-finite
numbers, invalid Unicode, unknown fields, and unknown operations are rejected.

The caller socket accepts exactly these envelopes:

* ``{"op":"host_draft","idempotencyKey":"...","content":{"text":"..."}}``
* ``{"op":"instrument_gesture","idempotencyKey":"...","content":{...}}``
* ``{"op":"stop"}``

The operator socket accepts controls only through an injected operator
controller. Its presence handshake and review details are never available on
the caller socket. The two predictable socket names are ``caller.sock`` and
``operator.sock`` under the private project-local ``tmp/mac-say/`` directory.
There is no TCP or other network listener.

The socket split and owner-only filesystem permissions separate model-callable
operations from the local operator path. This is not a boundary against
arbitrary code running as the same macOS user.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import Enum
import json
import math
import os
from pathlib import Path
import re
import secrets
import socket
import stat
import struct
import threading
import time
from euterpe.mac_say_contracts import (
    ContractError,
    HostDraft,
    InstalledVoice,
    InstrumentScore,
    RouteKind,
    SpeechRoute,
    VoiceClassification,
    validate_host_content,
    validate_instrument_content,
)
from euterpe.mac_say_context import ContextError, PerformanceContextSnapshot


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RUNTIME_DIR = Path("tmp/mac-say")

CALLER_SOCKET_NAME = "caller.sock"
OPERATOR_SOCKET_NAME = "operator.sock"
LOCK_FILE_NAME = "bridge.lock"

MAX_FRAME_BYTES = 8_192
MAX_RESPONSE_BYTES = 2_048
MAX_OPERATOR_RESPONSE_BYTES = 4_096
MAX_IDEMPOTENCY_KEY_BYTES = 128
MAX_UNIX_SOCKET_PATH_BYTES = 103
MAX_TIMEOUT_SECONDS = 30.0
MAX_OPERATOR_CHALLENGE_SECONDS = 15
LISTEN_BACKLOG = 1

CALLER_OPERATIONS = frozenset(
    {"host_draft", "instrument_gesture", "stop"}
)
OPERATOR_OPERATIONS = frozenset(
    {
        "console_open",
        "console_close",
        "review",
        "approve",
        "deny",
        "arm",
        "disarm",
        "set_route",
        "stop",
    }
)
_SPEECH_OPERATIONS = frozenset({"host_draft", "instrument_gesture"})
_IDEMPOTENCY_KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_CODE = re.compile(r"[a-z][a-z0-9_]{0,63}\Z")
_IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_STATUS = re.compile(r"[a-z][a-z0-9_-]{0,31}\Z")
_CAPABILITY = re.compile(r"[0-9a-f]{32}\Z")


class BridgeError(RuntimeError):
    """A bridge failure with a safe, content-free error code."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


class BridgeProtocolError(BridgeError):
    """A malformed or out-of-contract wire message."""


class BridgeSecurityError(BridgeError):
    """A filesystem or socket state that must fail closed."""


class BridgeAlreadyRunning(BridgeError):
    """An existing lock or socket path prevents a safe startup."""


class BridgeRole(str, Enum):
    CALLER = "caller"
    OPERATOR = "operator"


@dataclass(frozen=True)
class BridgeRequest:
    """One validated request delivered to an injected local handler."""

    role: BridgeRole
    op: str
    idempotency_key: str | None = None
    content: HostDraft | InstrumentScore | None = None
    presence_id: str | None = None
    challenge_id: str | None = None
    request_id: str | None = None
    mode: str | None = None
    route: SpeechRoute | None = None


BridgeHandler = Callable[[BridgeRequest], Mapping[str, object]]
ReadinessProvider = Callable[[], bool]
SessionLifecycle = Callable[[str | None], None]


def _reject_constant(_value: str) -> None:
    raise BridgeProtocolError("non_finite_number")


def _parse_float(value: str) -> float:
    parsed = float(value)
    if not math.isfinite(parsed):
        raise BridgeProtocolError("non_finite_number")
    return parsed


def _object_without_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise BridgeProtocolError("duplicate_key")
        result[key] = value
    return result


def _validate_json_tree(value: object, *, depth: int = 0, budget: list[int] | None = None) -> None:
    """Bound parsed/locally-built JSON structure as well as its encoded bytes."""
    if budget is None:
        budget = [1_024]
    budget[0] -= 1
    if budget[0] < 0 or depth > 24:
        raise BridgeProtocolError("json_structure_too_large")

    if value is None or type(value) is bool:
        return
    if type(value) is int:
        if value.bit_length() > 1_024:
            raise BridgeProtocolError("number_too_large")
        return
    if type(value) is float:
        if not math.isfinite(value):
            raise BridgeProtocolError("non_finite_number")
        return
    if type(value) is str:
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            raise BridgeProtocolError("invalid_unicode") from None
        return
    if type(value) is list:
        for item in value:
            _validate_json_tree(item, depth=depth + 1, budget=budget)
        return
    if type(value) is dict:
        for key, item in value.items():
            if type(key) is not str:
                raise BridgeProtocolError("invalid_json_key")
            _validate_json_tree(key, depth=depth + 1, budget=budget)
            _validate_json_tree(item, depth=depth + 1, budget=budget)
        return
    raise BridgeProtocolError("invalid_json_value")


def _operator_route(value: object) -> SpeechRoute:
    """Parse the closed route object used only on the operator socket."""
    if type(value) is not dict or type(value.get("kind")) is not str:
        raise BridgeProtocolError("invalid_route")
    kind = value["kind"]
    try:
        route_kind = RouteKind(kind)
    except ValueError:
        raise BridgeProtocolError("invalid_route_kind") from None
    try:
        if route_kind is RouteKind.DIRECT:
            if set(value) != {"kind", "intendedDevice"}:
                raise BridgeProtocolError("invalid_fields")
            return SpeechRoute(
                kind=route_kind,
                intended_device=value["intendedDevice"],
            )
        if set(value) != {"kind", "renderDirectory"}:
            raise BridgeProtocolError("invalid_fields")
        return SpeechRoute(
            kind=route_kind,
            render_directory=value["renderDirectory"],
        )
    except ContractError as exc:
        raise BridgeProtocolError(exc.code) from None


def _validate_operator_review(value: object) -> None:
    """Validate complete review details before they cross the operator socket."""
    expected = {"requestId", "text", "voice", "route", "context"}
    if type(value) is not dict or set(value) != expected:
        raise BridgeProtocolError("invalid_review")
    request_id = value["requestId"]
    if (
        type(request_id) is not str
        or not request_id.isascii()
        or not _IDENTIFIER.fullmatch(request_id)
    ):
        raise BridgeProtocolError("invalid_review")
    try:
        HostDraft(value["text"])
    except ContractError:
        raise BridgeProtocolError("invalid_review") from None

    voice = value["voice"]
    if type(voice) is not dict or set(voice) != {"id", "classification"}:
        raise BridgeProtocolError("invalid_review")
    try:
        classification = VoiceClassification(voice["classification"])
        selected_voice = InstalledVoice(voice["id"], classification)
    except (ContractError, TypeError, ValueError):
        raise BridgeProtocolError("invalid_review") from None
    if selected_voice.host_classification not in {
        VoiceClassification.PREMIUM,
        VoiceClassification.ENHANCED,
    }:
        raise BridgeProtocolError("invalid_review")

    _operator_route(value["route"])
    context = value["context"]
    if type(context) is not dict or set(context) != {
        "sessionId",
        "cueId",
        "sequence",
        "stateRevision",
        "epoch",
    }:
        raise BridgeProtocolError("invalid_review")
    try:
        PerformanceContextSnapshot(
            session_id=context["sessionId"],
            cue_id=context["cueId"],
            sequence=context["sequence"],
            state_revision=context["stateRevision"],
            epoch=context["epoch"],
        )
    except (ContextError, TypeError):
        raise BridgeProtocolError("invalid_review") from None


def encode_frame(
    message: dict[str, object], *, max_bytes: int = MAX_FRAME_BYTES
) -> bytes:
    """Serialize one JSON object as a bounded, length-prefixed frame."""
    if type(message) is not dict:
        raise BridgeProtocolError("invalid_object")
    _validate_json_tree(message)
    try:
        payload = json.dumps(
            message,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError, RecursionError):
        raise BridgeProtocolError("invalid_json") from None
    if not payload:
        raise BridgeProtocolError("empty_frame")
    if len(payload) > max_bytes:
        raise BridgeProtocolError("frame_too_large")
    return struct.pack("!I", len(payload)) + payload


def decode_object(payload: bytes) -> dict[str, object]:
    """Decode a strict UTF-8 JSON object, rejecting duplicates and non-finite values."""
    try:
        text = payload.decode("utf-8", errors="strict")
        value = json.loads(
            text,
            object_pairs_hook=_object_without_duplicates,
            parse_constant=_reject_constant,
            parse_float=_parse_float,
        )
    except BridgeProtocolError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError, ValueError):
        raise BridgeProtocolError("invalid_json") from None
    if type(value) is not dict:
        raise BridgeProtocolError("invalid_object")
    _validate_json_tree(value)
    return value


def _receive_exact(
    connection: socket.socket, size: int, deadline: float | None
) -> bytes:
    chunks: list[bytes] = []
    remaining = size
    while remaining:
        if deadline is not None:
            remaining_time = deadline - time.monotonic()
            if remaining_time <= 0:
                raise socket.timeout("frame deadline exceeded")
            connection.settimeout(remaining_time)
        chunk = connection.recv(remaining)
        if not chunk:
            raise BridgeProtocolError("truncated_frame")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def receive_frame(
    connection: socket.socket,
    *,
    max_bytes: int = MAX_RESPONSE_BYTES,
    timeout: float | None = None,
) -> dict[str, object]:
    """Read one bounded frame under one deadline covering header and body."""
    frame_timeout = connection.gettimeout() if timeout is None else timeout
    if frame_timeout is None:
        deadline = None
    else:
        deadline = time.monotonic() + _validated_timeout(frame_timeout)
    header = _receive_exact(connection, 4, deadline)
    size = struct.unpack("!I", header)[0]
    if size == 0:
        raise BridgeProtocolError("empty_frame")
    if size > max_bytes:
        raise BridgeProtocolError("frame_too_large")
    return decode_object(_receive_exact(connection, size, deadline))


def send_frame(
    connection: socket.socket,
    message: dict[str, object],
    *,
    max_bytes: int = MAX_RESPONSE_BYTES,
) -> None:
    """Write one bounded frame to a connected Unix stream socket."""
    connection.sendall(encode_frame(message, max_bytes=max_bytes))


def validate_request(role: BridgeRole | str, message: object) -> BridgeRequest:
    """Validate a request against the fixed operation set for one socket role."""
    try:
        parsed_role = role if type(role) is BridgeRole else BridgeRole(role)
    except (TypeError, ValueError):
        raise BridgeProtocolError("invalid_role") from None
    if type(message) is not dict:
        raise BridgeProtocolError("invalid_object")

    op = message.get("op")
    if type(op) is not str:
        raise BridgeProtocolError("invalid_operation")

    if parsed_role is BridgeRole.CALLER:
        if op not in CALLER_OPERATIONS:
            raise BridgeProtocolError("unsupported_operation")
        if op == "stop":
            if set(message) != {"op"}:
                raise BridgeProtocolError("invalid_fields")
            return BridgeRequest(parsed_role, op)

        if set(message) != {"op", "idempotencyKey", "content"}:
            raise BridgeProtocolError("invalid_fields")
        idempotency_key = message["idempotencyKey"]
        if (
            type(idempotency_key) is not str
            or not idempotency_key.isascii()
            or not _IDEMPOTENCY_KEY.fullmatch(idempotency_key)
            or len(idempotency_key.encode("ascii")) > MAX_IDEMPOTENCY_KEY_BYTES
        ):
            raise BridgeProtocolError("invalid_idempotency_key")
        content = message["content"]
        if type(content) is not dict:
            raise BridgeProtocolError("invalid_content")
        try:
            validated_content = (
                validate_host_content(content)
                if op == "host_draft"
                else validate_instrument_content(content)
            )
        except ContractError as exc:
            raise BridgeProtocolError(exc.code) from None
        return BridgeRequest(
            parsed_role,
            op,
            idempotency_key=idempotency_key,
            content=validated_content,
        )

    if op not in OPERATOR_OPERATIONS:
        raise BridgeProtocolError("unsupported_operation")
    if op == "console_open":
        if set(message) != {"op"}:
            raise BridgeProtocolError("invalid_fields")
        return BridgeRequest(parsed_role, op)

    presence_id = message.get("presenceId")
    if type(presence_id) is not str or not _CAPABILITY.fullmatch(presence_id):
        raise BridgeProtocolError("invalid_presence")

    if op in {"console_close", "review", "stop"}:
        if set(message) != {"op", "presenceId"}:
            raise BridgeProtocolError("invalid_fields")
        return BridgeRequest(parsed_role, op, presence_id=presence_id)

    if op in {"approve", "deny"}:
        if set(message) != {"op", "presenceId", "challengeId", "requestId"}:
            raise BridgeProtocolError("invalid_fields")
        challenge_id = message["challengeId"]
        request_id = message["requestId"]
        if type(challenge_id) is not str or not _CAPABILITY.fullmatch(challenge_id):
            raise BridgeProtocolError("invalid_challenge")
        if (
            type(request_id) is not str
            or not request_id.isascii()
            or not _IDENTIFIER.fullmatch(request_id)
        ):
            raise BridgeProtocolError("invalid_request_id")
        return BridgeRequest(
            parsed_role,
            op,
            presence_id=presence_id,
            challenge_id=challenge_id,
            request_id=request_id,
        )

    if op in {"arm", "disarm", "set_route"}:
        expected_fields = (
            {"op", "presenceId", "mode", "route"}
            if op == "set_route"
            else {"op", "presenceId", "mode"}
        )
        if set(message) != expected_fields:
            raise BridgeProtocolError("invalid_fields")
        mode = message["mode"]
        valid_modes = {"host", "instrument"}
        if op == "disarm":
            valid_modes = valid_modes | {"all"}
        if type(mode) is not str or mode not in valid_modes:
            raise BridgeProtocolError("invalid_mode")
        route = _operator_route(message["route"]) if op == "set_route" else None
        return BridgeRequest(
            parsed_role,
            op,
            presence_id=presence_id,
            mode=mode,
            route=route,
        )

    raise BridgeProtocolError("unsupported_operation")


_BASE_RESPONSE_KEYS = frozenset(
    {"sessionId", "status", "code", "requestId", "state", "ready"}
)
_OPERATOR_RESPONSE_KEYS = frozenset(
    {"presenceId", "challengeId", "review", "expiresInSeconds"}
)


def _validate_response(
    message: object, role: BridgeRole | str = BridgeRole.CALLER
) -> dict[str, object]:
    if type(message) is not dict:
        raise BridgeProtocolError("invalid_response")
    try:
        parsed_role = role if type(role) is BridgeRole else BridgeRole(role)
    except (TypeError, ValueError):
        raise BridgeProtocolError("invalid_role") from None
    allowed_keys = _BASE_RESPONSE_KEYS
    if parsed_role is BridgeRole.OPERATOR:
        allowed_keys = allowed_keys | _OPERATOR_RESPONSE_KEYS
    if not {"sessionId", "status"} <= set(message) or not set(message) <= allowed_keys:
        raise BridgeProtocolError("invalid_response")
    session_id = message["sessionId"]
    status_value = message["status"]
    if (
        type(session_id) is not str
        or not re.fullmatch(r"[0-9a-f]{32}", session_id)
        or type(status_value) is not str
        or not _STATUS.fullmatch(status_value)
    ):
        raise BridgeProtocolError("invalid_response")
    for key in ("code", "requestId", "state"):
        if key not in message:
            continue
        value = message[key]
        if type(value) is not str or not value or len(value) > 128 or not value.isascii():
            raise BridgeProtocolError("invalid_response")
    if "code" in message and not _CODE.fullmatch(message["code"]):
        raise BridgeProtocolError("invalid_response")
    if "requestId" in message and not _IDENTIFIER.fullmatch(message["requestId"]):
        raise BridgeProtocolError("invalid_response")
    if "state" in message and len(message["state"]) > 32:
        raise BridgeProtocolError("invalid_response")
    if "ready" in message and type(message["ready"]) is not bool:
        raise BridgeProtocolError("invalid_response")
    for key in ("presenceId", "challengeId"):
        if key in message and (
            type(message[key]) is not str
            or not _CAPABILITY.fullmatch(message[key])
        ):
            raise BridgeProtocolError("invalid_response")
    if "expiresInSeconds" in message and (
        type(message["expiresInSeconds"]) is not int
        or not 1 <= message["expiresInSeconds"] <= MAX_OPERATOR_CHALLENGE_SECONDS
    ):
        raise BridgeProtocolError("invalid_response")
    if "review" in message:
        if parsed_role is not BridgeRole.OPERATOR:
            raise BridgeProtocolError("invalid_response")
        _validate_operator_review(message["review"])
        if not {"challengeId", "expiresInSeconds"} <= set(message):
            raise BridgeProtocolError("invalid_response")
    return message


def _runtime_parts(runtime_dir: str | os.PathLike[str]) -> tuple[str, ...]:
    try:
        value = os.fspath(runtime_dir)
    except TypeError:
        raise BridgeSecurityError("invalid_runtime_directory") from None
    if (
        type(value) is not str
        or not value
        or value.startswith("/")
        or "\\" in value
        or "\x00" in value
    ):
        raise BridgeSecurityError("invalid_runtime_directory")
    parts = tuple(value.split("/"))
    if (
        len(parts) < 2
        or parts[:2] != ("tmp", "mac-say")
        or any(
            not re.fullmatch(r"[A-Za-z0-9._-]{1,40}", part)
            or part in {".", ".."}
            for part in parts
        )
        or len(parts) > 8
    ):
        raise BridgeSecurityError("invalid_runtime_directory")
    return parts


def _directory_flags() -> int:
    required = ("O_DIRECTORY", "O_NOFOLLOW")
    if any(not hasattr(os, flag) for flag in required):
        raise BridgeSecurityError("safe_directory_open_unavailable")
    return (
        os.O_RDONLY
        | os.O_DIRECTORY
        | os.O_NOFOLLOW
        | getattr(os, "O_CLOEXEC", 0)
    )


def _open_runtime_directory(
    parts: tuple[str, ...], *, create: bool, repair_private: bool
) -> int:
    """Open each project-relative component without traversing a symlink."""
    flags = _directory_flags()
    try:
        current_fd = os.open(os.fspath(PROJECT_ROOT), flags)
    except OSError:
        raise BridgeSecurityError("project_root_unavailable") from None

    try:
        for index, part in enumerate(parts):
            try:
                next_fd = os.open(part, flags, dir_fd=current_fd)
            except FileNotFoundError:
                if not create:
                    raise BridgeSecurityError("runtime_directory_missing") from None
                try:
                    os.mkdir(part, mode=0o700, dir_fd=current_fd)
                except FileExistsError:
                    pass
                next_fd = os.open(part, flags, dir_fd=current_fd)
            except OSError:
                raise BridgeSecurityError("unsafe_runtime_directory") from None

            metadata = os.fstat(next_fd)
            if metadata.st_uid != os.getuid():
                os.close(next_fd)
                raise BridgeSecurityError("runtime_directory_owner")
            mode = stat.S_IMODE(metadata.st_mode)
            if index == 0:
                if mode & 0o022 or mode & 0o700 != 0o700:
                    os.close(next_fd)
                    raise BridgeSecurityError("unsafe_runtime_parent_permissions")
            elif repair_private:
                os.fchmod(next_fd, 0o700)
            elif mode & 0o077 or mode & 0o700 != 0o700:
                os.close(next_fd)
                raise BridgeSecurityError("unsafe_runtime_permissions")

            os.close(current_fd)
            current_fd = next_fd
        return current_fd
    except Exception:
        try:
            os.close(current_fd)
        except OSError:
            pass
        raise


def _entry_stat(directory_fd: int, name: str) -> os.stat_result | None:
    try:
        return os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
    except FileNotFoundError:
        return None
    except OSError:
        raise BridgeSecurityError("runtime_entry_unavailable") from None


def _check_socket_path(path: Path) -> None:
    if len(os.fsencode(path)) > MAX_UNIX_SOCKET_PATH_BYTES:
        raise BridgeSecurityError("socket_path_too_long")


class BridgeClient:
    """Small strict client for either fixed bridge role."""

    def __init__(
        self,
        role: BridgeRole | str = BridgeRole.CALLER,
        *,
        runtime_dir: str | os.PathLike[str] = DEFAULT_RUNTIME_DIR,
        timeout: float = 1.0,
    ):
        try:
            self.role = role if type(role) is BridgeRole else BridgeRole(role)
        except (TypeError, ValueError):
            raise BridgeProtocolError("invalid_role") from None
        self._parts = _runtime_parts(runtime_dir)
        self.runtime_path = PROJECT_ROOT.joinpath(*self._parts)
        self.timeout = _validated_timeout(timeout)
        name = (
            CALLER_SOCKET_NAME
            if self.role is BridgeRole.CALLER
            else OPERATOR_SOCKET_NAME
        )
        self.socket_path = self.runtime_path / name
        _check_socket_path(self.socket_path)

    def request(self, message: dict[str, object]) -> dict[str, object]:
        """Send one locally validated request and return a strict response object."""
        validate_request(self.role, message)
        directory_fd = _open_runtime_directory(
            self._parts, create=False, repair_private=False
        )
        try:
            metadata = _entry_stat(
                directory_fd,
                CALLER_SOCKET_NAME
                if self.role is BridgeRole.CALLER
                else OPERATOR_SOCKET_NAME,
            )
            if (
                metadata is None
                or not stat.S_ISSOCK(metadata.st_mode)
                or metadata.st_uid != os.getuid()
                or stat.S_IMODE(metadata.st_mode) != 0o600
            ):
                raise BridgeSecurityError("unsafe_socket_path")
        finally:
            os.close(directory_fd)

        connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        connection.settimeout(self.timeout)
        try:
            connection.connect(os.fspath(self.socket_path))
            send_frame(connection, message, max_bytes=MAX_FRAME_BYTES)
            response_limit = (
                MAX_OPERATOR_RESPONSE_BYTES
                if self.role is BridgeRole.OPERATOR
                else MAX_RESPONSE_BYTES
            )
            response = receive_frame(
                connection,
                max_bytes=response_limit,
                timeout=self.timeout,
            )
            return _validate_response(response, self.role)
        except socket.timeout:
            raise BridgeError("socket_timeout") from None
        except OSError:
            raise BridgeError("socket_unavailable") from None
        finally:
            connection.close()


def _validated_timeout(value: object) -> float:
    if type(value) not in (int, float):
        raise BridgeError("invalid_timeout")
    try:
        seconds = float(value)
    except (OverflowError, ValueError):
        raise BridgeError("invalid_timeout") from None
    if not math.isfinite(seconds) or seconds <= 0 or seconds > MAX_TIMEOUT_SECONDS:
        raise BridgeError("invalid_timeout")
    return seconds


def _validated_handler_map(
    handlers: Mapping[str, BridgeHandler] | None, allowed: frozenset[str]
) -> dict[str, BridgeHandler]:
    if handlers is None:
        return {}
    if not isinstance(handlers, Mapping):
        raise BridgeError("invalid_handlers")
    copied: dict[str, BridgeHandler] = {}
    for operation, handler in handlers.items():
        if type(operation) is not str or operation not in allowed:
            raise BridgeError("unsupported_handler_operation")
        if not callable(handler):
            raise BridgeError("invalid_handler")
        copied[operation] = handler
    return copied


class MacSayBridge:
    """Two-socket AF_UNIX service with disabled-by-default readiness.

    The caller and operator listeners each have one dedicated request thread
    and a kernel backlog of one. A stalled caller therefore cannot consume the
    operator listener's worker or grow an unbounded work queue. Handlers are
    injected local callbacks; they should remain bounded and must never log
    request content.
    """

    def __init__(
        self,
        *,
        runtime_dir: str | os.PathLike[str] = DEFAULT_RUNTIME_DIR,
        timeout: float = 1.0,
        caller_handlers: Mapping[str, BridgeHandler] | None = None,
        operator_handlers: Mapping[str, BridgeHandler] | None = None,
        readiness: ReadinessProvider | None = None,
        session_lifecycle: SessionLifecycle | None = None,
    ):
        self._parts = _runtime_parts(runtime_dir)
        self.runtime_path = PROJECT_ROOT.joinpath(*self._parts)
        self._timeout = _validated_timeout(timeout)
        self._caller_handlers = _validated_handler_map(
            caller_handlers, CALLER_OPERATIONS
        )
        self._operator_handlers = _validated_handler_map(
            operator_handlers, OPERATOR_OPERATIONS
        )
        if readiness is not None and not callable(readiness):
            raise BridgeError("invalid_readiness_provider")
        self._readiness = readiness or (lambda: False)
        if session_lifecycle is not None and not callable(session_lifecycle):
            raise BridgeError("invalid_session_lifecycle")
        self._session_lifecycle = session_lifecycle
        self._lifecycle_session_active = False

        self._lifecycle_lock = threading.RLock()
        self._connections_lock = threading.Lock()
        self._stop_event = threading.Event()
        self._listeners: dict[BridgeRole, socket.socket] = {}
        self._threads: list[threading.Thread] = []
        self._connections: set[socket.socket] = set()
        self._runtime_fd: int | None = None
        self._lock_fd: int | None = None
        self._owned_entries: dict[str, tuple[int, int, str]] = {}
        self._started = False
        self._session_id: str | None = None

    @property
    def session_id(self) -> str | None:
        """The current ephemeral service-session ID, or ``None`` while stopped."""
        return self._session_id

    @property
    def caller_socket_path(self) -> Path:
        return self.runtime_path / CALLER_SOCKET_NAME

    @property
    def operator_socket_path(self) -> Path:
        return self.runtime_path / OPERATOR_SOCKET_NAME

    def start(self) -> MacSayBridge:
        """Create private sockets and start their independent request workers."""
        with self._lifecycle_lock:
            if self._started:
                raise BridgeError("already_started")
            self._stop_event.clear()
            try:
                _check_socket_path(self.caller_socket_path)
                _check_socket_path(self.operator_socket_path)
                self._runtime_fd = _open_runtime_directory(
                    self._parts, create=True, repair_private=True
                )
                self._acquire_process_lock()
                self._session_id = secrets.token_hex(16)
                if self._session_lifecycle is not None:
                    self._lifecycle_session_active = True
                    try:
                        self._session_lifecycle(self._session_id)
                    except Exception:
                        raise BridgeError("session_lifecycle_failed") from None
                for role in (BridgeRole.CALLER, BridgeRole.OPERATOR):
                    self._bind_listener(role)
                self._started = True
                for role in (BridgeRole.CALLER, BridgeRole.OPERATOR):
                    thread = threading.Thread(
                        target=self._serve_role,
                        args=(role, self._listeners[role], self._session_id),
                        name=f"mac-say-{role.value}",
                        daemon=True,
                    )
                    self._threads.append(thread)
                    thread.start()
            except Exception:
                self.close()
                raise
        return self

    def serve_forever(self) -> None:
        """Start the service if needed and block until interrupted or closed."""
        if not self._started:
            self.start()
        try:
            self._stop_event.wait()
        except KeyboardInterrupt:
            pass
        finally:
            self.close()

    def close(self) -> None:
        """Stop listeners and remove only lock/socket entries created here."""
        with self._lifecycle_lock:
            self._stop_event.set()
            if self._lifecycle_session_active:
                self._lifecycle_session_active = False
                try:
                    assert self._session_lifecycle is not None
                    self._session_lifecycle(None)
                except Exception:
                    # The bridge still closes its role sockets and owned
                    # resources. Queue integrations must make this callback
                    # bounded and fail closed.
                    pass
            for listener in tuple(self._listeners.values()):
                try:
                    listener.close()
                except OSError:
                    pass
            self._listeners.clear()

            with self._connections_lock:
                connections = tuple(self._connections)
            for connection in connections:
                try:
                    connection.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
                try:
                    connection.close()
                except OSError:
                    pass

            for thread in self._threads:
                if thread is not threading.current_thread():
                    thread.join(timeout=self._timeout + 0.25)
            self._threads.clear()

            self._cleanup_owned_resources()
            self._started = False
            self._session_id = None

    def __enter__(self) -> MacSayBridge:
        return self.start()

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.close()

    def _acquire_process_lock(self) -> None:
        assert self._runtime_fd is not None
        flags = (
            os.O_WRONLY
            | os.O_CREAT
            | os.O_EXCL
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_CLOEXEC", 0)
        )
        try:
            lock_fd = os.open(
                LOCK_FILE_NAME,
                flags,
                0o600,
                dir_fd=self._runtime_fd,
            )
        except FileExistsError:
            raise BridgeAlreadyRunning("runtime_locked") from None
        except OSError:
            raise BridgeSecurityError("runtime_lock_failed") from None
        self._lock_fd = lock_fd
        os.fchmod(lock_fd, 0o600)
        metadata = os.fstat(lock_fd)
        self._owned_entries[LOCK_FILE_NAME] = (
            metadata.st_dev,
            metadata.st_ino,
            "file",
        )

    def _bind_listener(self, role: BridgeRole) -> None:
        assert self._runtime_fd is not None
        name = (
            CALLER_SOCKET_NAME
            if role is BridgeRole.CALLER
            else OPERATOR_SOCKET_NAME
        )
        if _entry_stat(self._runtime_fd, name) is not None:
            raise BridgeAlreadyRunning("socket_path_exists")

        listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        listener.settimeout(0.1)
        try:
            listener.bind(os.fspath(self.runtime_path / name))
            metadata = _entry_stat(self._runtime_fd, name)
            if metadata is None or not stat.S_ISSOCK(metadata.st_mode):
                raise BridgeSecurityError("socket_creation_failed")
            if metadata.st_uid != os.getuid():
                raise BridgeSecurityError("socket_owner")
            self._owned_entries[name] = (
                metadata.st_dev,
                metadata.st_ino,
                "socket",
            )
            os.chmod(
                name,
                0o600,
                dir_fd=self._runtime_fd,
                follow_symlinks=False,
            )
            listener.listen(LISTEN_BACKLOG)
            self._listeners[role] = listener
        except Exception:
            listener.close()
            raise

    def _serve_role(
        self, role: BridgeRole, listener: socket.socket, session_id: str
    ) -> None:
        while not self._stop_event.is_set():
            try:
                connection, _address = listener.accept()
            except socket.timeout:
                continue
            except OSError:
                if self._stop_event.is_set():
                    return
                return

            connection.settimeout(self._timeout)
            with self._connections_lock:
                self._connections.add(connection)
            try:
                try:
                    message = receive_frame(
                        connection,
                        max_bytes=MAX_FRAME_BYTES,
                        timeout=self._timeout,
                    )
                except BridgeProtocolError as exc:
                    self._send_error(connection, exc.code, session_id)
                    continue
                if self._stop_event.is_set():
                    continue
                response = self._dispatch(role, message, session_id)
                try:
                    send_frame(
                        connection,
                        response,
                        max_bytes=(
                            MAX_OPERATOR_RESPONSE_BYTES
                            if role is BridgeRole.OPERATOR
                            else MAX_RESPONSE_BYTES
                        ),
                    )
                except BridgeProtocolError:
                    self._send_error(connection, "response_too_large", session_id)
            except (OSError, socket.timeout):
                # Connection errors are intentionally silent; speech content is
                # never included in logs or error output.
                pass
            finally:
                with self._connections_lock:
                    self._connections.discard(connection)
                try:
                    connection.close()
                except OSError:
                    pass

    def _dispatch(
        self,
        role: BridgeRole,
        message: dict[str, object],
        session_id: str,
    ) -> dict[str, object]:
        try:
            request = validate_request(role, message)
        except BridgeProtocolError as exc:
            return self._response(session_id, "rejected", code=exc.code)

        if role is BridgeRole.CALLER:
            if request.op in _SPEECH_OPERATIONS:
                try:
                    ready = self._readiness() is True
                except Exception:
                    ready = False
                if not ready:
                    return self._response(session_id, "unready", code="not_ready")
            handler = self._caller_handlers.get(request.op)
        else:
            handler = self._operator_handlers.get(request.op)

        if handler is None:
            return self._response(
                session_id, "unavailable", code="not_implemented"
            )
        try:
            result = handler(request)
            return self._response_from_handler(result, session_id, role)
        except Exception:
            return self._response(
                session_id, "unavailable", code="handler_failed"
            )

    def _response_from_handler(
        self,
        result: Mapping[str, object],
        session_id: str,
        role: BridgeRole = BridgeRole.CALLER,
    ) -> dict[str, object]:
        if not isinstance(result, Mapping):
            raise BridgeProtocolError("invalid_handler_response")
        values = dict(result)
        if "sessionId" in values or not {"status"} <= set(values):
            raise BridgeProtocolError("invalid_handler_response")
        allowed_response_keys = _BASE_RESPONSE_KEYS
        if role is BridgeRole.OPERATOR:
            allowed_response_keys = allowed_response_keys | _OPERATOR_RESPONSE_KEYS
        if not set(values) <= allowed_response_keys - {"sessionId"}:
            raise BridgeProtocolError("invalid_handler_response")
        response: dict[str, object] = {
            "sessionId": session_id,
            **values,
        }
        _validate_response(response, role)
        # Verify the exact response size before returning it to the socket loop.
        encode_frame(
            response,
            max_bytes=(
                MAX_OPERATOR_RESPONSE_BYTES
                if role is BridgeRole.OPERATOR
                else MAX_RESPONSE_BYTES
            ),
        )
        return response

    def _response(
        self,
        session_id: str,
        status_value: str,
        *,
        code: str | None = None,
    ) -> dict[str, object]:
        response: dict[str, object] = {
            "sessionId": session_id,
            "status": status_value,
        }
        if code is not None:
            response["code"] = code
        return response

    def _send_error(
        self, connection: socket.socket, code: str, session_id: str
    ) -> None:
        try:
            send_frame(
                connection,
                self._response(session_id, "rejected", code=code),
                max_bytes=MAX_RESPONSE_BYTES,
            )
        except (BridgeProtocolError, OSError, socket.timeout):
            pass

    def _cleanup_owned_resources(self) -> None:
        runtime_fd = self._runtime_fd
        if runtime_fd is not None:
            entries = [
                (name, identity)
                for name, identity in self._owned_entries.items()
                if name != LOCK_FILE_NAME
            ]
            lock_entry = self._owned_entries.get(LOCK_FILE_NAME)
            if lock_entry is not None:
                entries.append((LOCK_FILE_NAME, lock_entry))
            for name, (device, inode, expected_kind) in entries:
                try:
                    metadata = os.stat(
                        name,
                        dir_fd=runtime_fd,
                        follow_symlinks=False,
                    )
                except OSError:
                    continue
                same_entry = (metadata.st_dev, metadata.st_ino) == (device, inode)
                kind_matches = (
                    stat.S_ISSOCK(metadata.st_mode)
                    if expected_kind == "socket"
                    else stat.S_ISREG(metadata.st_mode)
                )
                if same_entry and kind_matches:
                    try:
                        os.unlink(name, dir_fd=runtime_fd)
                    except OSError:
                        pass
            self._owned_entries.clear()

        if self._lock_fd is not None:
            try:
                os.close(self._lock_fd)
            except OSError:
                pass
            self._lock_fd = None
        if runtime_fd is not None:
            try:
                os.close(runtime_fd)
            except OSError:
                pass
            self._runtime_fd = None


def main() -> int:
    """Run the disabled headless service until interrupted."""
    bridge = MacSayBridge()
    try:
        bridge.start()
        print("mac-say bridge listening; speech readiness is disabled")
        bridge.serve_forever()
    except BridgeError as exc:
        print(f"mac-say bridge did not start: {exc.code}")
        return 1
    finally:
        bridge.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
