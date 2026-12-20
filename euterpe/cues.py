"""Pure normalization for fixed, symbolic performance cues."""

import re

from .regions import CUE_POLICIES


_CUE_PATTERN = re.compile(r"CUE: ([a-z]+)", re.IGNORECASE | re.ASCII)
_SOURCES = frozenset({"pad", "live"})


def normalize_cue(payload, *, source):
    """Return a canonical cue key, or None for unsupported input or source."""
    if not isinstance(source, str) or source not in _SOURCES:
        return None
    if not isinstance(payload, str) or len(payload) > 64:
        return None

    match = _CUE_PATTERN.fullmatch(payload.strip(" "))
    if match is None:
        return None
    key = match.group(1).lower()
    return key if key in CUE_POLICIES else None
