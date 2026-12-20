"""Deterministic, bounded text presets for validated Instrument scores.

Preset output is a candidate representation, not evidence of voice-specific
articulation or audible behavior.
"""

from dataclasses import dataclass
from enum import Enum

from euterpe.mac_say_contracts import (
    Articulation,
    ContractError,
    InstrumentPhonemeScore,
    InstrumentTextScore,
)

PRESET_VERSION = 1
PRESET_MAX_UTF8_BYTES = 1024


class SupportStatus(str, Enum):
    PLAIN_TEXT = "plain_text"
    CANDIDATE_UNVERIFIED = "candidate_unverified"


@dataclass(frozen=True)
class CompiledPreset:
    version: int
    text: str
    support_status: SupportStatus
    dispatchable: bool


_VOWEL_PHONEMES = {"a": "AA", "e": "EH", "i": "IY", "o": "OW", "u": "UW"}
_CONSONANT_PHONEMES = {"h": "HH", "s": "S", "f": "F", "sh": "SH"}


def compile_instrument_preset(score: object) -> CompiledPreset:
    """Compile an exact validated score object; never accept renderer controls."""
    if type(score) is InstrumentTextScore:
        if score.articulation is Articulation.PLAIN_RECITAL:
            text = score.text
            status = SupportStatus.PLAIN_TEXT
            dispatchable = True
        elif score.articulation is Articulation.LEAP_FALL:
            # Fixed baseline tags bracket safe text segments; this is not a glide.
            text = (
                "[[pbas 90]]" + score.text[: len(score.text) // 2]
                + "[[pbas 110]]" + score.text[len(score.text) // 2 :]
                + "[[pbas 100]]"
            )
            status = SupportStatus.CANDIDATE_UNVERIFIED
            dispatchable = False
        else:
            raise ContractError("invalid_score_grammar")
    elif type(score) is InstrumentPhonemeScore:
        if score.articulation is Articulation.SUSTAINED_VOWEL:
            phoneme = _VOWEL_PHONEMES[score.phoneme]
        elif score.articulation is Articulation.CONSONANT_NOISE:
            phoneme = _CONSONANT_PHONEMES[score.phoneme]
        else:
            raise ContractError("invalid_score_grammar")
        text = f"[[inpt PHON]]{phoneme}[[inpt TEXT]]"
        status = SupportStatus.CANDIDATE_UNVERIFIED
        dispatchable = False
    else:
        raise ContractError("invalid_score_type")

    try:
        encoded = text.encode("utf-8")
    except UnicodeEncodeError:
        raise ContractError("invalid_unicode") from None
    if len(encoded) > PRESET_MAX_UTF8_BYTES:
        raise ContractError("compiled_text_too_long")
    return CompiledPreset(PRESET_VERSION, text, status, dispatchable)
