"""Pure dissolution score: elapsed region tendencies target a bounded index.

Considered nudges, caller-supplied lots, and signed room coupling adjust each
region's band-relative target. The index glides at no more than 0.02 per
second. Callers supply monotonic time and the stale-lot source; no clock,
randomness, audio, Live, or network API is used here.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
import json
import math
import os
from pathlib import Path
import tempfile
from types import MappingProxyType

from euterpe.regions import INITIAL_STATE, REGIONS, RegionState, transition


DEFAULT_STATE_PATH = Path("tmp/dissolution/state.json")
MAX_GLIDE_PER_SECOND = 0.02
MAX_CONSIDERED_NUDGE = 0.10
MAX_LOT_DRIFT = 0.05
STALE_DRIFT_AMPLITUDE = 0.02
STALE_AFTER_SECONDS = 120.0
DENSITY_BIAS_STEP = 0.10
REGION_BANDS: Mapping[str, tuple[float, float]] = MappingProxyType({
    "kleros": (0.70, 0.95), "mnemosyne": (0.25, 0.75),
    "auguries": (0.05, 0.60), "fearful_symmetry": (0.40, 0.90),
    "a_grain_of_sand": (0.80, 1.00),
})
REGION_DURATIONS_SECONDS: Mapping[str, float] = MappingProxyType({
    "kleros": 180.0, "mnemosyne": 420.0, "auguries": 420.0,
    "fearful_symmetry": 480.0, "a_grain_of_sand": 300.0,
})
ROOM_COUPLING_WEIGHTS: Mapping[str, float] = MappingProxyType({
    "kleros": 0.02, "mnemosyne": -0.04, "auguries": 0.04,
    "fearful_symmetry": 0.05, "a_grain_of_sand": 0.02,
})

_REGION_IDS = tuple(region.identifier for region in REGIONS)
_CUES = frozenset({"next", "prev", "freeze", "silence", "denser", "sparser", "end"})
_REPO_ROOT = Path(__file__).resolve().parents[1]


class DissolutionScoreError(ValueError):
    pass

def _number(value: object, code: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise DissolutionScoreError(code)
    try:
        result = float(value)
    except (OverflowError, TypeError, ValueError):
        raise DissolutionScoreError(code) from None
    if not math.isfinite(result):
        raise DissolutionScoreError(code)
    return result


def _plain_json(value: object) -> object:
    if isinstance(value, Mapping):
        if any(not isinstance(key, str) for key in value):
            raise DissolutionScoreError("invalid_palette_key")
        return {key: _plain_json(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain_json(item) for item in value]
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float) and math.isfinite(value):
        return value
    raise DissolutionScoreError("invalid_palette_value")


def _palettes(value: object) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise DissolutionScoreError("invalid_palettes")
    return MappingProxyType(_plain_json(value))


def _band(region: str) -> tuple[float, float]:
    if region not in REGION_BANDS:
        raise DissolutionScoreError("unknown_region")
    return REGION_BANDS[region]


def _clamp(value: float, low: float, high: float) -> float:
    return min(high, max(low, value))


def _tendency_position(region: str, progress: float) -> float:
    progress = _clamp(progress, 0.0, 1.0)
    if region == "kleros":
        return 0.80
    if region == "mnemosyne":
        return 0.85 - 0.65 * math.sin(math.pi * progress)
    if region == "auguries":
        return 0.15 + 0.85 * progress
    if region == "fearful_symmetry":
        return 0.30 + 0.70 * (
            2.0 * progress - progress * progress
        )
    if region == "a_grain_of_sand":
        return 0.50 + 0.50 * progress
    raise DissolutionScoreError("unknown_region")


def _distance_to_band(index: float, band: tuple[float, float]) -> float:
    low, high = band
    return low - index if index < low else index - high if index > high else 0.0


def _transition_rate(index: float, band: tuple[float, float]) -> float | None:
    distance = _distance_to_band(index, band)
    return min(MAX_GLIDE_PER_SECOND, distance / 10.0) if distance else None


def _move_toward(index: float, target: float, distance: float) -> float:
    difference = target - index
    if difference == 0.0 or distance <= 0.0:
        return index
    return index + math.copysign(min(abs(difference), distance), difference)


def _valid_region_state(value: object) -> bool:
    return isinstance(value, RegionState) and type(value.region_index) is int and (
        0 <= value.region_index < len(REGIONS)
    )


@dataclass(frozen=True)
class ScoreInputs:
    cue: str | None = None
    considered_nudge: float = 0.0
    lot_drift: float = 0.0
    room_coupling: float = 0.0
    active_palettes: Mapping[str, object] | None = None
    macro_tick: bool = False

    def __post_init__(self) -> None:
        if self.cue is not None and (
            not isinstance(self.cue, str) or self.cue not in _CUES
        ):
            raise DissolutionScoreError("unknown_cue")
        nudge, drift, coupling = (
            _number(self.considered_nudge, "invalid_considered_nudge"),
            _number(self.lot_drift, "invalid_lot_drift"),
            _number(self.room_coupling, "invalid_room_coupling"),
        )
        if (
            abs(nudge) > MAX_CONSIDERED_NUDGE
            or abs(drift) > MAX_LOT_DRIFT
            or not -1.0 <= coupling <= 1.0
            or not isinstance(self.macro_tick, bool)
        ):
            raise DissolutionScoreError("score_input_out_of_bounds")
        for name, value in zip(
            ("considered_nudge", "lot_drift", "room_coupling"),
            (nudge, drift, coupling),
        ):
            object.__setattr__(self, name, value)
        if self.active_palettes is not None:
            object.__setattr__(self, "active_palettes", _palettes(self.active_palettes))


@dataclass(frozen=True)
class ScoreState:
    index: float = 0.90
    target: float = 0.90
    region_state: RegionState = INITIAL_STATE
    region_started_at: float = 0.0
    updated_at: float = 0.0
    last_macro_tick_at: float = 0.0
    active_palettes: Mapping[str, object] = field(default_factory=dict)
    frozen: bool = False
    silenced: bool = False
    ending: bool = False
    macro_stale: bool = False
    density_bias: float = 0.0
    transition_glide_rate: float | None = None

    def __post_init__(self) -> None:
        index = _number(self.index, "invalid_index")
        target = _number(self.target, "invalid_target")
        if not 0.0 <= index <= 1.0 or not 0.0 <= target <= 1.0:
            raise DissolutionScoreError("index_or_target_out_of_bounds")
        if not _valid_region_state(self.region_state):
            raise DissolutionScoreError("invalid_region_state")
        band = _band(_REGION_IDS[self.region_state.region_index])
        rate = self.transition_glide_rate
        if rate is not None:
            rate = _number(rate, "invalid_transition_glide_rate")
            if not 0.0 < rate <= MAX_GLIDE_PER_SECOND:
                raise DissolutionScoreError("invalid_transition_glide_rate")
        if _distance_to_band(index, band) and rate is None:
            raise DissolutionScoreError("index_outside_region_band")
        time_names = ("region_started_at", "updated_at", "last_macro_tick_at")
        times = tuple(
            _number(getattr(self, name), f"invalid_{name}") for name in time_names
        )
        if min(times) < 0.0 or max(times[0], times[2]) > times[1]:
            raise DissolutionScoreError("time_after_update")
        for name, value in zip(time_names, times):
            object.__setattr__(self, name, value)
        if not all(
            isinstance(getattr(self, name), bool)
            for name in ("frozen", "silenced", "ending", "macro_stale")
        ):
            raise DissolutionScoreError("invalid_score_flag")
        density = _number(self.density_bias, "invalid_density_bias")
        if not -1.0 <= density <= 1.0:
            raise DissolutionScoreError("density_bias_out_of_bounds")
        for name, value in (
            ("index", index), ("target", target), ("density_bias", density),
            ("transition_glide_rate", rate),
        ):
            object.__setattr__(self, name, value)
        object.__setattr__(self, "active_palettes", _palettes(self.active_palettes))

    @property
    def region(self) -> str:
        return _REGION_IDS[self.region_state.region_index]

def initial_state(
    now: float = 0.0,
    *,
    region_state: RegionState = INITIAL_STATE,
    index: float | None = None,
    active_palettes: Mapping[str, object] | None = None,
) -> ScoreState:
    """Create an in-band state whose macro-stale clock starts at ``now``."""
    now = _number(now, "invalid_now")
    if not _valid_region_state(region_state):
        raise DissolutionScoreError("invalid_initial_state")
    region = _REGION_IDS[region_state.region_index]
    low, high = _band(region)
    if index is None:
        index = low + _tendency_position(region, 0.0) * (high - low)
    else:
        index = _number(index, "invalid_index")
    return ScoreState(
        index=index, target=index, region_state=region_state,
        region_started_at=now, updated_at=now, last_macro_tick_at=now,
        active_palettes={} if active_palettes is None else active_palettes,
    )


def step(
    state: ScoreState,
    now: float,
    inputs: ScoreInputs = ScoreInputs(),
    *,
    lot_source: Callable[[], float] | None = None,
) -> ScoreState:
    """Advance one score step; supply a [0, 1) lot when macro state is stale."""
    if not isinstance(state, ScoreState) or not isinstance(inputs, ScoreInputs):
        raise DissolutionScoreError("invalid_state_or_inputs")
    now = _number(now, "invalid_now")
    if now < state.updated_at:
        raise DissolutionScoreError("time_moved_backwards")

    last_macro = now if inputs.macro_tick else state.last_macro_tick_at
    stale = now - last_macro > STALE_AFTER_SECONDS
    region_state = state.region_state
    region_started = state.region_started_at
    changed = False
    if inputs.cue in ("next", "prev"):
        region_state = transition(region_state, inputs.cue)
        changed = region_state.region_index != state.region_state.region_index
        if changed:
            region_started = now

    ending = state.ending or inputs.cue == "end"
    if state.ending or inputs.cue == "end":
        # END preserves any existing stop state, and once latched only explicit
        # freeze/silence cues may assert additional stop flags during the coda.
        frozen = state.frozen or inputs.cue == "freeze"
        silenced = state.silenced or inputs.cue == "silence"
    else:
        frozen = state.frozen if inputs.cue is None else inputs.cue == "freeze"
        silenced = state.silenced if inputs.cue is None else inputs.cue == "silence"
    density = state.density_bias
    if inputs.cue == "denser":
        density = _clamp(density + DENSITY_BIAS_STEP, -1.0, 1.0)
    elif inputs.cue == "sparser":
        density = _clamp(density - DENSITY_BIAS_STEP, -1.0, 1.0)

    palettes = state.active_palettes
    if not frozen and inputs.cue is None and inputs.active_palettes is not None:
        palettes = inputs.active_palettes

    region = _REGION_IDS[region_state.region_index]
    low, high = _band(region)
    glide_rate = _transition_rate(state.index, (low, high)) if changed else (
        state.transition_glide_rate
    )
    if glide_rate is None and _distance_to_band(state.index, (low, high)):
        glide_rate = _transition_rate(state.index, (low, high))

    target = state.target
    if not frozen:
        if ending:
            target = high
        else:
            progress = min(
                1.0,
                max(0.0, (now - region_started) / REGION_DURATIONS_SECONDS[region]),
            )
            position = _tendency_position(region, progress)
            nudge = inputs.considered_nudge if inputs.cue is None else 0.0
            drift = inputs.lot_drift if inputs.cue is None else 0.0
            if stale:
                if lot_source is None or not callable(lot_source):
                    raise DissolutionScoreError("lot_source_required_when_macro_stale")
                draw = _number(lot_source(), "invalid_lot")
                if not 0.0 <= draw < 1.0:
                    raise DissolutionScoreError("lot_out_of_bounds")
                drift += (2.0 * draw - 1.0) * STALE_DRIFT_AMPLITUDE
            drift = _clamp(drift, -MAX_LOT_DRIFT, MAX_LOT_DRIFT)
            base = low + position * (high - low)
            coupling = inputs.room_coupling * ROOM_COUPLING_WEIGHTS[region]
            target = _clamp(base + nudge + drift + coupling, low, high)

    index = state.index
    elapsed = now - state.updated_at
    if not frozen and not changed and elapsed > 0.0:
        index = _move_toward(
            index, target, (glide_rate or MAX_GLIDE_PER_SECOND) * elapsed
        )
        index = _clamp(index, 0.0, 1.0)
    if not _distance_to_band(index, (low, high)):
        glide_rate = None

    return replace(
        state,
        index=index, target=target, region_state=region_state,
        region_started_at=region_started, updated_at=now, last_macro_tick_at=last_macro,
        active_palettes=palettes, frozen=frozen, silenced=silenced, ending=ending,
        macro_stale=stale, density_bias=density,
        transition_glide_rate=glide_rate,
    )


def _resolve_publish_path(path: str | os.PathLike[str]) -> Path:
    base = _REPO_ROOT / "tmp" / "dissolution"
    try:
        supplied = Path(path)
        unresolved = supplied if supplied.is_absolute() else _REPO_ROOT / supplied
        candidate = Path(
            os.path.abspath(unresolved)
        )
        candidate.relative_to(base)
    except (OSError, TypeError, ValueError):
        raise DissolutionScoreError("publish_path_outside_dissolution") from None
    if candidate == base or any(
        part.is_symlink()
        for part in (candidate, *candidate.parents)
        if part.is_relative_to(_REPO_ROOT)
    ):
        raise DissolutionScoreError("invalid_or_symlinked_publish_path")
    return candidate


def publish(
    state: ScoreState,
    path: str | os.PathLike[str] = DEFAULT_STATE_PATH,
) -> None:
    """Atomically publish index, region age, palettes, and score flags."""
    if not isinstance(state, ScoreState):
        raise DissolutionScoreError("invalid_state")
    payload = {
        "schema": "euterpe.dissolution-state/1",
        "index": state.index, "target": state.target, "region": state.region,
        "age_seconds": max(0.0, state.updated_at - state.region_started_at),
        "updated_at_monotonic": state.updated_at,
        "last_macro_tick_monotonic": state.last_macro_tick_at,
        "active_palettes": dict(state.active_palettes),
        "flags": {name: getattr(state, name) for name in (
            "frozen", "silenced", "ending", "macro_stale"
        )},
        "density_bias": state.density_bias,
    }
    try:
        data = json.dumps(
            payload, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
    except (TypeError, ValueError):
        raise DissolutionScoreError("invalid_state_json") from None

    target = _resolve_publish_path(path)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        raise DissolutionScoreError("publish_directory_unavailable") from None
    temporary: Path | None = None
    try:
        target = _resolve_publish_path(target)
        descriptor, name = tempfile.mkstemp(
            prefix=f".{target.name}.", suffix=".tmp", dir=target.parent
        )
        temporary = Path(name)
        with os.fdopen(descriptor, "wb") as output:
            if output.write(data) != len(data):
                raise DissolutionScoreError("atomic_publish_failed")
            output.flush()
            os.fsync(output.fileno())
        target = _resolve_publish_path(target)
        os.replace(temporary, target)
        temporary = None
    except OSError:
        raise DissolutionScoreError("atomic_publish_failed") from None
    finally:
        if temporary is not None:
            try:
                temporary.unlink()
            except OSError:
                pass
