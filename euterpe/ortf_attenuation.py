"""Offline, causal stereo spectral attenuation for the ORTF mic pair."""

from collections import deque
from math import ceil, cos, exp, isfinite, log10, pi, sin
from typing import Iterable, Sequence


SAMPLE_RATE_HZ = 48_000
FFT_SIZE = 4_096
OVERLAP = 4
HOP_SIZE = FFT_SIZE // OVERLAP
PERSISTENCE_MS = 300
ENTRY_SMOOTHING_MS = 50
RELEASE_MS = 200
DEFAULT_MAX_CUT_DB = 24.0
MAX_FIRST_BUILD_CUT_DB = 24.0
MAX_STEREO_GAIN_DIFFERENCE_DB = 12.0
REFERENCE_HISTORY_FRAMES = 6
PEAK_MATCH_BINS = 2
PEAK_NEIGHBORHOOD_RADIUS = 2
PEAK_PROMINENCE_RADIUS = 8
PEAK_PROMINENCE_GUARD_BINS = 2
PEAK_PROMINENCE_DB = 12.0
MIN_RELATIVE_PEAK_POWER = 1e-5
MIN_MIC_TO_REFERENCE_POWER_RATIO = 1e-4
MAX_ABS_SAMPLE_VALUE = 16.0

_BIN_COUNT = FFT_SIZE // 2 + 1
_HOP_SECONDS = HOP_SIZE / SAMPLE_RATE_HZ


def _fft(
    values: Sequence[float | complex], *, inverse: bool = False
) -> list[complex]:
    """Radix-2 FFT, kept local so this offline reference has no DSP dependency."""
    size = len(values)
    data = [complex(value) for value in values]

    reversed_index = 0
    for index in range(1, size):
        bit = size >> 1
        while reversed_index & bit:
            reversed_index ^= bit
            bit >>= 1
        reversed_index ^= bit
        if index < reversed_index:
            data[index], data[reversed_index] = data[reversed_index], data[index]

    span = 2
    direction = 1.0 if inverse else -1.0
    while span <= size:
        half = span // 2
        angle = direction * 2.0 * pi / span
        step = complex(cos(angle), sin(angle))
        for start in range(0, size, span):
            twiddle = 1.0 + 0.0j
            for offset in range(half):
                even = data[start + offset]
                odd = data[start + offset + half] * twiddle
                data[start + offset] = even + odd
                data[start + offset + half] = even - odd
                twiddle *= step
        span *= 2

    if inverse:
        scale = 1.0 / size
        data = [value * scale for value in data]
    return data


def _power_spectrum(spectrum: Sequence[complex]) -> list[float]:
    return [
        value.real * value.real + value.imag * value.imag
        for value in spectrum[:_BIN_COUNT]
    ]


def _local_peaks(power: Sequence[float]) -> list[int]:
    """Find locally prominent maxima above the relative spectral floor."""
    if len(power) < 5:
        return []
    global_max = max(power[2:-1])
    peak_floor = max(global_max * MIN_RELATIVE_PEAK_POWER, 1e-12)
    prominence_ratio = 10.0 ** (PEAK_PROMINENCE_DB / 10.0)
    prominent: list[int] = []
    for index in range(3, len(power) - 1):
        if (
            power[index] < peak_floor
            or power[index] < power[index - 1]
            or power[index] <= power[index + 1]
        ):
            continue

        neighborhood_start = max(2, index - PEAK_PROMINENCE_RADIUS)
        neighborhood_end = min(len(power) - 1, index + PEAK_PROMINENCE_RADIUS + 1)
        background = [
            power[other]
            for other in range(neighborhood_start, neighborhood_end)
            if abs(other - index) > PEAK_PROMINENCE_GUARD_BINS
        ]
        background.sort()
        local_median = background[len(background) // 2]
        prominence_floor = max(local_median, global_max * 1e-8, 1e-12)
        if power[index] >= prominence_floor * prominence_ratio:
            prominent.append(index)
    return prominent


class ORTFSpectralAttenuator:
    """Causal reference-keyed spectral attenuation for stereo ORTF audio.

    ``process`` accepts aligned mic/reference stereo blocks and returns one
    stereo sample per input sample. Both blocks must be present and equal in
    length: explicit zero-valued reference samples represent healthy silence,
    while an absent or mismatched reference is invalid. Samples must be finite
    and within ``[-MAX_ABS_SAMPLE_VALUE, MAX_ABS_SAMPLE_VALUE]``; values outside
    that range are rejected, never clipped. Invalid blocks raise ``ValueError``
    before processor state changes; raw audio is never substituted as fallback.

    The first ``FFT_SIZE`` output samples are latency padding. The measured
    stream latency is exposed as ``latency_samples``.
    """

    sample_rate_hz = SAMPLE_RATE_HZ
    fft_size = FFT_SIZE
    overlap = OVERLAP
    hop_size = HOP_SIZE
    persistence_ms = PERSISTENCE_MS
    entry_smoothing_ms = ENTRY_SMOOTHING_MS
    release_ms = RELEASE_MS
    latency_samples = FFT_SIZE

    def __init__(self, max_cut_db: float = DEFAULT_MAX_CUT_DB) -> None:
        try:
            cut_limit = float(max_cut_db)
        except (TypeError, ValueError) as exc:
            raise ValueError("max_cut_db must be finite and between 0 and 24 dB") from exc
        if not isfinite(cut_limit) or not 0.0 <= cut_limit <= MAX_FIRST_BUILD_CUT_DB:
            raise ValueError("max_cut_db must be finite and between 0 and 24 dB")

        self.max_cut_db = cut_limit
        self.persistence_frames = ceil(
            PERSISTENCE_MS / (1_000.0 * _HOP_SECONDS)
        )
        self._entry_alpha = exp(
            -_HOP_SECONDS / (ENTRY_SMOOTHING_MS / 1_000.0)
        )
        self._release_alpha = exp(-_HOP_SECONDS / (RELEASE_MS / 1_000.0))
        self._window = [
            0.5 - 0.5 * cos(2.0 * pi * index / FFT_SIZE)
            for index in range(FFT_SIZE)
        ]
        self.reset()

    def reset(self) -> None:
        """Clear stream history and restart with the documented latency."""
        self._mic_history = [deque(maxlen=FFT_SIZE), deque(maxlen=FFT_SIZE)]
        self._reference_history_samples = [
            deque(maxlen=FFT_SIZE),
            deque(maxlen=FFT_SIZE),
        ]
        self._peak_track_ages: dict[int, int] = {}
        self._reference_peak_history: deque[tuple[tuple[int, float], ...]] = deque(
            maxlen=REFERENCE_HISTORY_FRAMES
        )
        self._previous_mic_power = [[0.0] * _BIN_COUNT for _ in range(2)]
        self._mask_reduction_db = [[0.0] * _BIN_COUNT for _ in range(2)]
        self._ola: dict[int, list[float]] = {}
        self._input_index = -1
        self._frames_processed = 0

    @property
    def frames_processed(self) -> int:
        return self._frames_processed

    @property
    def last_mask_reduction_db(self) -> tuple[tuple[float, ...], tuple[float, ...]]:
        """Return the most recently applied L/R attenuation in dB by FFT bin."""
        return (
            tuple(self._mask_reduction_db[0]),
            tuple(self._mask_reduction_db[1]),
        )

    @staticmethod
    def _coerce_stereo_block(
        samples: Iterable[Sequence[float]], name: str
    ) -> list[tuple[float, float]]:
        try:
            rows = list(samples)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{name} must be an iterable of stereo samples") from exc

        normalized: list[tuple[float, float]] = []
        for index, row in enumerate(rows):
            try:
                if len(row) != 2:
                    raise ValueError
                left = float(row[0])
                right = float(row[1])
            except (TypeError, ValueError, IndexError, OverflowError) as exc:
                raise ValueError(
                    f"{name}[{index}] must contain exactly two numeric samples"
                ) from exc
            if not isfinite(left) or not isfinite(right):
                raise ValueError(f"{name}[{index}] contains a non-finite sample")
            if (
                abs(left) > MAX_ABS_SAMPLE_VALUE
                or abs(right) > MAX_ABS_SAMPLE_VALUE
            ):
                raise ValueError(
                    f"{name}[{index}] exceeds the accepted sample range "
                    f"[-{MAX_ABS_SAMPLE_VALUE}, {MAX_ABS_SAMPLE_VALUE}]"
                )
            normalized.append((left, right))
        return normalized

    def process(
        self,
        microphones: Iterable[Sequence[float]],
        reference: Iterable[Sequence[float]] | None = None,
    ) -> list[tuple[float, float]]:
        """Process aligned blocks with explicit reference-validity semantics.

        Both stereo blocks must be present and equal in length. An equal-length
        block of zero reference samples is healthy silence; an absent or
        mismatched reference raises ``ValueError``. Every sample must be finite
        and within ``[-MAX_ABS_SAMPLE_VALUE, MAX_ABS_SAMPLE_VALUE]``. Out-of-range
        values are rejected before state changes and are never clipped.
        """
        mic_block = self._coerce_stereo_block(microphones, "microphones")
        if reference is None:
            raise ValueError(
                "reference block is required; pass aligned zeros for healthy silence"
            )
        reference_block = self._coerce_stereo_block(reference, "reference")
        if len(mic_block) != len(reference_block):
            raise ValueError("microphones and reference blocks must have equal length")

        output: list[tuple[float, float]] = []
        for mic_pair, reference_pair in zip(mic_block, reference_block):
            self._input_index += 1
            self._mic_history[0].append(mic_pair[0])
            self._mic_history[1].append(mic_pair[1])
            self._reference_history_samples[0].append(reference_pair[0])
            self._reference_history_samples[1].append(reference_pair[1])

            if (self._input_index + 1) % HOP_SIZE == 0:
                frame_start = self._input_index - FFT_SIZE + 1
                self._process_frame(frame_start)

            source_index = self._input_index - self.latency_samples
            if source_index < 0:
                output.append((0.0, 0.0))
            else:
                accumulated = self._ola.pop(source_index, None)
                if accumulated is None or accumulated[2] <= 0.0:
                    raise RuntimeError("overlap-add output was not ready")
                output.append(
                    (
                        accumulated[0] / accumulated[2],
                        accumulated[1] / accumulated[2],
                    )
                )
        return output

    @staticmethod
    def _padded_frame(history: deque[float]) -> list[float]:
        values = list(history)
        return [0.0] * (FFT_SIZE - len(values)) + values

    def _advance_peak_tracks(
        self, reference_power: Sequence[float]
    ) -> tuple[tuple[int, float], ...]:
        current_peaks = _local_peaks(reference_power)
        unused = set(range(len(current_peaks)))
        next_tracks: dict[int, int] = {}
        stable: list[tuple[int, float]] = []

        for old_bin, old_age in sorted(self._peak_track_ages.items()):
            matches = [
                (abs(current_peaks[index] - old_bin), index)
                for index in unused
                if abs(current_peaks[index] - old_bin) <= PEAK_MATCH_BINS
            ]
            if not matches:
                continue
            _, matched_index = min(matches)
            matched_bin = current_peaks[matched_index]
            unused.remove(matched_index)
            age = old_age + 1
            # Keep the first observed bin as a fixed anchor. Repeatedly moving
            # the anchor would let a slowly drifting peak qualify indefinitely.
            next_tracks[old_bin] = max(next_tracks.get(old_bin, 0), age)
            if age >= self.persistence_frames:
                stable.append((old_bin, reference_power[matched_bin]))

        for index in sorted(unused):
            peak_bin = current_peaks[index]
            next_tracks[peak_bin] = max(next_tracks.get(peak_bin, 0), 1)

        self._peak_track_ages = next_tracks
        return tuple(stable)

    @staticmethod
    def _matching_mic_peak(
        mic_power: Sequence[float],
        mic_peaks: Sequence[int],
        reference_bin: int,
        reference_power: float,
    ) -> tuple[int, float] | None:
        peak_floor = max(max(mic_power[2:-1]) * 1e-8, 1e-12)
        # Conservative first-build screen: mic power must be at least −40 dB
        # relative to the reference peak. This is not a venue calibration.
        matching_floor = max(
            peak_floor,
            reference_power * MIN_MIC_TO_REFERENCE_POWER_RATIO,
        )
        matches = [
            peak_bin
            for peak_bin in mic_peaks
            if abs(peak_bin - reference_bin) <= PEAK_MATCH_BINS
            and mic_power[peak_bin] >= matching_floor
        ]
        if not matches:
            return None
        matched_bin = max(matches, key=lambda peak_bin: mic_power[peak_bin])
        return matched_bin, mic_power[matched_bin]

    @staticmethod
    def _transient_easing(
        current_power: float, previous_power: float
    ) -> float:
        rise_db = 10.0 * log10(
            (current_power + 1e-20) / (previous_power + 1e-20)
        )
        if rise_db <= 6.0:
            return 1.0
        return max(0.0, 1.0 - (rise_db - 6.0) / 12.0)

    @staticmethod
    def _excess_easing(mic_power: float, reference_power: float) -> float:
        excess_db = 10.0 * log10(
            (mic_power + 1e-20) / (reference_power + 1e-20)
        )
        if excess_db <= 6.0:
            return 1.0
        return max(0.0, 1.0 - (excess_db - 6.0) / 12.0)

    def _process_frame(self, frame_start: int) -> None:
        mic_frames = [
            self._padded_frame(history) for history in self._mic_history
        ]
        reference_frames = [
            self._padded_frame(history)
            for history in self._reference_history_samples
        ]
        mic_spectra = [
            _fft([sample * window for sample, window in zip(frame, self._window)])
            for frame in mic_frames
        ]
        reference_spectra = [
            _fft([sample * window for sample, window in zip(frame, self._window)])
            for frame in reference_frames
        ]
        mic_power = [_power_spectrum(spectrum) for spectrum in mic_spectra]
        reference_channel_power = [
            _power_spectrum(spectrum) for spectrum in reference_spectra
        ]
        # Mean stereo power deliberately avoids L/R waveform cancellation.
        reference_power = [
            (left + right) * 0.5
            for left, right in zip(
                reference_channel_power[0], reference_channel_power[1]
            )
        ]

        stable_peaks = self._advance_peak_tracks(reference_power)
        self._reference_peak_history.append(stable_peaks)
        active_reference_peaks: dict[int, float] = {}
        for frame_peaks in self._reference_peak_history:
            for peak_bin, power in frame_peaks:
                active_reference_peaks[peak_bin] = max(
                    active_reference_peaks.get(peak_bin, 0.0), power
                )

        mic_peaks = [_local_peaks(power) for power in mic_power]
        target_reduction = [[0.0] * _BIN_COUNT for _ in range(2)]
        for reference_bin, reference_peak_power in active_reference_peaks.items():
            lower = max(0, reference_bin - PEAK_MATCH_BINS)
            upper = min(_BIN_COUNT, reference_bin + PEAK_MATCH_BINS + 1)
            for channel in range(2):
                match = self._matching_mic_peak(
                    mic_power[channel],
                    mic_peaks[channel],
                    reference_bin,
                    reference_peak_power,
                )
                if match is None:
                    continue
                _, matched_power = match
                previous_power = max(
                    self._previous_mic_power[channel][lower:upper]
                )
                easing = min(
                    self._transient_easing(matched_power, previous_power),
                    self._excess_easing(matched_power, reference_peak_power),
                )
                for offset in range(-PEAK_NEIGHBORHOOD_RADIUS,
                                    PEAK_NEIGHBORHOOD_RADIUS + 1):
                    target_bin = reference_bin + offset
                    if not 1 <= target_bin < _BIN_COUNT - 1:
                        continue
                    neighborhood_weight = (
                        PEAK_NEIGHBORHOOD_RADIUS + 1 - abs(offset)
                    ) / (PEAK_NEIGHBORHOOD_RADIUS + 1)
                    target_reduction[channel][target_bin] = max(
                        target_reduction[channel][target_bin],
                        self.max_cut_db * neighborhood_weight * easing,
                    )

        for channel in range(2):
            for bin_index, target in enumerate(target_reduction[channel]):
                previous = self._mask_reduction_db[channel][bin_index]
                alpha = (
                    self._entry_alpha if target > previous else self._release_alpha
                )
                self._mask_reduction_db[channel][bin_index] = min(
                    self.max_cut_db,
                    max(0.0, target + (previous - target) * alpha),
                )

        # Never add attenuation to an unqualified mic to force a stereo match;
        # instead, ease the stronger cut so channel gain divergence stays bounded.
        for bin_index in range(_BIN_COUNT):
            left = self._mask_reduction_db[0][bin_index]
            right = self._mask_reduction_db[1][bin_index]
            if left > right + MAX_STEREO_GAIN_DIFFERENCE_DB:
                self._mask_reduction_db[0][bin_index] = (
                    right + MAX_STEREO_GAIN_DIFFERENCE_DB
                )
            elif right > left + MAX_STEREO_GAIN_DIFFERENCE_DB:
                self._mask_reduction_db[1][bin_index] = (
                    left + MAX_STEREO_GAIN_DIFFERENCE_DB
                )

        for channel, spectrum in enumerate(mic_spectra):
            for bin_index in range(_BIN_COUNT):
                gain = 10.0 ** (
                    -self._mask_reduction_db[channel][bin_index] / 20.0
                )
                spectrum[bin_index] *= gain
                if 0 < bin_index < FFT_SIZE // 2:
                    spectrum[FFT_SIZE - bin_index] *= gain

        reconstructed = [
            _fft(spectrum, inverse=True) for spectrum in mic_spectra
        ]
        for sample_offset, window in enumerate(self._window):
            sample_index = frame_start + sample_offset
            if sample_index < 0:
                continue
            accumulated = self._ola.setdefault(sample_index, [0.0, 0.0, 0.0])
            accumulated[0] += reconstructed[0][sample_offset].real * window
            accumulated[1] += reconstructed[1][sample_offset].real * window
            accumulated[2] += window * window

        self._previous_mic_power = mic_power
        self._frames_processed += 1
