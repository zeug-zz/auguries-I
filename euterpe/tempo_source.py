"""Operator-owned tempo-source configuration and deterministic resolution.

The mapper remains responsible for its strict confidence/stability gate. This
module selects manual, accepted-measured, or manually-banded raw tempo without
consulting summaries or model output. In band mode, estimates need confidence
at or above the separate operator threshold (default 0.25), be inside the
operator's band, and agree with the preceding eligible evaluation within 3%.
Each accepted update then moves at most 2% of the current verified tempo.

In-band noise below the confidence threshold never updates verified tempo.
For example, an 8-beat DP4 loop of 3668 ms corresponds to
``8 * 60000 / 3668 ~= 130.9`` BPM.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import json
import math
from typing import Any


OPERATOR_CONFIG_SCHEMA = "euterpe.operator/1"
MAX_OPERATOR_CONFIG_BYTES = 4 * 1024
TEMPO_SOURCE_MODES = frozenset(
    {"manual", "measured", "measured-within-band"}
)
_CONFIG_KEYS = frozenset(
    {
        "schema",
        "tempo_source",
        "manual_bpm",
        "band_percent",
        "band_confidence",
    }
)


def verified_tempo_from_summary(summary: object) -> float | None:
    """Return only the resolved tempo recorded by a feature summary.

    Raw measurements are intentionally not a fallback: callers that need to
    steer, suggest a macro step, or plan a capture must all share the same
    operator-verified value.
    """
    if not isinstance(summary, Mapping):
        return None
    tempo_source = summary.get("tempo_source")
    if not isinstance(tempo_source, Mapping):
        return None
    value = tempo_source.get("verified_bpm")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        verified = float(value)
    except (OverflowError, TypeError, ValueError):
        return None
    if not math.isfinite(verified) or not 20.0 <= verified <= 999.0:
        return None
    return verified


class TempoSourceConfigError(ValueError):
    """A stable, content-free operator tempo configuration error."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _number(
    value: object,
    *,
    minimum: float,
    maximum: float,
    inclusive_minimum: bool = True,
) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TempoSourceConfigError("invalid_tempo_source_config")
    try:
        result = float(value)
    except (OverflowError, TypeError, ValueError):
        raise TempoSourceConfigError("invalid_tempo_source_config") from None
    if (
        not math.isfinite(result)
        or (result < minimum if inclusive_minimum else result <= minimum)
        or result > maximum
    ):
        raise TempoSourceConfigError("invalid_tempo_source_config")
    return result


@dataclass(frozen=True)
class TempoSourceConfig:
    """Validated effective operator settings; an unset mode is auto-resolved."""

    tempo_source: str | None = None
    manual_bpm: float | None = None
    band_percent: float | None = None
    band_confidence: float = 0.25

    def __post_init__(self) -> None:
        if (
            self.tempo_source is not None
            and (
                type(self.tempo_source) is not str
                or self.tempo_source not in TEMPO_SOURCE_MODES
            )
        ):
            raise TempoSourceConfigError("invalid_tempo_source_config")
        if self.manual_bpm is not None:
            object.__setattr__(
                self,
                "manual_bpm",
                _number(self.manual_bpm, minimum=20.0, maximum=999.0),
            )
        if self.band_percent is not None:
            object.__setattr__(
                self,
                "band_percent",
                _number(
                    self.band_percent,
                    minimum=0.0,
                    maximum=20.0,
                    inclusive_minimum=False,
                ),
            )
        object.__setattr__(
            self,
            "band_confidence",
            _number(self.band_confidence, minimum=0.0, maximum=1.0),
        )

        if self.mode == "manual" and self.manual_bpm is None:
            raise TempoSourceConfigError("manual_tempo_requires_bpm")
        if self.mode == "measured-within-band" and (
            self.manual_bpm is None or self.band_percent is None
        ):
            raise TempoSourceConfigError("band_tempo_requires_bpm_and_band")

    @property
    def mode(self) -> str:
        """Resolve the unset source to manual-with-BPM or measured."""
        if self.tempo_source is not None:
            return self.tempo_source
        return "manual" if self.manual_bpm is not None else "measured"


@dataclass(frozen=True)
class TempoSourceOverrides:
    """CLI values that override corresponding operator-file fields."""

    tempo_source: str | None = None
    manual_bpm: float | None = None
    band_percent: float | None = None
    band_confidence: float | None = None

    def __post_init__(self) -> None:
        if (
            self.tempo_source is not None
            and (
                type(self.tempo_source) is not str
                or self.tempo_source not in TEMPO_SOURCE_MODES
            )
        ):
            raise TempoSourceConfigError("invalid_tempo_source_config")
        if self.manual_bpm is not None:
            object.__setattr__(
                self,
                "manual_bpm",
                _number(self.manual_bpm, minimum=20.0, maximum=999.0),
            )
        if self.band_percent is not None:
            object.__setattr__(
                self,
                "band_percent",
                _number(
                    self.band_percent,
                    minimum=0.0,
                    maximum=20.0,
                    inclusive_minimum=False,
                ),
            )
        if self.band_confidence is not None:
            object.__setattr__(
                self,
                "band_confidence",
                _number(self.band_confidence, minimum=0.0, maximum=1.0),
            )

    def apply(self, config: TempoSourceConfig) -> TempoSourceConfig:
        """Return ``config`` with every explicitly supplied CLI field applied."""
        if not isinstance(config, TempoSourceConfig):
            raise TempoSourceConfigError("invalid_tempo_source_config")
        try:
            return TempoSourceConfig(
                tempo_source=(
                    config.tempo_source
                    if self.tempo_source is None
                    else self.tempo_source
                ),
                manual_bpm=(
                    config.manual_bpm
                    if self.manual_bpm is None
                    else self.manual_bpm
                ),
                band_percent=(
                    config.band_percent
                    if self.band_percent is None
                    else self.band_percent
                ),
                band_confidence=(
                    config.band_confidence
                    if self.band_confidence is None
                    else self.band_confidence
                ),
            )
        except TempoSourceConfigError:
            raise


def _reject_json_constant(_value: str) -> None:
    raise ValueError("non-finite JSON constant")


def _reject_duplicate_keys(
    pairs: list[tuple[str, Any]],
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def parse_operator_config_json(payload: str) -> TempoSourceConfig:
    """Parse a bounded, strict ``euterpe.operator/1`` JSON document."""
    if type(payload) is not str:
        raise TempoSourceConfigError("invalid_operator_config_json")
    try:
        if len(payload.encode("utf-8")) > MAX_OPERATOR_CONFIG_BYTES:
            raise TempoSourceConfigError("operator_config_too_large")
        data = json.loads(
            payload,
            parse_constant=_reject_json_constant,
            object_pairs_hook=_reject_duplicate_keys,
        )
    except TempoSourceConfigError:
        raise
    except (UnicodeEncodeError, TypeError, ValueError):
        raise TempoSourceConfigError("invalid_operator_config_json") from None

    if (
        not isinstance(data, dict)
        or data.get("schema") != OPERATOR_CONFIG_SCHEMA
        or not set(data) <= _CONFIG_KEYS
        or "schema" not in data
    ):
        raise TempoSourceConfigError("invalid_operator_config_schema")

    try:
        return TempoSourceConfig(
            tempo_source=data.get("tempo_source"),
            manual_bpm=data.get("manual_bpm"),
            band_percent=data.get("band_percent"),
            band_confidence=data.get("band_confidence", 0.25),
        )
    except TempoSourceConfigError:
        raise


@dataclass(frozen=True)
class TempoSourceState:
    """One resolved tempo snapshot for a summary publication."""

    mode: str
    manual_bpm: float | None
    band_percent: float | None
    verified_bpm: float | None
    raw_bpm: float | None
    raw_confidence: float
    config_error: str | None

    def as_summary(self) -> dict[str, object]:
        return {
            "mode": self.mode,
            "manual_bpm": self.manual_bpm,
            "band_percent": self.band_percent,
            "verified_bpm": self.verified_bpm,
            "raw_bpm": self.raw_bpm,
            "raw_confidence": self.raw_confidence,
            "config_error": self.config_error,
        }


class TempoSourceResolver:
    """Resolve operator tempo configuration without altering mapper gates."""

    def __init__(self) -> None:
        self._config: TempoSourceConfig | None = None
        self._verified_bpm: float | None = None
        self._previous_in_band_bpm: float | None = None

    @staticmethod
    def _optional_bpm(value: object) -> float | None:
        if value is None:
            return None
        return _number(value, minimum=20.0, maximum=999.0)

    @staticmethod
    def _agrees(previous: float, current: float) -> bool:
        return abs(current - previous) / previous <= 0.03

    def _apply_config(self, config: TempoSourceConfig) -> None:
        if config == self._config:
            return

        old = self._config
        old_mode = None if old is None else old.mode
        mode = config.mode
        self._previous_in_band_bpm = None
        if mode == "manual":
            self._verified_bpm = config.manual_bpm
        elif mode == "measured":
            if old_mode != "measured":
                self._verified_bpm = None
        elif mode == "measured-within-band":
            if old_mode != "measured-within-band" or (
                old is None or old.manual_bpm != config.manual_bpm
            ):
                self._verified_bpm = config.manual_bpm
        self._config = config

    def evaluate(
        self,
        config: TempoSourceConfig,
        *,
        raw_bpm: object,
        raw_confidence: object,
        accepted_bpm: object,
        fresh: bool,
        config_error: str | None = None,
    ) -> TempoSourceState:
        """Resolve one mapper evaluation; stale evidence cannot advance state."""
        if not isinstance(config, TempoSourceConfig) or type(fresh) is not bool:
            raise TempoSourceConfigError("invalid_tempo_source_config")
        raw_value = self._optional_bpm(raw_bpm)
        accepted_value = self._optional_bpm(accepted_bpm)
        confidence = _number(raw_confidence, minimum=0.0, maximum=1.0)
        if config_error is not None and (
            type(config_error) is not str
            or not config_error
            or len(config_error) > 80
            or any(
                character not in "abcdefghijklmnopqrstuvwxyz0123456789_"
                for character in config_error
            )
        ):
            raise TempoSourceConfigError("invalid_tempo_source_config")

        self._apply_config(config)
        if config.mode == "manual":
            self._verified_bpm = config.manual_bpm
        elif config.mode == "measured":
            # The mapper's accepted value is the result of its unchanged
            # strict confidence, stability, and hysteresis gates.
            if fresh and accepted_value is not None:
                self._verified_bpm = accepted_value
        else:
            if fresh and raw_value is not None and (
                confidence >= config.band_confidence
                and abs(raw_value - config.manual_bpm)
                <= config.manual_bpm * config.band_percent / 100.0
            ):
                if (
                    self._previous_in_band_bpm is not None
                    and self._agrees(self._previous_in_band_bpm, raw_value)
                ):
                    if self._verified_bpm is None:
                        self._verified_bpm = config.manual_bpm
                    delta = raw_value - self._verified_bpm
                    maximum_step = self._verified_bpm * 0.02
                    step = max(-maximum_step, min(maximum_step, delta))
                    self._verified_bpm += step
                self._previous_in_band_bpm = raw_value
            else:
                # A stale, out-of-band, or low-confidence window breaks the
                # consecutive-window requirement without changing tempo.
                self._previous_in_band_bpm = None

        return TempoSourceState(
            mode=config.mode,
            manual_bpm=config.manual_bpm,
            band_percent=config.band_percent,
            verified_bpm=self._verified_bpm,
            raw_bpm=raw_value,
            raw_confidence=confidence,
            config_error=config_error,
        )


__all__ = [
    "MAX_OPERATOR_CONFIG_BYTES",
    "OPERATOR_CONFIG_SCHEMA",
    "TEMPO_SOURCE_MODES",
    "TempoSourceConfig",
    "TempoSourceConfigError",
    "TempoSourceOverrides",
    "TempoSourceResolver",
    "TempoSourceState",
    "parse_operator_config_json",
]
