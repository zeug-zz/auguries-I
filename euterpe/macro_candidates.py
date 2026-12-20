"""Pure, owner-bounded macro suggestions; this module never controls Live.

The allowlist is disabled unless :func:`load_allowlist` is explicitly given a
JSON file. Allowed target IDs are the Mnemosyne resonator and Grain Delay
controls, the four rehearsed wet controls, ``send.<track>.<A|B>``, and
``song.tempo_bpm``. Configuration files may live under ``docs/`` or
``tmp/live-analysis/``. Current values are read only from a fresh
``euterpe.macro-current-values/1`` file under ``tmp/live-analysis/``.

The following is a documented example only; it is not loaded automatically.
Save it to an approved location and pass that path explicitly to enable it.

    {
      "schema": "euterpe.macro-allowlist/1",
      "targets": [
        {"id":"mnemosyne.resonator.freq_hz","min":73.4,"max":294,"max_step":12,"units":"Hz"},
        {"id":"mnemosyne.grain.pitch_st","min":-12,"max":12,"max_step":1,"units":"st"},
        {"id":"voice.vocoder.dry_wet","min":0,"max":1,"max_step":0.05,"units":"ratio"},
        {"id":"mnemosyne.grain.dry_wet","min":0,"max":1,"max_step":0.05,"units":"ratio"},
        {"id":"mnemosyne.resonator.dry_wet","min":0,"max":1,"max_step":0.05,"units":"ratio"},
        {"id":"choir.reverb.dry_wet","min":0,"max":1,"max_step":0.05,"units":"ratio"},
        {"id":"send.mnemosyne.A","min":0,"max":0.6,"max_step":0.03,"units":"ratio"},
        {"id":"send.mnemosyne.B","min":0,"max":0.6,"max_step":0.03,"units":"ratio"},
        {"id":"send.voice.A","min":0,"max":0.6,"max_step":0.03,"units":"ratio"},
        {"id":"send.voice.B","min":0,"max":0.6,"max_step":0.03,"units":"ratio"},
        {"id":"send.choir.A","min":0,"max":0.6,"max_step":0.03,"units":"ratio"},
        {"id":"send.choir.B","min":0,"max":0.6,"max_step":0.03,"units":"ratio"},
        {"id":"song.tempo_bpm","min":60,"max":180,"max_step":3,"units":"bpm"}
      ]
    }

Pitch class maps deterministically to the nearest in-range equal-tempered
resonator frequency (A4=440 Hz), and to the nearest in-range semitone offset
for Grain Delay (C=0 st). Wet targets interpolate the accepted loudness and
brightness; sends interpolate accepted loudness and density. All suggestions
are advisory, confidence-gated, expiry-bounded, and clamped by both the
configured absolute range and per-step limit. Tempo has the additional hard
limit of 2% of the latest verified tempo.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import json
import math
import re
from pathlib import Path
import time
from types import MappingProxyType
from typing import Any

from euterpe.tempo_source import verified_tempo_from_summary


ALLOWLIST_SCHEMA = "euterpe.macro-allowlist/1"
CURRENT_VALUES_SCHEMA = "euterpe.macro-current-values/1"
MIN_ACCEPTED_CONFIDENCE = 0.70
MAX_CURRENT_VALUES_AGE_SECONDS = 30.0
MAX_CONFIG_BYTES = 16 * 1024
MAX_CURRENT_VALUES_BYTES = 8 * 1024
MAX_ALLOWLIST_TARGETS = 24

_REPO_ROOT = Path(__file__).resolve().parents[1]
_FIXED_TARGET_UNITS = {
    "mnemosyne.resonator.freq_hz": "Hz",
    "mnemosyne.grain.pitch_st": "st",
    "voice.vocoder.dry_wet": "ratio",
    "mnemosyne.grain.dry_wet": "ratio",
    "mnemosyne.resonator.dry_wet": "ratio",
    "choir.reverb.dry_wet": "ratio",
    "song.tempo_bpm": "bpm",
}
_SEND_ID = re.compile(r"send\.([a-z0-9][a-z0-9_-]{0,39})\.([AB])\Z")
_PROTECTED_IDS = frozenset(
    {
        "input.gain",
        "input_gain",
        "live.kill",
        "kill",
        "live.arm",
        "arm",
        "program_bus.mute",
        "program-bus.mute",
        "show.mode",
        "show_mode",
    }
)
_PROTECTED_SEND_TRACKS = frozenset({"program", "program-bus", "program_bus"})
_MEASURE_KEYS = frozenset(
    {"tempo", "pitch_class", "loudness", "brightness", "density"}
)


class MacroCandidateError(ValueError):
    """A stable, content-free macro configuration or state validation error."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _finite_number(value: object, code: str = "invalid_number") -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise MacroCandidateError(code)
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError):
        raise MacroCandidateError(code) from None
    if not math.isfinite(number):
        raise MacroCandidateError(code)
    return number


def _target_units(target_id: object) -> str:
    if not isinstance(target_id, str):
        raise MacroCandidateError("invalid_target_id")
    if target_id in _PROTECTED_IDS:
        raise MacroCandidateError("protected_target")
    units = _FIXED_TARGET_UNITS.get(target_id)
    if units is not None:
        return units
    send = _SEND_ID.fullmatch(target_id)
    if send is not None:
        if send.group(1) in _PROTECTED_SEND_TRACKS:
            raise MacroCandidateError("protected_target")
        return "ratio"
    raise MacroCandidateError("unknown_target_id")


@dataclass(frozen=True)
class MacroTarget:
    """One owner-configured absolute and per-suggestion parameter bound."""

    id: str
    minimum: float | int
    maximum: float | int
    max_step: float | int
    units: str

    def __post_init__(self) -> None:
        expected_units = _target_units(self.id)
        minimum = _finite_number(self.minimum, "invalid_target_range")
        maximum = _finite_number(self.maximum, "invalid_target_range")
        max_step = _finite_number(self.max_step, "invalid_target_step")
        if (
            self.units != expected_units
            or minimum >= maximum
            or max_step <= 0
            or max_step > maximum - minimum
        ):
            raise MacroCandidateError("invalid_target_range")
        if self.id == "mnemosyne.resonator.freq_hz" and minimum <= 0:
            raise MacroCandidateError("invalid_target_range")
        if self.id == "song.tempo_bpm" and minimum <= 0:
            raise MacroCandidateError("invalid_target_range")
        if self.units == "ratio" and not 0 <= minimum < maximum <= 1:
            raise MacroCandidateError("invalid_target_range")
        if self.units == "st":
            if (
                type(self.minimum) is not int
                or type(self.maximum) is not int
                or type(self.max_step) is not int
                or not -12 <= self.minimum < self.maximum <= 12
            ):
                raise MacroCandidateError("invalid_target_range")


@dataclass(frozen=True)
class MacroAllowlist:
    """Immutable owner-approved mapping of target IDs to bounded controls."""

    targets: Mapping[str, MacroTarget]

    def __post_init__(self) -> None:
        if not isinstance(self.targets, Mapping):
            raise MacroCandidateError("invalid_allowlist")
        copied: dict[str, MacroTarget] = {}
        for target_id, target in self.targets.items():
            if not isinstance(target, MacroTarget) or target_id != target.id:
                raise MacroCandidateError("invalid_allowlist")
            if target_id in copied:
                raise MacroCandidateError("duplicate_target_id")
            copied[target_id] = target
        if len(copied) > MAX_ALLOWLIST_TARGETS:
            raise MacroCandidateError("allowlist_too_large")
        object.__setattr__(
            self, "targets", MappingProxyType(dict(sorted(copied.items())))
        )


DISABLED_ALLOWLIST = MacroAllowlist({})


@dataclass(frozen=True)
class MacroCurrentValues:
    """Fresh, local current values loaded from the macro layer's state file."""

    values: Mapping[str, float | int]
    observed_at_unix: float
    expires_at_unix: float
    verified_tempo_bpm: float | None

    def __post_init__(self) -> None:
        if not isinstance(self.values, Mapping):
            raise MacroCandidateError("invalid_current_values")
        if any(type(target_id) is not str for target_id in self.values):
            raise MacroCandidateError("invalid_current_values")
        observed = _finite_number(
            self.observed_at_unix, "invalid_current_values_time"
        )
        expires = _finite_number(
            self.expires_at_unix, "invalid_current_values_time"
        )
        if expires <= observed:
            raise MacroCandidateError("invalid_current_values_time")
        if self.verified_tempo_bpm is not None:
            verified = _finite_number(
                self.verified_tempo_bpm, "invalid_verified_tempo"
            )
            if verified <= 0:
                raise MacroCandidateError("invalid_verified_tempo")
        object.__setattr__(
            self, "values", MappingProxyType(dict(sorted(self.values.items())))
        )


def _resolve_config_path(
    path: str | Path,
    *,
    repo_root: str | Path | None,
    allow_docs: bool,
) -> Path:
    try:
        root = Path(repo_root if repo_root is not None else _REPO_ROOT).resolve()
        supplied = Path(path)
        candidate = Path(
            supplied if supplied.is_absolute() else root / supplied
        )
        # Reject symlink components before resolving so config/current-state
        # files cannot redirect the runner outside their local data roots.
        probe = candidate
        while probe != root:
            if probe.is_symlink():
                raise MacroCandidateError("symlinked_config_path")
            if probe.parent == probe:
                raise MacroCandidateError("config_path_outside_repository")
            probe = probe.parent
        resolved = candidate.resolve(strict=True)
        roots = [root / "tmp" / "live-analysis"]
        if allow_docs:
            roots.append(root / "docs")
        if not any(
            resolved == allowed_root
            or allowed_root in resolved.parents
            for allowed_root in roots
        ):
            raise MacroCandidateError("config_path_outside_allowed_roots")
        if not resolved.is_file():
            raise MacroCandidateError("config_file_unavailable")
        return resolved
    except MacroCandidateError:
        raise
    except (OSError, TypeError, ValueError):
        raise MacroCandidateError("config_file_unavailable") from None


def _reject_json_constant(_value: str) -> None:
    raise ValueError("non-finite JSON constant")


def _reject_duplicate_keys(
    pairs: list[tuple[str, object]],
) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _decode_json(path: Path, limit: int, error_code: str) -> object:
    try:
        with path.open("rb") as source:
            payload = source.read(limit + 1)
        if len(payload) > limit:
            raise MacroCandidateError(error_code)
        return json.loads(
            payload.decode("utf-8"),
            parse_constant=_reject_json_constant,
            object_pairs_hook=_reject_duplicate_keys,
        )
    except MacroCandidateError:
        raise
    except (OSError, UnicodeDecodeError, ValueError, TypeError):
        raise MacroCandidateError(error_code) from None


def _make_target(data: object) -> MacroTarget:
    if not isinstance(data, dict) or set(data) != {
        "id",
        "min",
        "max",
        "max_step",
        "units",
    }:
        raise MacroCandidateError("invalid_target_schema")
    return MacroTarget(
        id=data["id"],
        minimum=data["min"],
        maximum=data["max"],
        max_step=data["max_step"],
        units=data["units"],
    )


def parse_allowlist_json(payload: str) -> MacroAllowlist:
    """Parse a strict allowlist JSON document without enabling any defaults."""
    try:
        data = json.loads(
            payload,
            parse_constant=_reject_json_constant,
            object_pairs_hook=_reject_duplicate_keys,
        )
    except (TypeError, ValueError):
        raise MacroCandidateError("invalid_allowlist_json") from None
    if not isinstance(data, dict) or set(data) != {"schema", "targets"}:
        raise MacroCandidateError("invalid_allowlist_schema")
    if data["schema"] != ALLOWLIST_SCHEMA or not isinstance(
        data["targets"], list
    ):
        raise MacroCandidateError("invalid_allowlist_schema")
    targets: dict[str, MacroTarget] = {}
    for item in data["targets"]:
        target = _make_target(item)
        if target.id in targets:
            raise MacroCandidateError("duplicate_target_id")
        targets[target.id] = target
    return MacroAllowlist(targets)


def load_allowlist(
    path: str | Path | None,
    *,
    repo_root: str | Path | None = None,
) -> MacroAllowlist:
    """Load an explicitly configured allowlist; ``None`` stays disabled."""
    if path is None:
        return DISABLED_ALLOWLIST
    resolved = _resolve_config_path(
        path, repo_root=repo_root, allow_docs=True
    )
    payload = _decode_json(resolved, MAX_CONFIG_BYTES, "invalid_allowlist_json")
    try:
        encoded = json.dumps(payload, allow_nan=False)
    except (TypeError, ValueError):
        raise MacroCandidateError("invalid_allowlist_json") from None
    return parse_allowlist_json(encoded)


def _current_number(value: object, target: MacroTarget) -> float | int:
    number = _finite_number(value, "invalid_current_value")
    if not target.minimum <= number <= target.maximum:
        raise MacroCandidateError("current_value_out_of_range")
    if target.units == "st":
        if type(value) is not int:
            raise MacroCandidateError("invalid_current_value")
        return value
    return number


def load_current_values(
    path: str | Path,
    allowlist: MacroAllowlist,
    *,
    now_unix: int | float | None = None,
    repo_root: str | Path | None = None,
) -> MacroCurrentValues | None:
    """Read a strictly shaped, fresh macro-layer state file.

    A missing file or an expired/future-dated file yields ``None``. Malformed,
    out-of-range, or unknown-target content raises ``MacroCandidateError``.
    """
    if not isinstance(allowlist, MacroAllowlist):
        raise MacroCandidateError("invalid_allowlist")
    try:
        resolved = _resolve_config_path(
            path, repo_root=repo_root, allow_docs=False
        )
    except MacroCandidateError as exc:
        if exc.code == "config_file_unavailable":
            return None
        raise
    data = _decode_json(
        resolved, MAX_CURRENT_VALUES_BYTES, "invalid_current_values_json"
    )
    if not isinstance(data, dict) or set(data) != {
        "schema",
        "observed_at_unix",
        "expires_at_unix",
        "values",
        "verified_tempo_bpm",
    }:
        raise MacroCandidateError("invalid_current_values_schema")
    if (
        data["schema"] != CURRENT_VALUES_SCHEMA
        or not isinstance(data["values"], dict)
    ):
        raise MacroCandidateError("invalid_current_values_schema")

    now = _finite_number(
        time.time() if now_unix is None else now_unix,
        "invalid_current_values_time",
    )
    observed = _finite_number(
        data["observed_at_unix"], "invalid_current_values_time"
    )
    expires = _finite_number(
        data["expires_at_unix"], "invalid_current_values_time"
    )
    if (
        expires <= observed
        or observed > now
        or expires <= now
        or now - observed > MAX_CURRENT_VALUES_AGE_SECONDS
        or expires - observed > MAX_CURRENT_VALUES_AGE_SECONDS
    ):
        return None

    values: dict[str, float | int] = {}
    for target_id, value in data["values"].items():
        target = allowlist.targets.get(target_id)
        if target is None:
            _target_units(target_id)
            raise MacroCandidateError("current_value_not_allowlisted")
        values[target_id] = _current_number(value, target)

    verified_value = data["verified_tempo_bpm"]
    verified: float | None
    if verified_value is None:
        verified = None
    else:
        verified = _finite_number(
            verified_value, "invalid_verified_tempo"
        )
        tempo_target = allowlist.targets.get("song.tempo_bpm")
        if (
            tempo_target is None
            or "song.tempo_bpm" not in values
            or not tempo_target.minimum <= verified <= tempo_target.maximum
            or verified != float(values["song.tempo_bpm"])
        ):
            raise MacroCandidateError("invalid_verified_tempo")

    return MacroCurrentValues(values, observed, expires, verified)


def _accepted_measure(
    accepted_state: Mapping[str, Any],
    measure: str,
    held: set[str],
) -> tuple[float | int, float] | None:
    if measure in held:
        return None
    accepted = accepted_state.get("accepted")
    if not isinstance(accepted, Mapping):
        return None
    item = accepted.get(measure)
    if not isinstance(item, Mapping) or set(item) != {"value", "confidence"}:
        return None
    value = item["value"]
    if value is None:
        return None
    try:
        confidence = _finite_number(item["confidence"], "invalid_confidence")
        number = _finite_number(value, "invalid_accepted_value")
    except MacroCandidateError:
        return None
    if not MIN_ACCEPTED_CONFIDENCE <= confidence <= 1.0:
        return None
    if measure == "pitch_class":
        if type(value) is not int or not 0 <= value <= 11:
            return None
        return value, confidence
    if measure == "tempo" and number <= 0:
        return None
    return number, confidence


def _state_expiry(accepted_state: Mapping[str, Any]) -> float | None:
    try:
        return _finite_number(
            accepted_state.get("expires_at_unix"), "invalid_summary_expiry"
        )
    except MacroCandidateError:
        return None


def _allowed_current_values(
    current_values: MacroCurrentValues | Mapping[str, Any],
    allowlist: MacroAllowlist,
) -> tuple[Mapping[str, Any], float | None]:
    if isinstance(current_values, MacroCurrentValues):
        values = current_values.values
        expiry = current_values.expires_at_unix
    elif isinstance(current_values, Mapping):
        values = current_values
        expiry = None
    else:
        raise MacroCandidateError("invalid_current_values")
    for target_id, value in values.items():
        target = allowlist.targets.get(target_id)
        if target is None:
            _target_units(target_id)
            raise MacroCandidateError("current_value_not_allowlisted")
        _current_number(value, target)
    return values, expiry


def _clamp_step(
    current: float | int,
    desired: float | int,
    target: MacroTarget,
    *,
    step_limit: float | None = None,
) -> float | int:
    step = target.max_step if step_limit is None else min(
        float(target.max_step), step_limit
    )
    goal = min(float(target.maximum), max(float(target.minimum), float(desired)))
    value = min(float(current) + step, max(float(current) - step, goal))
    value = min(float(target.maximum), max(float(target.minimum), value))
    if target.units == "st":
        # Semitone targets and steps are integral by construction.
        return int(round(value))
    return value


def _pitch_frequency(pc: int, current: float, target: MacroTarget) -> float | None:
    """Choose the closest in-range equal-tempered frequency for ``pc``."""
    c0_hz = 16.351597831287414
    base = c0_hz * 2.0 ** (pc / 12.0)
    min_octave = math.ceil(math.log2(float(target.minimum) / base))
    max_octave = math.floor(math.log2(float(target.maximum) / base))
    if min_octave > max_octave:
        return None
    options = [
        base * 2.0**octave
        for octave in range(min_octave, max_octave + 1)
    ]
    valid = [
        value
        for value in options
        if float(target.minimum) <= value <= float(target.maximum)
        and math.isfinite(value)
    ]
    return min(valid, key=lambda value: (abs(value - current), value)) if valid else None


def _pitch_offset(pc: int, current: int, target: MacroTarget) -> int | None:
    choices = [
        semitones
        for semitones in range(int(target.minimum), int(target.maximum) + 1)
        if semitones % 12 == pc
    ]
    if not choices:
        return None
    return min(choices, key=lambda value: (abs(value - current), value))


def _candidate(
    target: MacroTarget,
    current: float | int,
    desired: float | int,
    *,
    reason: str,
    confidence: float,
    expires_at: float,
    step_limit: float | None = None,
) -> dict[str, object] | None:
    value = _clamp_step(current, desired, target, step_limit=step_limit)
    if value == current:
        return None
    return {
        "target_id": target.id,
        "value": value,
        "from": current,
        "reason": reason,
        "confidence": confidence,
        "expires_at": expires_at,
    }


def propose_candidates(
    accepted_state: Mapping[str, Any],
    current_values: MacroCurrentValues | Mapping[str, Any],
    allowlist: MacroAllowlist,
) -> dict[str, dict[str, object]]:
    """Build deterministic advisory candidates from fresh accepted measures.

    ``accepted_state`` uses the summary shape, including ``tempo_source``.
    Tempo candidates use only that summary's resolved ``verified_bpm`` and
    require a matching verified tempo in fresh :class:`MacroCurrentValues`.
    A plain mapping is accepted for pure non-tempo candidates; its candidate
    expiry is bounded by the accepted summary's expiry.
    """
    if not isinstance(accepted_state, Mapping) or not isinstance(
        allowlist, MacroAllowlist
    ):
        raise MacroCandidateError("invalid_candidate_input")
    if not allowlist.targets or accepted_state.get("fresh") is not True:
        return {}
    accepted_expiry = _state_expiry(accepted_state)
    if accepted_expiry is None:
        return {}
    held_value = accepted_state.get("held", [])
    if not isinstance(held_value, (list, tuple, set, frozenset)) or any(
        type(item) is not str or item not in _MEASURE_KEYS for item in held_value
    ):
        return {}
    held = set(held_value)
    try:
        values, current_expiry = _allowed_current_values(
            current_values, allowlist
        )
    except MacroCandidateError:
        return {}
    expires_at = (
        accepted_expiry
        if current_expiry is None
        else min(accepted_expiry, current_expiry)
    )
    if expires_at <= 0:
        return {}

    result: dict[str, dict[str, object]] = {}
    pitch = _accepted_measure(accepted_state, "pitch_class", held)
    if pitch is not None:
        pitch_class, pitch_confidence = pitch
        frequency_target = allowlist.targets.get(
            "mnemosyne.resonator.freq_hz"
        )
        if (
            frequency_target is not None
            and frequency_target.id in values
        ):
            current = values[frequency_target.id]
            desired = _pitch_frequency(
                int(pitch_class), float(current), frequency_target
            )
            if desired is not None:
                candidate = _candidate(
                    frequency_target,
                    current,
                    desired,
                    reason=(
                        f"accepted pitch class {pitch_class}; "
                        "nearest in-range resonator frequency"
                    ),
                    confidence=pitch_confidence,
                    expires_at=expires_at,
                )
                if candidate is not None:
                    result[frequency_target.id] = candidate

        grain_target = allowlist.targets.get("mnemosyne.grain.pitch_st")
        if grain_target is not None and grain_target.id in values:
            current = values[grain_target.id]
            desired = _pitch_offset(
                int(pitch_class), int(current), grain_target
            )
            if desired is not None:
                candidate = _candidate(
                    grain_target,
                    current,
                    desired,
                    reason=(
                        f"accepted pitch class {pitch_class}; "
                        "semitone offset from C"
                    ),
                    confidence=pitch_confidence,
                    expires_at=expires_at,
                )
                if candidate is not None:
                    result[grain_target.id] = candidate

    loudness = _accepted_measure(accepted_state, "loudness", held)
    brightness = _accepted_measure(accepted_state, "brightness", held)
    if loudness is not None and brightness is not None:
        loudness_norm = min(1.0, max(0.0, (float(loudness[0]) + 60.0) / 60.0))
        brightness_norm = min(
            1.0, max(0.0, float(brightness[0]) / 24_000.0)
        )
        wet_goal = (loudness_norm + brightness_norm) / 2.0
        confidence = min(loudness[1], brightness[1])
        for target_id, target in allowlist.targets.items():
            if target.units != "ratio" or ".dry_wet" not in target_id:
                continue
            if target_id not in values:
                continue
            desired = (
                float(target.minimum)
                + wet_goal * (float(target.maximum) - float(target.minimum))
            )
            candidate = _candidate(
                target,
                values[target_id],
                desired,
                reason="accepted loudness and brightness evidence",
                confidence=confidence,
                expires_at=expires_at,
            )
            if candidate is not None:
                result[target_id] = candidate

    density = _accepted_measure(accepted_state, "density", held)
    if loudness is not None and density is not None:
        loudness_norm = min(1.0, max(0.0, (float(loudness[0]) + 60.0) / 60.0))
        density_norm = min(1.0, max(0.0, float(density[0]) / 20.0))
        send_goal = (loudness_norm + density_norm) / 2.0
        confidence = min(loudness[1], density[1])
        for target_id, target in allowlist.targets.items():
            if not target_id.startswith("send."):
                continue
            if target_id not in values:
                continue
            desired = (
                float(target.minimum)
                + send_goal * (float(target.maximum) - float(target.minimum))
            )
            candidate = _candidate(
                target,
                values[target_id],
                desired,
                reason="accepted loudness and density evidence",
                confidence=confidence,
                expires_at=expires_at,
            )
            if candidate is not None:
                result[target_id] = candidate

    tempo = _accepted_measure(accepted_state, "tempo", held)
    tempo_target = allowlist.targets.get("song.tempo_bpm")
    verified = verified_tempo_from_summary(accepted_state)
    current_state_verified = (
        current_values.verified_tempo_bpm
        if isinstance(current_values, MacroCurrentValues)
        else None
    )
    if (
        tempo is not None
        and tempo_target is not None
        and verified is not None
        and current_state_verified == verified
    ):
        current = values.get(tempo_target.id)
        if current is not None and float(current) == verified:
            candidate = _candidate(
                tempo_target,
                current,
                tempo[0],
                reason="accepted tempo estimate from verified tempo",
                confidence=tempo[1],
                expires_at=expires_at,
                step_limit=verified * 0.02,
            )
            if candidate is not None:
                result[tempo_target.id] = candidate

    return dict(sorted(result.items()))


def validate_summary_candidates(
    candidates: object,
    *,
    summary_expires_at: float,
    now_unix: float,
    allowlist: MacroAllowlist | None = None,
) -> bool:
    """Validate candidate shape, expiry, and configured numeric/step bounds."""
    if not isinstance(candidates, dict) or len(candidates) > MAX_ALLOWLIST_TARGETS:
        return False
    try:
        expiry = _finite_number(summary_expires_at, "invalid_summary_expiry")
        now = _finite_number(now_unix, "invalid_read_time")
    except MacroCandidateError:
        return False
    for target_id, item in candidates.items():
        try:
            units = _target_units(target_id)
        except MacroCandidateError:
            return False
        if (
            not isinstance(item, dict)
            or set(item)
            != {
                "target_id",
                "value",
                "from",
                "reason",
                "confidence",
                "expires_at",
            }
            or item["target_id"] != target_id
            or not isinstance(item["reason"], str)
            or not 1 <= len(item["reason"]) <= 160
        ):
            return False
        try:
            value = _finite_number(item["value"], "invalid_candidate_value")
            original = _finite_number(item["from"], "invalid_candidate_value")
            confidence = _finite_number(
                item["confidence"], "invalid_confidence"
            )
            candidate_expiry = _finite_number(
                item["expires_at"], "invalid_candidate_expiry"
            )
        except MacroCandidateError:
            return False
        if (
            not MIN_ACCEPTED_CONFIDENCE <= confidence <= 1.0
            or candidate_expiry <= now
            or candidate_expiry > expiry
        ):
            return False
        if units == "st" and (
            type(item["value"]) is not int or type(item["from"]) is not int
        ):
            return False
        if allowlist is not None:
            target = allowlist.targets.get(target_id)
            if (
                target is None
                or not target.minimum <= value <= target.maximum
                or not target.minimum <= original <= target.maximum
            ):
                return False
            limit = float(target.max_step)
            if target_id == "song.tempo_bpm":
                limit = min(limit, original * 0.02)
            if abs(value - original) > limit + 1e-9:
                return False
    return True


__all__ = [
    "ALLOWLIST_SCHEMA",
    "CURRENT_VALUES_SCHEMA",
    "DISABLED_ALLOWLIST",
    "MacroAllowlist",
    "MacroCandidateError",
    "MacroCurrentValues",
    "MacroTarget",
    "load_allowlist",
    "load_current_values",
    "parse_allowlist_json",
    "propose_candidates",
    "validate_summary_candidates",
]
