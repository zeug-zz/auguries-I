"""Pure meso score engine and strict file-format parsers.

The macro inbox is ``tmp/dissolution/macro.json``:
``{"schema":"euterpe.macro-inbox/1","seq":1,"t_unix":...,
"live_bpm":72,"palettes":{}}`` with optional ``considered_nudge``,
``cue":{"id":"...","name":"freeze"}``, ``rotations``, and
``pitch_recast":{"pitch_classes":[...]}``. Its only accepted
cues are next/prev, silence/freeze, denser/sparser, end, speak and capture;
``kill`` is Live-owned and rejected. A repeated cue id is consumed once.

The optional config is ``tmp/dissolution/config.json`` with schema
``euterpe.dissolution-config/1``, optional ``seed``, and optional boolean
flags ``drone``, ``choir``, ``resonator``, ``slices``, ``gate``, ``grain`` and
``ccs``. ``max_state_age_seconds`` controls state restoration age (default
1800 seconds). The runner supplies an ``os.urandom`` seed when none is configured.

MIDI detune is represented by 12-TET note clusters and register spread, not
pitch-bend. The send curve is A=1-index, B=4*index*(1-index), C=index and
D=index²; CC 111 follows the slices rotation phase.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
import json
import math
from types import MappingProxyType
from typing import Any

from euterpe.dissolution_score import (
    ScoreInputs,
    ScoreState,
    initial_state as initial_score_state,
)
from euterpe.regions import REGIONS, RegionState
from euterpe.rotations import (
    ErosionState,
    LayerRegistry,
    RotationError,
    current_rotation,
    levels,
    resolve_rotation,
)
from euterpe.runaway_guard import RunawayGuardState
from euterpe.ortf_features import (
    CleanedCompositionFeatures,
    CleanedEvidenceState,
    EMPTY_CLEANED_STATE,
)
from euterpe.score_osc import (
    encode_cc,
    encode_note,
)


MACRO_INBOX_SCHEMA = "euterpe.macro-inbox/1"
DISSOLUTION_CONFIG_SCHEMA = "euterpe.dissolution-config/1"
STATE_SCHEMA = "euterpe.dissolution-state/1"
MACRO_INBOX_MAX_BYTES = 8 * 1024
CONFIG_MAX_BYTES = 4 * 1024
STATE_MAX_BYTES = 1024 * 1024
DEFAULT_MAX_STATE_AGE_SECONDS = 30.0 * 60.0
DEFAULT_LIVE_BPM = 72.0
LOOP_SECONDS = 0.05
HEARTBEAT_SECONDS = 1.0
STATE_SECONDS = 1.0
SCORE_SECONDS = 1.0
CC_MIN_INTERVAL = 0.1

LAYER_FLAGS = ("drone", "choir", "resonator", "slices", "gate", "grain", "ccs")
ROTATION_LAYERS = ("drone", "choir", "resonator", "slices", "gate", "grain")
GATED_LAYERS = ("choir", "slices", "gate", "grain")
STEPS_PER_BEAT = MappingProxyType(
    {"choir": 2, "slices": 4, "gate": 2, "grain": 8}
)
BASE_DENSITY = MappingProxyType(
    {"choir": 0.45, "slices": 0.70, "gate": 0.50, "grain": 0.35}
)
TRIGGER_PITCH = MappingProxyType({"slices": 60, "gate": 36, "grain": 72})
CHANNEL_FOR_LAYER = MappingProxyType(
    {"drone": 1, "choir": 2, "resonator": 3, "slices": 4, "gate": 5, "grain": 6}
)
ROTATION_DEFAULTS = MappingProxyType(
    {
        "drone": "golden",
        "choir": "cedra",
        "resonator": "silver",
        "slices": 0.623,
        "gate": 0.612,
        "grain": 0.632,
    }
)
ROTATION_PHASES = MappingProxyType(
    {"drone": 0.07, "choir": 0.23, "resonator": 0.41,
     "slices": 0.59, "gate": 0.73, "grain": 0.89}
)
REGION_CCS = MappingProxyType(
    {
        "kleros": 15,
        "mnemosyne": 16,
        "auguries": 17,
        "fearful_symmetry": 18,
        "a_grain_of_sand": 19,
    }
)
_VALID_CUES = frozenset(
    {"next", "prev", "silence", "freeze", "denser", "sparser", "end", "speak", "capture"}
)
_SCORE_CUES = frozenset({"next", "prev", "silence", "freeze", "denser", "sparser", "end"})
_MEASURES = ("tempo", "pitch_class", "loudness", "brightness", "density")
_MEASURE_BOUNDS = {
    "tempo": (50.0, 180.0),
    "pitch_class": (0.0, 11.0),
    "loudness": (-120.0, 6.0),
    "brightness": (0.0, 24_000.0),
    "density": (0.0, 20.0),
}


class MesoError(ValueError):
    """A strict meso input or state error with a stable code."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _reject_constant(_value: str) -> None:
    raise ValueError("non-finite JSON number")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _strict_json(payload: str, limit: int, code: str) -> object:
    if type(payload) is not str:
        raise MesoError(code)
    try:
        if len(payload.encode("utf-8")) > limit:
            raise MesoError("document_too_large")
        return json.loads(
            payload, parse_constant=_reject_constant, object_pairs_hook=_unique_object
        )
    except MesoError:
        raise
    except (UnicodeEncodeError, TypeError, ValueError):
        raise MesoError(code) from None


def _number(value: object, code: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise MesoError(code)
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        raise MesoError(code) from None
    if not math.isfinite(result):
        raise MesoError(code)
    return result


def _bounded(value: object, low: float, high: float, code: str) -> float:
    number = _number(value, code)
    if not low <= number <= high:
        raise MesoError(code)
    return number


def _clean_string(value: object, *, maximum: int, code: str) -> str:
    if type(value) is not str or not value or len(value) > maximum:
        raise MesoError(code)
    if any(ord(character) < 0x20 or ord(character) == 0x7F for character in value):
        raise MesoError(code)
    return value


@dataclass(frozen=True)
class MacroCue:
    identifier: str
    name: str


@dataclass(frozen=True)
class MacroInbox:
    seq: int
    t_unix: float
    live_bpm: float
    palettes: Mapping[str, object]
    considered_nudge: float = 0.0
    cue: MacroCue | None = None
    rotations: Mapping[str, str | float] = field(default_factory=dict)
    pitch_recast: tuple[int, ...] | None = None


def parse_macro_inbox(payload: str) -> MacroInbox:
    """Parse the strict ``euterpe.macro-inbox/1`` document described above."""
    data = _strict_json(payload, MACRO_INBOX_MAX_BYTES, "invalid_macro_inbox_json")
    required = {"schema", "seq", "t_unix", "live_bpm", "palettes"}
    optional = {"considered_nudge", "cue", "rotations", "pitch_recast"}
    if not isinstance(data, dict) or not required <= set(data) or not set(data) <= required | optional:
        raise MesoError("invalid_macro_inbox_schema")
    if data["schema"] != MACRO_INBOX_SCHEMA:
        raise MesoError("invalid_macro_inbox_schema")
    seq = data["seq"]
    if type(seq) is not int or not 0 <= seq <= (1 << 31) - 1:
        raise MesoError("invalid_macro_sequence")
    t_unix = _number(data["t_unix"], "invalid_macro_timestamp")
    if t_unix < 0:
        raise MesoError("invalid_macro_timestamp")
    live_bpm = _bounded(data["live_bpm"], 20.0, 999.0, "invalid_live_bpm")
    considered_nudge = _bounded(
        data.get("considered_nudge", 0.0), -0.1, 0.1, "invalid_considered_nudge"
    )
    palettes = data["palettes"]
    if not isinstance(palettes, dict):
        raise MesoError("invalid_macro_palettes")
    try:
        checked = ScoreInputs(active_palettes=palettes).active_palettes
    except ValueError:
        raise MesoError("invalid_macro_palettes") from None
    cue_value = data.get("cue")
    cue = None
    if cue_value is not None:
        if not isinstance(cue_value, dict) or set(cue_value) != {"id", "name"}:
            raise MesoError("invalid_macro_cue")
        identifier = _clean_string(cue_value["id"], maximum=128, code="invalid_macro_cue")
        name = cue_value["name"]
        if type(name) is not str or name not in _VALID_CUES:
            raise MesoError("invalid_macro_cue")
        cue = MacroCue(identifier, name)
    rotations_value = data.get("rotations", {})
    if not isinstance(rotations_value, dict) or not set(rotations_value) <= set(ROTATION_LAYERS):
        raise MesoError("invalid_macro_rotations")
    rotations: dict[str, str | float] = {}
    for layer, spec in rotations_value.items():
        try:
            theta = resolve_rotation(spec)
        except (ValueError, TypeError):
            raise MesoError("invalid_macro_rotations") from None
        if isinstance(spec, str):
            rotations[layer] = spec
        else:
            rotations[layer] = theta
    pitch_recast = None
    if "pitch_recast" in data:
        pitch_recast_value = data["pitch_recast"]
        if (
            not isinstance(pitch_recast_value, dict)
            or set(pitch_recast_value) != {"pitch_classes"}
        ):
            raise MesoError("invalid_pitch_recast")
        pitch_classes = pitch_recast_value["pitch_classes"]
        if (
            not isinstance(pitch_classes, list)
            or not 1 <= len(pitch_classes) <= 6
            or any(type(pitch_class) is not int or not 0 <= pitch_class <= 11
                   for pitch_class in pitch_classes)
            or len(set(pitch_classes)) != len(pitch_classes)
        ):
            raise MesoError("invalid_pitch_recast")
        pitch_recast = tuple(pitch_classes)
    return MacroInbox(
        seq=seq,
        t_unix=t_unix,
        live_bpm=live_bpm,
        palettes=checked or {},
        considered_nudge=considered_nudge,
        cue=cue,
        rotations=MappingProxyType(rotations),
        pitch_recast=pitch_recast,
    )


@dataclass(frozen=True)
class MesoConfig:
    seed: str
    layers: Mapping[str, bool] = field(
        default_factory=lambda: MappingProxyType({name: True for name in LAYER_FLAGS})
    )
    max_state_age_seconds: float = DEFAULT_MAX_STATE_AGE_SECONDS

    def __post_init__(self) -> None:
        seed = _clean_string(self.seed, maximum=128, code="invalid_seed")
        if not isinstance(self.layers, Mapping) or set(self.layers) != set(LAYER_FLAGS):
            raise MesoError("invalid_layer_flags")
        if any(type(value) is not bool for value in self.layers.values()):
            raise MesoError("invalid_layer_flags")
        max_state_age = _number(
            self.max_state_age_seconds, "invalid_max_state_age_seconds"
        )
        if max_state_age <= 0.0:
            raise MesoError("invalid_max_state_age_seconds")
        object.__setattr__(self, "seed", seed)
        object.__setattr__(self, "layers", MappingProxyType(dict(self.layers)))
        object.__setattr__(self, "max_state_age_seconds", max_state_age)

    def enabled(self, layer: str) -> bool:
        return self.layers[layer]


def default_config(seed: str) -> MesoConfig:
    return MesoConfig(seed=seed)


def parse_dissolution_config(payload: str, *, default_seed: str) -> MesoConfig:
    """Parse optional versioned config; omitted flags default enabled."""
    data = _strict_json(payload, CONFIG_MAX_BYTES, "invalid_dissolution_config_json")
    allowed = {"schema", "seed", "max_state_age_seconds", *LAYER_FLAGS}
    if (
        not isinstance(data, dict)
        or data.get("schema") != DISSOLUTION_CONFIG_SCHEMA
        or not set(data) <= allowed
    ):
        raise MesoError("invalid_dissolution_config_schema")
    flags = {name: data.get(name, True) for name in LAYER_FLAGS}
    if any(type(value) is not bool for value in flags.values()):
        raise MesoError("invalid_layer_flags")
    return MesoConfig(
        seed=data.get("seed", default_seed),
        layers=flags,
        max_state_age_seconds=data.get(
            "max_state_age_seconds", DEFAULT_MAX_STATE_AGE_SECONDS
        ),
    )


def _summary_is_fresh(summary: object, now_unix: float) -> tuple[bool, dict[str, dict[str, float | int]]]:
    if not isinstance(summary, Mapping) or summary.get("fresh") is not True:
        return False, {}
    try:
        schema = summary.get("schema")
        if schema is not None and schema not in {
            "euterpe.feature-summary/3",
            "euterpe.feature-summary/4",
        }:
            return False, {}
        expires = _number(summary.get("expires_at_unix"), "invalid_summary")
        observed = summary.get("observed_at_unix")
        if observed is not None:
            observed = _number(observed, "invalid_summary")
            if observed > now_unix or expires <= observed:
                return False, {}
        sources = summary.get("sources")
        if sources is not None:
            if not isinstance(sources, Mapping):
                return False, {}
            mic_source = sources.get("lottery_in")
            if mic_source is not None:
                if not isinstance(mic_source, Mapping):
                    return False, {}
                mic_stalled = mic_source.get("stalled", False)
                if type(mic_stalled) is not bool:
                    return False, {}
                if mic_stalled:
                    return False, {}
        accepted = summary.get("accepted")
        if expires <= now_unix or not isinstance(accepted, Mapping) or set(accepted) != set(_MEASURES):
            return False, {}
        parsed: dict[str, dict[str, float | int]] = {}
        for measure in _MEASURES:
            entry = accepted[measure]
            if not isinstance(entry, Mapping) or set(entry) != {"value", "confidence"}:
                return False, {}
            confidence = _bounded(entry["confidence"], 0.0, 1.0, "invalid_summary")
            value = entry["value"]
            if value is None:
                parsed[measure] = {"confidence": confidence, "value": None}  # type: ignore[dict-item]
                continue
            low, high = _MEASURE_BOUNDS[measure]
            number = _bounded(value, low, high, "invalid_summary")
            if measure == "pitch_class" and type(value) is not int:
                return False, {}
            parsed[measure] = {"value": value, "confidence": confidence}
        return True, parsed
    except (MesoError, KeyError, TypeError, ValueError):
        return False, {}


def room_response_from_summary(
    summary: object,
    *,
    summary_fresh: bool,
) -> dict[str, float] | None:
    """Accept only confident v4 room features backed by an audible fresh tap."""
    if (
        not summary_fresh
        or not isinstance(summary, Mapping)
        or summary.get("schema") != "euterpe.feature-summary/4"
    ):
        return None
    room = summary.get("room")
    output = summary.get("output")
    if (
        not isinstance(room, Mapping)
        or set(room) != {
            "fresh",
            "loudness_ratio_db",
            "damping",
            "confidence",
        }
        or room.get("fresh") is not True
        or not isinstance(output, Mapping)
        or set(output)
        != {"fresh", "loudness_db", "brightness_hz", "observed_at_unix"}
        or output.get("fresh") is not True
    ):
        return None
    try:
        output_loudness = _bounded(
            output.get("loudness_db"),
            -120.0,
            6.0,
            "invalid_room_response",
        )
        output_brightness = _bounded(
            output.get("brightness_hz"),
            0.0,
            24_000.0,
            "invalid_room_response",
        )
        confidence = _bounded(
            room.get("confidence"), 0.5, 1.0, "invalid_room_response"
        )
        damping = _bounded(room.get("damping"), 0.0, 1.0, "invalid_room_response")
        loudness_ratio_db = _bounded(
            room.get("loudness_ratio_db"),
            -126.0,
            126.0,
            "invalid_room_response",
        )
    except MesoError:
        return None
    if output_loudness <= -60.0 or output_brightness <= 0.0:
        return None
    return {
        "damping": damping,
        "loudness_ratio_db": loudness_ratio_db,
        "confidence": confidence,
    }


def _feature_frame(summary: Mapping[str, dict[str, float | int]]) -> dict[str, float]:
    frame: dict[str, float] = {}
    for measure, item in summary.items():
        value = item["value"]
        if value is not None:
            frame[measure] = float(value)
            frame[f"{measure}_confidence"] = float(item["confidence"])
    return frame


def voicing_bucket(index: float) -> int:
    return 0 if index < 1 / 3 else 1 if index < 2 / 3 else 2


def voicing_for(pitch_class: int, bucket: int) -> tuple[int, ...]:
    """Return one, three, or six bounded 12-TET pitches for the accepted class."""
    root = 48 + pitch_class
    if root > 55:
        root -= 12
    if bucket == 0:
        return (root,)
    if bucket == 1:
        return (root, root + 7, root + 12)
    return (root - 12, root - 2, root, root + 1, root + 2, root + 12)


@dataclass(frozen=True)
class LedgerEvent:
    kind: str
    record: Mapping[str, object]


@dataclass(frozen=True)
class MesoState:
    score: ScoreState
    started_at: float
    last_now: float
    last_macro_seq: int | None
    last_macro: MacroInbox | None
    lot_seq: int
    seen_cue_ids: frozenset[str]
    live_bpm: float
    pitch_class: int | None
    pitch_signature: tuple[int, int] | None
    choir_pending: tuple[int, ...]
    held_notes: frozenset[tuple[int, int]]
    rotations: Mapping[str, ErosionState]
    phases: Mapping[str, float]
    step_due: Mapping[str, float]
    step_numbers: Mapping[str, int]
    due_offs: Mapping[tuple[int, int], float]
    last_density: float
    heartbeat_seq: int
    next_heartbeat_at: float
    next_score_at: float
    last_cc_values: Mapping[int, int]
    last_cc_sent_at: Mapping[int, float]
    cc_recent: Mapping[int, tuple[float, ...]]
    layer_flags: Mapping[str, bool]
    ledger_error: bool = False
    config_invalid: bool = False
    runaway: RunawayGuardState = field(default_factory=RunawayGuardState)
    last_summary_identity: tuple[float | None, float] | None = None
    drone_pitch_class: int | None = None
    drone_allowed_pitch_classes: tuple[int, ...] | None = None
    escaped_from_pitch_class: int | None = None
    self_echo_since: float | None = None
    self_echo_seconds: float = 0.0
    self_echo_confidence: float = 0.0
    self_echo_active: bool = False
    self_echo_escape_armed: bool = True
    cleaned_evidence_state: CleanedEvidenceState = EMPTY_CLEANED_STATE
    last_drone_shade_region: str | None = None


@dataclass(frozen=True)
class MesoResult:
    state: MesoState
    packets: tuple[bytes, ...]
    events: tuple[LedgerEvent, ...]
    status: tuple[str, ...]
    sampler_triggers: tuple["SamplerTrigger", ...] = ()
    sampler_suppressed: tuple[int, ...] = ()
    composition_features: CleanedCompositionFeatures | None = None
    composition_error: str | None = None
    macro_cue: MacroCue | None = None


@dataclass(frozen=True)
class SamplerTrigger:
    """A deterministic, readiness-checked logical-channel sampler trigger."""

    channel: int
    slot: str
    path: str
    generation: int
    start: float
    length: float
    transpose: float
    reverse: int
    gain: float


def initial_meso_state(now: float, config: MesoConfig) -> MesoState:
    now = _number(now, "invalid_clock")
    rotations = {
        layer: ErosionState(
            layer=layer,
            theta_target=resolve_rotation(ROTATION_DEFAULTS[layer]),
            level=0,
            changed_at=now,
        )
        for layer in ROTATION_LAYERS
    }
    return MesoState(
        score=initial_score_state(now),
        started_at=now,
        last_now=now,
        last_macro_seq=None,
        last_macro=None,
        lot_seq=0,
        seen_cue_ids=frozenset(),
        live_bpm=DEFAULT_LIVE_BPM,
        pitch_class=None,
        pitch_signature=None,
        choir_pending=(),
        held_notes=frozenset(),
        rotations=MappingProxyType(rotations),
        phases=MappingProxyType(dict(ROTATION_PHASES)),
        step_due=MappingProxyType(
            {name: now + 60.0 / DEFAULT_LIVE_BPM / STEPS_PER_BEAT[name] for name in GATED_LAYERS}
        ),
        step_numbers=MappingProxyType({name: -1 for name in GATED_LAYERS}),
        due_offs=MappingProxyType({}),
        last_density=0.5,
        heartbeat_seq=0,
        next_heartbeat_at=now,
        next_score_at=now,
        last_cc_values=MappingProxyType({}),
        last_cc_sent_at=MappingProxyType({}),
        cc_recent=MappingProxyType({}),
        layer_flags=MappingProxyType(dict(config.layers)),
    )


def restore_meso_state(
    payload: object,
    *,
    now_monotonic: float,
    now_unix: float,
    config: MesoConfig,
) -> tuple[MesoState, int, int]:
    """Restore durable score state, rebasing monotonic timestamps to this process."""
    if not isinstance(payload, Mapping) or payload.get("schema") != STATE_SCHEMA:
        raise MesoError("invalid_state_schema")
    if not isinstance(config, MesoConfig):
        raise MesoError("invalid_config")

    now = _number(now_monotonic, "invalid_clock")
    wall_now = _number(now_unix, "invalid_clock")
    updated_unix = _number(
        payload.get("updated_at_unix"), "missing_or_invalid_updated_at_unix"
    )
    if updated_unix < 0.0 or wall_now < updated_unix:
        raise MesoError("state_clock_mismatch")
    file_age = wall_now - updated_unix
    if file_age > config.max_state_age_seconds:
        raise MesoError("state_stale")

    saved_updated = _number(
        payload.get("updated_at_monotonic"), "invalid_state_timestamp"
    )
    saved_macro = _number(
        payload.get("last_macro_tick_monotonic"), "invalid_state_timestamp"
    )
    region_age = _number(payload.get("age_seconds"), "invalid_state_region_age")
    if (
        min(saved_updated, saved_macro, region_age) < 0.0
        or saved_macro > saved_updated
    ):
        raise MesoError("invalid_state_timestamp")

    macro_age = saved_updated - saved_macro + file_age
    region_elapsed = region_age + file_age
    if not math.isfinite(macro_age) or not math.isfinite(region_elapsed):
        raise MesoError("invalid_state_timestamp")
    # Keep the persisted monotonic epoch when the process clock has reset
    # (for example, after a reboot), while advancing it by the wall-clock age.
    # This also keeps newly written ledger timestamps comparable to old entries.
    effective_now = max(now, saved_updated + file_age, macro_age, region_elapsed, 0.0)

    region_name = payload.get("region")
    region_indexes = {
        region.identifier: index for index, region in enumerate(REGIONS)
    }
    if type(region_name) is not str or region_name not in region_indexes:
        raise MesoError("invalid_state_region")
    region_state = RegionState(region_indexes[region_name])

    flags = payload.get("flags")
    flag_names = {"frozen", "silenced", "ending", "macro_stale"}
    if (
        not isinstance(flags, Mapping)
        or not flag_names <= set(flags)
        or any(type(flags[name]) is not bool for name in flag_names)
    ):
        raise MesoError("invalid_state_flags")
    palettes = payload.get("active_palettes")
    if not isinstance(palettes, Mapping):
        raise MesoError("invalid_state_palettes")

    try:
        score = ScoreState(
            index=payload.get("index"),
            target=payload.get("target"),
            region_state=region_state,
            region_started_at=effective_now - region_elapsed,
            updated_at=effective_now,
            last_macro_tick_at=effective_now - macro_age,
            active_palettes=palettes,
            frozen=flags["frozen"],
            silenced=flags["silenced"],
            ending=flags["ending"],
            macro_stale=flags["macro_stale"],
            density_bias=payload.get("density_bias"),
            transition_glide_rate=payload.get("transition_glide_rate"),
        )
    except (TypeError, ValueError):
        raise MesoError("invalid_state_score") from None

    live_bpm = _bounded(
        payload.get("live_bpm"), 20.0, 999.0, "invalid_state_live_bpm"
    )
    last_macro_seq = payload.get("last_macro_seq")
    if last_macro_seq is not None and (
        type(last_macro_seq) is not int or not 0 <= last_macro_seq <= (1 << 31) - 1
    ):
        raise MesoError("invalid_state_macro_sequence")

    cue_ids = payload.get("seen_cue_ids")
    if (
        not isinstance(cue_ids, list)
        or len(cue_ids) > 4096
        or any(
            type(identifier) is not str
            or not identifier
            or len(identifier) > 128
            or any(
                ord(character) < 0x20 or ord(character) == 0x7F
                for character in identifier
            )
            for identifier in cue_ids
        )
        or len(set(cue_ids)) != len(cue_ids)
    ):
        raise MesoError("invalid_state_cue_ids")

    drone_pitch_class = payload.get("drone_pitch_class")
    if drone_pitch_class is not None and (
        type(drone_pitch_class) is not int or not 0 <= drone_pitch_class <= 11
    ):
        raise MesoError("invalid_state_drone_pitch_class")
    allowed_classes = payload.get("drone_allowed_pitch_classes")
    if allowed_classes is not None and (
        not isinstance(allowed_classes, list)
        or not 1 <= len(allowed_classes) <= 6
        or any(
            type(value) is not int or not 0 <= value <= 11
            for value in allowed_classes
        )
        or len(set(allowed_classes)) != len(allowed_classes)
    ):
        raise MesoError("invalid_state_drone_pitch_classes")

    rotations_value = payload.get("rotations")
    if not isinstance(rotations_value, Mapping) or set(rotations_value) != set(
        ROTATION_LAYERS
    ):
        raise MesoError("invalid_state_rotations")
    rotations: dict[str, ErosionState] = {}
    phases: dict[str, float] = {}
    registry = LayerRegistry()
    for layer in ROTATION_LAYERS:
        item = rotations_value[layer]
        if not isinstance(item, Mapping):
            raise MesoError("invalid_state_rotations")
        theta_spec = item.get("theta_target")
        if not isinstance(theta_spec, str) and (
            isinstance(theta_spec, bool) or not isinstance(theta_spec, (int, float))
        ):
            raise MesoError("invalid_state_rotations")
        try:
            theta_target = resolve_rotation(theta_spec)
        except (RotationError, TypeError, ValueError):
            raise MesoError("invalid_state_rotations") from None
        level = item.get("level")
        if type(level) is not int or not 0 <= level < len(levels(theta_target)):
            raise MesoError("invalid_state_rotations")
        theta = _number(item.get("theta"), "invalid_state_rotations")
        phase = _bounded(item.get("phase"), 0.0, 1.0, "invalid_state_rotations")
        if phase >= 1.0:
            raise MesoError("invalid_state_rotations")
        erosion = ErosionState(layer, theta_target, level, effective_now)
        if not math.isclose(
            theta, float(current_rotation(erosion)), abs_tol=1e-9
        ):
            raise MesoError("invalid_state_rotations")
        try:
            registry.assign(layer, current_rotation(erosion), phase)
        except RotationError:
            raise MesoError("invalid_state_rotations") from None
        rotations[layer] = erosion
        phases[layer] = phase

    speak_seq = payload.get("speak_seq")
    capture_seq = payload.get("capture_seq")
    for value in (speak_seq, capture_seq):
        if type(value) is not int or not 0 <= value <= (1 << 31) - 1:
            raise MesoError("invalid_state_cue_sequence")

    initial = initial_meso_state(effective_now, config)
    restored = replace(
        initial,
        score=score,
        last_macro_seq=last_macro_seq,
        seen_cue_ids=frozenset(cue_ids),
        live_bpm=live_bpm,
        held_notes=frozenset(),
        pitch_signature=None,
        choir_pending=(),
        due_offs=MappingProxyType({}),
        rotations=MappingProxyType(rotations),
        phases=MappingProxyType(phases),
        drone_pitch_class=drone_pitch_class,
        drone_allowed_pitch_classes=(
            None if allowed_classes is None else tuple(allowed_classes)
        ),
    )
    return restored, speak_seq, capture_seq


def _append_note_offs(
    held: set[tuple[int, int]], packets: list[bytes], channels: set[int] | None = None
) -> None:
    for channel, pitch in sorted(tuple(held)):
        if channels is None or channel in channels:
            packets.append(encode_note(channel, pitch, 0))
            held.remove((channel, pitch))


def _cc_emit(
    cc: int,
    value: int,
    now: float,
    packets: list[bytes],
    values: dict[int, int],
    sent_at: dict[int, float],
    recent: dict[int, tuple[float, ...]],
    enabled: bool,
) -> None:
    if not enabled or values.get(cc) == value:
        return
    if cc in sent_at and now - sent_at[cc] < CC_MIN_INTERVAL - 1e-9:
        return
    window = tuple(t for t in recent.get(cc, ()) if now - t < 1.0)
    if len(window) >= 10:
        return
    packets.append(encode_cc(cc, value))
    values[cc] = value
    sent_at[cc] = now
    recent[cc] = (*window, now)
