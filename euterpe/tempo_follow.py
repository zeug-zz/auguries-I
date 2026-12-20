"""Bounded, operator-owned tempo following for Live."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import math

from euterpe.tempo_source import TempoSourceConfig, verified_tempo_from_summary


MAX_STEP_RATIO = 0.02
DEADBAND_BPM = 0.5
DEFAULT_RANGE = (40.0, 200.0)


class TempoFollowError(ValueError):
    """Invalid tempo-follow input with a stable error code."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class TempoDecision:
    action: str
    source: str
    target: float | None
    live_bpm: float
    new_bpm: float | None


def tempo_target(
    config: TempoSourceConfig, summary: Mapping | None
) -> float | None:
    """Resolve the target exclusively from operator config and verified data."""
    if not isinstance(config, TempoSourceConfig):
        raise TempoFollowError("invalid_tempo_source_config")
    if config.mode == "manual":
        return config.manual_bpm
    return verified_tempo_from_summary(summary)


def _valid_number(value: object) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(value)
    )


def decide(
    config: TempoSourceConfig,
    summary: Mapping | None,
    live_bpm: float,
    *,
    capture_active: bool,
    bpm_range: tuple[float, float] = DEFAULT_RANGE,
) -> TempoDecision:
    if not _valid_number(live_bpm) or not 20.0 <= live_bpm <= 999.0:
        raise TempoFollowError("invalid_live_tempo")
    if (
        not isinstance(bpm_range, tuple)
        or len(bpm_range) != 2
        or any(not _valid_number(value) for value in bpm_range)
        or not 20.0 <= bpm_range[0] < bpm_range[1] <= 999.0
    ):
        raise TempoFollowError("invalid_bpm_range")

    live = float(live_bpm)
    target = tempo_target(config, summary)
    if capture_active:
        return TempoDecision("frozen", config.mode, target, live, None)
    if target is None:
        return TempoDecision("no-target", config.mode, None, live, None)

    target = min(float(bpm_range[1]), max(float(bpm_range[0]), target))
    delta = target - live
    if abs(delta) < DEADBAND_BPM:
        return TempoDecision("deadband", config.mode, target, live, None)

    max_step = live * MAX_STEP_RATIO
    if abs(delta) <= max_step:
        new_bpm = target
    elif delta > 0:
        new_bpm = math.floor((live + max_step) * 1000) / 1000
    else:
        new_bpm = math.ceil((live - max_step) * 1000) / 1000
    new_bpm = min(float(bpm_range[1]), max(float(bpm_range[0]), new_bpm))
    return TempoDecision("step", config.mode, target, live, new_bpm)


def ledger_record(decision: TempoDecision, now: float) -> dict:
    return {
        "t": now,
        "source": decision.source,
        "target": decision.target,
        "previous": decision.live_bpm,
        "new": decision.new_bpm,
        "action": decision.action,
    }


__all__ = [
    "DEFAULT_RANGE",
    "DEADBAND_BPM",
    "MAX_STEP_RATIO",
    "TempoDecision",
    "TempoFollowError",
    "decide",
    "ledger_record",
    "tempo_target",
]
