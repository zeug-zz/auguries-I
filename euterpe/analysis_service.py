"""Non-realtime coordinator for bounded local feature summaries.

The runner listens only through :class:`AnalysisFeatureReceiver`, which binds
UDP to ``127.0.0.1`` (default port 9001). It receives derived numbers only;
this module does not import audio, Live, MCP, or network-client APIs. A
``--summary`` path must stay under this repository's ``tmp/live-analysis/``
directory. New summaries use additive schema ``euterpe.feature-summary/4``
and remain bounded to 8 KiB; readers continue to accept v3 summaries.
"""

from __future__ import annotations

import argparse
from collections import deque
from collections.abc import Callable, Mapping
import json
import math
import os
from pathlib import Path
import signal
import sys
import tempfile
import threading
import time
from typing import Any

from euterpe.chance_ledger import ChanceLedger
from euterpe.analysis_features import (
    LOOPBACK_HOST,
    SOURCE_LOTTERY_IN,
    SOURCE_VOICE,
    AnalysisFeatureReceiver,
    FeatureDecision,
    FeatureFrame,
)
from euterpe.analysis_mapper import (
    AnalysisMapper,
    AnalysisMapperError,
    MapperConfig,
    MapperState,
)
from euterpe.macro_candidates import (
    DISABLED_ALLOWLIST,
    MacroAllowlist,
    MacroCandidateError,
    load_allowlist,
    load_current_values,
    propose_candidates,
    validate_summary_candidates,
)
from euterpe.pitch_sets import (
    DEFAULT_PITCH_SET_REGISTRY,
    PitchSetError,
    load_pitch_sets,
)
from euterpe.tempo_source import (
    MAX_OPERATOR_CONFIG_BYTES,
    TempoSourceConfig,
    TempoSourceConfigError,
    TempoSourceOverrides,
    TempoSourceResolver,
    TempoSourceState,
    parse_operator_config_json,
)
from euterpe.runctl import (
    RunControlError,
    clear_stop_file,
    remove_stop_file,
    stop_requested,
)


SCHEMA_VERSION = "euterpe.feature-summary/4"
LEGACY_SCHEMA_VERSION = "euterpe.feature-summary/3"
OUTPUT_SILENCE_GATE_DB = -60.0
ROOM_DAMPING_WINDOW_COUNT = 3
MAX_SUMMARY_BYTES = 8 * 1024
DEFAULT_PORT = 9001
DEFAULT_SUMMARY_PATH = Path("tmp/live-analysis/feature-summary.json")
DEFAULT_OPERATOR_CONFIG_PATH = Path("tmp/live-analysis/operator.json")
DEFAULT_EVALUATION_INTERVAL_SECONDS = 0.5
DEFAULT_PUBLISH_INTERVAL_SECONDS = 1.0
DEFAULT_SUMMARY_TTL_SECONDS = 5.0
DEFAULT_POLL_INTERVAL_SECONDS = 0.05
# Held pitch-class/density values expire unless confident raw evidence recurs.
HELD_EVIDENCE_EXPIRY_SECONDS = 8.0
# A repeated active mic level with no pitch for 5 s is an advisory DSP-stall.
MIC_STALL_SECONDS = 5.0
MIC_STALL_MAX_FRAME_GAP_SECONDS = 1.0
DEFAULT_LEDGER_PATH = Path("tmp/dissolution/ledger.jsonl")
DEFAULT_STOP_FILE_PATH = Path("tmp/dissolution/control/analysis_service.stop")

_REPO_ROOT = Path(__file__).resolve().parents[1]
_MEASURES = ("tempo", "pitch_class", "loudness", "brightness", "density")
_MEASURE_BOUNDS: dict[str, tuple[float, float]] = {
    "tempo": (50.0, 180.0),
    "pitch_class": (0.0, 11.0),
    "loudness": (-120.0, 6.0),
    "brightness": (0.0, 24_000.0),
    "density": (0.0, 20.0),
}
_SOURCE_NAMES = {
    SOURCE_LOTTERY_IN: "lottery_in",
    # Preserve the v3 key for consumers; source 1 now means output tap (D10).
    SOURCE_VOICE: "voice",
}
_TOP_LEVEL_KEYS = frozenset(
    {
        "schema",
        "observed_at_monotonic",
        "observed_at_unix",
        "expires_at_unix",
        "fresh",
        "pitch_mode",
        "pitch_set",
        "pitch_set_provenance",
        "tempo_source",
        "raw",
        "accepted",
        "held",
        "changed",
        "sources",
        "candidates",
    }
)
_V4_TOP_LEVEL_KEYS = _TOP_LEVEL_KEYS | {"output"}
_V4_ROOM_TOP_LEVEL_KEYS = _V4_TOP_LEVEL_KEYS | {"room"}


class AnalysisServiceError(ValueError):
    """A stable, content-free summary, path, or runner configuration error."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


class _MicStallDetector:
    """Flag active mic frames whose absent pitch and level are frozen.

    Quiet frames at or below the established -60 dBFS gate are intentionally
    excluded: a steady silence floor is normal, not evidence of a DSP stall.
    """

    def __init__(self) -> None:
        self._run_started_at: float | None = None
        self._last_frame_at: float | None = None
        self._last_loudness: float | None = None
        self.stalled = False

    def _reset(self) -> None:
        self._run_started_at = None
        self._last_frame_at = None
        self._last_loudness = None
        self.stalled = False

    def observe(self, frame: FeatureFrame) -> None:
        if frame.source != SOURCE_LOTTERY_IN:
            return

        at = float(frame.received_at)
        loudness = float(frame.loudness_db)
        if frame.pitch_midi >= 0.0 or loudness <= -60.0:
            self._reset()
            return

        if (
            self._last_frame_at is None
            or self._last_loudness is None
            or at <= self._last_frame_at
            or at - self._last_frame_at > MIC_STALL_MAX_FRAME_GAP_SECONDS
            or loudness != self._last_loudness
        ):
            self._run_started_at = at
            self._last_frame_at = at
            self._last_loudness = loudness
            self.stalled = False
            return

        self._last_frame_at = at
        self._last_loudness = loudness
        if (
            self._run_started_at is not None
            and at - self._run_started_at >= MIC_STALL_SECONDS
        ):
            self.stalled = True


def _finite_number(value: object, code: str = "invalid_number") -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise AnalysisServiceError(code)
    try:
        result = float(value)
    except (OverflowError, TypeError, ValueError):
        raise AnalysisServiceError(code) from None
    if not math.isfinite(result):
        raise AnalysisServiceError(code)
    return result


def _positive_seconds(value: object, code: str) -> float:
    result = _finite_number(value, code)
    if result <= 0:
        raise AnalysisServiceError(code)
    return result


def resolve_summary_path(
    path: str | os.PathLike[str] = DEFAULT_SUMMARY_PATH,
    *,
    repo_root: str | os.PathLike[str] | None = None,
) -> Path:
    """Resolve a summary path and reject paths or symlinks outside the output tree.

    Relative paths are interpreted from the repository root. Existing symlinks
    in the path, including a symlink at the target, are rejected rather than
    followed.
    """
    try:
        root = Path(repo_root if repo_root is not None else _REPO_ROOT).resolve()
        supplied = Path(path)
    except (OSError, TypeError, ValueError):
        raise AnalysisServiceError("invalid_summary_path") from None

    base = root / "tmp" / "live-analysis"
    candidate = Path(
        os.path.abspath(supplied if supplied.is_absolute() else root / supplied)
    )
    try:
        candidate.relative_to(base)
    except ValueError:
        raise AnalysisServiceError("summary_path_outside_live_analysis") from None
    if candidate == base:
        raise AnalysisServiceError("invalid_summary_path")

    # Check each existing component, not just the final resolved path. In
    # particular this prevents a symlinked tmp/live-analysis directory from
    # redirecting the atomic replacement elsewhere.
    probe = candidate
    while probe != root:
        if probe.is_symlink():
            raise AnalysisServiceError("symlinked_summary_path")
        if probe.parent == probe:
            raise AnalysisServiceError("summary_path_outside_repository")
        probe = probe.parent

    try:
        candidate.resolve(strict=False).relative_to(base.resolve(strict=False))
    except (OSError, ValueError):
        raise AnalysisServiceError("summary_path_outside_live_analysis") from None
    return candidate


def _resolve_operator_config_path(
    path: str | os.PathLike[str],
    *,
    repo_root: str | os.PathLike[str],
) -> Path:
    """Resolve the operator file inside tmp/live-analysis and reject symlinks."""
    try:
        root = Path(repo_root).resolve()
        supplied = Path(path)
    except (OSError, TypeError, ValueError):
        raise AnalysisServiceError("invalid_operator_config_path") from None

    base = root / "tmp" / "live-analysis"
    candidate = Path(
        os.path.abspath(supplied if supplied.is_absolute() else root / supplied)
    )
    try:
        candidate.relative_to(base)
    except ValueError:
        raise AnalysisServiceError("operator_config_path_outside_live_analysis") from None
    if candidate == base:
        raise AnalysisServiceError("invalid_operator_config_path")

    probe = candidate
    while probe != root:
        if probe.is_symlink():
            raise AnalysisServiceError("symlinked_operator_config_path")
        if probe.parent == probe:
            raise AnalysisServiceError("operator_config_path_outside_repository")
        probe = probe.parent
    try:
        candidate.resolve(strict=False).relative_to(base.resolve(strict=False))
    except (OSError, ValueError):
        raise AnalysisServiceError("operator_config_path_outside_live_analysis") from None
    return candidate


_UNSET_CONFIG_SIGNATURE = object()


class _OperatorTempoConfigReloader:
    """Bounded mtime-based reload; invalid files retain the last valid config."""

    def __init__(
        self,
        *,
        path: str | os.PathLike[str],
        repo_root: str | os.PathLike[str],
        overrides: TempoSourceOverrides,
    ) -> None:
        if not isinstance(overrides, TempoSourceOverrides):
            raise AnalysisServiceError("invalid_tempo_source_overrides")
        self.path = _resolve_operator_config_path(path, repo_root=repo_root)
        self.repo_root = Path(repo_root)
        self.overrides = overrides
        default_config = TempoSourceConfig()
        try:
            self.config = self.overrides.apply(default_config)
        except TempoSourceConfigError:
            # A source that needs a value from operator.json may be completed
            # once the file is loaded; measured is the safe initial fallback.
            self.config = TempoSourceConfig()
        self.config_error: str | None = None
        self._error_signature: object | None = None
        self._signature: object = _UNSET_CONFIG_SIGNATURE

    def refresh(self) -> bool:
        """Reload after an mtime/size change; return whether config was replaced."""
        try:
            resolved = _resolve_operator_config_path(
                self.path,
                repo_root=self.repo_root,
            )
            info = resolved.stat()
        except FileNotFoundError:
            signature: object = None
            info = None
        except AnalysisServiceError as exc:
            self.config_error = exc.code
            self._error_signature = None
            return False
        except OSError:
            self.config_error = "operator_config_file_unavailable"
            self._error_signature = None
            return False

        try:
            is_regular_file = info is not None and resolved.is_file()
        except OSError:
            self.config_error = "operator_config_file_unavailable"
            self._error_signature = None
            return False
        if info is not None and not is_regular_file:
            signature = (info.st_mtime_ns, info.st_size)
            if signature == self._signature:
                return False
            self._signature = signature
            self.config_error = "operator_config_file_unavailable"
            self._error_signature = signature
            return False
        if info is not None:
            signature = (info.st_mtime_ns, info.st_size)
        if signature == self._signature:
            if (
                self.config_error is not None
                and self._error_signature is None
            ):
                self.config_error = None
            return False
        self._signature = signature

        if info is None:
            file_config = TempoSourceConfig()
        else:
            if info.st_size > MAX_OPERATOR_CONFIG_BYTES:
                self.config_error = "operator_config_too_large"
                self._error_signature = signature
                return False
            try:
                with resolved.open("rb") as source:
                    payload = source.read(MAX_OPERATOR_CONFIG_BYTES + 1)
            except OSError:
                self.config_error = "operator_config_file_unavailable"
                self._error_signature = None
                return False
            if len(payload) > MAX_OPERATOR_CONFIG_BYTES:
                self.config_error = "operator_config_too_large"
                self._error_signature = signature
                return False
            try:
                decoded = payload.decode("utf-8")
            except UnicodeDecodeError:
                self.config_error = "invalid_operator_config_json"
                self._error_signature = signature
                return False
            try:
                file_config = parse_operator_config_json(decoded)
            except TempoSourceConfigError as exc:
                self.config_error = exc.code
                self._error_signature = signature
                return False

        try:
            effective = self.overrides.apply(file_config)
        except TempoSourceConfigError as exc:
            self.config_error = exc.code
            self._error_signature = signature
            return False
        self.config = effective
        self.config_error = None
        self._error_signature = None
        return True


def _json_number(value: object, *, measure: str, allow_none: bool = True) -> int | float | None:
    if value is None and allow_none:
        return None
    number = _finite_number(value, "invalid_summary_number")
    lower, upper = _MEASURE_BOUNDS[measure]
    if not lower <= number <= upper:
        raise AnalysisServiceError("summary_value_out_of_range")
    if measure == "pitch_class" and (
        type(value) is not int or not 0 <= value <= 11
    ):
        raise AnalysisServiceError("summary_value_out_of_range")
    return value  # preserve integral pitch classes and finite JSON numbers


def _confidence(value: object) -> float:
    confidence = _finite_number(value, "invalid_summary_confidence")
    if not 0.0 <= confidence <= 1.0:
        raise AnalysisServiceError("invalid_summary_confidence")
    return confidence


def _estimate_for(evidence: Any, measure: str) -> Any:
    if measure == "pitch_class":
        return evidence.pitch_class.estimate
    return getattr(evidence, measure)


def _raw_measures(evidence: Any) -> dict[str, dict[str, object]]:
    raw: dict[str, dict[str, object]] = {}
    for measure in _MEASURES:
        estimate = _estimate_for(evidence, measure)
        item: dict[str, object] = {
            "value": _json_number(estimate.value, measure=measure),
            "confidence": _confidence(estimate.confidence),
            "observed_at_monotonic": (
                None
                if estimate.observed_at is None
                else _finite_number(
                    estimate.observed_at, "invalid_summary_observation_time"
                )
            ),
        }
        raw[measure] = item
    return raw


def _output_summary(
    evidence: Any,
    *,
    observed_at_monotonic: float,
    observed_at_unix: float,
) -> dict[str, object]:
    """Summarize source 1 without admitting it to the mic's musical measures."""
    loudness = _json_number(evidence.loudness.value, measure="loudness")
    brightness = _json_number(evidence.brightness.value, measure="brightness")
    source_observed_at = evidence.loudness.observed_at
    observed_unix = None
    if source_observed_at is not None:
        observed_unix = _finite_number(
            observed_at_unix
            + (
                _finite_number(
                    source_observed_at, "invalid_summary_observation_time"
                )
                - _finite_number(
                    observed_at_monotonic,
                    "invalid_summary_observation_time",
                )
            ),
            "invalid_summary_observation_time",
        )

    fresh = bool(
        evidence.fresh
        and loudness is not None
        and float(loudness) > OUTPUT_SILENCE_GATE_DB
    )
    return {
        "fresh": fresh,
        "loudness_db": loudness if fresh else None,
        "brightness_hz": brightness if fresh else None,
        "observed_at_unix": observed_unix,
    }


def _empty_room_summary() -> dict[str, object]:
    return {
        "fresh": False,
        "loudness_ratio_db": None,
        "damping": None,
        "confidence": 0.0,
    }


def _room_summary(
    state: MapperState,
    output: Mapping[str, object],
    *,
    accepted_confidences: Mapping[str, float],
    damping_windows: deque[float],
) -> dict[str, object]:
    """Derive smoothed room transfer features from fresh mic and output data."""
    mic = state.sources.get(SOURCE_LOTTERY_IN)
    output_source = state.sources.get(SOURCE_VOICE)
    if (
        mic is None
        or not mic.fresh
        or output_source is None
        or not output_source.fresh
        or state.stale
        or output.get("fresh") is not True
    ):
        damping_windows.clear()
        return _empty_room_summary()

    mic_loudness = state.accepted.loudness_db
    mic_brightness = state.accepted.brightness_hz
    output_loudness = output.get("loudness_db")
    output_brightness = output.get("brightness_hz")
    mic_confidences = (
        accepted_confidences.get("loudness", 0.0),
        accepted_confidences.get("brightness", 0.0),
        mic.loudness.confidence,
        mic.brightness.confidence,
        output_source.loudness.confidence,
        output_source.brightness.confidence,
    )
    try:
        confidence = min(_confidence(value) for value in mic_confidences)
        mic_loudness = _json_number(mic_loudness, measure="loudness")
        mic_brightness = _json_number(mic_brightness, measure="brightness")
        output_loudness = _json_number(output_loudness, measure="loudness")
        output_brightness = _json_number(output_brightness, measure="brightness")
    except AnalysisServiceError:
        damping_windows.clear()
        return _empty_room_summary()

    if (
        confidence < 0.5
        or mic_loudness is None
        or float(mic_loudness) <= OUTPUT_SILENCE_GATE_DB
        or mic_brightness is None
        or output_loudness is None
        or output_brightness is None
        or float(output_brightness) <= 0.0
    ):
        damping_windows.clear()
        return _empty_room_summary()

    ratio = float(mic_brightness) / float(output_brightness)
    damping = 1.0 - min(1.0, max(0.0, ratio))
    damping_windows.append(damping)
    smoothed_damping = sum(damping_windows) / len(damping_windows)
    return {
        "fresh": True,
        "loudness_ratio_db": round(float(mic_loudness) - float(output_loudness), 6),
        "damping": round(smoothed_damping, 6),
        "confidence": round(confidence, 6),
    }


def _accepted_value(accepted: Any, measure: str) -> int | float | None:
    attribute = {
        "tempo": "tempo_bpm",
        "pitch_class": "pitch_class",
        "loudness": "loudness_db",
        "brightness": "brightness_hz",
        "density": "density_per_second",
    }[measure]
    return _json_number(getattr(accepted, attribute), measure=measure)


def _build_summary(
    state: MapperState,
    *,
    tempo_source: TempoSourceState,
    observed_at_monotonic: float,
    observed_at_unix: float,
    ttl_seconds: float,
    accepted_confidences: Mapping[str, float],
    output_summary: Mapping[str, object] | None = None,
    room_summary: Mapping[str, object] | None = None,
    mic_stalled: bool = False,
    expired_measures: frozenset[str] = frozenset(),
) -> dict[str, object]:
    expiry = observed_at_unix + ttl_seconds
    if not math.isfinite(expiry) or expiry <= observed_at_unix:
        raise AnalysisServiceError("invalid_summary_expiry")

    raw = _raw_measures(state.raw)
    accepted: dict[str, dict[str, object]] = {}
    for measure in _MEASURES:
        accepted[measure] = {
            "value": (
                None
                if measure in expired_measures
                else _accepted_value(state.accepted, measure)
            ),
            "confidence": (
                0.0
                if measure in expired_measures
                else _confidence(accepted_confidences.get(measure, 0.0))
            ),
        }

    sources: dict[str, dict[str, object]] = {}
    for source_id, source_name in _SOURCE_NAMES.items():
        evidence = state.sources[source_id]
        source_summary: dict[str, object] = {
            "fresh": bool(
                evidence.fresh
                and not (source_id == SOURCE_LOTTERY_IN and mic_stalled)
            ),
            "raw": _raw_measures(evidence),
        }
        if source_id == SOURCE_LOTTERY_IN:
            source_summary["stalled"] = bool(mic_stalled)
        sources[source_name] = source_summary
    output = (
        _output_summary(
            state.sources[SOURCE_VOICE],
            observed_at_monotonic=observed_at_monotonic,
            observed_at_unix=observed_at_unix,
        )
        if output_summary is None
        else dict(output_summary)
    )
    room = _empty_room_summary() if room_summary is None else dict(room_summary)

    known = set(_MEASURES)
    held = set(state.held) - set(expired_measures)
    changed = set(state.changed)
    if not held <= known or not changed <= known:
        raise AnalysisServiceError("invalid_mapper_state")

    return {
        "schema": SCHEMA_VERSION,
        "pitch_mode": state.pitch_mode,
        "pitch_set": state.pitch_set_id,
        "pitch_set_provenance": state.pitch_set_provenance,
        "tempo_source": tempo_source.as_summary(),
        "observed_at_monotonic": _finite_number(
            observed_at_monotonic, "invalid_summary_observation_time"
        ),
        "observed_at_unix": observed_at_unix,
        "expires_at_unix": expiry,
        "fresh": not state.stale and not mic_stalled,
        "raw": raw,
        "accepted": accepted,
        "held": sorted(held),
        "changed": sorted(changed),
        "sources": sources,
        "output": output,
        "room": room,
        # The macro-candidate allowlist belongs to task 2.3.
        "candidates": {},
    }


def _serialize_summary(summary: Mapping[str, object]) -> bytes:
    try:
        encoded = json.dumps(
            summary,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError):
        raise AnalysisServiceError("malformed_summary") from None
    if len(encoded) > MAX_SUMMARY_BYTES:
        raise AnalysisServiceError("summary_too_large")
    return encoded


def atomic_write_summary(
    path: str | os.PathLike[str],
    summary: Mapping[str, object],
    *,
    repo_root: str | os.PathLike[str] | None = None,
) -> None:
    """Atomically replace a bounded summary via a fsynced sibling temporary."""
    target = resolve_summary_path(path, repo_root=repo_root)
    payload = _serialize_summary(summary)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        raise AnalysisServiceError("summary_directory_unavailable") from None

    # Resolve again after directory creation and immediately before replacing:
    # a symlinked destination is never followed or overwritten silently.
    target = resolve_summary_path(target, repo_root=repo_root)
    temporary: Path | None = None
    try:
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{target.name}.",
            suffix=".tmp",
            dir=target.parent,
        )
        temporary = Path(temporary_name)
        with os.fdopen(descriptor, "wb") as output:
            written = output.write(payload)
            if written != len(payload):
                raise AnalysisServiceError("atomic_summary_write_failed")
            output.flush()
            os.fsync(output.fileno())
        target = resolve_summary_path(target, repo_root=repo_root)
        os.replace(temporary, target)
        temporary = None
    except AnalysisServiceError:
        raise
    except OSError:
        raise AnalysisServiceError("atomic_summary_write_failed") from None
    finally:
        if temporary is not None:
            try:
                temporary.unlink()
            except FileNotFoundError:
                pass
            except OSError:
                pass


def _valid_summary_measure(
    value: object,
    measure: str,
    *,
    raw: bool,
) -> bool:
    if not isinstance(value, dict):
        return False
    keys = {"value", "confidence"}
    if raw:
        keys.add("observed_at_monotonic")
    if set(value) != keys:
        return False
    try:
        _json_number(value["value"], measure=measure)
        _confidence(value["confidence"])
        if raw:
            observation = value["observed_at_monotonic"]
            if observation is not None:
                _finite_number(observation, "invalid_summary_observation_time")
    except AnalysisServiceError:
        return False
    return True


def _valid_tempo_source_summary(value: object) -> bool:
    if not isinstance(value, dict) or set(value) != {
        "mode",
        "manual_bpm",
        "band_percent",
        "verified_bpm",
        "raw_bpm",
        "raw_confidence",
        "config_error",
    }:
        return False
    mode = value.get("mode")
    if type(mode) is not str or mode not in {
        "manual",
        "measured",
        "measured-within-band",
    }:
        return False
    try:
        manual_bpm = value["manual_bpm"]
        if manual_bpm is not None:
            manual_bpm = _finite_number(
                manual_bpm, "invalid_summary_tempo_source"
            )
            if not 20.0 <= manual_bpm <= 999.0:
                return False
        band_percent = value["band_percent"]
        if band_percent is not None:
            band_percent = _finite_number(
                band_percent, "invalid_summary_tempo_source"
            )
            if not 0.0 < band_percent <= 20.0:
                return False
        verified_bpm = value["verified_bpm"]
        if verified_bpm is not None:
            verified_bpm = _finite_number(
                verified_bpm, "invalid_summary_tempo_source"
            )
            if not 20.0 <= verified_bpm <= 999.0:
                return False
        raw_bpm = _json_number(value["raw_bpm"], measure="tempo")
        _confidence(value["raw_confidence"])
    except (AnalysisServiceError, KeyError):
        return False

    config_error = value["config_error"]
    if config_error is not None and (
        type(config_error) is not str
        or not config_error
        or len(config_error) > 80
        or any(
            character not in "abcdefghijklmnopqrstuvwxyz0123456789_"
            for character in config_error
        )
    ):
        return False
    if mode == "manual":
        if manual_bpm is None or verified_bpm != manual_bpm:
            return False
    elif mode == "measured-within-band":
        if (
            manual_bpm is None
            or band_percent is None
            or verified_bpm is None
        ):
            return False
        if verified_bpm is not None and abs(verified_bpm - manual_bpm) > (
            manual_bpm * band_percent / 100.0 + 1e-9
        ):
            return False
    elif verified_bpm is not None and not 50.0 <= verified_bpm <= 180.0:
        return False
    return raw_bpm is None or 50.0 <= raw_bpm <= 180.0


def _valid_output_summary(value: object) -> bool:
    if not isinstance(value, dict) or set(value) != {
        "fresh",
        "loudness_db",
        "brightness_hz",
        "observed_at_unix",
    }:
        return False
    fresh = value["fresh"]
    if type(fresh) is not bool:
        return False
    try:
        loudness = _json_number(value["loudness_db"], measure="loudness")
        brightness = _json_number(value["brightness_hz"], measure="brightness")
        observed_at = value["observed_at_unix"]
        if observed_at is not None:
            _finite_number(observed_at, "invalid_summary_observation_time")
    except AnalysisServiceError:
        return False
    if fresh:
        return (
            loudness is not None
            and brightness is not None
            and float(loudness) > OUTPUT_SILENCE_GATE_DB
            and observed_at is not None
        )
    return loudness is None and brightness is None


def _valid_room_summary(value: object) -> bool:
    if not isinstance(value, dict) or set(value) != {
        "fresh",
        "loudness_ratio_db",
        "damping",
        "confidence",
    }:
        return False
    fresh = value["fresh"]
    if type(fresh) is not bool:
        return False
    try:
        confidence = _confidence(value["confidence"])
        ratio = value["loudness_ratio_db"]
        damping = value["damping"]
        if ratio is not None:
            ratio = _finite_number(ratio, "invalid_summary_number")
        if damping is not None:
            damping = _finite_number(damping, "invalid_summary_number")
            if not 0.0 <= damping <= 1.0:
                return False
    except AnalysisServiceError:
        return False
    if fresh:
        return ratio is not None and damping is not None and confidence >= 0.5
    return ratio is None and damping is None and confidence == 0.0


def _is_valid_summary(summary: object, now_unix: float) -> bool:
    if not isinstance(summary, dict):
        return False
    schema = summary.get("schema")
    if schema == SCHEMA_VERSION:
        if frozenset(summary) not in {
            _V4_TOP_LEVEL_KEYS,
            _V4_ROOM_TOP_LEVEL_KEYS,
        }:
            return False
        if not _valid_output_summary(summary.get("output")):
            return False
        if "room" in summary and not _valid_room_summary(summary.get("room")):
            return False
    elif schema == LEGACY_SCHEMA_VERSION:
        if set(summary) != _TOP_LEVEL_KEYS:
            return False
    else:
        return False
    pitch_mode = summary.get("pitch_mode")
    pitch_set = summary.get("pitch_set")
    pitch_set_provenance = summary.get("pitch_set_provenance")
    if type(pitch_mode) is not str:
        return False
    if pitch_mode == "measured":
        if pitch_set is not None or pitch_set_provenance is not None:
            return False
    elif pitch_mode == "constructed":
        if (
            type(pitch_set) is not str
            or not pitch_set
            or len(pitch_set) > 64
            or pitch_set[0] not in "abcdefghijklmnopqrstuvwxyz0123456789"
            or any(
                character not in "abcdefghijklmnopqrstuvwxyz0123456789._-"
                for character in pitch_set
            )
            or type(pitch_set_provenance) is not str
            or not pitch_set_provenance.strip()
            or len(pitch_set_provenance) > 1024
            or any(
                ord(character) < 0x20 or ord(character) == 0x7F
                for character in pitch_set_provenance
            )
        ):
            return False
    else:
        return False
    if not _valid_tempo_source_summary(summary.get("tempo_source")):
        return False
    if type(summary.get("fresh")) is not bool:
        return False
    try:
        _finite_number(
            summary["observed_at_monotonic"], "invalid_summary_observation_time"
        )
        observed_unix = _finite_number(
            summary["observed_at_unix"], "invalid_summary_observation_time"
        )
        expiry = _finite_number(summary["expires_at_unix"], "invalid_summary_expiry")
    except AnalysisServiceError:
        return False
    if (
        expiry <= observed_unix
        or observed_unix > now_unix
        or expiry <= now_unix
    ):
        return False

    raw = summary.get("raw")
    accepted = summary.get("accepted")
    if not isinstance(raw, dict) or set(raw) != set(_MEASURES):
        return False
    if not isinstance(accepted, dict) or set(accepted) != set(_MEASURES):
        return False
    if any(not _valid_summary_measure(raw[name], name, raw=True) for name in _MEASURES):
        return False
    if any(
        not _valid_summary_measure(accepted[name], name, raw=False)
        for name in _MEASURES
    ):
        return False
    tempo_source = summary["tempo_source"]
    if (
        tempo_source["raw_bpm"] != raw["tempo"]["value"]
        or tempo_source["raw_confidence"] != raw["tempo"]["confidence"]
    ):
        return False

    for name in ("held", "changed"):
        items = summary.get(name)
        if (
            not isinstance(items, list)
            or len(items) > len(_MEASURES)
            or any(type(item) is not str or item not in _MEASURES for item in items)
            or len(set(items)) != len(items)
        ):
            return False

    sources = summary.get("sources")
    if not isinstance(sources, dict) or set(sources) != set(_SOURCE_NAMES.values()):
        return False
    for source_name, source in sources.items():
        source_keys = (
            {"fresh", "raw", "stalled"}
            if source_name == "lottery_in" and "stalled" in source
            else {"fresh", "raw"}
        ) if isinstance(source, dict) else set()
        if (
            not isinstance(source, dict)
            or set(source) != source_keys
            or type(source["fresh"]) is not bool
            or (
                "stalled" in source
                and type(source["stalled"]) is not bool
            )
            or not isinstance(source["raw"], dict)
            or set(source["raw"]) != set(_MEASURES)
            or any(
                not _valid_summary_measure(source["raw"][name], name, raw=True)
                for name in _MEASURES
            )
        ):
            return False
        if source_name == "lottery_in" and source.get("stalled") is True:
            if source["fresh"] or summary["fresh"]:
                return False

    return validate_summary_candidates(
        summary.get("candidates"),
        summary_expires_at=expiry,
        now_unix=now_unix,
    )


def read_summary(
    path: str | os.PathLike[str] = DEFAULT_SUMMARY_PATH,
    now_unix: int | float | None = None,
    *,
    repo_root: str | os.PathLike[str] | None = None,
    allowlist: MacroAllowlist | None = None,
) -> dict[str, object] | None:
    """Read a valid, unexpired v3/v4 summary; return ``None`` for invalid input."""
    try:
        now = _finite_number(
            time.time() if now_unix is None else now_unix,
            "invalid_read_time",
        )
        target = resolve_summary_path(path, repo_root=repo_root)
        with target.open("rb") as source:
            payload = source.read(MAX_SUMMARY_BYTES + 1)
        if len(payload) > MAX_SUMMARY_BYTES:
            return None
        decoded = payload.decode("utf-8")

        def reject_constant(_value: str) -> None:
            raise ValueError("non-finite JSON number")

        def reject_duplicate_keys(
            pairs: list[tuple[str, object]],
        ) -> dict[str, object]:
            result: dict[str, object] = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError("duplicate JSON object key")
                result[key] = value
            return result

        parsed = json.loads(
            decoded,
            parse_constant=reject_constant,
            object_pairs_hook=reject_duplicate_keys,
        )
    except (
        AnalysisServiceError,
        OSError,
        UnicodeDecodeError,
        ValueError,
        TypeError,
    ):
        return None
    if not _is_valid_summary(parsed, now):
        return None
    if allowlist is not None:
        if not isinstance(allowlist, MacroAllowlist):
            return None
        expiry = parsed["expires_at_unix"]
        if not validate_summary_candidates(
            parsed["candidates"],
            summary_expires_at=expiry,
            now_unix=now,
            allowlist=allowlist,
        ):
            return None
    return parsed


class AnalysisService:
    """Bounded, deterministic receiver-to-mapper coordinator.

    ``receiver.poll(timeout)`` is the only input seam. The production receiver
    returns one accepted frame at a time; frames are observed directly and
    never put in an application queue. Evaluations use a monotonic cadence and
    publications use a separate cadence, except that a non-empty ``changed``
    set publishes immediately.
    """

    def __init__(
        self,
        receiver: Any | None = None,
        mapper: Any | None = None,
        *,
        summary_path: str | os.PathLike[str] = DEFAULT_SUMMARY_PATH,
        repo_root: str | os.PathLike[str] | None = None,
        evaluation_interval_seconds: float = DEFAULT_EVALUATION_INTERVAL_SECONDS,
        publish_interval_seconds: float = DEFAULT_PUBLISH_INTERVAL_SECONDS,
        ttl_seconds: float = DEFAULT_SUMMARY_TTL_SECONDS,
        poll_interval_seconds: float = DEFAULT_POLL_INTERVAL_SECONDS,
        operator_config_path: str | os.PathLike[str] = DEFAULT_OPERATOR_CONFIG_PATH,
        tempo_source_overrides: TempoSourceOverrides | None = None,
        macro_allowlist: MacroAllowlist | None = None,
        current_values_path: str | os.PathLike[str] | None = None,
        monotonic_clock: Callable[[], float] = time.monotonic,
        unix_clock: Callable[[], float] = time.time,
        writer: Callable[[Path, Mapping[str, object]], None] | None = None,
        stop_file_path: str | os.PathLike[str] = DEFAULT_STOP_FILE_PATH,
    ):
        if not callable(monotonic_clock) or not callable(unix_clock):
            raise AnalysisServiceError("invalid_clock")
        self.evaluation_interval_seconds = _positive_seconds(
            evaluation_interval_seconds, "invalid_evaluation_interval"
        )
        self.publish_interval_seconds = _positive_seconds(
            publish_interval_seconds, "invalid_publish_interval"
        )
        self.ttl_seconds = _positive_seconds(ttl_seconds, "invalid_summary_ttl")
        self.poll_interval_seconds = _positive_seconds(
            poll_interval_seconds, "invalid_poll_interval"
        )
        self.receiver = receiver if receiver is not None else AnalysisFeatureReceiver()
        self.mapper = mapper if mapper is not None else AnalysisMapper()
        self._monotonic_clock = monotonic_clock
        self._unix_clock = unix_clock
        self.repo_root = (
            Path(repo_root).resolve() if repo_root is not None else _REPO_ROOT
        )
        self.stop_file_path = stop_file_path
        self.exit_reason = "normal"
        self._control_error_logged = False
        if tempo_source_overrides is None:
            tempo_source_overrides = TempoSourceOverrides()
        if not isinstance(tempo_source_overrides, TempoSourceOverrides):
            raise AnalysisServiceError("invalid_tempo_source_overrides")
        self._operator_tempo_config = _OperatorTempoConfigReloader(
            path=operator_config_path,
            repo_root=self.repo_root,
            overrides=tempo_source_overrides,
        )
        self._tempo_source_resolver = TempoSourceResolver()
        self._last_published_tempo_signature: object = _UNSET_CONFIG_SIGNATURE
        self.summary_path = resolve_summary_path(
            summary_path, repo_root=self.repo_root
        )
        if macro_allowlist is not None and not isinstance(
            macro_allowlist, MacroAllowlist
        ):
            raise AnalysisServiceError("invalid_macro_allowlist")
        self.macro_allowlist = (
            DISABLED_ALLOWLIST
            if macro_allowlist is None
            else macro_allowlist
        )
        self.current_values_path = current_values_path
        if writer is not None and not callable(writer):
            raise AnalysisServiceError("invalid_writer")
        self.writer = (
            writer
            if writer is not None
            else lambda path, summary: atomic_write_summary(
                path, summary, repo_root=self.repo_root
            )
        )
        self._accepted_confidences = {measure: 0.0 for measure in _MEASURES}
        self._last_raw_evidence_at: dict[str, float | None] = {
            "pitch_class": None,
            "density": None,
        }
        self._mic_stall_detector = _MicStallDetector()
        self._room_damping_windows: deque[float] = deque(
            maxlen=ROOM_DAMPING_WINDOW_COUNT
        )

    def _monotonic_now(self) -> float:
        try:
            return _finite_number(
                self._monotonic_clock(), "invalid_monotonic_clock"
            )
        except Exception as exc:
            if isinstance(exc, AnalysisServiceError):
                raise
            raise AnalysisServiceError("monotonic_clock_unavailable") from None

    def _evaluate_tempo_source(self, state: MapperState) -> TempoSourceState:
        self._operator_tempo_config.refresh()
        try:
            return self._tempo_source_resolver.evaluate(
                self._operator_tempo_config.config,
                raw_bpm=state.raw.tempo.value,
                raw_confidence=state.raw.tempo.confidence,
                accepted_bpm=state.accepted.tempo_bpm,
                fresh=state.raw.fresh,
                config_error=self._operator_tempo_config.config_error,
            )
        except TempoSourceConfigError as exc:
            raise AnalysisServiceError(exc.code) from None

    def _tempo_source_signature(self, state: TempoSourceState) -> tuple[object, ...]:
        return (
            self._operator_tempo_config.config,
            state.mode,
            state.verified_bpm,
            state.config_error,
        )

    def _refresh_raw_evidence_times(
        self,
        state: MapperState,
        now_monotonic: float,
    ) -> None:
        if state.stale or not state.raw.fresh or self._mic_stall_detector.stalled:
            return
        mapper_config = getattr(self.mapper, "config", None)
        threshold = getattr(mapper_config, "drop_confidence", 0.45)
        for measure in ("pitch_class", "density"):
            estimate = _estimate_for(state.raw, measure)
            if (
                estimate.value is None
                or estimate.confidence < threshold
                or estimate.observed_at is None
            ):
                continue
            observed_at = _finite_number(
                estimate.observed_at, "invalid_summary_observation_time"
            )
            if observed_at <= now_monotonic:
                self._last_raw_evidence_at[measure] = observed_at

    def _expired_held_measures(
        self,
        state: MapperState,
        now_monotonic: float,
    ) -> frozenset[str]:
        expired: set[str] = set()
        for measure in ("pitch_class", "density"):
            if _accepted_value(state.accepted, measure) is None:
                continue
            last_evidence_at = self._last_raw_evidence_at[measure]
            if (
                last_evidence_at is None
                or now_monotonic - last_evidence_at
                >= HELD_EVIDENCE_EXPIRY_SECONDS
            ):
                expired.add(measure)
        return frozenset(expired)

    def _publish(
        self,
        state: MapperState,
        now_monotonic: float,
        *,
        tempo_source: TempoSourceState | None = None,
    ) -> None:
        now_monotonic = _finite_number(
            now_monotonic, "invalid_summary_observation_time"
        )
        if tempo_source is None:
            tempo_source = self._evaluate_tempo_source(state)
        mic_stalled = self._mic_stall_detector.stalled
        if not mic_stalled:
            for measure in state.changed:
                if _accepted_value(state.accepted, measure) is not None:
                    estimate = _estimate_for(state.raw, measure)
                    self._accepted_confidences[measure] = _confidence(
                        estimate.confidence
                    )
            self._refresh_raw_evidence_times(state, now_monotonic)
            for measure in ("pitch_class", "density"):
                estimate = _estimate_for(state.raw, measure)
                if (
                    _accepted_value(state.accepted, measure) is not None
                    and estimate.value is not None
                    and estimate.confidence
                    >= getattr(
                        getattr(self.mapper, "config", None),
                        "drop_confidence",
                        0.45,
                    )
                ):
                    self._accepted_confidences[measure] = _confidence(
                        estimate.confidence
                    )
        expired_measures = self._expired_held_measures(
            state, now_monotonic
        )
        try:
            now_unix = _finite_number(
                self._unix_clock(), "invalid_unix_clock"
            )
        except Exception as exc:
            if isinstance(exc, AnalysisServiceError):
                raise
            raise AnalysisServiceError("unix_clock_unavailable") from None

        output_summary = _output_summary(
            state.sources[SOURCE_VOICE],
            observed_at_monotonic=now_monotonic,
            observed_at_unix=now_unix,
        )
        room_summary = (
            _empty_room_summary()
            if mic_stalled
            else _room_summary(
                state,
                output_summary,
                accepted_confidences=self._accepted_confidences,
                damping_windows=self._room_damping_windows,
            )
        )
        summary = _build_summary(
            state,
            tempo_source=tempo_source,
            observed_at_monotonic=now_monotonic,
            observed_at_unix=now_unix,
            ttl_seconds=self.ttl_seconds,
            accepted_confidences=self._accepted_confidences,
            output_summary=output_summary,
            room_summary=room_summary,
            mic_stalled=mic_stalled,
            expired_measures=expired_measures,
        )
        if self.macro_allowlist.targets and self.current_values_path is not None:
            try:
                current_values = load_current_values(
                    self.current_values_path,
                    self.macro_allowlist,
                    now_unix=now_unix,
                    repo_root=self.repo_root,
                )
                if current_values is not None:
                    summary["candidates"] = propose_candidates(
                        summary,
                        current_values,
                        self.macro_allowlist,
                    )
                    if not validate_summary_candidates(
                        summary["candidates"],
                        summary_expires_at=summary["expires_at_unix"],
                        now_unix=now_unix,
                        allowlist=self.macro_allowlist,
                    ):
                        summary["candidates"] = {}
            except MacroCandidateError:
                # Macro suggestions are optional and advisory. An absent,
                # stale, or invalid current-state file never blocks analysis.
                summary["candidates"] = {}
        _serialize_summary(summary)
        self.writer(self.summary_path, summary)

    def _observe_decision(self, decision: object) -> None:
        def observe_frame(frame: FeatureFrame) -> None:
            if frame.source != SOURCE_LOTTERY_IN:
                self.mapper.observe(frame)
                return

            was_stalled = self._mic_stall_detector.stalled
            if was_stalled:
                self._mic_stall_detector.observe(frame)
                if not self._mic_stall_detector.stalled:
                    # Resume only with the first changed/pitched frame, never
                    # by feeding the repeated stall frames as fresh evidence.
                    self.mapper.observe(frame)
                return

            self.mapper.observe(frame)
            self._mic_stall_detector.observe(frame)

        if isinstance(decision, FeatureFrame):
            observe_frame(decision)
            return
        if not isinstance(decision, FeatureDecision):
            # A structurally compatible receiver is permitted for tests.
            accepted = getattr(decision, "accepted", False)
            frame = getattr(decision, "frame", None)
        else:
            accepted = decision.accepted
            frame = decision.frame
        if accepted:
            if not isinstance(frame, FeatureFrame):
                raise AnalysisServiceError("invalid_receiver_decision")
            observe_frame(frame)

    def run(
        self,
        *,
        stop_event: Any | None = None,
        max_runtime_seconds: float | None = None,
        bind_receiver: bool = True,
    ) -> None:
        """Run until stopped or bounded runtime expires, then close the receiver."""
        if stop_event is None:
            stop_event = threading.Event()
        is_set = getattr(stop_event, "is_set", None)
        if not callable(is_set):
            raise AnalysisServiceError("invalid_stop_event")
        runtime = (
            None
            if max_runtime_seconds is None
            else _finite_number(
                max_runtime_seconds, "invalid_max_runtime"
            )
        )
        if runtime is not None and runtime <= 0:
            raise AnalysisServiceError("invalid_max_runtime")
        poll = getattr(self.receiver, "poll", None)
        if not callable(poll):
            raise AnalysisServiceError("invalid_receiver")

        close = getattr(self.receiver, "close", None)
        self.exit_reason = "normal"
        try:
            clear_stop_file(
                "analysis_service",
                repo_root=self.repo_root,
                stop_file_path=self.stop_file_path,
            )
        except RunControlError as exc:
            print(f"analysis service stop control rejected: {exc}", file=sys.stderr)
            self._control_error_logged = True

        def file_stop_requested() -> bool:
            try:
                return stop_requested(
                    "analysis_service",
                    repo_root=self.repo_root,
                    stop_file_path=self.stop_file_path,
                )
            except RunControlError as exc:
                if not self._control_error_logged:
                    print(
                        f"analysis service stop control rejected: {exc}",
                        file=sys.stderr,
                    )
                    self._control_error_logged = True
                return False

        try:
            if bind_receiver:
                bind = getattr(self.receiver, "bind", None)
                if callable(bind):
                    bind()

            started_at = self._monotonic_now()
            deadline = None if runtime is None else started_at + runtime
            next_evaluation = started_at
            last_clock = started_at
            last_publish: float | None = None

            while not is_set():
                if file_stop_requested():
                    self.exit_reason = "stop-file"
                    break
                now = self._monotonic_now()
                if now < last_clock:
                    raise AnalysisServiceError("monotonic_clock_regressed")
                last_clock = now
                if deadline is not None and now >= deadline:
                    break

                if now >= next_evaluation:
                    state = self.mapper.evaluate(now)
                    tempo_source = self._evaluate_tempo_source(state)
                    tempo_signature = self._tempo_source_signature(
                        tempo_source
                    )
                    should_publish = (
                        last_publish is None
                        or bool(state.changed)
                        or now - last_publish >= self.publish_interval_seconds
                        or tempo_signature
                        != self._last_published_tempo_signature
                    )
                    if should_publish:
                        self._publish(
                            state,
                            now,
                            tempo_source=tempo_source,
                        )
                        self._last_published_tempo_signature = tempo_signature
                        last_publish = self._monotonic_now()

                    missed_intervals = (
                        math.floor(
                            (now - next_evaluation)
                            / self.evaluation_interval_seconds
                        )
                        + 1
                    )
                    next_evaluation += (
                        missed_intervals * self.evaluation_interval_seconds
                    )
                    continue

                wait = min(
                    self.poll_interval_seconds,
                    1.0,
                    next_evaluation - now,
                )
                if deadline is not None:
                    wait = min(wait, deadline - now)
                if wait <= 0:
                    continue
                decision = poll(timeout=wait)
                if decision is not None:
                    self._observe_decision(decision)
        finally:
            if callable(close):
                try:
                    close()
                except Exception as exc:
                    print(
                        "analysis service receiver close failed: "
                        f"{type(exc).__name__}",
                        file=sys.stderr,
                    )
            if self.exit_reason == "stop-file":
                try:
                    remove_stop_file(
                        "analysis_service",
                        repo_root=self.repo_root,
                        stop_file_path=self.stop_file_path,
                    )
                except RunControlError as exc:
                    print(
                        f"analysis service stop control cleanup failed: {exc}",
                        file=sys.stderr,
                    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Receive derived feature OSC on 127.0.0.1 and publish a bounded "
            "local summary."
        )
    )
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"loopback UDP port (default: {DEFAULT_PORT}; 0 selects an ephemeral port)",
    )
    parser.add_argument(
        "--summary",
        default=str(DEFAULT_SUMMARY_PATH),
        help="summary path, confined to repository tmp/live-analysis/",
    )
    parser.add_argument(
        "--run-seconds",
        type=float,
        default=None,
        help="optional bounded runtime, useful for supervised or test runs",
    )
    parser.add_argument(
        "--operator-config",
        default=str(DEFAULT_OPERATOR_CONFIG_PATH),
        help=(
            "operator tempo config JSON under tmp/live-analysis/ "
            "(default: tmp/live-analysis/operator.json)"
        ),
    )
    parser.add_argument(
        "--pitch-mode",
        choices=("measured", "constructed"),
        default="measured",
        help=(
            "operator-selected pitch interpretation (default: measured; "
            "measured classes are never snapped)"
        ),
    )
    parser.add_argument(
        "--pitch-set",
        default=None,
        help=(
            "registered constructed-set ID; required with constructed mode "
            "and invalid with measured mode"
        ),
    )
    parser.add_argument(
        "--pitch-set-file",
        default=None,
        help=(
            "strict euterpe.pitch-sets/1 JSON under docs/ or "
            "tmp/live-analysis/ to register additional named sets"
        ),
    )
    parser.add_argument(
        "--tempo-source",
        choices=("manual", "measured", "measured-within-band"),
        default=None,
        help="operator tempo source; unset resolves from --manual-bpm or operator.json",
    )
    parser.add_argument(
        "--manual-bpm",
        type=float,
        default=None,
        help="operator reference tempo in BPM (20–999)",
    )
    parser.add_argument(
        "--band-percent",
        type=float,
        default=None,
        help="operator tolerance around manual BPM for measured-within-band (0–20%%)",
    )
    parser.add_argument(
        "--band-confidence",
        type=float,
        default=None,
        help="separate in-band confidence threshold (default: 0.25)",
    )
    parser.add_argument(
        "--macro-allowlist",
        default=None,
        help=(
            "explicit owner allowlist JSON under docs/ or "
            "tmp/live-analysis/; omitted means disabled"
        ),
    )
    parser.add_argument(
        "--current-values",
        default=None,
        help=(
            "fresh macro-layer current-values JSON under "
            "tmp/live-analysis/; omitted means no candidates"
        ),
    )
    return parser


def main(
    argv: list[str] | None = None,
    *,
    stop_file_path: str | os.PathLike[str] = DEFAULT_STOP_FILE_PATH,
    ledger_path: str | os.PathLike[str] = DEFAULT_LEDGER_PATH,
) -> int:
    """Run the loopback-only CLI; SIGINT/SIGTERM close the UDP receiver."""
    args = _parser().parse_args(argv)
    stop_event = threading.Event()
    previous_handlers: dict[int, Any] = {}
    service: AnalysisService | None = None
    exit_reason = "normal"

    def request_shutdown(_signum: int, _frame: Any) -> None:
        stop_event.set()

    try:
        tempo_source_overrides = TempoSourceOverrides(
            tempo_source=args.tempo_source,
            manual_bpm=args.manual_bpm,
            band_percent=args.band_percent,
            band_confidence=args.band_confidence,
        )
        pitch_set_registry = (
            DEFAULT_PITCH_SET_REGISTRY
            if args.pitch_set_file is None
            else load_pitch_sets(
                args.pitch_set_file,
                repo_root=_REPO_ROOT,
            )
        )
        mapper = AnalysisMapper(
            MapperConfig(
                pitch_mode=args.pitch_mode,
                pitch_set_id=args.pitch_set,
                pitch_set_registry=pitch_set_registry,
            )
        )
        receiver = AnalysisFeatureReceiver(host=LOOPBACK_HOST, port=args.port)
        macro_allowlist = load_allowlist(
            args.macro_allowlist,
            repo_root=_REPO_ROOT,
        )
        service = AnalysisService(
            receiver,
            mapper,
            summary_path=args.summary,
            operator_config_path=args.operator_config,
            tempo_source_overrides=tempo_source_overrides,
            macro_allowlist=macro_allowlist,
            current_values_path=args.current_values,
            stop_file_path=stop_file_path,
        )
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                previous_handlers[sig] = signal.signal(sig, request_shutdown)
            except ValueError:
                # Signal handlers are only available from the main thread.
                continue
        service.run(
            stop_event=stop_event,
            max_runtime_seconds=args.run_seconds,
            bind_receiver=True,
        )
        exit_reason = service.exit_reason
    except (
        AnalysisServiceError,
        AnalysisMapperError,
        PitchSetError,
        TempoSourceConfigError,
        ValueError,
        OSError,
    ) as exc:
        code = getattr(exc, "code", None)
        if code is None and isinstance(exc, AnalysisMapperError):
            code = str(exc)
        if not isinstance(code, str):
            code = str(exc)[:120] or "analysis_service_failed"
        print(f"analysis service failed: {code}", file=sys.stderr)
        return 2
    finally:
        for sig, handler in previous_handlers.items():
            signal.signal(sig, handler)
    if exit_reason == "stop-file":
        ledger = ChanceLedger(ledger_path)
        if not ledger.append(
            "status",
            {
                "t": time.time(),
                "phase": "analysis_service",
                "event": "exit",
                "reason": "stop-file",
            },
        ):
            print("analysis service ledger status write failed", file=sys.stderr)
        print(
            json.dumps(
                {"event": "exit", "reason": "stop-file"},
                sort_keys=True,
                separators=(",", ":"),
            ),
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
