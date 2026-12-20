"""Small Eonta-inspired reference fixtures, not an exhaustive set catalogue.

Pitch classes come from the archived note list in
``plans/eonta/eonta_ableton_implementation.md``. Durations come from the
``eonta_duration_set`` in
``plans/eonta/cline-control/prompts/eonta_sequences.json`` and are CC-ramp
gesture seconds, not measured rhythm.
"""

from types import MappingProxyType


EONTA_REFERENCE_PITCH_CLASSES = frozenset({0, 4, 5, 8, 9, 11})
EONTA_CC_RAMP_SECONDS = (1.0, 1.5, 2.0, 3.0, 5.0)

PROVENANCE = MappingProxyType({
    "pitch_classes": (
        "Pitch classes from the archived note list in "
        "plans/eonta/eonta_ableton_implementation.md; reference collection, "
        "not every Eonta set."
    ),
    "cc_ramp_seconds": (
        "Durations from eonta_duration_set in "
        "plans/eonta/cline-control/prompts/eonta_sequences.json; CC-ramp "
        "gesture seconds, not measured rhythm."
    ),
})


def nearest_reference_pitch_class(pc: int) -> int:
    """Return the nearest reference pitch class using circular distance."""
    if type(pc) is not int or not 0 <= pc <= 11:
        raise ValueError("pc must be an integer from 0 to 11")

    return min(
        EONTA_REFERENCE_PITCH_CLASSES,
        key=lambda candidate: (min((candidate - pc) % 12, (pc - candidate) % 12), candidate),
    )
