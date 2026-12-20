"""Pure deterministic meso conductor state transitions.

``parse_macro_inbox`` (re-exported here) validates the documented strict
``euterpe.macro-inbox/1`` contract; ``MesoCore.tick`` takes parsed inputs and
returns OSC packets/events plus a new immutable state. No clock, files,
randomness, Live/MCP or socket I/O is performed in this module.

In legacy mode, verified analysis tempo may enrich the score chance frame. An
explicit ``cleaned_evidence`` tick input selects residual-only composition
features while raw summary inputs remain dedicated to protection. The clock
always follows the macro inbox's Live ``live_bpm`` (or 72 BPM fallback).
"""

from __future__ import annotations

from collections.abc import Mapping
import math
from types import MappingProxyType
from dataclasses import replace

from euterpe.chance_ledger import Lot, cast_lot
from euterpe.dissolution_score import ScoreInputs, step as step_score
from euterpe.fragments import processing_depth
from euterpe.ortf_features import (
    CleanedCompositionFeatures,
    select_composition_features,
)
from euterpe.runaway_guard import (
    observation_from_summary,
    output_loudness_from_summary,
    step as step_runaway_guard,
)
from euterpe.rotations import (
    ErosionState,
    LayerRegistry,
    RotationError,
    current_rotation,
    erode,
    gate,
    levels,
    resolve_rotation,
    velocity,
)
from euterpe.score_osc import (
    SAMPLER_SLOT_IDS,
    ScoreOscError,
    encode_alloff,
    encode_cc,
    encode_heartbeat,
    encode_note,
    encode_sampler_load,
)
from euterpe.tempo_source import verified_tempo_from_summary
from euterpe.meso_protocol import (
    BASE_DENSITY,
    CC_MIN_INTERVAL,
    CHANNEL_FOR_LAYER,
    CONFIG_MAX_BYTES,
    DISSOLUTION_CONFIG_SCHEMA,
    GATED_LAYERS,
    HEARTBEAT_SECONDS,
    LAYER_FLAGS,
    MACRO_INBOX_SCHEMA,
    MACRO_INBOX_MAX_BYTES,
    REGION_CCS,
    SCORE_SECONDS,
    STEPS_PER_BEAT,
    TRIGGER_PITCH,
    LedgerEvent,
    MacroCue,
    MacroInbox,
    MesoConfig,
    MesoError,
    MesoResult,
    MesoState,
    SamplerTrigger,
    _append_note_offs,
    _cc_emit,
    _feature_frame,
    _number,
    _SCORE_CUES,
    _VALID_CUES,
    _summary_is_fresh,
    default_config,
    initial_meso_state,
    parse_dissolution_config,
    parse_macro_inbox,
    room_response_from_summary,
    voicing_bucket,
    voicing_for,
)

_CLEANED_EVIDENCE_UNCONFIGURED = object()
PITCH_CONFIDENCE_MIN = 0.3
# CC 112 is a region-entry shade: 0 is darkest and 127 is flat/open. Its
# guard-scaled value is sent once per region so Live's conductor moves persist.
DRONE_SHADE_CC = 112
DRONE_SHADE_BY_REGION = {
    "kleros": 30,
    "mnemosyne": 50,
    "auguries": 80,
    "fearful_symmetry": 127,
    "a_grain_of_sand": 15,
}
# Live-mapped guardrail ceilings: CC 9 is send B; CC 107 drives bounded effects;
# CC 111 is Spectral Resonator Mod Rate.
CC_CEILINGS = {9: 90, 107: 95, 111: 70}


def _summary_identity(summary: object) -> tuple[float | None, float] | None:
    """Identify a single published analysis window for guard de-duplication."""
    if not isinstance(summary, Mapping):
        return None
    try:
        observed = summary.get("observed_at_unix")
        observed_at = (
            None if observed is None else _number(observed, "invalid_summary")
        )
        expires_at = _number(summary.get("expires_at_unix"), "invalid_summary")
    except MesoError:
        return None
    return observed_at, expires_at


def _accepted_from_cleaned_features(
    features: CleanedCompositionFeatures,
) -> dict[str, dict[str, float | int | None]]:
    """Project fresh cleaned features into Meso's existing composition inputs."""
    activity_confidence = (
        features.activity_confidence if features.activity_observed else 0.0
    )
    return {
        "pitch_class": {
            "value": features.pitch_class,
            "confidence": features.pitch_confidence,
        },
        "loudness": {
            "value": features.loudness_db,
            "confidence": activity_confidence,
        },
        "brightness": {
            "value": features.brightness_hz,
            "confidence": activity_confidence,
        },
        "density": {
            "value": (
                features.density_per_second
                if features.activity_observed
                else 0.0
            ),
            "confidence": activity_confidence,
        },
    }


def _nearest_allowed_pitch_class(
    pitch_class: int,
    allowed: tuple[int, ...] | None,
) -> int:
    if not allowed or pitch_class in allowed:
        return pitch_class
    return min(
        allowed,
        key=lambda candidate: (
            min((candidate - pitch_class) % 12, (pitch_class - candidate) % 12),
            candidate,
        ),
    )


def _escape_pitch_class(
    pitch_class: int,
    allowed: tuple[int, ...] | None,
) -> int:
    """Choose the next allowed class clockwise, or shift one semitone if free."""
    alternatives = tuple(
        candidate for candidate in (allowed or ()) if candidate != pitch_class
    )
    if alternatives:
        return min(
            alternatives,
            key=lambda candidate: ((candidate - pitch_class) % 12, candidate),
        )
    return pitch_class if allowed else (pitch_class + 1) % 12


def _eligible_sampler_slots(
    sampler_slots: Mapping[str, Mapping[str, object]] | None,
    channel: int,
) -> list[tuple[str, Mapping[str, object]]]:
    """Keep only ready slots whose current path still matches the wire inventory."""
    if not isinstance(sampler_slots, Mapping):
        return []
    result = []
    for name in SAMPLER_SLOT_IDS:
        item = sampler_slots.get(name)
        if (
            not isinstance(item, Mapping)
            or item.get("ready") is not True
            or type(item.get("path")) is not str
            or type(item.get("generation")) is not int
            or item["generation"] < 0
            or item["generation"] > (1 << 31) - 1
        ):
            continue
        fragment_generation = item.get("fragment_generation", 0)
        if (
            type(fragment_generation) is not int
            or not 0 <= fragment_generation <= (1 << 31) - 1
        ):
            continue
        if (channel == 2) != name.startswith("choir-"):
            continue
        if channel == 2 and (
            type(item.get("reference_midi_pitch")) is not int
            or not 0 <= item["reference_midi_pitch"] <= 127
        ):
            continue
        try:
            encode_sampler_load(name, item["path"])
        except ScoreOscError:
            continue
        result.append((name, item))
    return result


def _sampler_trigger(
    *,
    channel: int,
    slot_name: str,
    slot: Mapping[str, object],
    index: float,
    x: float,
    step_number: int,
    lot_value: float,
    drone_pitch_class: int | None,
    pitch_class: int | None,
    allowed_pitch_classes: tuple[int, ...] | None,
) -> SamplerTrigger:
    """Derive bounded sampler parameters from the score, lot and rotation phase."""
    try:
        fragment_generation = slot.get("fragment_generation", 0)
        if type(fragment_generation) is not int or fragment_generation < 0:
            raise ValueError
        depth = (
            processing_depth(index, fragment_generation)
            if slot_name.startswith("fragment-")
            else index
        )
    except (OverflowError, TypeError, ValueError):
        depth = index

    choice = (lot_value + x) % 1.0
    if channel == 6:
        length = (0.03 + 0.05 * (1.0 - depth)) * (0.9 + 0.2 * choice)
        length = min(0.08, max(0.03, length))
    else:
        length = max(0.06, 0.3 * (1.0 - depth) ** 2) * (0.9 + 0.2 * choice)
        length = min(0.3, max(0.06, length))

    if channel == 4 and depth < 0.3:
        slices_per_file = max(1, int(1.0 / length))
        ordered_index = max(0, step_number) % slices_per_file
        start = min(1.0 - length, ordered_index * length)
    else:
        start = choice * (1.0 - length)
    # OSC encodes these as float32; leave a tiny margin so quantization cannot
    # push the final slice a few ULPs beyond the normalized file duration.
    start = max(0.0, min(start, 1.0 - length - 1e-6))

    root = drone_pitch_class if drone_pitch_class is not None else pitch_class
    if root is None:
        root = 0
    pitch_classes = allowed_pitch_classes or (root,)
    selected_class = pitch_classes[
        min(len(pitch_classes) - 1, int(choice * len(pitch_classes)))
    ]
    pitch_delta = ((selected_class - root + 6) % 12) - 6
    octave_spread = round((choice * 2.0 - 1.0) * 12.0 * depth)
    transpose = float(
        min(24, max(-24, round(pitch_delta * depth) + octave_spread))
    )
    if channel == 2:
        reference_midi_pitch = int(slot["reference_midi_pitch"])
        target_pitch_class = (
            drone_pitch_class if drone_pitch_class is not None else pitch_class
        )
        if type(target_pitch_class) is not int or not 0 <= target_pitch_class <= 11:
            raise ValueError("choir trigger requires an accepted drone pitch class")
        # Pick the matching pitch class in the octave nearest the rendered reference.
        transpose = float(
            (target_pitch_class - reference_midi_pitch % 12 + 6) % 12 - 6
        )
    reverse = int(depth >= 0.4 and choice < depth)
    gain = 0.6 * (1.0 - 0.25 * depth)
    if channel == 6:
        gain *= 0.85
    return SamplerTrigger(
        channel=channel,
        slot=slot_name,
        path=str(slot["path"]),
        generation=int(slot["generation"]),
        start=float(start),
        length=float(length),
        transpose=transpose,
        reverse=reverse,
        gain=min(0.6, max(0.0, gain)),
    )


class MesoCore:
    """Deterministic state transition engine; all I/O belongs to the runner."""

    def __init__(self, config: MesoConfig):
        self.config = config

    def initial_state(self, now: float) -> MesoState:
        return initial_meso_state(now, self.config)

    def tick(
        self,
        state: MesoState,
        now: float,
        summary: object,
        macro_inbox: MacroInbox | None,
        *,
        now_unix: float,
        config: MesoConfig | None = None,
        macro_invalid: bool = False,
        config_invalid: bool = False,
        ledger_error: bool = False,
        cue: str | None = None,
        sampler_slots: Mapping[str, Mapping[str, object]] | None = None,
        cleaned_evidence: object = _CLEANED_EVIDENCE_UNCONFIGURED,
    ) -> MesoResult:
        """Advance one tick; explicitly supplying cleaned evidence selects it.

        A supplied ``None`` or invalid/stale envelope fails closed for
        composition features. Omitting the argument retains legacy selection.
        """
        now = _number(now, "invalid_clock")
        now_unix = _number(now_unix, "invalid_clock")
        if now < state.last_now:
            raise MesoError("clock_moved_backwards")
        packets: list[bytes] = []
        events: list[LedgerEvent] = []
        active_config = self.config if config is None else config
        if not isinstance(active_config, MesoConfig):
            raise MesoError("invalid_config")
        enabled = active_config.layers
        raw_fresh, raw_accepted = _summary_is_fresh(summary, now_unix)
        raw_room_response = room_response_from_summary(
            summary,
            summary_fresh=raw_fresh,
        )
        if cleaned_evidence is _CLEANED_EVIDENCE_UNCONFIGURED:
            composition_selection = select_composition_features(
                summary,
                now_unix=now_unix,
                cleaned_state=state.cleaned_evidence_state,
            )
        else:
            composition_selection = select_composition_features(
                summary,
                now_unix=now_unix,
                cleaned_evidence=cleaned_evidence,
                cleaned_state=state.cleaned_evidence_state,
            )
        cleaned_mode = composition_selection.mode == "cleaned"
        composition_features = (
            composition_selection.features
            if isinstance(
                composition_selection.features,
                CleanedCompositionFeatures,
            )
            else None
        )
        if cleaned_mode:
            composition_fresh = composition_selection.available
            composition_accepted = (
                _accepted_from_cleaned_features(composition_features)
                if composition_features is not None
                else {}
            )
        else:
            composition_fresh = raw_fresh
            composition_accepted = raw_accepted
        runaway_state = state.runaway
        summary_identity = state.last_summary_identity
        output_loudness = (
            output_loudness_from_summary(summary) if raw_fresh else None
        )
        if not raw_fresh or output_loudness is None:
            runaway_state = step_runaway_guard(
                runaway_state,
                now,
                tap_available=False,
                unavailable_reason="guard-no-tap",
            )
            summary_identity = None
        else:
            candidate_identity = _summary_identity(summary)
            is_new_summary = candidate_identity != state.last_summary_identity
            observation = (
                observation_from_summary(summary, now, summary_fresh=True)
                if is_new_summary
                else None
            )
            if is_new_summary and observation is None:
                runaway_state = step_runaway_guard(
                    runaway_state,
                    now,
                    tap_available=False,
                    unavailable_reason="guard-no-mic",
                )
                summary_identity = None
            else:
                runaway_state = step_runaway_guard(
                    runaway_state,
                    now,
                    observation,
                    tap_available=True,
                )
                summary_identity = candidate_identity
        if state.runaway.alert != runaway_state.alert:
            events.append(
                LedgerEvent(
                    "status",
                    {
                        "t": now,
                        "status": "runaway-alert",
                        "active": runaway_state.alert,
                        "factor": runaway_state.factor,
                        "reason": runaway_state.reason,
                    },
                )
            )
        if cleaned_mode:
            if composition_fresh:
                measured_density = composition_accepted["density"]["value"]
                state_density = (
                    min(1.0, max(0.0, float(measured_density) / 20.0))
                    if measured_density is not None
                    else 0.0
                )
            else:
                state_density = 0.0
        elif raw_fresh:
            measured_density = raw_accepted["density"]["value"]
            if measured_density is not None:
                state_density = min(1.0, max(0.0, float(measured_density) / 20.0))
            else:
                state_density = state.last_density
        else:
            state_density = state.last_density

        last_macro = state.last_macro
        last_macro_seq = state.last_macro_seq
        last_macro_tick = False
        allowed_pitch_classes = state.drone_allowed_pitch_classes
        pitch_recast_received = False
        cue_name: str | None = None
        cue_received = False
        rotation_invalid = False
        macro_cue: MacroCue | None = None
        seen_cues = set(state.seen_cue_ids)
        invalid = macro_invalid
        if cue is not None and (type(cue) is not str or cue not in _VALID_CUES):
            raise MesoError("invalid_cue")
        operator_end = cue == "end"
        if macro_inbox is not None:
            if last_macro_seq is None or macro_inbox.seq > last_macro_seq:
                last_macro_seq = macro_inbox.seq
                if state.score.ending or operator_end:
                    events.append(
                        LedgerEvent(
                            "rejected",
                            {
                                "t": now,
                                "event": "macro",
                                "seq": macro_inbox.seq,
                                "reason": "state_ending",
                            },
                        )
                    )
                elif macro_inbox.cue is not None and macro_inbox.cue.name == "end":
                    events.append(
                        LedgerEvent(
                            "rejected",
                            {
                                "t": now,
                                "event": "macro",
                                "seq": macro_inbox.seq,
                                "reason": "operator_owned_end",
                            },
                        )
                    )
                else:
                    last_macro = macro_inbox
                    last_macro_tick = True
                    if macro_inbox.pitch_recast is not None:
                        allowed_pitch_classes = macro_inbox.pitch_recast
                        pitch_recast_received = True
                    if macro_inbox.cue is not None:
                        if macro_inbox.cue.name in {"next", "prev"}:
                            seen_cues.add(macro_inbox.cue.identifier)
                            events.append(
                                LedgerEvent(
                                    "rejected",
                                    {
                                        "t": now,
                                        "event": "cue",
                                        "cue": macro_inbox.cue.name,
                                        "id": macro_inbox.cue.identifier,
                                        "reason": "operator_cue_required",
                                    },
                                )
                            )
                        elif macro_inbox.cue.identifier not in seen_cues:
                            seen_cues.add(macro_inbox.cue.identifier)
                            cue_received = True
                            macro_cue = macro_inbox.cue
                            if macro_inbox.cue.name in _SCORE_CUES:
                                cue_name = macro_inbox.cue.name
                    for layer, spec in macro_inbox.rotations.items():
                        try:
                            theta = resolve_rotation(spec)
                            old = state.rotations[layer]
                        except (RotationError, KeyError, TypeError, ValueError):
                            rotation_invalid = True
                            continue
                        if not math.isclose(theta, old.theta_target, abs_tol=1e-12):
                            rotations = dict(state.rotations)
                            new_level = min(
                                max(old.level, 0),
                                len(levels(theta)) - 1,
                            )
                            changed_at = (
                                now if new_level != old.level else old.changed_at
                            )
                            rotations[layer] = ErosionState(
                                layer, theta, new_level, changed_at
                            )
                            state = replace(state, rotations=MappingProxyType(rotations))
            elif macro_inbox.seq < last_macro_seq:
                invalid = True
        if cue is not None:
            # A physical Mira press wins a same-loop race with a queued macro
            # cue. Record the displaced macro cue rather than silently losing it.
            if macro_cue is not None:
                events.append(
                    LedgerEvent(
                        "rejected",
                        {
                            "t": now,
                            "event": "cue",
                            "cue": macro_cue.name,
                            "id": macro_cue.identifier,
                            "reason": "superseded_by_mira_cue",
                        },
                    )
                )
                macro_cue = None
            cue_received = True
            cue_name = cue if cue in _SCORE_CUES else None
        live_bpm = last_macro.live_bpm if last_macro is not None else state.live_bpm

        # A score step is intentionally slower than the 50 ms conductor loop;
        # the stale-drift lot and the shared index therefore change at 1 Hz.
        should_score = (
            now >= state.next_score_at
            or last_macro_tick
            or cue_received
            or cue_name is not None
        )
        new_score = state.score
        lot_tick = state.lot_seq
        if should_score:
            input_palettes = None if last_macro is None else last_macro.palettes
            nudge = last_macro.considered_nudge if last_macro_tick and last_macro else 0.0
            frame = (
                _feature_frame(composition_accepted)
                if composition_fresh
                else None
            )
            if frame is not None and not cleaned_mode:
                verified_bpm = verified_tempo_from_summary(summary)
                if verified_bpm is not None:
                    frame["verified_tempo_bpm"] = verified_bpm
            lot_holder: list[Lot] = []

            def lot_source() -> float:
                nonlocal lot_tick
                lot = cast_lot(active_config.seed, lot_tick, frame)
                lot_tick += 1
                lot_holder.append(lot)
                return lot.value

            score_inputs = ScoreInputs(
                cue=cue_name,
                considered_nudge=nudge,
                active_palettes=input_palettes,
                macro_tick=last_macro_tick,
            )
            score_state = state.score
            new_score = step_score(score_state, now, score_inputs, lot_source=lot_source)
            if lot_holder:
                lot = lot_holder[-1]
                events.append(
                LedgerEvent(
                        "lot",
                        {"t": now, "lot": lot, "frame": frame},
                    )
                )
            if new_score.region != state.score.region:
                events.append(
                    LedgerEvent(
                        "region",
                        {"t": now, "from": state.score.region, "to": new_score.region},
                    )
                )
        next_score_at = now + SCORE_SECONDS if should_score else state.next_score_at

        rotations = dict(state.rotations)
        if not new_score.frozen:
            for layer, erosion in tuple(rotations.items()):
                rotations[layer] = erode(erosion, new_score.index, now)
        registry = LayerRegistry()
        for layer, erosion in rotations.items():
            registry.assign(layer, current_rotation(erosion), state.phases[layer])

        held = set(state.held_notes)
        due_offs = dict(state.due_offs)
        signature = state.pitch_signature
        if cleaned_mode:
            pitch_class = (
                composition_features.held_pitch_class
                if composition_features is not None
                and composition_features.activity
                else None
            )
        else:
            pitch_class = state.pitch_class
        drone_pitch_class = state.drone_pitch_class
        escaped_from_pitch_class = state.escaped_from_pitch_class
        choir_pending = list(state.choir_pending)
        newly_paused = cue_name in {"freeze", "silence"}
        flags_disabled = any(
            state.layer_flags.get(layer, True) and not enabled[layer] for layer in LAYER_FLAGS
        )
        if newly_paused or flags_disabled:
            _append_note_offs(held, packets)
            packets.append(encode_alloff())
            signature = None
            choir_pending.clear()
            due_offs.clear()

        paused = new_score.frozen or new_score.silenced
        if new_score.ending:
            choir_pending.clear()
        suppress_notes = paused or new_score.ending or newly_paused or flags_disabled
        for key, due in tuple(due_offs.items()):
            if now >= due:
                if key in held:
                    packets.append(encode_note(key[0], key[1], 0))
                    held.remove(key)
                due_offs.pop(key, None)
        raw_pitch_measure = raw_accepted.get("pitch_class", {})
        raw_pitch_confident = (
            raw_fresh
            and raw_pitch_measure.get("value") is not None
            and float(raw_pitch_measure.get("confidence", 0.0)) >= PITCH_CONFIDENCE_MIN
        )
        raw_accepted_pitch_class = (
            int(raw_pitch_measure["value"])
            if raw_pitch_confident
            else None
        )
        pitch_measure = composition_accepted.get("pitch_class", {})
        composition_pitch_confident = (
            composition_fresh
            and pitch_measure.get("value") is not None
            and float(pitch_measure.get("confidence", 0.0)) >= PITCH_CONFIDENCE_MIN
        )
        if cleaned_mode:
            accepted_pitch_class = (
                composition_features.held_pitch_class
                if composition_features is not None
                and composition_features.activity
                else None
            )
        else:
            accepted_pitch_class = (
                int(pitch_measure["value"])
                if composition_pitch_confident
                else state.pitch_class
            )
        if composition_pitch_confident:
            accepted_pitch_class = int(pitch_measure["value"])
        if (
            accepted_pitch_class is None
            and pitch_recast_received
            and allowed_pitch_classes
        ):
            # Unpitched room (noise): seed the drone from the conductor's recast.
            accepted_pitch_class = int(allowed_pitch_classes[0])
            pitch_class = accepted_pitch_class
        self_echo_active = False
        self_echo_since = None
        self_echo_seconds = 0.0
        self_echo_confidence = 0.0
        self_echo_escape_armed = state.self_echo_escape_armed
        locked_pitch_class = state.drone_pitch_class
        drone_is_sustained = any(
            channel == 1 for channel, _pitch in state.held_notes
        )
        if (
            raw_pitch_confident
            and enabled["drone"]
            and not suppress_notes
            and raw_accepted_pitch_class is not None
            and locked_pitch_class is not None
            and drone_is_sustained
            and raw_room_response is not None
            and raw_room_response["loudness_ratio_db"] <= -3.0
            and raw_accepted_pitch_class == locked_pitch_class
        ):
            self_echo_active = True
            self_echo_since = (
                state.self_echo_since
                if state.self_echo_active and state.self_echo_since is not None
                else now
            )
            self_echo_seconds = max(0.0, now - self_echo_since)
            self_echo_confidence = min(
                float(raw_pitch_measure.get("confidence", 0.0)),
                raw_room_response["confidence"],
            )
        else:
            self_echo_escape_armed = True

        lock_escaped = (
            self_echo_active
            and self_echo_escape_armed
            and self_echo_seconds > 20.0
            and locked_pitch_class is not None
        )
        if lock_escaped:
            escaped_from_pitch_class = locked_pitch_class
            drone_pitch_class = _escape_pitch_class(
                locked_pitch_class, allowed_pitch_classes
            )
            self_echo_escape_armed = False
            events.append(
                LedgerEvent(
                    "status",
                    {
                        "t": now,
                        "event": "lock-escape",
                        "pitch_class": locked_pitch_class,
                        "seconds": round(self_echo_seconds, 6),
                    },
                )
            )
        if pitch_recast_received:
            escaped_from_pitch_class = None
        if composition_pitch_confident:
            pitch_class = int(pitch_measure["value"])
        bucket = voicing_bucket(new_score.index)
        new_signature = (
            None if accepted_pitch_class is None else (accepted_pitch_class, bucket)
        )
        if accepted_pitch_class is not None and (
            composition_pitch_confident or pitch_recast_received
        ):
            regular_desired = voicing_for(accepted_pitch_class, bucket)
            drone_bucket = bucket
            if (
                escaped_from_pitch_class is not None
                and accepted_pitch_class == escaped_from_pitch_class
                and not pitch_recast_received
                and state.drone_pitch_class is not None
            ):
                drone_pitch_class = state.drone_pitch_class
                drone_bucket = 2
            else:
                if (
                    escaped_from_pitch_class is not None
                    and accepted_pitch_class != escaped_from_pitch_class
                ):
                    escaped_from_pitch_class = None
                drone_pitch_class = _nearest_allowed_pitch_class(
                    accepted_pitch_class, allowed_pitch_classes
                )
            if lock_escaped and locked_pitch_class is not None:
                drone_pitch_class = _escape_pitch_class(
                    locked_pitch_class, allowed_pitch_classes
                )
                drone_bucket = 2
            drone_desired = voicing_for(drone_pitch_class, drone_bucket)
            if not suppress_notes and signature != new_signature:
                _append_note_offs(held, packets, {1, 2, 3})
                for layer in ("drone", "resonator"):
                    if enabled[layer]:
                        channel = CHANNEL_FOR_LAYER[layer]
                        desired = drone_desired if layer == "drone" else regular_desired
                        for pitch in desired:
                            packets.append(encode_note(channel, pitch, 82 if layer == "drone" else 68))
                            held.add((channel, pitch))
                choir_pending = list(regular_desired) if enabled["choir"] else []
                if composition_pitch_confident:
                    signature = new_signature
            elif not suppress_notes and signature == new_signature:
                for layer in ("drone", "resonator"):
                    if enabled[layer]:
                        channel = CHANNEL_FOR_LAYER[layer]
                        desired = drone_desired if layer == "drone" else regular_desired
                        target = {(channel, pitch) for pitch in desired}
                        existing = {note for note in held if note[0] == channel}
                        _append_note_offs(held, packets, {channel} if existing != target else set())
                        if existing != target:
                            for pitch in desired:
                                packets.append(
                                    encode_note(channel, pitch, 82 if layer == "drone" else 68)
                                )
                                held.add((channel, pitch))
                if enabled["choir"]:
                    choir_held = {pitch for channel, pitch in held if channel == 2}
                    choir_pending = [
                        pitch for pitch in regular_desired if pitch not in choir_held
                    ]
                else:
                    _append_note_offs(held, packets, {2})
                    choir_pending = []
            elif suppress_notes:
                # Keep the accepted class and signature through silence/freeze;
                # a later cue clears the pause and causes a fresh re-voice.
                signature = None
        # Layer disable releases are fail-safe even if no fresh summary exists.
        for layer, channel in CHANNEL_FOR_LAYER.items():
            if layer in enabled and not enabled[layer]:
                _append_note_offs(held, packets, {channel})
        if not enabled["choir"]:
            choir_pending.clear()
        if not any(channel == 1 for channel, _pitch in held):
            drone_pitch_class = None

        # Advance live rotation clocks. Choir note entries are deliberately
        # staggered, one accepted note per successful choir rotation gate.
        step_due = dict(state.step_due)
        if not math.isclose(live_bpm, state.live_bpm, abs_tol=1e-9):
            step_due = {
                layer: now + 60.0 / live_bpm / STEPS_PER_BEAT[layer]
                for layer in GATED_LAYERS
            }
        step_numbers = dict(state.step_numbers)
        step_hits: dict[str, tuple[bool, float]] = {}
        for layer in GATED_LAYERS:
            duration = 60.0 / live_bpm / STEPS_PER_BEAT[layer]
            if now >= step_due[layer]:
                missed = max(1, math.floor((now - step_due[layer]) / duration) + 1)
                step_numbers[layer] += missed
                step_due[layer] += missed * duration
                rotation = current_rotation(rotations[layer])
                density = min(
                    1.0,
                    max(0.0, BASE_DENSITY[layer] * (1.0 + new_score.density_bias) * state_density),
                )
                hit, x = gate(rotation, state.phases[layer], density, step_numbers[layer])
                step_hits[layer] = (hit, x)
            else:
                step_hits[layer] = (False, 0.0)

        sampler_triggers: list[SamplerTrigger] = []
        sampler_suppressed: list[int] = []
        sampler_pitch_class = pitch_class
        sampler_drone_pitch_class = drone_pitch_class
        if cleaned_mode:
            sampler_pitch_class = (
                composition_features.held_pitch_class
                if composition_features is not None
                and composition_features.activity
                else None
            )
            if sampler_pitch_class is None:
                sampler_drone_pitch_class = None
            elif (
                escaped_from_pitch_class == sampler_pitch_class
                and state.drone_pitch_class is not None
            ):
                sampler_drone_pitch_class = state.drone_pitch_class
            else:
                sampler_drone_pitch_class = _nearest_allowed_pitch_class(
                    sampler_pitch_class,
                    allowed_pitch_classes,
                )

        def sampler_trigger_for(layer: str, channel: int, x: float) -> None:
            candidates = _eligible_sampler_slots(sampler_slots, channel)
            if not candidates:
                sampler_suppressed.append(channel)
                return
            if channel == 6 or (channel == 4 and new_score.index < 0.3):
                candidates.sort(
                    key=lambda pair: (
                        0 if pair[0].startswith("fragment-") else 1,
                        pair[0],
                    )
                )
            else:
                candidates.sort(
                    key=lambda pair: (
                        0 if pair[0].startswith("blake-") else 1,
                        pair[0],
                    )
                )
            non_busy = [
                candidate
                for candidate in candidates
                if candidate[1].get("busy") is not True
            ]
            if non_busy:
                candidates = non_busy
            step_number = max(0, step_numbers[layer])
            lot_offsets = {"choir": 1, "slices": 17, "grain": 37}
            lot_tick = state.lot_seq + step_number + lot_offsets[layer]
            lot_value = cast_lot(self.config.seed, lot_tick, None).value
            choice = (lot_value + x) % 1.0
            if channel == 4 and new_score.index < 0.3:
                selected_index = step_number % len(candidates)
            else:
                selected_index = min(
                    len(candidates) - 1, int(choice * len(candidates))
                )
            slot_name, slot = candidates[selected_index]
            sampler_triggers.append(
                _sampler_trigger(
                    channel=channel,
                    slot_name=slot_name,
                    slot=slot,
                    index=new_score.index,
                    x=x,
                    step_number=step_numbers[layer],
                    lot_value=lot_value,
                    drone_pitch_class=sampler_drone_pitch_class,
                    pitch_class=sampler_pitch_class,
                    allowed_pitch_classes=allowed_pitch_classes,
                )
            )

        if (
            not suppress_notes
            and composition_fresh
            and (composition_pitch_confident or drone_pitch_class is not None)
            and enabled["choir"]
        ):
            hit, x = step_hits["choir"]
            if hit and choir_pending:
                pitch = choir_pending.pop(0)
                packets.append(encode_note(2, pitch, velocity(x)))
                held.add((2, pitch))
                sampler_trigger_for("choir", 2, x)

        # Channels 4 and 6 are logical Max sampler roles, not IAC MIDI.
        # Channel 5 remains a Live side-chain gate pulse with a paired note-off.
        for layer in ("slices", "gate", "grain"):
            if not enabled[layer] or suppress_notes:
                continue
            hit, x = step_hits[layer]
            if hit:
                if layer == "slices":
                    sampler_trigger_for(layer, 4, x)
                    continue
                if layer == "grain":
                    sampler_trigger_for(layer, 6, x)
                    continue
                channel = CHANNEL_FOR_LAYER[layer]
                pitch = TRIGGER_PITCH[layer]
                key = (channel, pitch)
                if key in held:
                    packets.append(encode_note(channel, pitch, 0))
                    held.remove(key)
                packets.append(encode_note(channel, pitch, velocity(x)))
                held.add(key)
                gate_length = min(0.08, 0.4 * 60.0 / live_bpm / STEPS_PER_BEAT[layer])
                # The paired off is emitted on a later core tick, before any
                # subsequent trigger on this channel.
                due_offs[key] = now + gate_length

        # Index and send levels only emit on change. CC 110 is an explicit
        # two-message pulse for each deterministic lot.
        cc_values = dict(state.last_cc_values)
        cc_sent = dict(state.last_cc_sent_at)
        cc_recent = dict(state.cc_recent)
        cc_enabled = enabled["ccs"]
        last_drone_shade_region = state.last_drone_shade_region
        _cc_emit(
            107,
            min(CC_CEILINGS[107], round(new_score.index * 127)),
            now,
            packets,
            cc_values,
            cc_sent,
            cc_recent,
            cc_enabled,
        )
        if not cleaned_mode and raw_room_response is not None:
            _cc_emit(
                108,
                round(raw_room_response["damping"] * 127),
                now,
                packets,
                cc_values,
                cc_sent,
                cc_recent,
                cc_enabled,
            )
        _cc_emit(
            109,
            127 if self_echo_active else 0,
            now,
            packets,
            cc_values,
            cc_sent,
            cc_recent,
            cc_enabled,
        )
        index = new_score.index
        sends = (
            round((1.0 - index) * 127),
            round(4.0 * index * (1.0 - index) * 127),
            round(index * 127),
            round(index * index * 127),
        )
        for cc, value in zip((8, 9, 10, 11), sends):
            scaled_value = min(
                127, max(0, round(value * runaway_state.factor))
            )
            ceiling = CC_CEILINGS.get(cc)
            if ceiling is not None:
                scaled_value = min(scaled_value, ceiling)
            _cc_emit(
                cc,
                scaled_value,
                now,
                packets,
                cc_values,
                cc_sent,
                cc_recent,
                cc_enabled,
            )
        region_cc = REGION_CCS[new_score.region]
        if state.score.region != new_score.region or 15 not in cc_values:
            for region, cc in REGION_CCS.items():
                _cc_emit(
                    cc,
                    127 if cc == region_cc else 0,
                    now,
                    packets,
                    cc_values,
                    cc_sent,
                    cc_recent,
                    cc_enabled,
                )
        if new_score.region != last_drone_shade_region:
            shade_value = round(
                DRONE_SHADE_BY_REGION[new_score.region] * runaway_state.factor
            )
            _cc_emit(
                DRONE_SHADE_CC,
                shade_value,
                now,
                packets,
                cc_values,
                cc_sent,
                cc_recent,
                cc_enabled,
            )
            # If CC output is disabled, or the per-CC rate limit deferred this
            # value, leave the region pending and retry on the next tick.
            if cc_enabled and cc_values.get(DRONE_SHADE_CC) == shade_value:
                last_drone_shade_region = new_score.region
        slices_rotation = current_rotation(rotations["slices"])
        slices_theta = float(slices_rotation)
        phase_ramp = (
            (now - state.started_at) * live_bpm / 60.0 * slices_theta + state.phases["slices"]
        ) % 1.0
        _cc_emit(
            111,
            min(CC_CEILINGS[111], round(phase_ramp * 127)),
            now,
            packets,
            cc_values,
            cc_sent,
            cc_recent,
            cc_enabled,
        )
        if cc_enabled and any(event.kind == "lot" for event in events):
            # At most one stale-score lot is cast per one-second score step.
            window = tuple(
                t for t in cc_recent.get(110, ()) if now - t < 1.0
            )
            if len(window) <= 8:
                packets.append(encode_cc(110, 127))
                packets.append(encode_cc(110, 0))
                cc_values[110] = 0
                cc_sent[110] = now
                cc_recent[110] = (*window, now, now)

        heartbeat_seq = state.heartbeat_seq
        next_heartbeat_at = state.next_heartbeat_at
        if now >= next_heartbeat_at:
            heartbeat_seq += 1
            packets.append(encode_heartbeat(heartbeat_seq))
            missed = max(1, math.floor((now - next_heartbeat_at) / HEARTBEAT_SECONDS) + 1)
            next_heartbeat_at += missed * HEARTBEAT_SECONDS

        statuses: list[str] = []
        if new_score.macro_stale:
            statuses.append("macro-stale")
        if not raw_fresh:
            statuses.append("summary-stale")
        if runaway_state.reason == "guard-no-tap":
            statuses.append("guard-no-tap")
        elif runaway_state.reason == "guard-no-mic":
            statuses.append("guard-no-mic")
        if runaway_state.alert:
            statuses.append("runaway-alert")
        if invalid:
            statuses.append("macro-invalid")
        if rotation_invalid:
            statuses.append("rotation-invalid")
        if ledger_error:
            statuses.append("ledger-error")
        if config_invalid:
            statuses.append("config-invalid")
        if new_score.frozen:
            statuses.append("frozen")
        if new_score.silenced:
            statuses.append("silenced")
        if new_score.ending:
            statuses.append("ending")
        if self_echo_active:
            statuses.append("self-echo")
        if lock_escaped:
            statuses.append("lock-escape")
        next_state = MesoState(
            score=new_score,
            started_at=state.started_at,
            last_now=now,
            last_macro_seq=last_macro_seq,
            last_macro=last_macro,
            lot_seq=lot_tick,
            seen_cue_ids=frozenset(seen_cues),
            live_bpm=live_bpm,
            pitch_class=pitch_class,
            pitch_signature=signature,
            choir_pending=tuple(choir_pending),
            held_notes=frozenset(held),
            rotations=MappingProxyType(rotations),
            phases=state.phases,
            step_due=MappingProxyType(step_due),
            step_numbers=MappingProxyType(step_numbers),
            due_offs=MappingProxyType(due_offs),
            last_density=state_density,
            heartbeat_seq=heartbeat_seq,
            next_heartbeat_at=next_heartbeat_at,
            next_score_at=next_score_at,
            last_cc_values=MappingProxyType(cc_values),
            last_cc_sent_at=MappingProxyType(cc_sent),
            cc_recent=MappingProxyType(cc_recent),
            layer_flags=MappingProxyType(dict(enabled)),
            ledger_error=ledger_error,
            config_invalid=config_invalid,
            runaway=runaway_state,
            last_summary_identity=summary_identity,
            drone_pitch_class=drone_pitch_class,
            drone_allowed_pitch_classes=allowed_pitch_classes,
            escaped_from_pitch_class=escaped_from_pitch_class,
            self_echo_since=self_echo_since,
            self_echo_seconds=self_echo_seconds,
            self_echo_confidence=self_echo_confidence,
            self_echo_active=self_echo_active,
            self_echo_escape_armed=self_echo_escape_armed,
            cleaned_evidence_state=composition_selection.cleaned_state,
            last_drone_shade_region=last_drone_shade_region,
        )
        return MesoResult(
            next_state,
            tuple(packets),
            tuple(events),
            tuple(statuses),
            tuple(sampler_triggers),
            tuple(sampler_suppressed),
            composition_features,
            composition_selection.error if cleaned_mode else None,
            macro_cue,
        )

    def shutdown(self, state: MesoState) -> MesoResult:
        """Return explicit note-offs followed by OSC alloff for normal exit."""
        packets: list[bytes] = []
        held = set(state.held_notes)
        _append_note_offs(held, packets)
        packets.append(encode_alloff())
        stopped = replace(
            state,
            held_notes=frozenset(),
            pitch_signature=None,
            choir_pending=(),
            due_offs=MappingProxyType({}),
            self_echo_since=None,
            self_echo_seconds=0.0,
            self_echo_confidence=0.0,
            self_echo_active=False,
            self_echo_escape_armed=True,
        )
        return MesoResult(stopped, tuple(packets), (), ())


__all__ = [
    "DISSOLUTION_CONFIG_SCHEMA",
    "MACRO_INBOX_SCHEMA",
    "MesoConfig",
    "MesoCore",
    "MesoError",
    "MesoResult",
    "MesoState",
    "MacroCue",
    "MacroInbox",
    "DRONE_SHADE_CC",
    "DRONE_SHADE_BY_REGION",
    "default_config",
    "initial_meso_state",
    "parse_dissolution_config",
    "parse_macro_inbox",
    "voicing_bucket",
    "voicing_for",
]
