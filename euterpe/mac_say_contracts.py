"""Pure contracts for operator configuration and model-supplied speech content.

This module intentionally does not discover voices or devices, run ``say``,
compile scores, manage cue context, or start audio. Installed inventory and
classifications are explicit operator inputs; no candidate is inferred or
silently substituted.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from pathlib import PurePosixPath
import unicodedata


HOST_TEXT_MAX_CODEPOINTS = 280
HOST_TEXT_MAX_UTF8_BYTES = 512
MAX_IDENTIFIER_UTF8_BYTES = 256

# These are closed score-token labels, not assertions about how a particular
# installed voice will render them. Voice-specific behavior remains unverified.
SUSTAINED_VOWEL_PHONEMES = frozenset({"a", "e", "i", "o", "u"})
CONSONANT_NOISE_PHONEMES = frozenset({"h", "s", "f", "sh"})

_CONTROL_CATEGORIES = frozenset({"Cc", "Cf", "Cs", "Zl", "Zp"})
_MARKUP_DELIMITERS = frozenset("<>[]")
_HOST_FIELDS = frozenset({"text"})
_INSTRUMENT_TEXT_FIELDS = frozenset({"articulation", "text"})
_INSTRUMENT_PHONEME_FIELDS = frozenset({"articulation", "phoneme"})


class ContractError(ValueError):
    """A safe, structured rejection of configuration or caller content."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


class VoiceClassification(str, Enum):
    """Operator-owned classification; the bridge does not infer voice quality."""

    PREMIUM = "premium"
    ENHANCED = "enhanced"
    UNVERIFIED = "unverified"


class RouteKind(str, Enum):
    RENDER = "render"
    DIRECT = "direct"


class Articulation(str, Enum):
    PLAIN_RECITAL = "plain_recital"
    LEAP_FALL = "leap_fall"
    SUSTAINED_VOWEL = "sustained_vowel"
    CONSONANT_NOISE = "consonant_noise"


def _utf8(value: str, *, code: str) -> bytes:
    try:
        return value.encode("utf-8")
    except UnicodeEncodeError:
        raise ContractError(code) from None


def _valid_operator_identifier(value: object, *, code: str) -> str:
    if type(value) is not str or not value or value != value.strip():
        raise ContractError(code)
    encoded = _utf8(value, code=code)
    if len(encoded) > MAX_IDENTIFIER_UTF8_BYTES:
        raise ContractError(code)
    if value == "?" or value.startswith("-") or any(
        unicodedata.category(character) in _CONTROL_CATEGORIES
        for character in value
    ):
        raise ContractError(code)
    return value


def _validated_text(value: object) -> str:
    if type(value) is not str:
        raise ContractError("invalid_text")

    encoded = _utf8(value, code="invalid_unicode")
    if not value.strip() or any(
        unicodedata.category(character) in _CONTROL_CATEGORIES
        for character in value
    ):
        raise ContractError("invalid_text")
    if any(character in _MARKUP_DELIMITERS for character in value):
        raise ContractError("markup_not_allowed")
    if len(value) > HOST_TEXT_MAX_CODEPOINTS:
        raise ContractError("text_too_long")
    if len(encoded) > HOST_TEXT_MAX_UTF8_BYTES:
        raise ContractError("text_too_long")
    return value


def is_valid_text(value: object) -> bool:
    """Return whether text satisfies the shared bounded plain-text contract."""
    try:
        _validated_text(value)
    except ContractError:
        return False
    return True


@dataclass(frozen=True)
class InstalledVoice:
    """One exact voice identifier from an operator-observed installed inventory."""

    voice_id: str
    host_classification: VoiceClassification

    def __post_init__(self):
        _valid_operator_identifier(self.voice_id, code="invalid_voice_id")
        if type(self.host_classification) is not VoiceClassification:
            raise ContractError("invalid_voice_classification")


@dataclass(frozen=True)
class SpeechRoute:
    """An operator-configured render or direct route.

    Direct routes must name their intended installed output device. Render
    routes must name a project-local output directory under ``tmp/mac-say`` and
    cannot carry a device selection.
    """

    kind: RouteKind
    intended_device: str | None = None
    render_directory: str | None = None

    def __post_init__(self):
        if type(self.kind) is not RouteKind:
            raise ContractError("invalid_route_kind")
        if self.kind is RouteKind.DIRECT:
            if self.intended_device is None or self.render_directory is not None:
                raise ContractError("invalid_direct_route")
            _valid_operator_identifier(
                self.intended_device, code="invalid_output_device"
            )
            return

        if self.intended_device is not None or self.render_directory is None:
            raise ContractError("invalid_render_route")
        _validate_render_directory(self.render_directory)


def _validate_render_directory(value: object) -> str:
    if type(value) is not str or not value or "\\" in value:
        raise ContractError("invalid_render_directory")
    _utf8(value, code="invalid_render_directory")
    if any(
        unicodedata.category(character) in _CONTROL_CATEGORIES
        for character in value
    ):
        raise ContractError("invalid_render_directory")
    path = PurePosixPath(value)
    parts = path.parts
    if (
        path.is_absolute()
        or ".." in parts
        or not parts
        or parts[:2] != ("tmp", "mac-say")
    ):
        raise ContractError("invalid_render_directory")
    return value


@dataclass(frozen=True)
class OperatorConfig:
    """Immutable operator-owned inventory, voice selection, and route policy.

    Host is deliberately disabled only when both ``host_voice_id`` and
    ``host_route`` are ``None``. Instrument configuration remains required.
    """

    installed_voices: tuple[InstalledVoice, ...]
    installed_output_devices: tuple[str, ...]
    host_voice_id: str | None
    instrument_voice_id: str
    host_route: SpeechRoute | None
    instrument_route: SpeechRoute

    def __post_init__(self):
        if type(self.installed_voices) is not tuple or not self.installed_voices:
            raise ContractError("invalid_voice_inventory")
        if any(type(voice) is not InstalledVoice for voice in self.installed_voices):
            raise ContractError("invalid_voice_inventory")
        voice_ids = tuple(voice.voice_id for voice in self.installed_voices)
        if len(set(voice_ids)) != len(voice_ids):
            raise ContractError("duplicate_voice")

        if (
            type(self.installed_output_devices) is not tuple
            or any(
                type(device) is not str
                for device in self.installed_output_devices
            )
        ):
            raise ContractError("invalid_device_inventory")
        devices = tuple(
            _valid_operator_identifier(device, code="invalid_output_device")
            for device in self.installed_output_devices
        )
        if len(set(devices)) != len(devices):
            raise ContractError("duplicate_output_device")

        voice_by_id = {voice.voice_id: voice for voice in self.installed_voices}
        instrument_voice_id = _valid_operator_identifier(
            self.instrument_voice_id, code="unknown_voice"
        )
        if instrument_voice_id not in voice_by_id:
            raise ContractError("unknown_voice")

        host_disabled = self.host_voice_id is None and self.host_route is None
        if (self.host_voice_id is None) != (self.host_route is None):
            raise ContractError("partial_host_configuration")
        if not host_disabled:
            host_voice_id = _valid_operator_identifier(
                self.host_voice_id, code="unknown_voice"
            )
            host_voice = voice_by_id.get(host_voice_id)
            if host_voice is None:
                raise ContractError("unknown_voice")
            if host_voice.host_classification not in {
                VoiceClassification.PREMIUM,
                VoiceClassification.ENHANCED,
            }:
                raise ContractError("host_voice_unverified")

        routes = (self.instrument_route,) if host_disabled else (
            self.host_route,
            self.instrument_route,
        )
        for route in routes:
            if type(route) is not SpeechRoute:
                raise ContractError("invalid_route")
            if (
                route.kind is RouteKind.DIRECT
                and route.intended_device not in devices
            ):
                raise ContractError("unknown_output_device")


@dataclass(frozen=True)
class HostDraft:
    """Validated Host text; approval remains outside this content contract."""

    text: str

    def __post_init__(self):
        _validated_text(self.text)


@dataclass(frozen=True)
class InstrumentTextScore:
    """Text-bearing score form for recital and leap/fall candidates."""

    articulation: Articulation
    text: str

    def __post_init__(self):
        if type(self.articulation) is not Articulation:
            raise ContractError("invalid_score_grammar")
        if self.articulation not in {
            Articulation.PLAIN_RECITAL,
            Articulation.LEAP_FALL,
        }:
            raise ContractError("invalid_score_grammar")
        _validated_text(self.text)


@dataclass(frozen=True)
class InstrumentPhonemeScore:
    """Single-token score form for sustained-vowel and consonant/noise candidates."""

    articulation: Articulation
    phoneme: str

    def __post_init__(self):
        if type(self.articulation) is not Articulation:
            raise ContractError("invalid_score_grammar")
        if self.articulation is Articulation.SUSTAINED_VOWEL:
            allowed = SUSTAINED_VOWEL_PHONEMES
        elif self.articulation is Articulation.CONSONANT_NOISE:
            allowed = CONSONANT_NOISE_PHONEMES
        else:
            raise ContractError("invalid_score_grammar")
        if type(self.phoneme) is not str or self.phoneme not in allowed:
            raise ContractError("unsupported_phoneme")


InstrumentScore = InstrumentTextScore | InstrumentPhonemeScore


def _require_exact_fields(
    payload: object, expected_fields: frozenset[str]
) -> Mapping[str, object]:
    if not isinstance(payload, Mapping):
        raise ContractError("invalid_fields")
    try:
        fields = set(payload.keys())
    except (TypeError, ValueError):
        raise ContractError("invalid_fields") from None
    if fields != expected_fields:
        raise ContractError("invalid_fields")
    return payload


def validate_host_content(payload: object) -> HostDraft:
    """Validate the exact model-facing Host content object (only ``text``)."""
    fields = _require_exact_fields(payload, _HOST_FIELDS)
    return HostDraft(text=fields["text"])


def validate_instrument_content(payload: object) -> InstrumentScore:
    """Validate one complete, exact-key Instrument score object."""
    if not isinstance(payload, Mapping):
        raise ContractError("invalid_fields")
    articulation_value = payload.get("articulation")
    if type(articulation_value) is not str:
        raise ContractError("unsupported_articulation")
    try:
        articulation = Articulation(articulation_value)
    except ValueError:
        raise ContractError("unsupported_articulation") from None

    if articulation in {Articulation.PLAIN_RECITAL, Articulation.LEAP_FALL}:
        fields = _require_exact_fields(payload, _INSTRUMENT_TEXT_FIELDS)
        return InstrumentTextScore(
            articulation=articulation,
            text=fields["text"],
        )

    fields = _require_exact_fields(payload, _INSTRUMENT_PHONEME_FIELDS)
    return InstrumentPhonemeScore(
        articulation=articulation,
        phoneme=fields["phoneme"],
    )
