"""Pure planning for bounded, explicitly cued Lottery In captures."""

import math
from dataclasses import dataclass
from numbers import Real

from euterpe.capture import MAX_CAPTURE_BYTES, MAX_CAPTURE_DURATION_MS


HEADER_MARGIN_BYTES = 4_096


class CapturePlanError(ValueError):
    """A capture request could not be safely planned."""

    def __init__(self, code):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class CapturePlan:
    start_beat: float
    end_beat: float
    beats: float
    seconds: float
    estimated_bytes: int
    tempo_bpm: float


def _finite_real(value):
    return isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value)


def plan_capture(
    requested_beats,
    verified_tempo_bpm,
    *,
    start_beat,
    sample_rate=48_000,
    channels=2,
    bytes_per_sample=3,
):
    """Return a bounded estimate; no recording or external access is performed.

    Estimated payload bytes round the sample count up and add a 4 KiB
    container/header margin.
    """
    if (
        not _finite_real(verified_tempo_bpm)
        or not 20 <= verified_tempo_bpm <= 999
    ):
        raise CapturePlanError("tempo_unverified")
    if not _finite_real(requested_beats) or requested_beats <= 0:
        raise CapturePlanError("invalid_beats")
    if not _finite_real(start_beat) or start_beat < 0:
        raise CapturePlanError("invalid_start")
    if (
        not _finite_real(sample_rate)
        or not 8_000 <= sample_rate <= 192_000
        or type(channels) is not int
        or not 1 <= channels <= 2
        or type(bytes_per_sample) is not int
        or bytes_per_sample not in (2, 3, 4)
    ):
        raise CapturePlanError("invalid_format")

    beats = requested_beats
    seconds = beats * 60 / verified_tempo_bpm
    if seconds > MAX_CAPTURE_DURATION_MS / 1_000:
        raise CapturePlanError("exceeds_duration")

    estimated_bytes = (
        math.ceil(seconds * sample_rate) * channels * bytes_per_sample
        + HEADER_MARGIN_BYTES
    )
    if estimated_bytes > MAX_CAPTURE_BYTES:
        raise CapturePlanError("exceeds_size")

    return CapturePlan(
        start_beat=start_beat,
        end_beat=start_beat + beats,
        beats=beats,
        seconds=seconds,
        estimated_bytes=estimated_bytes,
        tempo_bpm=verified_tempo_bpm,
    )
