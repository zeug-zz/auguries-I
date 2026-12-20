"""Offline validity and bounds policy for one cleaned ORTF capture ring.

This module stores only frame-range metadata; it is not an audio buffer and
does not connect or route audio.  A caller reports contiguous cleaned-output
blocks, splitting blocks whenever validity changes.  Healthy zero-valued
reference blocks are valid; unavailable reference or invalid processor output
breaks the current valid interval.  There is deliberately no raw-input API.

Capture cues use the raw input frame clock.  For a measured causal processor
latency of D frames, the selected ring endpoint is ``cue_endpoint + D``.  A
caller may retry the same cue while the cleaned stream advances; no capture is
ready until the ring has emitted that endpoint.  Epoch, rate, generation and
validity checks then ensure the selected half-open window cannot cross a fault
or stream discontinuity, including when its circular-ring indices wrap.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from numbers import Real
from typing import Iterable


PRE_ROLL_SECONDS = 12
MAX_CAPTURE_SECONDS = 9
MAX_CAPTURE_BYTES = 4 * 1024 * 1024
WAV_HEADER_BUDGET_BYTES = 1_024
STEREO_INT24_FRAME_BYTES = 2 * 3

CLEANED_CAPTURE_SCHEMA = "euterpe.cleaned-capture/1"
CLEANED_CAPTURE_LABEL = "cleaned"
CLEANED_CAPTURE_SOURCE = "cleaned_ortf_residual"
CLEANED_CAPTURE_CHANNELS = 2
CLEANED_CAPTURE_BITS_PER_SAMPLE = 24
CLEANED_CAPTURE_SAMPLE_FORMAT = "pcm_s24le"


class CapturePolicyError(ValueError):
    """A malformed policy input with a stable, content-free error code."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _strict_nonnegative_int(value: object, code: str) -> int:
    if type(value) is not int or value < 0:
        raise CapturePolicyError(code)
    return value


def _strict_positive_int(value: object, code: str) -> int:
    if type(value) is not int or value <= 0:
        raise CapturePolicyError(code)
    return value


def _epoch(value: object) -> str:
    if type(value) is not str or not value.strip():
        raise CapturePolicyError("invalid_epoch")
    return value


def _seconds(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise CapturePolicyError("invalid_duration")
    try:
        seconds = float(value)
    except (OverflowError, TypeError, ValueError):
        raise CapturePolicyError("invalid_duration") from None
    if not math.isfinite(seconds) or seconds <= 0:
        raise CapturePolicyError("invalid_duration")
    if seconds > MAX_CAPTURE_SECONDS:
        raise CapturePolicyError("duration_exceeds_limit")
    return seconds


@dataclass(frozen=True, slots=True)
class FrameInterval:
    """A half-open frame interval in one caller-defined stream coordinate."""

    start_frame: int
    end_frame_exclusive: int

    def __post_init__(self) -> None:
        start = _strict_nonnegative_int(self.start_frame, "invalid_interval")
        end = _strict_positive_int(
            self.end_frame_exclusive, "invalid_interval"
        )
        if end <= start:
            raise CapturePolicyError("invalid_interval")

    def intersects(self, start_frame: int, end_frame_exclusive: int) -> bool:
        return (
            self.start_frame < end_frame_exclusive
            and start_frame < self.end_frame_exclusive
        )

    def contains(self, frame: int) -> bool:
        return self.start_frame <= frame < self.end_frame_exclusive


@dataclass(frozen=True, slots=True)
class CaptureExportMetadata:
    """The stable identity/format contract to attach to a cleaned export."""

    sample_rate_hz: int
    schema: str = CLEANED_CAPTURE_SCHEMA
    label: str = CLEANED_CAPTURE_LABEL
    source: str = CLEANED_CAPTURE_SOURCE
    channels: int = CLEANED_CAPTURE_CHANNELS
    bits_per_sample: int = CLEANED_CAPTURE_BITS_PER_SAMPLE
    sample_format: str = CLEANED_CAPTURE_SAMPLE_FORMAT

    def __post_init__(self) -> None:
        _strict_positive_int(self.sample_rate_hz, "invalid_sample_rate")
        if (
            self.schema != CLEANED_CAPTURE_SCHEMA
            or self.label != CLEANED_CAPTURE_LABEL
            or self.source != CLEANED_CAPTURE_SOURCE
            or self.channels != CLEANED_CAPTURE_CHANNELS
            or self.bits_per_sample != CLEANED_CAPTURE_BITS_PER_SAMPLE
            or self.sample_format != CLEANED_CAPTURE_SAMPLE_FORMAT
        ):
            raise CapturePolicyError("invalid_capture_metadata")

    def as_dict(self) -> dict[str, str | int]:
        return {
            "schema": self.schema,
            "label": self.label,
            "source": self.source,
            "sample_rate_hz": self.sample_rate_hz,
            "channels": self.channels,
            "bits_per_sample": self.bits_per_sample,
            "sample_format": self.sample_format,
        }


@dataclass(frozen=True, slots=True)
class ValidityObservation:
    """Validity result for one reported cleaned-output block."""

    valid: bool
    generation: int
    interval: FrameInterval | None
    ring_origin_frame: int | None
    reason: str | None = None
    reset_reason: str | None = None


@dataclass(frozen=True, slots=True)
class CaptureDecision:
    """Pending, rejected, or ready selection from the existing circular ring.

    ``ring_start_frame`` is the physical index after rebasing index zero to
    ``ring_origin_frame`` on the current stream start/reset.
    """

    status: str
    reason: str | None
    raw_cue_endpoint_frame: int
    cleaned_endpoint_frame: int | None
    ready_after_frame: int | None
    start_frame: int | None
    end_frame_exclusive: int | None
    frame_count: int
    payload_bytes: int
    bounded_file_bytes: int
    ring_capacity_frames: int | None
    ring_origin_frame: int | None
    ring_start_frame: int | None
    first_segment_frames: int
    second_segment_frames: int
    metadata: CaptureExportMetadata | None

    @property
    def ready(self) -> bool:
        return self.status == "ready"


class CleanedCapturePolicy:
    """Track one stream's valid suffix and plan safe windows without audio data.

    Each call to :meth:`observe_block` describes a constant-validity block of
    *emitted cleaned output* frames.  The supplied frame indices are monotonic
    within an epoch unless a discontinuity is being reported.  A reset starts
    a new validity generation. The consumer MUST rebase the one existing
    rolling ring at each stream start/reset so physical ring index zero
    corresponds to that reset block's ``start_frame``; returned ring indices
    are offsets from this origin. It must not reuse cue/ring mappings from an
    older generation. The ring may be reset/resized in place, never duplicated.
    """

    __slots__ = (
        "_epoch",
        "_sample_rate_hz",
        "_expected_next_frame",
        "_latest_frame_exclusive",
        "_ring_origin_frame",
        "_valid_interval",
        "_generation",
    )

    def __init__(self) -> None:
        self._epoch: str | None = None
        self._sample_rate_hz: int | None = None
        self._expected_next_frame: int | None = None
        self._latest_frame_exclusive: int | None = None
        self._ring_origin_frame: int | None = None
        self._valid_interval: FrameInterval | None = None
        self._generation = 0

    @property
    def epoch(self) -> str | None:
        return self._epoch

    @property
    def sample_rate_hz(self) -> int | None:
        return self._sample_rate_hz

    @property
    def latest_frame_exclusive(self) -> int | None:
        return self._latest_frame_exclusive

    @property
    def valid_interval(self) -> FrameInterval | None:
        return self._valid_interval

    @property
    def generation(self) -> int:
        return self._generation

    def observe_block(
        self,
        start_frame: int,
        frame_count: int,
        *,
        epoch: str,
        sample_rate_hz: int,
        reference_healthy: bool,
        processor_output_valid: bool,
    ) -> ValidityObservation:
        """Record a block's health; no audio samples are accepted or retained.

        An all-zero reference is still healthy when ``reference_healthy`` is
        true.  The flags are explicit producer facts, so zero signal cannot be
        mistaken for a failed reference.  A caller must split a block at every
        within-block health transition to identify affected frames exactly.
        The producer must report latency-padding frames as processor-invalid
        and mark every emitted output frame affected by a reference/processor
        fault invalid, including the processor's window/overlap-add tail. This
        policy does not infer the processor's padding or tail length.
        When ``reset_reason`` is non-null, the consumer rebases the existing
        ring before appending this block and uses ``ring_origin_frame`` as its
        absolute frame coordinate for physical index zero.
        """
        start = _strict_nonnegative_int(start_frame, "invalid_frame_range")
        count = _strict_positive_int(frame_count, "invalid_frame_range")
        rate = _strict_positive_int(sample_rate_hz, "invalid_sample_rate")
        stream_epoch = _epoch(epoch)
        if type(reference_healthy) is not bool:
            raise CapturePolicyError("invalid_reference_health")
        if type(processor_output_valid) is not bool:
            raise CapturePolicyError("invalid_processor_health")
        end = start + count

        reset_reason = None
        if self._epoch is None:
            reset_reason = "stream_start"
        elif stream_epoch != self._epoch:
            reset_reason = "epoch_changed"
        elif rate != self._sample_rate_hz:
            reset_reason = "sample_rate_changed"
        elif start != self._expected_next_frame:
            reset_reason = "discontinuity"

        if reset_reason is not None:
            if self._epoch is not None:
                self._generation += 1
            self._valid_interval = None
            self._ring_origin_frame = start

        fault_reason = None
        if not reference_healthy and not processor_output_valid:
            fault_reason = "reference_and_processor_invalid"
        elif not reference_healthy:
            fault_reason = "reference_unavailable"
        elif not processor_output_valid:
            fault_reason = "processor_output_invalid"

        if fault_reason is not None:
            if self._valid_interval is not None:
                self._generation += 1
            self._valid_interval = None
        elif self._valid_interval is None:
            self._valid_interval = FrameInterval(start, end)
        else:
            self._valid_interval = FrameInterval(
                self._valid_interval.start_frame, end
            )

        self._epoch = stream_epoch
        self._sample_rate_hz = rate
        self._expected_next_frame = end
        self._latest_frame_exclusive = end
        if self._ring_origin_frame is None:
            self._ring_origin_frame = start

        return ValidityObservation(
            valid=fault_reason is None,
            generation=self._generation,
            interval=self._valid_interval,
            ring_origin_frame=self._ring_origin_frame,
            reason=fault_reason,
            reset_reason=reset_reason,
        )

    def plan_capture(
        self,
        raw_cue_endpoint_frame: int,
        requested_seconds: float,
        *,
        raw_epoch: str,
        raw_sample_rate_hz: int,
        raw_generation: int,
        measured_processing_delay_frames: int,
        existing_ring_frame_count: int,
        inhibited_intervals: Iterable[FrameInterval] = (),
    ) -> CaptureDecision:
        """Map a raw cue to a delayed cleaned-ring endpoint using causal wait.

        The output endpoint is ``raw cue endpoint + measured delay``.  If that
        frame has not yet been emitted, the result is ``pending`` and the
        caller retries the same cue/epoch/generation after the stream advances.
        A successful selection must fit the current 12-second ring, one
        uninterrupted valid interval, the 9-second limit and the WAV byte cap.
        ``existing_ring_frame_count`` must be the measured frame count of that
        one existing ring, not a request to allocate or emulate a buffer.

        ``inhibited_intervals`` are half-open intervals in the **raw input
        frame coordinate**, covering returned playback and its acoustic tail.
        They must belong to the cue's raw epoch/rate coordinate. A cue inside
        one is blocked. The cleaned ring window
        ``[cue + delay - frames, cue + delay)`` maps back to raw input frames as
        ``[cue - frames, cue)``; any overlap with an inhibit interval blocks
        export even after playback itself has stopped.
        """
        cue = _strict_nonnegative_int(
            raw_cue_endpoint_frame, "invalid_cue_endpoint"
        )
        duration = _seconds(requested_seconds)
        delay = _strict_nonnegative_int(
            measured_processing_delay_frames, "invalid_processing_delay"
        )
        cue_epoch = _epoch(raw_epoch)
        cue_rate = _strict_positive_int(
            raw_sample_rate_hz, "invalid_sample_rate"
        )
        cue_generation = _strict_nonnegative_int(
            raw_generation, "invalid_generation"
        )
        observed_ring_frames = _strict_positive_int(
            existing_ring_frame_count, "invalid_ring_capacity"
        )
        try:
            blocks = tuple(inhibited_intervals)
        except TypeError:
            raise CapturePolicyError("invalid_inhibit_intervals") from None
        if any(type(block) is not FrameInterval for block in blocks):
            raise CapturePolicyError("invalid_inhibit_intervals")

        rate = self._sample_rate_hz
        if rate is None:
            return self._unavailable(cue, "cleaned_stream_unavailable")
        metadata = CaptureExportMetadata(sample_rate_hz=rate)
        ring_capacity = PRE_ROLL_SECONDS * rate
        requested_frames = math.floor(duration * rate)
        if requested_frames <= 0:
            raise CapturePolicyError("duration_below_one_frame")
        size_limited_frames = (
            MAX_CAPTURE_BYTES - WAV_HEADER_BUDGET_BYTES
        ) // STEREO_INT24_FRAME_BYTES
        frame_count = min(
            requested_frames,
            MAX_CAPTURE_SECONDS * rate,
            size_limited_frames,
        )
        payload_bytes = frame_count * STEREO_INT24_FRAME_BYTES
        bounded_file_bytes = payload_bytes + WAV_HEADER_BUDGET_BYTES
        endpoint = cue + delay

        if cue_epoch != self._epoch:
            return self._unavailable(
                cue,
                "stream_epoch_changed",
                endpoint=endpoint,
                frame_count=frame_count,
                payload_bytes=payload_bytes,
                file_bytes=bounded_file_bytes,
                ring_capacity=ring_capacity,
                metadata=metadata,
            )
        if cue_rate != rate:
            return self._unavailable(
                cue,
                "sample_rate_changed",
                endpoint=endpoint,
                frame_count=frame_count,
                payload_bytes=payload_bytes,
                file_bytes=bounded_file_bytes,
                ring_capacity=ring_capacity,
                metadata=metadata,
            )
        if cue_generation != self._generation:
            return self._unavailable(
                cue,
                "stream_generation_changed",
                endpoint=endpoint,
                frame_count=frame_count,
                payload_bytes=payload_bytes,
                file_bytes=bounded_file_bytes,
                ring_capacity=ring_capacity,
                metadata=metadata,
            )
        if observed_ring_frames != ring_capacity:
            return self._unavailable(
                cue,
                "pre_roll_capacity_mismatch",
                endpoint=endpoint,
                frame_count=frame_count,
                payload_bytes=payload_bytes,
                file_bytes=bounded_file_bytes,
                ring_capacity=ring_capacity,
                metadata=metadata,
            )

        start = endpoint - frame_count
        raw_start = start - delay
        for interval in blocks:
            if interval.contains(cue):
                return self._unavailable(
                    cue,
                    "capture_inhibited",
                    endpoint=endpoint,
                    start=start,
                    frame_count=frame_count,
                    payload_bytes=payload_bytes,
                    file_bytes=bounded_file_bytes,
                    ring_capacity=ring_capacity,
                    metadata=metadata,
                )
            if interval.intersects(raw_start, cue):
                return self._unavailable(
                    cue,
                    "pre_roll_contaminated",
                    endpoint=endpoint,
                    start=start,
                    frame_count=frame_count,
                    payload_bytes=payload_bytes,
                    file_bytes=bounded_file_bytes,
                    ring_capacity=ring_capacity,
                    metadata=metadata,
                )

        latest = self._latest_frame_exclusive
        if latest is None:
            return self._unavailable(
                cue,
                "cleaned_stream_unavailable",
                endpoint=endpoint,
                frame_count=frame_count,
                payload_bytes=payload_bytes,
                file_bytes=bounded_file_bytes,
                ring_capacity=ring_capacity,
                metadata=metadata,
            )
        if latest < endpoint:
            return CaptureDecision(
                status="pending",
                reason="processing_delay_pending",
                raw_cue_endpoint_frame=cue,
                cleaned_endpoint_frame=endpoint,
                ready_after_frame=endpoint,
                start_frame=start,
                end_frame_exclusive=endpoint,
                frame_count=frame_count,
                payload_bytes=payload_bytes,
                bounded_file_bytes=bounded_file_bytes,
                ring_capacity_frames=ring_capacity,
                ring_origin_frame=self._ring_origin_frame,
                ring_start_frame=None,
                first_segment_frames=0,
                second_segment_frames=0,
                metadata=metadata,
            )

        interval = self._valid_interval
        if interval is None:
            return self._unavailable(
                cue,
                "cleaned_stream_invalid",
                endpoint=endpoint,
                start=start,
                frame_count=frame_count,
                payload_bytes=payload_bytes,
                file_bytes=bounded_file_bytes,
                ring_capacity=ring_capacity,
                metadata=metadata,
            )

        ring_oldest = max(
            self._ring_origin_frame
            if self._ring_origin_frame is not None
            else latest - ring_capacity,
            latest - ring_capacity,
        )
        if start < ring_oldest:
            return self._unavailable(
                cue,
                "pre_roll_unavailable",
                endpoint=endpoint,
                start=start,
                frame_count=frame_count,
                payload_bytes=payload_bytes,
                file_bytes=bounded_file_bytes,
                ring_capacity=ring_capacity,
                metadata=metadata,
            )
        if (
            start < interval.start_frame
            or endpoint > interval.end_frame_exclusive
        ):
            return self._unavailable(
                cue,
                "window_crosses_invalid_samples",
                endpoint=endpoint,
                start=start,
                frame_count=frame_count,
                payload_bytes=payload_bytes,
                file_bytes=bounded_file_bytes,
                ring_capacity=ring_capacity,
                metadata=metadata,
            )

        ring_origin = self._ring_origin_frame
        if ring_origin is None:
            return self._unavailable(
                cue,
                "ring_origin_unavailable",
                endpoint=endpoint,
                start=start,
                frame_count=frame_count,
                payload_bytes=payload_bytes,
                file_bytes=bounded_file_bytes,
                ring_capacity=ring_capacity,
                metadata=metadata,
            )
        # Physical index zero is rebased to ring_origin_frame on each stream
        # start/reset; absolute frame modulo is wrong for nonzero origins.
        ring_start = (start - ring_origin) % ring_capacity
        first_segment = min(frame_count, ring_capacity - ring_start)
        second_segment = frame_count - first_segment
        return CaptureDecision(
            status="ready",
            reason=None,
            raw_cue_endpoint_frame=cue,
            cleaned_endpoint_frame=endpoint,
            ready_after_frame=endpoint,
            start_frame=start,
            end_frame_exclusive=endpoint,
            frame_count=frame_count,
            payload_bytes=payload_bytes,
            bounded_file_bytes=bounded_file_bytes,
            ring_capacity_frames=ring_capacity,
            ring_origin_frame=ring_origin,
            ring_start_frame=ring_start,
            first_segment_frames=first_segment,
            second_segment_frames=second_segment,
            metadata=metadata,
        )

    @staticmethod
    def _unavailable(
        cue: int,
        reason: str,
        *,
        endpoint: int | None = None,
        start: int | None = None,
        frame_count: int = 0,
        payload_bytes: int = 0,
        file_bytes: int = 0,
        ring_capacity: int | None = None,
        ring_origin: int | None = None,
        metadata: CaptureExportMetadata | None = None,
    ) -> CaptureDecision:
        return CaptureDecision(
            status="rejected",
            reason=reason,
            raw_cue_endpoint_frame=cue,
            cleaned_endpoint_frame=endpoint,
            ready_after_frame=endpoint,
            start_frame=start,
            end_frame_exclusive=endpoint,
            frame_count=frame_count,
            payload_bytes=payload_bytes,
            bounded_file_bytes=file_bytes,
            ring_capacity_frames=ring_capacity,
            ring_origin_frame=ring_origin,
            ring_start_frame=None,
            first_segment_frames=0,
            second_segment_frames=0,
            metadata=metadata,
        )
