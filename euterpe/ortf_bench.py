"""Deterministic synthetic offline comparator for ORTF bed attenuation.

This bench is a software fixture, not evidence about a room or live routing.
The 9/10 reference is the digital bed only; clean collaborator/stem sources
exist only in the acoustic microphone mix.
"""

import json
import math
from dataclasses import dataclass
from random import Random

from euterpe.ortf_attenuation import (
    DEFAULT_MAX_CUT_DB,
    FFT_SIZE,
    HOP_SIZE,
    SAMPLE_RATE_HZ,
    ORTFSpectralAttenuator,
)


_CHANNELS = ("L", "R")
_MODES = ("raw", "fixed", "spectral")
_TRUE_DELAYS = (7, 13)
_TRUE_GAINS = (0.42, 0.31)
_BED_FILTERS = ((0.82, 0.15, 0.03), (0.74, 0.20, 0.06))
_MIC_GAIN_AFTER_STEP = (1.55, 0.72)
_MAX_FIT_DELAY = 32
_RMS_ACTIVITY_WINDOW = SAMPLE_RATE_HZ // 50  # 20 ms


@dataclass(frozen=True)
class Fixture:
    clean: list
    bed: list
    reference: list
    microphones: list
    labels: list
    calibration_end: int
    events: dict
    bed_level_step: int
    mic_gain_step: int
    delays: tuple
    gains: tuple
    filters: tuple
    mic_gain_after_step: tuple


def _tone(n, frequency, amplitude, phase=0.0):
    return amplitude * math.sin(
        2.0 * math.pi * frequency * n / SAMPLE_RATE_HZ + phase
    )


def _rms(values):
    return math.sqrt(sum(value * value for value in values) / max(1, len(values)))


def _fixture():
    """Build bed-only calibration and independent clean-source test scenes."""
    scene_hops = {
        "calibration_a": 12,
        "calibration_b": 12,
        "bed_level_change": 36,
        "mic_gain_step": 36,
        "same_pitch_collaborator": 48,
        "unpitched_collaborator": 48,
        "voice_3_4_transient": 60,
        "memory_5_6_transient": 60,
    }
    clean, bed, mic_gain, labels, events = [], [], [], [], {}
    left_noise = Random(20261211)
    right_noise = Random(20261212)
    collaborator_noise = Random(20261213)
    previous_unpitched = (0.0, 0.0)
    bed_level_step = None
    mic_gain_step = None

    for scene, hops in scene_hops.items():
        start = len(clean)
        length = hops * HOP_SIZE
        if scene in ("bed_level_change", "mic_gain_step"):
            step = start + (length // 2)
            if scene == "bed_level_change":
                bed_level_step = step
            else:
                mic_gain_step = step

        if scene in ("same_pitch_collaborator", "unpitched_collaborator"):
            event_start = start + 12 * HOP_SIZE
            event_end = start + 38 * HOP_SIZE
            events[scene] = (event_start, event_end)
        elif scene in ("voice_3_4_transient", "memory_5_6_transient"):
            # 960 ms of verified zero-bed release follows the sustained bed.
            event_start = start + 45 * HOP_SIZE
            events[scene] = (event_start, event_start + 64)

        for local_index in range(length):
            sample_index = start + local_index
            bed_level = 1.0
            if scene == "bed_level_change" and sample_index >= bed_level_step:
                bed_level = 0.40
            if scene in ("voice_3_4_transient", "memory_5_6_transient"):
                bed_level = 0.0

            bed_left = bed_level * (
                _tone(sample_index, 440.0, 0.16)
                + _tone(sample_index, 880.0, 0.042, 0.31)
                + left_noise.uniform(-0.004, 0.004)
            )
            bed_right = bed_level * (
                _tone(sample_index, 440.0, 0.135, 0.37)
                + _tone(sample_index, 660.0, 0.036, 0.82)
                + right_noise.uniform(-0.004, 0.004)
            )
            source_left = source_right = 0.0

            if scene == "same_pitch_collaborator":
                event_start, event_end = events[scene]
                if event_start <= sample_index < event_end:
                    # A shared 440 Hz pitch plus a known off-peak control.
                    source_left += _tone(sample_index, 440.0, 0.20, 0.93)
                    source_right += _tone(sample_index, 440.0, 0.13, 1.17)
                    source_left += _tone(sample_index, 311.0, 0.035, 0.42)
                    source_right += _tone(sample_index, 311.0, 0.018, 1.51)

            elif scene == "unpitched_collaborator":
                event_start, event_end = events[scene]
                if event_start <= sample_index < event_end:
                    current = (
                        collaborator_noise.uniform(-1.0, 1.0),
                        collaborator_noise.uniform(-1.0, 1.0),
                    )
                    previous_unpitched = (
                        0.72 * current[0] + 0.28 * previous_unpitched[0],
                        0.72 * current[1] + 0.28 * previous_unpitched[1],
                    )
                    source_left += 0.17 * previous_unpitched[0]
                    source_right += 0.085 * previous_unpitched[1]

            elif scene in ("voice_3_4_transient", "memory_5_6_transient"):
                event_start, _ = events[scene]
                offset = sample_index - event_start
                if 0 <= offset < 64:
                    decay = math.exp(-offset / 12.0)
                    if scene == "voice_3_4_transient":
                        source_left += 0.82 * decay
                        source_right -= 0.24 * decay
                    else:
                        source_left += 0.22 * decay
                        source_right += 0.70 * decay

            clean.append((source_left, source_right))
            bed.append((bed_left, bed_right))
            if scene == "mic_gain_step" and sample_index >= mic_gain_step:
                mic_gain.append(_MIC_GAIN_AFTER_STEP)
            else:
                mic_gain.append((1.0, 1.0))

        labels.append((scene, start, len(clean)))

    # A distinct copy documents the routing contract: reference contains the
    # bed source exactly and is never formed by copying the acoustic mic mix.
    reference = list(bed)
    microphones = []
    for sample_index, clean_pair in enumerate(clean):
        bleed = []
        for channel in (0, 1):
            filtered = 0.0
            for tap_index, tap in enumerate(_BED_FILTERS[channel]):
                source_index = sample_index - _TRUE_DELAYS[channel] - tap_index
                if source_index >= 0:
                    filtered += tap * reference[source_index][channel]
            bleed.append(
                _TRUE_GAINS[channel] * mic_gain[sample_index][channel] * filtered
            )
        microphones.append(
            (clean_pair[0] + bleed[0], clean_pair[1] + bleed[1])
        )

    calibration_end = labels[1][2]
    return Fixture(
        clean=clean,
        bed=bed,
        reference=reference,
        microphones=microphones,
        labels=labels,
        calibration_end=calibration_end,
        events=events,
        bed_level_step=bed_level_step,
        mic_gain_step=mic_gain_step,
        delays=_TRUE_DELAYS,
        gains=_TRUE_GAINS,
        filters=_BED_FILTERS,
        mic_gain_after_step=_MIC_GAIN_AFTER_STEP,
    )


def fit_delay_gain(reference, microphones, start, end, max_delay=_MAX_FIT_DELAY):
    """Fit each mic's integer delay and least-squares gain on bed-only audio."""
    fits = []
    for channel in (0, 1):
        best = (float("inf"), 0, 0.0)
        for delay in range(max_delay + 1):
            pairs = [
                (microphones[index][channel], reference[index - delay][channel])
                for index in range(max(start, delay), end)
            ]
            denominator = sum(value * value for _, value in pairs)
            gain = (
                sum(microphone * value for microphone, value in pairs)
                / denominator
                if denominator
                else 0.0
            )
            error = sum(
                (microphone - gain * value) ** 2
                for microphone, value in pairs
            )
            if error < best[0]:
                best = (error, delay, gain)
        fits.append((best[1], best[2]))
    return tuple(fits)


def _subtracted(microphones, reference, fitted):
    result = []
    for index, pair in enumerate(microphones):
        result.append(
            tuple(
                pair[channel]
                - fitted[channel][1]
                * (
                    reference[index - fitted[channel][0]][channel]
                    if index >= fitted[channel][0]
                    else 0.0
                )
                for channel in (0, 1)
            )
        )
    return result


def _aligned_spectral(fixture):
    processor = ORTFSpectralAttenuator()
    rendered = []
    observed_max_cut = 0.0
    for start in range(0, len(fixture.microphones), HOP_SIZE):
        end = min(len(fixture.microphones), start + HOP_SIZE)
        rendered.extend(
            processor.process(
                fixture.microphones[start:end], fixture.reference[start:end]
            )
        )
        observed_max_cut = max(
            observed_max_cut,
            *(max(channel_mask) for channel_mask in processor.last_mask_reduction_db),
        )

    flush_length = FFT_SIZE + HOP_SIZE
    rendered.extend(
        processor.process(
            [(0.0, 0.0)] * flush_length,
            [(0.0, 0.0)] * flush_length,
        )
    )
    aligned = rendered[FFT_SIZE : FFT_SIZE + len(fixture.clean)]
    return aligned, observed_max_cut


def _projected_amplitude(data, channel, start, end, frequency):
    sine = cosine = 0.0
    for index in range(start, end):
        sample = data[index][channel]
        phase = 2.0 * math.pi * frequency * index / SAMPLE_RATE_HZ
        sine += sample * math.sin(phase)
        cosine += sample * math.cos(phase)
    return 2.0 * math.hypot(sine, cosine) / max(1, end - start)


def _activity_metrics(data, channel, event_start):
    baseline_start = event_start - int(0.08 * SAMPLE_RATE_HZ)
    baseline_end = event_start - int(0.01 * SAMPLE_RATE_HZ)
    baseline = _rms([row[channel] for row in data[baseline_start:baseline_end]])
    threshold = max(baseline * 1.20, baseline + 0.001)
    search_end = min(
        len(data) - _RMS_ACTIVITY_WINDOW,
        event_start + int(0.08 * SAMPLE_RATE_HZ),
    )
    detected = None
    event_rms = 0.0
    for candidate in range(event_start, search_end + 1, SAMPLE_RATE_HZ // 200):
        event_rms = _rms(
            [
                row[channel]
                for row in data[candidate : candidate + _RMS_ACTIVITY_WINDOW]
            ]
        )
        if event_rms >= threshold:
            detected = candidate - event_start
            break
    first_window = _rms(
        [
            row[channel]
            for row in data[
                event_start : event_start + _RMS_ACTIVITY_WINDOW
            ]
        ]
    )
    ratio = first_window / max(baseline, 1e-12)
    return {
        "baseline_rms": baseline,
        "event_rms": first_window,
        "activity_ratio": ratio,
        "onset_detected_after_samples": detected,
    }


def _rounded(value, digits=7):
    return round(float(value), digits)


def _check(checks, name, passed, metric, limit):
    checks.append(
        {
            "name": name,
            "status": "PASS" if passed else "FAIL",
            "metric": metric,
            "limit": limit,
        }
    )


def _window_metrics(fixture, fixed, spectral):
    windows = []
    mode_data = {
        "raw": fixture.microphones,
        "fixed": fixed,
        "spectral": spectral,
    }
    for name, start, end in fixture.labels:
        window = {
            "name": name,
            "start_sample": start,
            "end_sample": end,
            "channels": {},
        }
        for channel, side in enumerate(_CHANNELS):
            window["channels"][side] = {
                mode: {
                    "rms": _rounded(
                        _rms([row[channel] for row in data[start:end]])
                    ),
                    "error_rms_vs_clean": _rounded(
                        _rms(
                            [
                                data[index][channel] - fixture.clean[index][channel]
                                for index in range(start, end)
                            ]
                        )
                    ),
                }
                for mode, data in mode_data.items()
            }
        windows.append(window)
    return windows


def run_bench():
    fixture = _fixture()
    fitted = fit_delay_gain(
        fixture.reference,
        fixture.microphones,
        0,
        fixture.calibration_end,
    )
    fixed = _subtracted(fixture.microphones, fixture.reference, fitted)
    spectral, observed_max_cut = _aligned_spectral(fixture)
    mode_data = {"raw": fixture.microphones, "fixed": fixed, "spectral": spectral}
    windows = _window_metrics(fixture, fixed, spectral)
    checks = []

    excluded_names = ("voice_3_4_transient", "memory_5_6_transient")
    calibration_clean = all(
        pair == (0.0, 0.0) for pair in fixture.clean[:fixture.calibration_end]
    )
    excluded_bed_is_silent = all(
        fixture.reference[index] == (0.0, 0.0)
        for scene in excluded_names
        for label, start, end in fixture.labels
        if label == scene
        for index in range(start, end)
    )
    excluded_source_is_audible = all(
        any(fixture.clean[index] != (0.0, 0.0) for index in range(start, end))
        for name in excluded_names
        for label, start, end in fixture.labels
        if label == name
    )
    _check(
        checks,
        "reference_contains_bed_only",
        fixture.reference == fixture.bed
        and calibration_clean
        and excluded_bed_is_silent
        and excluded_source_is_audible,
        {
            "reference_equals_bed": fixture.reference == fixture.bed,
            "calibration_clean_is_silent": calibration_clean,
            "excluded_pair_reference_is_silent": excluded_bed_is_silent,
            "excluded_pair_clean_source_is_audible": excluded_source_is_audible,
        },
        "Reference exactly matches bed; calibration has no clean source; 3/4 and 5/6 cues are audible with zero 9/10 reference.",
    )

    delay_errors = [
        abs(fitted[channel][0] - fixture.delays[channel]) for channel in (0, 1)
    ]
    fit_gains = [fitted[channel][1] for channel in (0, 1)]
    fit_ok = (
        max(delay_errors) <= 1
        and all(math.isfinite(gain) and gain > 0.0 for gain in fit_gains)
        and abs(fit_gains[0] - fit_gains[1]) >= 0.02
    )
    _check(
        checks,
        "independent_fixed_fit_is_measurable",
        fit_ok,
        {
            "true_delays_samples": list(fixture.delays),
            "fitted_delays_samples": [item[0] for item in fitted],
            "delay_errors_samples": delay_errors,
            "fitted_gains": [_rounded(gain) for gain in fit_gains],
            "true_transfer_gains": list(fixture.gains),
        },
        "Bed-only calibration; each fitted delay within 1 sample, positive distinct channel gains.",
    )

    bed_level_scene = next(
        (start, end)
        for name, start, end in fixture.labels
        if name == "bed_level_change"
    )
    bed_start, bed_end = bed_level_scene
    bed_step = fixture.bed_level_step
    pre_start = bed_start + int(0.10 * SAMPLE_RATE_HZ)
    pre_end = bed_step - int(0.05 * SAMPLE_RATE_HZ)
    post_start = bed_step + int(0.10 * SAMPLE_RATE_HZ)
    post_end = bed_end - int(0.05 * SAMPLE_RATE_HZ)
    bed_before = _rms([row[0] for row in fixture.reference[pre_start:pre_end]])
    bed_after = _rms([row[0] for row in fixture.reference[post_start:post_end]])
    mic_before = _rms([row[0] for row in fixture.microphones[pre_start:pre_end]])
    mic_after = _rms([row[0] for row in fixture.microphones[post_start:post_end]])
    bed_ratio = bed_after / max(bed_before, 1e-12)
    mic_ratio = mic_after / max(mic_before, 1e-12)
    bed_change_ok = 0.34 <= bed_ratio <= 0.46 and 0.34 <= mic_ratio <= 0.50
    _check(
        checks,
        "bed_level_change_reaches_reference_and_mics",
        bed_change_ok,
        {
            "reference_after_before_rms": _rounded(bed_ratio),
            "mic_after_before_rms": _rounded(mic_ratio),
        },
        "Lowered bed is 0.34–0.46× in reference and 0.34–0.50× in the acoustic mic path.",
    )

    gain_scene = next(
        (start, end)
        for name, start, end in fixture.labels
        if name == "mic_gain_step"
    )
    gain_start, gain_end = gain_scene
    gain_step = fixture.mic_gain_step
    gain_pre_start = gain_start + int(0.10 * SAMPLE_RATE_HZ)
    gain_pre_end = gain_step - int(0.05 * SAMPLE_RATE_HZ)
    gain_post_start = gain_step + int(0.10 * SAMPLE_RATE_HZ)
    gain_post_end = gain_end - int(0.05 * SAMPLE_RATE_HZ)
    reference_before = _rms(
        [row[0] for row in fixture.reference[gain_pre_start:gain_pre_end]]
    )
    reference_after = _rms(
        [row[0] for row in fixture.reference[gain_post_start:gain_post_end]]
    )
    mic_gain_ratios = []
    for channel in (0, 1):
        before = _rms(
            [
                row[channel]
                for row in fixture.microphones[gain_pre_start:gain_pre_end]
            ]
        )
        after = _rms(
            [
                row[channel]
                for row in fixture.microphones[gain_post_start:gain_post_end]
            ]
        )
        mic_gain_ratios.append(after / max(before, 1e-12))
    reference_stability = reference_after / max(reference_before, 1e-12)
    mic_gain_ok = (
        0.98 <= reference_stability <= 1.02
        and abs(mic_gain_ratios[0] - fixture.mic_gain_after_step[0]) <= 0.08
        and abs(mic_gain_ratios[1] - fixture.mic_gain_after_step[1]) <= 0.08
    )
    _check(
        checks,
        "mic_side_gain_step_leaves_prefader_reference_stable",
        mic_gain_ok,
        {
            "reference_after_before_rms": _rounded(reference_stability),
            "mic_after_before_rms_by_channel": [
                _rounded(value) for value in mic_gain_ratios
            ],
            "expected_mic_gain_by_channel": list(fixture.mic_gain_after_step),
        },
        "Reference changes by at most 2%; acoustic mic gains follow the independent steps within 0.08×.",
    )

    channel_masks_max = observed_max_cut
    cap_ok = (
        DEFAULT_MAX_CUT_DB == 24.0
        and channel_masks_max <= DEFAULT_MAX_CUT_DB + 1e-9
    )
    _check(
        checks,
        "default_spectral_cut_is_bounded_at_24_db",
        cap_ok,
        {
            "default_cap_db": DEFAULT_MAX_CUT_DB,
            "maximum_observed_mask_db": _rounded(channel_masks_max, 5),
        },
        "Default cap is 24 dB and no observed spectral mask exceeds it.",
    )

    bed_only_start = post_start
    bed_only_end = post_end
    stable_bed_attenuation = {}
    for channel, side in enumerate(_CHANNELS):
        raw_amplitude = _projected_amplitude(
            fixture.microphones, channel, bed_only_start, bed_only_end, 440.0
        )
        cleaned_amplitude = _projected_amplitude(
            spectral, channel, bed_only_start, bed_only_end, 440.0
        )
        stable_bed_attenuation[side] = {
            "raw_440_hz_amplitude": _rounded(raw_amplitude),
            "spectral_440_hz_amplitude": _rounded(cleaned_amplitude),
            "spectral_to_raw_ratio": _rounded(
                cleaned_amplitude / max(raw_amplitude, 1e-12)
            ),
        }
    attenuation_ok = all(
        values["spectral_to_raw_ratio"] <= 0.90
        for values in stable_bed_attenuation.values()
    )
    _check(
        checks,
        "stable_bed_tone_is_attenuated_after_warmup",
        attenuation_ok,
        stable_bed_attenuation,
        "At least 10% less 440 Hz amplitude in both mics after the 300 ms persistence warmup.",
    )

    collaborator_metrics = {}
    collaborator_ok = True
    for scene in ("same_pitch_collaborator", "unpitched_collaborator"):
        event_start, _ = fixture.events[scene]
        collaborator_metrics[scene] = {}
        for mode, data in mode_data.items():
            channel_metrics = {
                side: _activity_metrics(data, channel, event_start)
                for channel, side in enumerate(_CHANNELS)
            }
            collaborator_metrics[scene][mode] = channel_metrics
            for values in channel_metrics.values():
                detected = values["onset_detected_after_samples"]
                if (
                    values["activity_ratio"] < 1.20
                    or detected is None
                    or detected > int(0.02 * SAMPLE_RATE_HZ)
                ):
                    collaborator_ok = False
    _check(
        checks,
        "same_pitch_and_unpitched_collaborator_onsets_remain_active",
        collaborator_ok,
        collaborator_metrics,
        "For both mic channels and all three modes, activity is >=1.20× baseline and onset is detected within 20 ms.",
    )

    off_peak_start = fixture.events["same_pitch_collaborator"][0] + int(
        0.10 * SAMPLE_RATE_HZ
    )
    off_peak_end = fixture.events["same_pitch_collaborator"][0] + int(
        0.35 * SAMPLE_RATE_HZ
    )
    off_peak_metrics = {}
    for channel, side in enumerate(_CHANNELS):
        expected = _projected_amplitude(
            fixture.clean, channel, off_peak_start, off_peak_end, 311.0
        )
        actual = _projected_amplitude(
            spectral, channel, off_peak_start, off_peak_end, 311.0
        )
        off_peak_metrics[side] = {
            "clean_311_hz_amplitude": _rounded(expected),
            "spectral_311_hz_amplitude": _rounded(actual),
            "spectral_to_clean_ratio": _rounded(actual / max(expected, 1e-12)),
        }
    off_peak_ok = all(
        0.90 <= values["spectral_to_clean_ratio"] <= 1.10
        for values in off_peak_metrics.values()
    )
    _check(
        checks,
        "off_peak_collaborator_energy_is_not_blanket_attenuated",
        off_peak_ok,
        off_peak_metrics,
        "311 Hz clean-source amplitude remains within 10% outside the targeted bed peaks.",
    )

    transient_metrics = {}
    transient_ok = True
    expected_orientation = {
        "voice_3_4_transient": "L",
        "memory_5_6_transient": "R",
    }
    scene_ranges = {
        name: (start, end) for name, start, end in fixture.labels
    }
    for scene in excluded_names:
        event_start, event_end = fixture.events[scene]
        scene_start, scene_end = scene_ranges[scene]
        transient_metrics[scene] = {
            "reference_rms": _rounded(
                _rms(
                    [
                        sample
                        for pair in fixture.reference[scene_start:scene_end]
                        for sample in pair
                    ]
                )
            ),
            "release_ms_before_event": _rounded(
                1000.0
                * (event_start - scene_start)
                / SAMPLE_RATE_HZ,
            ),
            "modes": {},
        }
        for mode, data in mode_data.items():
            peaks = [
                max(abs(row[channel]) for row in data[event_start : event_start + 64])
                for channel in (0, 1)
            ]
            clean_peaks = [
                max(
                    abs(row[channel])
                    for row in fixture.clean[event_start : event_start + 64]
                )
                for channel in (0, 1)
            ]
            ratios = [
                peaks[channel] / max(clean_peaks[channel], 1e-12)
                for channel in (0, 1)
            ]
            onset_metrics = {
                side: _activity_metrics(data, channel, event_start)
                for channel, side in enumerate(_CHANNELS)
            }
            orientation = "L" if peaks[0] > peaks[1] else "R"
            transient_metrics[scene]["modes"][mode] = {
                "peak_ratio_to_clean_by_channel": [
                    _rounded(value) for value in ratios
                ],
                "dominant_channel": orientation,
                "onset_detected_after_samples_by_channel": {
                    side: onset_metrics[side]["onset_detected_after_samples"]
                    for side in _CHANNELS
                },
            }
            if (
                any(not 0.85 <= ratio <= 1.15 for ratio in ratios)
                or orientation != expected_orientation[scene]
                or any(
                    onset_metrics[side]["onset_detected_after_samples"] is None
                    or onset_metrics[side]["onset_detected_after_samples"]
                    > int(0.02 * SAMPLE_RATE_HZ)
                    for side in _CHANNELS
                )
            ):
                transient_ok = False
    _check(
        checks,
        "zero_bed_excluded_pair_transients_survive_release_in_order",
        transient_ok and excluded_bed_is_silent,
        transient_metrics,
        "After at least 900 ms of zero-bed release, 3/4 and 5/6 transient onsets are detected within 20 ms, peak ratios stay within 15%, and channel cue order is preserved.",
    )

    orientation_metrics = {}
    orientation_ok = True
    expected_collaborator_orientation = {
        "same_pitch_collaborator": "L",
        "unpitched_collaborator": "L",
    }
    for scene, expected in expected_collaborator_orientation.items():
        orientation_metrics[scene] = {}
        event_start, _ = fixture.events[scene]
        for mode, data in mode_data.items():
            measures = {
                side: collaborator_metrics[scene][mode][side]["event_rms"]
                - collaborator_metrics[scene][mode][side]["baseline_rms"]
                for channel, side in enumerate(_CHANNELS)
            }
            actual = "L" if measures["L"] > measures["R"] else "R"
            orientation_metrics[scene][mode] = {
                "incremental_activity_rms_by_channel": {
                    side: _rounded(value) for side, value in measures.items()
                },
                "expected_dominant_channel": expected,
                "measured_dominant_channel": actual,
            }
            if actual != expected:
                orientation_ok = False
    _check(
        checks,
        "collaborator_stereo_order_is_preserved",
        orientation_ok,
        orientation_metrics,
        "Known left-dominant same-pitch and unpitched cues remain left-dominant in raw, fixed, and spectral outputs.",
    )

    passed = all(check["status"] == "PASS" for check in checks)
    return {
        "synthetic_only": True,
        "status": "PASS" if passed else "FAIL",
        "readiness": "not_evaluated",
        "evidence_scope": "deterministic synthetic offline comparator only; no venue or live-routing claim",
        "sample_rate_hz": SAMPLE_RATE_HZ,
        "spectral_latency_samples": FFT_SIZE,
        "default_cap_db": DEFAULT_MAX_CUT_DB,
        "consider_9_db": {
            "decision": "deferred",
            "enabled": False,
            "reason": "No rehearsal evidence is supplied; synthetic collaborator tests cannot establish identifiability at a 9 dB cut.",
        },
        "fixture": {
            "sample_count": len(fixture.clean),
            "true_delay_samples": list(fixture.delays),
            "true_transfer_gain": list(fixture.gains),
            "filter_taps_by_channel": [list(taps) for taps in fixture.filters],
            "mic_gain_step_by_channel": list(fixture.mic_gain_after_step),
            "fitted_delay_gain": [
                {"delay_samples": delay, "gain": _rounded(gain)}
                for delay, gain in fitted
            ],
            "calibration": {
                "start_sample": 0,
                "end_sample": fixture.calibration_end,
                "clean_source_rms": _rounded(
                    _rms(
                        [
                            value
                            for pair in fixture.clean[: fixture.calibration_end]
                            for value in pair
                        ]
                    )
                ),
                "disjoint_from_evaluation": fixture.calibration_end
                <= min(start for _, start, _ in fixture.labels[2:]),
            },
            "stereo_order": list(_CHANNELS),
        },
        "windows": windows,
        "checks": checks,
        "summary_metrics": {
            "maximum_observed_mask_db": _rounded(observed_max_cut, 5),
            "stable_bed_440_hz_attenuation": stable_bed_attenuation,
            "collaborator_onsets_and_activity": collaborator_metrics,
            "off_peak_energy": off_peak_metrics,
            "excluded_pair_transients": transient_metrics,
        },
        "limits": {
            "fixed_comparator": "Independent integer delay/gain is fitted only to the bed-only calibration interval; filtering mismatch is intentionally reported, not treated as a venue default.",
            "spectral_comparator": "The synthetic bench measures this fixed 24 dB processor and does not establish audibility, room response, or collaborator identifiability in rehearsal.",
        },
    }


def main():
    print(json.dumps(run_bench(), sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
