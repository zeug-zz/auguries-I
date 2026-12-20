"""Pure runaway protection for correlated microphone/output loudness.

The meso layer supplies one observation for each new, fresh analysis summary.
Microphone loudness is ``summary["accepted"]["loudness"]["value"]`` when the
summary itself is fresh. Output loudness is read from
``summary["output"]["loudness_db"]`` only when
``summary["output"]["fresh"] is True``; a missing, stale, or invalid output tap
leaves the guard inactive.

This module uses only the standard library and immutable state transitions. It
does not send MIDI or interact with Live.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
import math


MIN_FACTOR = 0.5
RAMP_SECONDS = 1.0
QUIET_SECONDS = 5.0
RECOVERY_PER_SECOND = 0.1
MIN_RISE_DB = 3.0
MIN_CORRELATION = 0.8
HISTORY_LIMIT = 6


def _finite_number(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if math.isfinite(result) else None


@dataclass(frozen=True)
class RunawayObservation:
    """One paired loudness reading from a single fresh analysis window."""

    mic_loudness_db: float
    out_loudness_db: float
    t: float

    def __post_init__(self) -> None:
        for name in ("mic_loudness_db", "out_loudness_db", "t"):
            value = _finite_number(getattr(self, name))
            if value is None:
                raise ValueError("invalid_runaway_observation")
            object.__setattr__(self, name, value)


@dataclass(frozen=True)
class RunawayGuardState:
    """Immutable detector history, attenuation ramp and alert lifecycle."""

    history: tuple[RunawayObservation, ...] = ()
    factor: float = 1.0
    alert: bool = False
    reason: str = "guard-no-tap"
    phase: str = "idle"
    down_started_at: float | None = None
    down_start_factor: float = 1.0
    quiet_since: float | None = None
    recovery_started_at: float | None = None
    recovery_start_factor: float = MIN_FACTOR
    last_updated_at: float | None = None


def output_loudness_from_summary(summary: object) -> float | None:
    """Return the fresh output tap loudness, or ``None`` when it is unavailable."""
    if not isinstance(summary, Mapping):
        return None
    output = summary.get("output")
    if not isinstance(output, Mapping) or output.get("fresh") is not True:
        return None
    return _finite_number(output.get("loudness_db"))


def observation_from_summary(
    summary: object, t: float, *, summary_fresh: bool
) -> RunawayObservation | None:
    """Build one paired observation from a fresh summary and its output tap."""
    if summary_fresh is not True or not isinstance(summary, Mapping):
        return None
    accepted = summary.get("accepted")
    if not isinstance(accepted, Mapping):
        return None
    loudness = accepted.get("loudness")
    if not isinstance(loudness, Mapping):
        return None
    mic_loudness = _finite_number(loudness.get("value"))
    out_loudness = output_loudness_from_summary(summary)
    timestamp = _finite_number(t)
    if mic_loudness is None or out_loudness is None or timestamp is None:
        return None
    return RunawayObservation(mic_loudness, out_loudness, timestamp)


def _pearson(history: tuple[RunawayObservation, ...]) -> float | None:
    if len(history) < 3:
        return None
    mic = tuple(item.mic_loudness_db for item in history)
    output = tuple(item.out_loudness_db for item in history)
    mic_mean = sum(mic) / len(mic)
    output_mean = sum(output) / len(output)
    mic_delta = tuple(value - mic_mean for value in mic)
    output_delta = tuple(value - output_mean for value in output)
    numerator = sum(left * right for left, right in zip(mic_delta, output_delta))
    denominator = math.sqrt(
        sum(value * value for value in mic_delta)
        * sum(value * value for value in output_delta)
    )
    if denominator == 0.0:
        return None
    return numerator / denominator


def is_runaway_condition(
    history: tuple[RunawayObservation, ...],
) -> bool:
    """Check the latest three rises and correlation over up to six windows."""
    recent = history[-HISTORY_LIMIT:]
    if len(recent) < 3:
        return False
    last_three = recent[-3:]
    mic = tuple(item.mic_loudness_db for item in last_three)
    output = tuple(item.out_loudness_db for item in last_three)
    if not (
        mic[0] < mic[1] < mic[2]
        and output[0] < output[1] < output[2]
        and mic[2] - mic[0] >= MIN_RISE_DB
        and output[2] - output[0] >= MIN_RISE_DB
    ):
        return False
    correlation = _pearson(recent)
    return correlation is not None and correlation >= MIN_CORRELATION


def _factor_at(state: RunawayGuardState, now: float) -> float:
    if state.phase == "ramping-down":
        if state.down_started_at is None:
            return state.factor
        progress = min(1.0, max(0.0, (now - state.down_started_at) / RAMP_SECONDS))
        return max(
            MIN_FACTOR,
            state.down_start_factor
            - (state.down_start_factor - MIN_FACTOR) * progress,
        )
    if state.phase == "recovering":
        if state.recovery_started_at is None:
            return state.factor
        elapsed = max(0.0, now - state.recovery_started_at)
        return min(
            1.0,
            state.recovery_start_factor + RECOVERY_PER_SECOND * elapsed,
        )
    return state.factor


def step(
    state: RunawayGuardState,
    now: float,
    observation: RunawayObservation | None = None,
    *,
    tap_available: bool,
    unavailable_reason: str = "guard-no-tap",
) -> RunawayGuardState:
    """Advance the guard; pass an observation only for a new summary window."""
    timestamp = _finite_number(now)
    if timestamp is None:
        raise ValueError("invalid_runaway_clock")
    if state.last_updated_at is not None and timestamp < state.last_updated_at:
        raise ValueError("runaway_clock_moved_backwards")
    if type(tap_available) is not bool:
        raise ValueError("invalid_tap_availability")
    if observation is not None and not isinstance(observation, RunawayObservation):
        raise ValueError("invalid_runaway_observation")

    if not tap_available:
        factor = state.factor
        phase = state.phase
        if phase == "ramping-down":
            factor = _factor_at(state, timestamp)
            if (
                state.down_started_at is not None
                and timestamp >= state.down_started_at + RAMP_SECONDS
            ):
                phase = "hold"
        elif phase == "recovering":
            # Without a fresh tap there is no evidence of a quiet loop. Pause
            # recovery at the last known attenuation instead of restoring sends.
            phase = "hold"
        return replace(
            state,
            history=(),
            factor=factor,
            reason=unavailable_reason,
            phase=phase,
            quiet_since=None,
            recovery_started_at=None,
            recovery_start_factor=factor,
            last_updated_at=timestamp,
        )

    history = state.history
    condition = False
    if observation is not None:
        history = (*history, observation)[-HISTORY_LIMIT:]
        condition = is_runaway_condition(history)

    factor = _factor_at(state, timestamp)
    phase = state.phase
    alert = state.alert
    down_started_at = state.down_started_at
    down_start_factor = state.down_start_factor
    quiet_since = state.quiet_since
    recovery_started_at = state.recovery_started_at
    recovery_start_factor = state.recovery_start_factor

    if phase == "ramping-down" and down_started_at is not None:
        if timestamp >= down_started_at + RAMP_SECONDS:
            phase = "hold"

    if condition:
        if (
            not alert
            or phase == "recovering"
            or (phase == "hold" and factor > MIN_FACTOR + 1e-12)
        ):
            phase = "ramping-down"
            down_started_at = timestamp
            down_start_factor = factor
            recovery_started_at = None
        alert = True
        quiet_since = None
    elif observation is not None and alert and phase != "recovering":
        if quiet_since is None:
            quiet_since = timestamp

    if phase == "ramping-down":
        if down_started_at is None:
            down_started_at = timestamp
            down_start_factor = factor
        progress = min(1.0, max(0.0, (timestamp - down_started_at) / RAMP_SECONDS))
        factor = max(
            MIN_FACTOR,
            down_start_factor - (down_start_factor - MIN_FACTOR) * progress,
        )
        if progress >= 1.0:
            factor = MIN_FACTOR
            phase = "hold"
    elif phase == "hold":
        # Hold the last attenuation (normally 0.5; it may be higher if an
        # unavailable tap paused a recovery).
        factor = state.factor if state.phase == "hold" else factor

    if (
        alert
        and phase != "ramping-down"
        and phase != "recovering"
        and quiet_since is not None
        and timestamp >= quiet_since + QUIET_SECONDS
    ):
        recovery_started_at = quiet_since + QUIET_SECONDS
        recovery_start_factor = factor
        phase = "recovering"

    if phase == "recovering":
        if recovery_started_at is None:
            recovery_started_at = timestamp
            recovery_start_factor = factor
        factor = min(
            1.0,
            recovery_start_factor
            + RECOVERY_PER_SECOND * max(0.0, timestamp - recovery_started_at),
        )
        if factor >= 1.0:
            factor = 1.0
            phase = "idle"
            alert = False
            quiet_since = None
            down_started_at = None
            down_start_factor = 1.0
            recovery_started_at = None
            recovery_start_factor = MIN_FACTOR
    elif not alert:
        factor = 1.0
        phase = "idle"
        quiet_since = None
        down_started_at = None
        down_start_factor = 1.0
        recovery_started_at = None
        recovery_start_factor = MIN_FACTOR

    reason = "correlated-rise" if alert else "clear"
    return RunawayGuardState(
        history=history,
        factor=min(1.0, max(MIN_FACTOR, factor)),
        alert=alert,
        reason=reason,
        phase=phase,
        down_started_at=down_started_at,
        down_start_factor=down_start_factor,
        quiet_since=quiet_since,
        recovery_started_at=recovery_started_at,
        recovery_start_factor=recovery_start_factor,
        last_updated_at=timestamp,
    )


__all__ = [
    "MIN_FACTOR",
    "RunawayGuardState",
    "RunawayObservation",
    "is_runaway_condition",
    "observation_from_summary",
    "output_loudness_from_summary",
    "step",
]
