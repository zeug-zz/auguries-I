"""Strict, bounded receiver for local derived OSC features.

The only accepted OSC 1.0 message is ``/euterpe/features`` with seven arguments
in this order:

``seq:i, source:i, loudness_db:f, brightness_hz:f, onset:i,
pitch_midi:f, pitch_salience:f``.

The OSC typetag string starts with a comma and has exactly seven tags. The
``seq``, ``source``, and ``onset`` arguments must use ``i``; each of the four
feature values accepts ``i`` or ``f`` and is normalized to a Python float.
``,iiffiff`` is the all-float-fields-encoded-as-``f`` form.

``source`` is ``0`` for Lottery In and ``1`` for the analysis-only Program Bus
output tap. Source 1 keeps its original wire ID; the old summary name ``voice``
is retained for compatibility, but it never represents a Live input.
``seq`` is a non-negative OSC int32 that increases independently for each
source. A source may start a new sequence epoch with a lower sequence only
after its latest accepted frame has been stale for at least one second.
Bundles are rejected. At most 20 accepted datagrams are retained per sliding
second, and only the latest accepted frame for each source is kept for one
second.

The receiver handles derived numeric data only; it has no audio, Live, MCP, or
external-service dependency. Loopback limits network reachability but does not
authenticate the sending process, so these features are not authorization for
Live writes or safety-control changes.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import ipaddress
import math
import socket
import struct
import time


OSC_ADDRESS = "/euterpe/features"
OSC_TYPE_TAGS = ",iiffiff"
MAX_PACKET_BYTES = 256
MAX_UPDATES_PER_SECOND = 20
RATE_WINDOW_SECONDS = 1.0
STALE_AFTER_SECONDS = 1.0

LOOPBACK_HOST = "127.0.0.1"
SOURCE_LOTTERY_IN = 0
# Design D10/D11 repurposes this existing wire ID as the output tap. Keep the
# constant name for callers that still use the legacy "voice" source label.
SOURCE_VOICE = 1

_OSC_INT32_MAX = (1 << 31) - 1
_FEATURE_ARGUMENT_BYTES = 7 * 4
_INTEGER_ARGUMENT_INDICES = frozenset({0, 1, 4})
_FLOAT_FIELDS = frozenset(
    {"loudness_db", "brightness_hz", "pitch_midi", "pitch_salience"}
)


class AnalysisFeatureError(ValueError):
    """A content-free configuration or OSC error with a stable code."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class FeatureMessage:
    """One schema-validated OSC feature message, before receive-time stamping."""

    sequence: int
    source: int
    loudness_db: float
    brightness_hz: float
    onset: int
    pitch_midi: float
    pitch_salience: float


@dataclass(frozen=True)
class FeatureFrame:
    """One accepted feature message stamped with the receiver's monotonic time."""

    sequence: int
    source: int
    loudness_db: float
    brightness_hz: float
    onset: int
    pitch_midi: float
    pitch_salience: float
    received_at: float


@dataclass(frozen=True)
class FeatureDecision:
    """The bounded result of checking one datagram."""

    accepted: bool
    reason: str
    frame: FeatureFrame | None = None


def _read_osc_string(packet: bytes, offset: int) -> tuple[bytes, int]:
    """Read one OSC string and require its terminator and zero padding."""
    if offset >= len(packet):
        raise AnalysisFeatureError("truncated_string")
    try:
        terminator = packet.index(b"\0", offset)
    except ValueError:
        raise AnalysisFeatureError("unterminated_string") from None

    string_bytes = packet[offset:terminator]
    encoded_length = terminator - offset + 1
    padded_length = (encoded_length + 3) & ~3
    end = offset + padded_length
    if end > len(packet):
        raise AnalysisFeatureError("truncated_string")
    if any(packet[terminator + 1 : end]):
        raise AnalysisFeatureError("invalid_padding")
    return string_bytes, end


def _decode_ascii(value: bytes) -> str:
    try:
        return value.decode("ascii")
    except UnicodeDecodeError:
        raise AnalysisFeatureError("invalid_osc_string") from None


def _validate_message(message: FeatureMessage) -> None:
    if (
        type(message.sequence) is not int
        or not 0 <= message.sequence <= _OSC_INT32_MAX
    ):
        raise AnalysisFeatureError("invalid_sequence")
    if type(message.source) is not int or message.source not in {
        SOURCE_LOTTERY_IN,
        SOURCE_VOICE,
    }:
        raise AnalysisFeatureError("invalid_source")
    if type(message.onset) is not int or message.onset not in (0, 1):
        raise AnalysisFeatureError("invalid_onset")

    values = {
        "loudness_db": message.loudness_db,
        "brightness_hz": message.brightness_hz,
        "pitch_midi": message.pitch_midi,
        "pitch_salience": message.pitch_salience,
    }
    for name in _FLOAT_FIELDS:
        value = values[name]
        if type(value) is not float or not math.isfinite(value):
            raise AnalysisFeatureError("non_finite_value")

    if not -120.0 <= message.loudness_db <= 6.0:
        raise AnalysisFeatureError("value_out_of_range")
    if not 0.0 <= message.brightness_hz <= 24_000.0:
        raise AnalysisFeatureError("value_out_of_range")
    if not (
        message.pitch_midi == -1.0
        or 0.0 <= message.pitch_midi <= 127.0
    ):
        raise AnalysisFeatureError("value_out_of_range")
    if not 0.0 <= message.pitch_salience <= 1.0:
        raise AnalysisFeatureError("value_out_of_range")


def decode_osc_message(data: bytes | bytearray) -> FeatureMessage:
    """Decode one strict OSC 1.0 feature message without using socket state."""
    if type(data) not in (bytes, bytearray):
        raise AnalysisFeatureError("invalid_packet")
    if len(data) > MAX_PACKET_BYTES:
        raise AnalysisFeatureError("oversized_packet")
    packet = bytes(data)
    if packet.startswith(b"#bundle\0"):
        raise AnalysisFeatureError("unsupported_bundle")
    if not packet:
        raise AnalysisFeatureError("invalid_message")
    if len(packet) % 4:
        raise AnalysisFeatureError("invalid_alignment")

    address_bytes, offset = _read_osc_string(packet, 0)
    address = _decode_ascii(address_bytes)
    if address != OSC_ADDRESS:
        raise AnalysisFeatureError("unknown_address")

    typetag_bytes, offset = _read_osc_string(packet, offset)
    typetags = _decode_ascii(typetag_bytes)
    argument_tags = typetags[1:] if typetags.startswith(",") else ""
    if len(argument_tags) != 7:
        raise AnalysisFeatureError("invalid_typetags")
    if any(tag not in "if" for tag in argument_tags):
        raise AnalysisFeatureError("invalid_typetags")
    if any(argument_tags[index] != "i" for index in _INTEGER_ARGUMENT_INDICES):
        raise AnalysisFeatureError("invalid_typetags")

    if len(packet) - offset < _FEATURE_ARGUMENT_BYTES:
        raise AnalysisFeatureError("truncated_arguments")
    if len(packet) - offset > _FEATURE_ARGUMENT_BYTES:
        raise AnalysisFeatureError("trailing_data")

    values: list[int | float] = []
    for index, tag in enumerate(argument_tags):
        if tag == "i":
            value = struct.unpack_from("!i", packet, offset)[0]
            if index not in _INTEGER_ARGUMENT_INDICES:
                value = float(value)
        else:
            value = struct.unpack_from("!f", packet, offset)[0]
            if not math.isfinite(value):
                raise AnalysisFeatureError("non_finite_value")
        values.append(value)
        offset += 4

    message = FeatureMessage(
        sequence=values[0],
        source=values[1],
        loudness_db=values[2],
        brightness_hz=values[3],
        onset=values[4],
        pitch_midi=values[5],
        pitch_salience=values[6],
    )
    _validate_message(message)
    return message


def _validate_timestamp(value: object) -> float:
    if type(value) not in (int, float):
        raise AnalysisFeatureError("invalid_time")
    try:
        timestamp = float(value)
    except (OverflowError, ValueError):
        raise AnalysisFeatureError("invalid_time") from None
    if not math.isfinite(timestamp):
        raise AnalysisFeatureError("invalid_time")
    return timestamp


def _is_loopback_address(address: object) -> bool:
    if not isinstance(address, tuple) or len(address) not in (2, 4):
        return False
    host, port = address[:2]
    if type(host) is not str or type(port) is not int or not 0 <= port <= 65_535:
        return False
    if "%" in host:
        return False
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


class AnalysisFeatureReceiver:
    """Loopback-only, fixed-state receiver for bounded derived feature frames.

    ``handle_datagram`` is the pure-ish test seam: it parses one supplied
    datagram and address without opening a socket. A schema-valid, in-order
    sequence is consumed before the rate check, so an over-rate packet is
    rejected rather than queued or accepted later by replaying the same
    sequence. A lower sequence starts a new epoch only when that source has
    had no fresh accepted frame for at least one second; repeated values are
    rejected even after expiry.
    """

    def __init__(
        self,
        host: str = LOOPBACK_HOST,
        port: int = 0,
        *,
        clock=time.monotonic,
    ):
        if type(host) is not str or host != LOOPBACK_HOST:
            raise AnalysisFeatureError("loopback_only")
        if type(port) is not int or not 0 <= port <= 65_535:
            raise AnalysisFeatureError("invalid_port")
        if not callable(clock):
            raise AnalysisFeatureError("invalid_clock")

        self.host = host
        self.port = port
        self._clock = clock
        self._socket: socket.socket | None = None
        self._latest: dict[int, FeatureFrame] = {}
        self._last_sequence: dict[int, int] = {}
        self._last_valid_at: dict[int, float] = {}
        self._accepted_at: deque[float] = deque()
        self._last_observed_at: float | None = None

    def _timestamp(self, now: object | None) -> float:
        if now is None:
            try:
                now = self._clock()
            except Exception:
                raise AnalysisFeatureError("clock_unavailable") from None
        timestamp = _validate_timestamp(now)
        if (
            self._last_observed_at is not None
            and timestamp < self._last_observed_at
        ):
            raise AnalysisFeatureError("clock_regressed")
        self._last_observed_at = timestamp
        return timestamp

    def handle_datagram(
        self,
        data: bytes | bytearray,
        addr: object,
        now: object | None = None,
    ) -> FeatureDecision:
        """Validate and coalesce one datagram; never queues rejected updates."""
        if not _is_loopback_address(addr):
            return FeatureDecision(False, "non_loopback")
        try:
            message = decode_osc_message(data)
            timestamp = self._timestamp(now)
        except AnalysisFeatureError as exc:
            return FeatureDecision(False, exc.code)

        previous_sequence = self._last_sequence.get(message.source)
        if previous_sequence is not None:
            if message.sequence == previous_sequence:
                return FeatureDecision(False, "repeated_sequence")
            if message.sequence < previous_sequence:
                last_valid_at = self._last_valid_at.get(message.source)
                source_is_stale = (
                    last_valid_at is not None
                    and timestamp - last_valid_at >= STALE_AFTER_SECONDS
                )
                if not source_is_stale:
                    return FeatureDecision(False, "out_of_order_sequence")

        # A valid forward sequence or stale reset is one-way even when
        # rate-limited. This prevents a rejected update from being replayed
        # after the rate window.
        self._last_sequence[message.source] = message.sequence

        while (
            self._accepted_at
            and timestamp - self._accepted_at[0] >= RATE_WINDOW_SECONDS
        ):
            self._accepted_at.popleft()
        if len(self._accepted_at) >= MAX_UPDATES_PER_SECOND:
            return FeatureDecision(False, "rate_limit")

        frame = FeatureFrame(
            sequence=message.sequence,
            source=message.source,
            loudness_db=message.loudness_db,
            brightness_hz=message.brightness_hz,
            onset=message.onset,
            pitch_midi=message.pitch_midi,
            pitch_salience=message.pitch_salience,
            received_at=timestamp,
        )
        self._accepted_at.append(timestamp)
        self._latest[message.source] = frame
        self._last_valid_at[message.source] = timestamp
        return FeatureDecision(True, "accepted", frame)

    def current_state(self, now: object | None = None) -> dict[int, FeatureFrame]:
        """Return fresh latest frames only, keyed by source ID.

        A frame expires at the exact one-second boundary. The returned mapping
        is a copy, so callers cannot mutate receiver state.
        """
        timestamp = self._timestamp(now)
        fresh: dict[int, FeatureFrame] = {}
        for source, frame in tuple(self._latest.items()):
            age = timestamp - frame.received_at
            if age >= STALE_AFTER_SECONDS:
                del self._latest[source]
            else:
                fresh[source] = frame
        return fresh

    def bind(self) -> AnalysisFeatureReceiver:
        """Bind an IPv4 UDP socket only to 127.0.0.1."""
        if self._socket is not None:
            raise AnalysisFeatureError("already_bound")
        try:
            listener = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        except OSError:
            raise AnalysisFeatureError("socket_bind_failed") from None
        try:
            listener.bind((LOOPBACK_HOST, self.port))
            bound_host, bound_port = listener.getsockname()[:2]
            if bound_host != LOOPBACK_HOST:
                raise AnalysisFeatureError("socket_bind_failed")
        except AnalysisFeatureError:
            listener.close()
            raise
        except OSError:
            listener.close()
            raise AnalysisFeatureError("socket_bind_failed") from None
        self.port = bound_port
        self._socket = listener
        return self

    def close(self) -> None:
        """Close the receiver socket, if one was opened."""
        listener, self._socket = self._socket, None
        if listener is not None:
            try:
                listener.close()
            except OSError:
                pass

    def poll(self, timeout: float | None = 0.1) -> FeatureDecision | None:
        """Block for at most ``timeout`` and handle at most one UDP datagram."""
        listener = self._socket
        if listener is None:
            raise AnalysisFeatureError("socket_not_bound")
        if timeout is not None:
            timeout = _validate_timestamp(timeout)
            if timeout < 0:
                raise AnalysisFeatureError("invalid_timeout")
        try:
            listener.settimeout(timeout)
            data, addr = listener.recvfrom(MAX_PACKET_BYTES + 1)
        except socket.timeout:
            return None
        except OSError:
            raise AnalysisFeatureError("socket_receive_failed") from None
        return self.handle_datagram(data, addr)

    def serve(self, stop_event, *, poll_interval: float = 0.1) -> None:
        """Bind and block polling until ``stop_event.is_set()`` becomes true."""
        is_set = getattr(stop_event, "is_set", None)
        if not callable(is_set):
            raise AnalysisFeatureError("invalid_stop_event")
        interval = _validate_timestamp(poll_interval)
        if interval <= 0:
            raise AnalysisFeatureError("invalid_timeout")
        if self._socket is None:
            self.bind()
        try:
            while not is_set():
                self.poll(timeout=interval)
        finally:
            self.close()
