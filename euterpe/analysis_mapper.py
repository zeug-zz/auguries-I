"""Pure, bounded mapping of derived audio features to musical evidence.

``AnalysisMapper`` consumes validated :class:`FeatureFrame` values and never
reads a clock, performs I/O, or uses randomness. Callers supply monotonic
timestamps in each frame and to :meth:`evaluate`.

The default measurement window is 2 seconds, with up to 64 recent onset IOIs
retained across a 15-second tempo window. Tempo needs at least 8 distinct
onsets. Its confidence uses a least-squares period fit over inferred integer
beat positions, which averages frame-quantization error across a run rather
than treating adjacent frame-sized IOI differences as separate tempos. IOI
consistency allows one configurable frame quantum (100 ms by default), plus
the expected accumulated beat jitter. Onset-phase concentration is squared
and multiplied by the consistent-IOI fraction, with an onset-count factor
ramping from 0.80 at 8 events to 1.0 at 10. At least four IOIs and 60% of the
intervals must fit, and periods at or below two frame quanta receive zero
confidence. Only after this fit does the reported BPM fold by octaves into
50--180. This avoids treating frame-grid-quantized random intervals as a
confident pulse. Tempo and pitch-class changes require confidence
>= 0.70 for 3 consecutive evaluations of the same candidate; confidence
below 0.45 resets a pending candidate and holds (never clears) the last
accepted value. Values in between preserve the current state. Loudness,
brightness, and density use a rolling-window median/count and may update at
the 0.70 threshold without the three-window gate.

Density is an inter-onset rate, computed as ``(onsets - 1) / (last - first)``
within the measurement window. Using the span between the first and last
onsets avoids the one-event edge bias from dividing a short or phase-shifted
onset count by the full configured window. It requires at least three onsets
spanning at least one second by default; shorter or thinner evidence reports
zero with low confidence.

Lottery In (mic source 0) and the Program Bus output tap (source 1) are
analyzed independently. Only fresh mic evidence can contribute to the combined
view or accepted tempo, pitch class, loudness, brightness, and density. Source
1 is retained for per-source raw reporting only; its loud, confident pitch or
onset stream must never cause Euterpe to analyse its own output as the room.
Mic evidence below the configurable -80 dBFS activity floor still reports its
non-periodic measurements but suppresses tempo and pitch candidates. Pitch
evidence is a salience-weighted 12-class histogram, not a chord claim.
Fractional MIDI pitches are rounded to the nearest semitone with
half-semitone ties upward. Measured mode accepts that raw class after the
confidence/stability gate. Constructed mode snaps the gated class to its
selected named pitch set, preserving the measured class separately. The
archived CC-ramp durations are not used as rhythm or tempo evidence.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import math
from statistics import median
from types import MappingProxyType
from typing import Mapping

from euterpe.analysis_features import (
    FeatureFrame,
    SOURCE_LOTTERY_IN,
    SOURCE_VOICE,
)
from euterpe.pitch_sets import (
    DEFAULT_PITCH_SET_REGISTRY,
    PitchSetRegistry,
)


_SOURCES = (SOURCE_LOTTERY_IN, SOURCE_VOICE)
_MEASURE_NAMES = frozenset(
    {"tempo", "pitch_class", "loudness", "brightness", "density"}
)
_MAX_FRAME_CAPACITY = 4096
_MAX_IOI_CAPACITY = 64
_MIN_ONSETS = 8
_MIN_PERIOD_QUANTA = 2.0
_MIN_CONSISTENT_IOIS = 4
_MIN_CONSISTENT_IOI_FRACTION = 0.60
_FULL_TEMPO_COUNT_EXTRA = 2
_MAX_BEAT_JITTER_FRACTION = 0.04
_PERIOD_FIT_ITERATIONS = 8
_MIN_DENSITY_ONSETS = 3
_MIN_DENSITY_SPAN_SECONDS = 1.0
_DEFAULT_ACTIVE_LOUDNESS_FLOOR_DB = -80.0
_PITCH_CLASS_COUNT = 12
_STABILITY_SCALE_DB = 18.0
_STABILITY_SCALE_HZ = 4000.0


class AnalysisMapperError(ValueError):
    """A stable, content-free configuration, time, or frame validation error."""


@dataclass(frozen=True)
class MapperConfig:
    """Bounded mapper defaults; all times are seconds on a monotonic clock."""

    window_seconds: float = 2.0
    tempo_window_seconds: float = 15.0
    freshness_seconds: float = 1.0
    min_onsets: int = _MIN_ONSETS
    max_ioi_intervals: int = 64
    min_bpm: float = 50.0
    max_bpm: float = 180.0
    accept_confidence: float = 0.70
    drop_confidence: float = 0.45
    stable_windows: int = 3
    tempo_tolerance: float = 0.03
    max_frames_per_source: int = 512
    frame_quantum_seconds: float = 0.1
    min_density_onsets: int = _MIN_DENSITY_ONSETS
    min_density_span_seconds: float = _MIN_DENSITY_SPAN_SECONDS
    active_loudness_floor_db: float = _DEFAULT_ACTIVE_LOUDNESS_FLOOR_DB
    pitch_mode: str = "measured"
    pitch_set_id: str | None = None
    pitch_set_registry: PitchSetRegistry = DEFAULT_PITCH_SET_REGISTRY

    def __post_init__(self) -> None:
        for name in (
            "window_seconds",
            "tempo_window_seconds",
            "freshness_seconds",
            "frame_quantum_seconds",
            "min_density_span_seconds",
            "active_loudness_floor_db",
            "min_bpm",
            "max_bpm",
            "accept_confidence",
            "drop_confidence",
            "tempo_tolerance",
        ):
            value = getattr(self, name)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise AnalysisMapperError("invalid_config")

        if (
            self.window_seconds <= 0
            or self.tempo_window_seconds <= 0
            or self.freshness_seconds <= 0
            or self.frame_quantum_seconds <= 0
            or self.min_density_span_seconds <= 0
            or not -120.0 <= self.active_loudness_floor_db <= 6.0
            or self.min_bpm <= 0
            or self.max_bpm <= self.min_bpm
            or not 0 < self.accept_confidence <= 1
            or not 0 <= self.drop_confidence < self.accept_confidence
            or not 0 <= self.tempo_tolerance < 1
        ):
            raise AnalysisMapperError("invalid_config")

        integer_settings = (
            ("min_onsets", self.min_onsets, _MIN_ONSETS, 65),
            ("max_ioi_intervals", self.max_ioi_intervals, 3, _MAX_IOI_CAPACITY),
            ("stable_windows", self.stable_windows, 1, 100),
            ("max_frames_per_source", self.max_frames_per_source, 4, _MAX_FRAME_CAPACITY),
            (
                "min_density_onsets",
                self.min_density_onsets,
                _MIN_DENSITY_ONSETS,
                _MAX_FRAME_CAPACITY,
            ),
        )
        for _name, value, lower, upper in integer_settings:
            if type(value) is not int or not lower <= value <= upper:
                raise AnalysisMapperError("invalid_config")
        if self.max_ioi_intervals < self.min_onsets - 1:
            raise AnalysisMapperError("invalid_config")
        if (
            type(self.pitch_mode) is not str
            or self.pitch_mode not in {"measured", "constructed"}
            or not isinstance(self.pitch_set_registry, PitchSetRegistry)
        ):
            raise AnalysisMapperError("invalid_config")
        if self.pitch_mode == "measured":
            if self.pitch_set_id is not None:
                raise AnalysisMapperError("invalid_config")
        elif (
            type(self.pitch_set_id) is not str
            or self.pitch_set_registry.get(self.pitch_set_id) is None
        ):
            raise AnalysisMapperError("invalid_config")


@dataclass(frozen=True)
class MeasureEstimate:
    """One raw estimate and the confidence/time supporting it."""

    value: float | int | None
    confidence: float
    observed_at: float | None


@dataclass(frozen=True)
class PitchClassEvidence:
    """Raw pitch-class evidence; it deliberately contains no chord label."""

    estimate: MeasureEstimate
    histogram: tuple[float, ...]
    top_pc: int | None


@dataclass(frozen=True)
class AnalysisEvidence:
    """Raw measure estimates for one source or the combined view."""

    tempo: MeasureEstimate
    pitch_class: PitchClassEvidence
    loudness: MeasureEstimate
    brightness: MeasureEstimate
    density: MeasureEstimate
    fresh: bool


@dataclass(frozen=True)
class AcceptedMeasures:
    """Last values admitted to the mapper's musical state."""

    tempo_bpm: float | None
    pitch_class: int | None
    loudness_db: float | None
    brightness_hz: float | None
    density_per_second: float | None


@dataclass(frozen=True)
class MapperState:
    """Immutable combined mapper snapshot returned by ``evaluate``."""

    raw: AnalysisEvidence
    accepted: AcceptedMeasures
    held: frozenset[str]
    changed: frozenset[str]
    stale: bool
    sources: Mapping[int, AnalysisEvidence]
    pitch_mode: str
    pitch_set_id: str | None
    pitch_set_provenance: str | None


@dataclass
class _CandidateGate:
    accepted: float | int | None = None
    candidate: float | int | None = None
    consecutive: int = 0


def _empty_pitch(observed_at: float | None) -> PitchClassEvidence:
    return PitchClassEvidence(
        estimate=MeasureEstimate(None, 0.0, observed_at),
        histogram=(0.0,) * _PITCH_CLASS_COUNT,
        top_pc=None,
    )


def _empty_evidence(
    observed_at: float | None = None, *, fresh: bool = False
) -> AnalysisEvidence:
    return AnalysisEvidence(
        tempo=MeasureEstimate(None, 0.0, observed_at),
        pitch_class=_empty_pitch(observed_at),
        loudness=MeasureEstimate(None, 0.0, observed_at),
        brightness=MeasureEstimate(None, 0.0, observed_at),
        density=MeasureEstimate(None, 0.0, observed_at),
        fresh=fresh,
    )


def _validate_now(now: object) -> float:
    if (
        isinstance(now, bool)
        or not isinstance(now, (int, float))
        or not math.isfinite(now)
    ):
        raise AnalysisMapperError("invalid_time")
    return float(now)


def _validate_frame(frame: FeatureFrame) -> float:
    if not isinstance(frame, FeatureFrame):
        raise AnalysisMapperError("invalid_frame")
    if (
        type(frame.sequence) is not int
        or frame.sequence < 0
        or type(frame.source) is not int
        or frame.source not in _SOURCES
        or type(frame.onset) is not int
        or frame.onset not in (0, 1)
    ):
        raise AnalysisMapperError("invalid_frame")

    numeric_fields = (
        frame.loudness_db,
        frame.brightness_hz,
        frame.pitch_midi,
        frame.pitch_salience,
        frame.received_at,
    )
    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        for value in numeric_fields
    ):
        raise AnalysisMapperError("invalid_frame")
    if (
        not -120.0 <= frame.loudness_db <= 6.0
        or not 0.0 <= frame.brightness_hz <= 24_000.0
        or not (
            frame.pitch_midi == -1.0
            or 0.0 <= frame.pitch_midi <= 127.0
        )
        or not 0.0 <= frame.pitch_salience <= 1.0
    ):
        raise AnalysisMapperError("invalid_frame")
    return float(frame.received_at)


def _confidence(value: float) -> float:
    return min(1.0, max(0.0, value))


def _stability(values: list[float], scale: float) -> float:
    center = median(values)
    mad = median([abs(value - center) for value in values])
    return 1.0 / (1.0 + mad / scale)


def _same_candidate(
    left: float | int,
    right: float | int,
    measure: str,
    tempo_tolerance: float,
) -> bool:
    if measure == "tempo":
        denominator = max(abs(float(left)), abs(float(right)), 1.0)
        return abs(float(left) - float(right)) / denominator <= tempo_tolerance
    return left == right


class AnalysisMapper:
    """Deterministic feature-to-musical-state mapper with fixed-size history."""

    def __init__(self, config: MapperConfig = MapperConfig()):
        if not isinstance(config, MapperConfig):
            raise AnalysisMapperError("invalid_config")
        self.config = config
        self._frames: dict[int, deque[FeatureFrame]] = {
            source: deque(maxlen=config.max_frames_per_source)
            for source in _SOURCES
        }
        self._onsets: dict[int, deque[float]] = {
            source: deque(maxlen=config.max_ioi_intervals + 1)
            for source in _SOURCES
        }
        self._gates = {
            "tempo": _CandidateGate(),
            "pitch_class": _CandidateGate(),
        }
        self._accepted_direct: dict[str, float | None] = {
            "loudness": None,
            "brightness": None,
            "density": None,
        }
        self._reported_tempo: float | None = None
        self._reported_pitch_class: int | None = None
        self._last_evaluated_at: float | None = None

    def observe(self, frame: FeatureFrame) -> None:
        """Retain one validated frame and its onset, if any.

        Duplicate/out-of-order sequences are rejected. A lower sequence may
        begin a new receiver epoch only after the prior source has been stale
        for at least the configured freshness period.
        """
        received_at = _validate_frame(frame)
        frames = self._frames[frame.source]
        reset_epoch = False
        if frames:
            previous = frames[-1]
            if received_at < previous.received_at:
                raise AnalysisMapperError("frame_time_regressed")
            if frame.sequence <= previous.sequence:
                reset_epoch = (
                    frame.sequence < previous.sequence
                    and received_at - previous.received_at
                    >= self.config.freshness_seconds
                )
                if not reset_epoch:
                    raise AnalysisMapperError("frame_sequence_not_increasing")

        if reset_epoch:
            # Do not let IOIs or pitch/loudness samples straddle a receiver
            # sequence epoch after its state has expired.
            frames.clear()
            self._onsets[frame.source].clear()
            for gate in self._gates.values():
                gate.candidate = None
                gate.consecutive = 0
        frames.append(frame)
        if frame.onset:
            onsets = self._onsets[frame.source]
            if not onsets or received_at > onsets[-1]:
                onsets.append(received_at)

    @property
    def buffered_frame_counts(self) -> Mapping[int, int]:
        """Return immutable per-source frame-buffer sizes for diagnostics."""
        return MappingProxyType(
            {source: len(frames) for source, frames in self._frames.items()}
        )

    @property
    def buffered_onset_counts(self) -> Mapping[int, int]:
        """Return immutable per-source onset-buffer sizes for diagnostics."""
        return MappingProxyType(
            {source: len(onsets) for source, onsets in self._onsets.items()}
        )

    def _fold_bpm(self, bpm: float) -> float:
        while bpm < self.config.min_bpm:
            bpm *= 2.0
        while bpm > self.config.max_bpm:
            bpm /= 2.0
        return bpm

    def _source_evidence(self, source: int, now: float) -> AnalysisEvidence:
        frames = self._frames[source]
        if not frames:
            return _empty_evidence()

        latest_at = float(frames[-1].received_at)
        age = now - latest_at
        fresh = 0.0 <= age < self.config.freshness_seconds
        if not fresh:
            return _empty_evidence(latest_at)

        window_start = now - self.config.window_seconds
        window_frames = [
            frame
            for frame in frames
            if window_start < frame.received_at <= now
        ]
        if not window_frames:
            return _empty_evidence(latest_at, fresh=True)

        freshness_factor = _confidence(
            1.0 - age / self.config.freshness_seconds
        )
        sample_factor = min(1.0, len(window_frames) / 4.0)
        observed_at = float(window_frames[-1].received_at)

        loudness_values = [float(frame.loudness_db) for frame in window_frames]
        brightness_values = [
            float(frame.brightness_hz) for frame in window_frames
        ]
        loudness = median(loudness_values)
        brightness = median(brightness_values)
        loudness_confidence = _confidence(
            sample_factor
            * _stability(loudness_values, _STABILITY_SCALE_DB)
            * freshness_factor
        )
        brightness_confidence = _confidence(
            sample_factor
            * _stability(brightness_values, _STABILITY_SCALE_HZ)
            * freshness_factor
        )

        onset_times_in_window: list[float] = []
        for frame in window_frames:
            onset_at = float(frame.received_at)
            if (
                frame.onset
                and (
                    not onset_times_in_window
                    or onset_at > onset_times_in_window[-1]
                )
            ):
                onset_times_in_window.append(onset_at)
        density = 0.0
        density_confidence = 0.0
        if len(onset_times_in_window) >= self.config.min_density_onsets:
            onset_span = (
                onset_times_in_window[-1] - onset_times_in_window[0]
            )
            if onset_span >= self.config.min_density_span_seconds:
                density = (len(onset_times_in_window) - 1) / onset_span
                density_confidence = _confidence(
                    sample_factor * freshness_factor
                )

        onset_start = now - self.config.tempo_window_seconds
        onset_times = [
            onset_at
            for onset_at in self._onsets[source]
            if onset_start < onset_at <= now
        ]
        tempo_observed_at = onset_times[-1] if onset_times else None
        tempo_value: float | None = None
        tempo_confidence = 0.0
        if len(onset_times) >= self.config.min_onsets:
            intervals = [
                right - left
                for left, right in zip(onset_times, onset_times[1:])
                if right > left
            ]
            if len(intervals) >= self.config.min_onsets - 1:
                # Start at the median IOI, then assign integer beat counts to
                # each gap and regress onset time against cumulative beat
                # position. This averages frame-quantization error across the
                # full run instead of interpreting alternating adjacent frame
                # multiples as separate tempos.
                unfolded_period = median(intervals)
                if unfolded_period > 0:
                    beat_multiples: list[int] = []
                    beat_positions = [0]
                    for _ in range(_PERIOD_FIT_ITERATIONS):
                        beat_multiples = [
                            max(
                                1,
                                math.floor(interval / unfolded_period + 0.5),
                            )
                            for interval in intervals
                        ]
                        beat_positions = [0]
                        for multiple in beat_multiples:
                            beat_positions.append(
                                beat_positions[-1] + multiple
                            )

                        mean_position = (
                            sum(beat_positions) / len(beat_positions)
                        )
                        mean_time = sum(onset_times) / len(onset_times)
                        position_variance = sum(
                            (position - mean_position) ** 2
                            for position in beat_positions
                        )
                        if position_variance <= 0:
                            break
                        fitted_period = sum(
                            (position - mean_position)
                            * (onset_at - mean_time)
                            for position, onset_at in zip(
                                beat_positions, onset_times
                            )
                        ) / position_variance
                        if fitted_period <= 0:
                            break
                        if abs(fitted_period - unfolded_period) < 1e-9:
                            unfolded_period = fitted_period
                            break
                        unfolded_period = fitted_period

                    # Reassign with the final period so consistency and phase
                    # confidence refer to the same fit.
                    beat_multiples = [
                        max(
                            1,
                            math.floor(interval / unfolded_period + 0.5),
                        )
                        for interval in intervals
                    ]
                    phase_angles = [
                        2.0
                        * math.pi
                        * (
                            (onset_at - onset_times[0])
                            % unfolded_period
                        )
                        / unfolded_period
                        for onset_at in onset_times
                    ]
                    phase_concentration = math.hypot(
                        sum(math.cos(angle) for angle in phase_angles),
                        sum(math.sin(angle) for angle in phase_angles),
                    ) / len(phase_angles)

                    consistent_iois = 0
                    for interval, beat_multiple in zip(
                        intervals, beat_multiples
                    ):
                        # Each observed onset is quantized within one frame,
                        # so an IOI differs from its unquantized value by at
                        # most one frame quantum. Per-beat timing variation
                        # adds a small tolerance that grows with skipped beats.
                        fit_tolerance = (
                            self.config.frame_quantum_seconds
                            + _MAX_BEAT_JITTER_FRACTION
                            * unfolded_period
                            * math.sqrt(beat_multiple)
                        )
                        if abs(
                            interval
                            - beat_multiple * unfolded_period
                        ) <= fit_tolerance:
                            consistent_iois += 1

                    consistent_fraction = (
                        consistent_iois / len(intervals)
                    )
                    minimum_consistent = min(
                        len(intervals),
                        max(
                            _MIN_CONSISTENT_IOIS,
                            math.ceil(
                                _MIN_CONSISTENT_IOI_FRACTION
                                * len(intervals)
                            ),
                        ),
                    )
                    resolution_factor = _confidence(
                        unfolded_period / self.config.frame_quantum_seconds
                        - _MIN_PERIOD_QUANTA
                    )
                    if consistent_iois >= minimum_consistent:
                        count_factor = min(
                            1.0,
                            len(onset_times)
                            / (
                                self.config.min_onsets
                                + _FULL_TEMPO_COUNT_EXTRA
                            ),
                        )
                        tempo_confidence = _confidence(
                            phase_concentration**2
                            * consistent_fraction
                            * count_factor
                            * resolution_factor
                            * freshness_factor
                        )
                    # Folding changes only the reported candidate. The fit
                    # above has been completed entirely in raw IOI space.
                    tempo_value = round(
                        self._fold_bpm(60.0 / unfolded_period), 1
                    )

        histogram = [0.0] * _PITCH_CLASS_COUNT
        saliences: list[float] = []
        pitch_observed_at: float | None = None
        for frame in window_frames:
            if frame.pitch_midi < 0 or frame.pitch_salience <= 0:
                continue
            nearest_semitone = math.floor(float(frame.pitch_midi) + 0.5)
            pitch_class = nearest_semitone % _PITCH_CLASS_COUNT
            salience = float(frame.pitch_salience)
            histogram[pitch_class] += salience
            saliences.append(salience)
            pitch_observed_at = float(frame.received_at)

        histogram_total = sum(histogram)
        top_pc: int | None = None
        pitch_value: int | None = None
        pitch_confidence = 0.0
        if histogram_total > 0 and saliences:
            top_pc = max(
                range(_PITCH_CLASS_COUNT),
                key=lambda pitch_class: (histogram[pitch_class], -pitch_class),
            )
            pitch_value = top_pc
            concentration = histogram[top_pc] / histogram_total
            pitch_support = min(1.0, len(saliences) / 4.0)
            mean_salience = sum(saliences) / len(saliences)
            pitch_confidence = _confidence(
                concentration
                * pitch_support
                * mean_salience
                * freshness_factor
            )

        return AnalysisEvidence(
            tempo=MeasureEstimate(
                tempo_value, tempo_confidence, tempo_observed_at
            ),
            pitch_class=PitchClassEvidence(
                estimate=MeasureEstimate(
                    pitch_value, pitch_confidence, pitch_observed_at
                ),
                histogram=tuple(histogram),
                top_pc=top_pc,
            ),
            loudness=MeasureEstimate(
                loudness, loudness_confidence, observed_at
            ),
            brightness=MeasureEstimate(
                brightness, brightness_confidence, observed_at
            ),
            density=MeasureEstimate(
                density, density_confidence, observed_at
            ),
            fresh=True,
        )

    def _combined_evidence(
        self,
        sources: Mapping[int, AnalysisEvidence],
    ) -> AnalysisEvidence:
        """Use Lottery In exclusively; source 1 is an analysis-only output tap."""
        mic = sources[SOURCE_LOTTERY_IN]
        if not mic.fresh:
            return mic
        if (
            mic.loudness.value is not None
            and mic.loudness.value >= self.config.active_loudness_floor_db
        ):
            return mic

        # Preserve mic level/brightness/density while suppressing pitch and
        # tempo when Lottery In is below its activity floor. The output tap is
        # never a fallback, even when it is fresh and much louder.
        observed_at = mic.loudness.observed_at
        return AnalysisEvidence(
            tempo=MeasureEstimate(None, 0.0, observed_at),
            pitch_class=_empty_pitch(observed_at),
            loudness=mic.loudness,
            brightness=mic.brightness,
            density=mic.density,
            fresh=True,
        )

    def _update_gated(
        self,
        measure: str,
        candidate: float | int | None,
        confidence: float,
        *,
        fresh: bool,
        advance_window: bool,
    ) -> bool:
        gate = self._gates[measure]
        if (
            not fresh
            or confidence < self.config.drop_confidence
            or candidate is None
        ):
            gate.candidate = None
            gate.consecutive = 0
            return gate.accepted is not None

        if confidence < self.config.accept_confidence:
            gate.candidate = None
            gate.consecutive = 0
            return gate.accepted is not None

        if gate.accepted is not None and _same_candidate(
            gate.accepted,
            candidate,
            measure,
            self.config.tempo_tolerance,
        ):
            gate.candidate = None
            gate.consecutive = 0
            return False

        if not advance_window:
            return gate.accepted is not None

        if gate.candidate is None or not _same_candidate(
            gate.candidate,
            candidate,
            measure,
            self.config.tempo_tolerance,
        ):
            gate.candidate = candidate
            gate.consecutive = 1
        else:
            gate.consecutive += 1

        if gate.consecutive >= self.config.stable_windows:
            gate.accepted = (
                round(float(candidate), 1)
                if measure == "tempo"
                else int(candidate)
            )
            gate.candidate = None
            gate.consecutive = 0
            return False
        return gate.accepted is not None

    def _update_direct(
        self,
        measure: str,
        estimate: MeasureEstimate,
        *,
        fresh: bool,
    ) -> tuple[bool, bool]:
        """Return (held, changed) for an ungated, confidence-bounded measure."""
        current = self._accepted_direct[measure]
        if (
            not fresh
            or estimate.confidence < self.config.accept_confidence
            or estimate.value is None
        ):
            return current is not None, False

        value = float(estimate.value)
        changed = current != value
        self._accepted_direct[measure] = value
        return False, changed

    def evaluate(self, now: float) -> MapperState:
        """Return an immutable raw/accepted snapshot at explicit monotonic time."""
        timestamp = _validate_now(now)
        if (
            self._last_evaluated_at is not None
            and timestamp < self._last_evaluated_at
        ):
            raise AnalysisMapperError("time_regressed")
        advance_window = (
            self._last_evaluated_at is None
            or timestamp > self._last_evaluated_at
        )
        self._last_evaluated_at = timestamp

        source_evidence = {
            source: self._source_evidence(source, timestamp)
            for source in _SOURCES
        }
        sources = MappingProxyType(source_evidence)
        raw = self._combined_evidence(sources)
        fresh = raw.fresh
        selected_pitch_set = (
            None
            if self.config.pitch_set_id is None
            else self.config.pitch_set_registry.get(self.config.pitch_set_id)
        )
        if (
            self.config.pitch_mode == "constructed"
            and selected_pitch_set is None
        ):
            raise AnalysisMapperError("invalid_config")
        stale = not fresh
        changed: set[str] = set()
        held: set[str] = set()

        tempo_candidate = raw.tempo.value
        if self._update_gated(
            "tempo",
            tempo_candidate,
            raw.tempo.confidence,
            fresh=fresh,
            advance_window=advance_window,
        ):
            held.add("tempo")
        elif self._gates["tempo"].accepted is not None and (
            raw.tempo.value is None
            or raw.tempo.confidence < self.config.accept_confidence
        ):
            held.add("tempo")
        if (
            self._gates["tempo"].accepted is not None
            and tempo_candidate is not None
            and raw.tempo.confidence >= self.config.accept_confidence
            and _same_candidate(
                self._gates["tempo"].accepted,
                tempo_candidate,
                "tempo",
                self.config.tempo_tolerance,
            )
        ):
            held.discard("tempo")
        if (
            self._gates["tempo"].accepted is not None
            and self._gates["tempo"].accepted != getattr(
                self, "_reported_tempo"
            )
        ):
            changed.add("tempo")
            self._reported_tempo = self._gates["tempo"].accepted

        # Gate the measured class itself; a constructed-set snap happens only
        # after this unchanged confidence/stability/hysteresis decision.
        pitch_candidate = raw.pitch_class.estimate.value
        if self._update_gated(
            "pitch_class",
            pitch_candidate,
            raw.pitch_class.estimate.confidence,
            fresh=fresh,
            advance_window=advance_window,
        ):
            held.add("pitch_class")
        elif self._gates["pitch_class"].accepted is not None and (
            pitch_candidate is None
            or raw.pitch_class.estimate.confidence
            < self.config.accept_confidence
        ):
            held.add("pitch_class")
        if (
            self._gates["pitch_class"].accepted is not None
            and pitch_candidate is not None
            and raw.pitch_class.estimate.confidence
            >= self.config.accept_confidence
            and pitch_candidate == self._gates["pitch_class"].accepted
        ):
            held.discard("pitch_class")
        accepted_raw_pitch = self._gates["pitch_class"].accepted
        accepted_pitch_class: int | None = None
        if accepted_raw_pitch is not None:
            if self.config.pitch_mode == "measured":
                accepted_pitch_class = int(accepted_raw_pitch)
            else:
                if selected_pitch_set is None:
                    raise AnalysisMapperError("invalid_config")
                accepted_pitch_class = selected_pitch_set.nearest_class(
                    int(accepted_raw_pitch)
                )
        if (
            accepted_pitch_class is not None
            and accepted_pitch_class != self._reported_pitch_class
        ):
            changed.add("pitch_class")
            self._reported_pitch_class = accepted_pitch_class

        direct_fields = (
            ("loudness", raw.loudness),
            ("brightness", raw.brightness),
            ("density", raw.density),
        )
        for name, estimate in direct_fields:
            was_held, was_changed = self._update_direct(
                name, estimate, fresh=fresh
            )
            if was_held:
                held.add(name)
            if was_changed:
                changed.add(name)
            if (
                self._accepted_direct[name] is not None
                and fresh
                and estimate.confidence >= self.config.accept_confidence
            ):
                held.discard(name)

        if stale:
            held.update(_MEASURE_NAMES)

        accepted = AcceptedMeasures(
            tempo_bpm=(
                float(self._gates["tempo"].accepted)
                if self._gates["tempo"].accepted is not None
                else None
            ),
            pitch_class=accepted_pitch_class,
            loudness_db=self._accepted_direct["loudness"],
            brightness_hz=self._accepted_direct["brightness"],
            density_per_second=self._accepted_direct["density"],
        )
        return MapperState(
            raw=raw,
            accepted=accepted,
            held=frozenset(held),
            changed=frozenset(changed),
            stale=stale,
            sources=sources,
            pitch_mode=self.config.pitch_mode,
            pitch_set_id=self.config.pitch_set_id,
            pitch_set_provenance=(
                None if selected_pitch_set is None else selected_pitch_set.provenance
            ),
        )
