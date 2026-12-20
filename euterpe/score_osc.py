"""Strict OSC 1.0 score-message encoders and loopback UDP sender."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import ipaddress
import math
import re
import socket
import struct
from types import MappingProxyType

from euterpe.fragments import is_capture_filename


MAP_VERSION = 1
NOTE_CHANNELS = MappingProxyType(
    {1: "drone", 2: "choir", 3: "resonator", 4: "slices", 5: "gate", 6: "grain"}
)
CONTROL_CHANNEL = 16
CONTROL_CCS = MappingProxyType(
    {
        8: "send_a",
        9: "send_b",
        10: "send_c",
        11: "send_d",
        15: "region_kleros",
        16: "region_mnemosyne",
        17: "region_auguries",
        18: "region_fearful_symmetry",
        19: "region_a_grain_of_sand",
        102: "loudness",
        103: "brightness",
        104: "density",
        105: "onset",
        106: "salience",
        107: "dissolution",
        108: "damping",
        109: "self_echo",
        110: "lot_pulse",
        111: "rotation_phase",
        112: "drone_shade",
    }
)
MAX_FEATURE_CCS = frozenset({102, 103, 104, 105, 106})
SLEW_SECONDS = (1.0, 1.5, 2.0, 3.0, 5.0)
SCORE_PORT = 9002
CUE_PORT = 9003
CAPTURE_ACK_PORT = 9004
MAX_CAPTURE_SECONDS = 9.0
DEFAULT_CAPTURE_SECONDS = 6.0
MAX_PACKET_BYTES = 512
MAX_CUE_PACKET_BYTES = 256
MAX_CAPTURE_ACK_PACKET_BYTES = 256
MAX_SAMPLER_PACKET_BYTES = 512
MAX_SAMPLER_ACK_PACKET_BYTES = 256
MAX_SAMPLER_PATH_BYTES = 400
SAMPLER_CHANNELS = frozenset({2, 4, 6})
SAMPLER_SLOT_PATHS = MappingProxyType(
    {
        "blake-a": "tmp/dissolution/renders/",
        "blake-b": "tmp/dissolution/renders/",
        "fragment-0": "tmp/dissolution/fragments/",
        "fragment-1": "tmp/dissolution/fragments/",
        "fragment-2": "tmp/dissolution/fragments/",
        "fragment-3": "tmp/dissolution/fragments/",
        "fragment-4": "tmp/dissolution/fragments/",
        "fragment-5": "tmp/dissolution/fragments/",
        "choir-ah": "assets/choir/ah.wav",
        "choir-ee": "assets/choir/ee.wav",
        "choir-oo": "assets/choir/oo.wav",
    }
)
SAMPLER_SLOT_IDS = tuple(SAMPLER_SLOT_PATHS)
_OSC_INT32_MAX = (1 << 31) - 1
_SAMPLER_FILENAME = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\.(?:wav|aiff)\Z",
    re.IGNORECASE,
)
_SAMPLER_ACK_SLOT = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,63}\Z")


class ScoreOscError(ValueError):
    """A score protocol error with a stable, content-free code."""

    def __init__(self, code: str, *, received_typetag: str | None = None):
        self.code = code
        self.received_typetag = received_typetag
        super().__init__(code)


@dataclass(frozen=True)
class CaptureAck:
    """A checked Max capture acknowledgement."""

    status: str
    filename: str | None = None
    seconds: float | None = None


@dataclass(frozen=True)
class SamplerLoadAck:
    """A checked Max sampler load result."""

    slot: str
    ready: bool


def _osc_string(value: str) -> bytes:
    encoded = value.encode("ascii") + b"\0"
    return encoded + b"\0" * (-len(encoded) % 4)


def _message(address: str, tags: str, *values: int | float | str) -> bytes:
    packet = _osc_string(address) + _osc_string(tags)
    for tag, value in zip(tags[1:], values):
        if tag == "i":
            packet += struct.pack(">i", value)
        elif tag == "f":
            packet += struct.pack(">f", value)
        elif tag == "s":
            packet += _osc_string(value)
    return packet


def _read_osc_string(packet: bytes, offset: int) -> tuple[bytes, int]:
    if offset >= len(packet):
        raise ScoreOscError("truncated_string")
    try:
        terminator = packet.index(b"\0", offset)
    except ValueError:
        raise ScoreOscError("unterminated_string") from None
    encoded_length = terminator - offset + 1
    end = offset + ((encoded_length + 3) & ~3)
    if end > len(packet):
        raise ScoreOscError("truncated_string")
    if any(packet[terminator + 1 : end]):
        raise ScoreOscError("invalid_padding")
    return packet[offset:terminator], end


def _read_capture_ack_string(packet: bytes, offset: int) -> tuple[str, int]:
    raw, end = _read_osc_string(packet, offset)
    try:
        value = raw.decode("ascii")
    except UnicodeDecodeError:
        raise ScoreOscError("invalid_capture_ack") from None
    return value, end


def _capture_ack_typetag_diagnostic(typetags: bytes) -> str:
    """Return bounded, printable evidence for a rejected capture typetag."""
    try:
        decoded = typetags.decode("ascii")
    except UnicodeDecodeError:
        return f"0x{typetags.hex()}"
    if any(not 0x20 <= ord(character) <= 0x7E for character in decoded):
        return f"0x{typetags.hex()}"
    return decoded


def _valid_sampler_path(slot: str, path: str) -> bool:
    if type(slot) is not str or slot not in SAMPLER_SLOT_PATHS:
        return False
    if type(path) is not str:
        return False
    try:
        encoded = path.encode("ascii")
    except UnicodeEncodeError:
        return False
    if (
        not encoded
        or len(encoded) > MAX_SAMPLER_PATH_BYTES
        or path.startswith("/")
        or "\\" in path
        or ":" in path
        or any(not 0x21 <= ord(character) <= 0x7E for character in path)
    ):
        return False

    allowed_path = SAMPLER_SLOT_PATHS[slot]
    if slot.startswith("choir-"):
        return path == allowed_path
    if not path.startswith(allowed_path):
        return False
    filename = path[len(allowed_path):]
    if "/" in filename or not _SAMPLER_FILENAME.fullmatch(filename):
        return False
    if slot.startswith("fragment-"):
        return filename.lower().endswith(".wav")
    return True


def _finite_sampler_number(value: object) -> bool:
    return type(value) is int or (type(value) is float and math.isfinite(value))


def _integer(value: object, low: int, high: int, code: str) -> int:
    if type(value) is not int or not low <= value <= high:
        raise ScoreOscError(code)
    return value


def encode_note(channel: int, pitch: int, velocity: int) -> bytes:
    if type(channel) is not int or channel not in NOTE_CHANNELS:
        raise ScoreOscError("invalid_channel")
    _integer(pitch, 0, 127, "invalid_pitch")
    _integer(velocity, 0, 127, "invalid_velocity")
    return _message("/eu/note", ",iii", channel, pitch, velocity)


def encode_cc(cc: int, value: int) -> bytes:
    if type(cc) is not int or cc not in CONTROL_CCS:
        raise ScoreOscError("invalid_cc")
    if cc in MAX_FEATURE_CCS:
        raise ScoreOscError("feature_cc_reserved")
    _integer(value, 0, 127, "invalid_value")
    return _message("/eu/cc", ",ii", cc, value)


def encode_slew(cc: int, seconds: float) -> bytes:
    if type(cc) is not int or cc not in CONTROL_CCS:
        raise ScoreOscError("invalid_cc")
    if type(seconds) not in (int, float) or seconds not in SLEW_SECONDS:
        raise ScoreOscError("invalid_slew")
    return _message("/eu/slew", ",if", cc, seconds)


def encode_heartbeat(seq: int) -> bytes:
    _integer(seq, 0, (1 << 31) - 1, "invalid_sequence")
    return _message("/eu/heartbeat", ",i", seq)


def encode_alloff() -> bytes:
    return _message("/eu/alloff", ",")


def encode_capture(seconds: float) -> bytes:
    if (
        type(seconds) not in (int, float)
        or not math.isfinite(seconds)
        or not 0 < seconds <= MAX_CAPTURE_SECONDS
    ):
        raise ScoreOscError("invalid_capture_seconds")
    return _message("/eu/capture", ",f", seconds)


def encode_sampler_load(slot: str, path: str) -> bytes:
    """Encode one bounded Max sampler load request."""
    if type(slot) is not str or slot not in SAMPLER_SLOT_PATHS:
        raise ScoreOscError("invalid_sampler_slot")
    if not _valid_sampler_path(slot, path):
        raise ScoreOscError("invalid_sampler_path")
    packet = _message("/eu/sampler/load", ",ss", slot, path)
    if len(packet) > MAX_SAMPLER_PACKET_BYTES:
        raise ScoreOscError("oversized_packet")
    return packet


def encode_sampler_slice(
    channel: int,
    slot: str,
    start: float,
    length: float,
    transpose_semitones: float,
    reverse: int,
    gain: float,
) -> bytes:
    """Encode one bounded Max sampler slice trigger."""
    if type(channel) is not int or channel not in SAMPLER_CHANNELS:
        raise ScoreOscError("invalid_channel")
    if type(slot) is not str or slot not in SAMPLER_SLOT_PATHS:
        raise ScoreOscError("invalid_sampler_slot")
    if (
        type(start) not in (int, float)
        or not _finite_sampler_number(start)
        or not 0 <= start < 1
        or type(length) not in (int, float)
        or not _finite_sampler_number(length)
        or not 0 < length <= 1
        or start + length > 1
    ):
        raise ScoreOscError("invalid_sampler_slice")
    if (
        type(transpose_semitones) not in (int, float)
        or not _finite_sampler_number(transpose_semitones)
        or not -24 <= transpose_semitones <= 24
    ):
        raise ScoreOscError("invalid_sampler_transpose")
    if type(reverse) is not int or reverse not in (0, 1):
        raise ScoreOscError("invalid_sampler_reverse")
    if (
        type(gain) not in (int, float)
        or not _finite_sampler_number(gain)
        or not 0 <= gain <= 1
    ):
        raise ScoreOscError("invalid_sampler_gain")
    start = float(start)
    length = float(length)
    transpose_semitones = float(transpose_semitones)
    gain = float(gain)
    start32 = struct.unpack(">f", struct.pack(">f", start))[0]
    length32 = struct.unpack(">f", struct.pack(">f", length))[0]
    if start32 >= 1 or length32 <= 0 or start32 + length32 > 1:
        raise ScoreOscError("invalid_sampler_slice")
    packet = _message(
        "/eu/sampler/slice",
        ",isfffif",
        channel,
        slot,
        start32,
        length32,
        transpose_semitones,
        reverse,
        gain,
    )
    if len(packet) > MAX_SAMPLER_PACKET_BYTES:
        raise ScoreOscError("oversized_packet")
    return packet


def encode_sampler_loaded(slot: str, ready: int) -> bytes:
    """Encode the Max-to-meso sampler readiness acknowledgement."""
    if (
        type(slot) is not str
        or not _SAMPLER_ACK_SLOT.fullmatch(slot)
        or type(ready) is not int
        or ready not in (0, 1)
        or (ready == 1 and slot not in SAMPLER_SLOT_PATHS)
    ):
        raise ScoreOscError("invalid_sampler_ack")
    packet = _message("/eu/sampler/loaded", ",si", slot, ready)
    if len(packet) > MAX_SAMPLER_ACK_PACKET_BYTES:
        raise ScoreOscError("oversized_packet")
    return packet


def decode_sampler_loaded(packet: bytes | bytearray) -> SamplerLoadAck:
    """Decode one bounded Max-to-meso sampler readiness acknowledgement."""
    if type(packet) not in (bytes, bytearray):
        raise ScoreOscError("invalid_packet")
    if len(packet) > MAX_SAMPLER_ACK_PACKET_BYTES:
        raise ScoreOscError("oversized_packet")
    raw = bytes(packet)
    if not raw or len(raw) % 4:
        raise ScoreOscError("invalid_alignment")
    address, offset = _read_osc_string(raw, 0)
    if address != b"/eu/sampler/loaded":
        raise ScoreOscError("unknown_address")
    typetags, offset = _read_osc_string(raw, offset)
    if typetags != b",si":
        raise ScoreOscError("invalid_typetags")
    slot_bytes, offset = _read_osc_string(raw, offset)
    try:
        slot = slot_bytes.decode("ascii")
    except UnicodeDecodeError:
        raise ScoreOscError("invalid_sampler_slot") from None
    if not _SAMPLER_ACK_SLOT.fullmatch(slot):
        raise ScoreOscError("invalid_sampler_slot")
    if len(raw) - offset != 4:
        raise ScoreOscError("invalid_argument_length")
    status = struct.unpack_from(">i", raw, offset)[0]
    if status not in (0, 1) or (status == 1 and slot not in SAMPLER_SLOT_PATHS):
        raise ScoreOscError("invalid_sampler_status")
    return SamplerLoadAck(slot=slot, ready=status == 1)


def encode_capture_ack(filename: str, seconds: float) -> bytes:
    """Encode a successful ``/eu/captured ,sf`` Max-to-meso acknowledgement."""
    if not is_capture_filename(filename):
        raise ScoreOscError("invalid_capture_filename")
    if (
        type(seconds) not in (int, float)
        or not math.isfinite(seconds)
        or not 0 < seconds <= MAX_CAPTURE_SECONDS
    ):
        raise ScoreOscError("invalid_capture_seconds")
    return _message("/eu/captured", ",sf", filename, float(seconds))


def encode_capture_busy() -> bytes:
    """Encode Max's bounded-busy response to a duplicate capture request."""
    return _message("/eu/captured", ",s", "busy")


def decode_capture_ack(packet: bytes | bytearray) -> CaptureAck:
    """Decode one bounded Max-to-meso capture acknowledgement."""
    if type(packet) not in (bytes, bytearray):
        raise ScoreOscError("invalid_packet")
    if len(packet) > MAX_CAPTURE_ACK_PACKET_BYTES:
        raise ScoreOscError("oversized_packet")
    raw = bytes(packet)
    if not raw or len(raw) % 4:
        raise ScoreOscError("invalid_alignment")
    address, offset = _read_osc_string(raw, 0)
    if address != b"/eu/captured":
        raise ScoreOscError("unknown_address")
    typetags, offset = _read_osc_string(raw, offset)
    received_typetag = _capture_ack_typetag_diagnostic(typetags)
    try:
        return _decode_capture_ack_payload(raw, offset, typetags)
    except ScoreOscError as exc:
        if exc.received_typetag is not None:
            raise
        raise ScoreOscError(
            exc.code,
            received_typetag=received_typetag,
        ) from None


def _decode_capture_ack_payload(
    raw: bytes,
    offset: int,
    typetags: bytes,
) -> CaptureAck:
    if typetags == b",s":
        status, offset = _read_capture_ack_string(raw, offset)
        if offset != len(raw) or status != "busy":
            raise ScoreOscError("invalid_capture_ack")
        return CaptureAck(status="busy")
    if typetags not in {b",sf", b",si"}:
        raise ScoreOscError(
            "invalid_typetags",
        )
    filename, offset = _read_capture_ack_string(raw, offset)
    if not is_capture_filename(filename):
        raise ScoreOscError("invalid_capture_filename")
    if len(raw) - offset != 4:
        raise ScoreOscError("invalid_argument_length")
    if typetags == b",si":
        seconds = float(struct.unpack_from(">i", raw, offset)[0])
    else:
        seconds = struct.unpack_from(">f", raw, offset)[0]
    if not math.isfinite(seconds) or not 0 < seconds <= MAX_CAPTURE_SECONDS:
        raise ScoreOscError("invalid_capture_seconds")
    return CaptureAck(status="complete", filename=filename, seconds=seconds)


def encode_learn(cc: int, seconds: int) -> bytes:
    """Encode a bounded single-CC MIDI-learn sweep request."""
    if type(cc) is not int or cc not in CONTROL_CCS:
        raise ScoreOscError("invalid_cc")
    _integer(seconds, 1, 20, "invalid_learn_seconds")
    return _message("/eu/learn", ",ii", cc, seconds)


def encode_learn_note(channel: int, pitch: int) -> bytes:
    """Encode a one-second note-check request on a mapped note channel."""
    if type(channel) is not int or channel not in NOTE_CHANNELS:
        raise ScoreOscError("invalid_channel")
    _integer(pitch, 0, 127, "invalid_pitch")
    return _message("/eu/learn_note", ",ii", channel, pitch)


def encode_cue(cue: str, sequence: int) -> bytes:
    """Encode one Mira cue press using the strict loopback OSC contract."""
    if (
        type(cue) is not str
        or not cue
        or len(cue) > 128
        or any(ord(character) < 0x20 or ord(character) == 0x7F for character in cue)
    ):
        raise ScoreOscError("invalid_cue")
    try:
        cue.encode("ascii")
    except UnicodeEncodeError:
        raise ScoreOscError("invalid_cue") from None
    _integer(sequence, 1, _OSC_INT32_MAX, "invalid_sequence")
    return _message("/euterpe/cue", ",si", cue, sequence)


def decode_cue(packet: bytes | bytearray) -> tuple[str, int]:
    """Decode one bounded ``/euterpe/cue ,si`` OSC message."""
    if type(packet) not in (bytes, bytearray):
        raise ScoreOscError("invalid_packet")
    if len(packet) > MAX_CUE_PACKET_BYTES:
        raise ScoreOscError("oversized_packet")
    raw = bytes(packet)
    if not raw:
        raise ScoreOscError("invalid_packet")
    if raw.startswith(b"#bundle\0"):
        raise ScoreOscError("unsupported_bundle")
    if len(raw) % 4:
        raise ScoreOscError("invalid_alignment")
    address, offset = _read_osc_string(raw, 0)
    if address != b"/euterpe/cue":
        raise ScoreOscError("unknown_address")
    typetags, offset = _read_osc_string(raw, offset)
    if typetags != b",si":
        raise ScoreOscError("invalid_typetags")
    cue_bytes, offset = _read_osc_string(raw, offset)
    try:
        cue = cue_bytes.decode("ascii")
    except UnicodeDecodeError:
        raise ScoreOscError("invalid_cue") from None
    if len(raw) - offset != 4:
        raise ScoreOscError("invalid_argument_length")
    sequence = struct.unpack_from(">i", raw, offset)[0]
    # Reuse the encoder's content-free argument validation.
    encode_cue(cue, sequence)
    return cue, sequence


def encode_status(status: Mapping[str, object]) -> bytes:
    """Encode ``/eu/status`` region/index/six flags and sustained pitch class."""
    if not isinstance(status, Mapping):
        raise ScoreOscError("invalid_status")
    required_flags = (
        "frozen",
        "silenced",
        "ending",
        "macro_stale",
        "runaway_alert",
        "self_echo_active",
    )
    if (
        type(status.get("region_index")) is not int
        or not 0 <= status["region_index"] <= 4
        or type(status.get("dissolution_index")) not in (int, float)
        or not 0.0 <= status["dissolution_index"] <= 1.0
        or not math.isfinite(status["dissolution_index"])
        or set(status)
        != {"region_index", "dissolution_index", "pitch_class", *required_flags}
        or type(status.get("pitch_class")) is not int
        or not -1 <= status["pitch_class"] <= 11
        or any(type(status.get(name)) is not bool for name in required_flags)
    ):
        raise ScoreOscError("invalid_status")
    return _message(
        "/eu/status",
        ",ifiiiiiii",
        status["region_index"],
        float(status["dissolution_index"]),
        *(int(status[name]) for name in required_flags),
        status["pitch_class"],
    )


class ScoreSender:
    """Send encoded score datagrams only to a literal loopback IP address."""

    def __init__(self, host="127.0.0.1", port=SCORE_PORT, sock_factory=socket.socket):
        if type(host) is not str:
            raise ScoreOscError("non_loopback_target")
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            raise ScoreOscError("non_loopback_target") from None
        if not address.is_loopback:
            raise ScoreOscError("non_loopback_target")
        if type(port) is not int or not 1024 <= port <= 65535:
            raise ScoreOscError("invalid_port")
        self.host = host
        self.port = port
        self.send_errors = 0
        try:
            self._socket = sock_factory(
                socket.AF_INET6 if address.version == 6 else socket.AF_INET,
                socket.SOCK_DGRAM,
            )
        except OSError:
            self._socket = None
            self.send_errors += 1

    def send(self, packet: bytes) -> None:
        if type(packet) is not bytes or len(packet) > MAX_PACKET_BYTES:
            raise ScoreOscError("invalid_packet")
        if self._socket is None:
            self.send_errors += 1
            return
        try:
            self._socket.sendto(packet, (self.host, self.port))
        except OSError:
            self.send_errors += 1

    def close(self) -> None:
        if self._socket is not None:
            try:
                self._socket.close()
            except OSError:
                pass
            self._socket = None

    def _send_encoded(self, packet: bytes) -> None:
        self.send(packet)

    def note(self, channel, pitch, velocity):
        self._send_encoded(encode_note(channel, pitch, velocity))

    def cc(self, cc, value):
        self._send_encoded(encode_cc(cc, value))

    def slew(self, cc, seconds):
        self._send_encoded(encode_slew(cc, seconds))

    def heartbeat(self, seq):
        self._send_encoded(encode_heartbeat(seq))

    def alloff(self):
        self._send_encoded(encode_alloff())

    def capture(self, seconds):
        self._send_encoded(encode_capture(seconds))

    def learn(self, cc, seconds):
        self._send_encoded(encode_learn(cc, seconds))

    def learn_note(self, channel, pitch):
        self._send_encoded(encode_learn_note(channel, pitch))
