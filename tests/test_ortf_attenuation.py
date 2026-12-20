import math
import random
import unittest

from euterpe.ortf_attenuation import (
    DEFAULT_MAX_CUT_DB,
    ENTRY_SMOOTHING_MS,
    FFT_SIZE,
    HOP_SIZE,
    MAX_ABS_SAMPLE_VALUE,
    MIN_MIC_TO_REFERENCE_POWER_RATIO,
    MAX_STEREO_GAIN_DIFFERENCE_DB,
    OVERLAP,
    PERSISTENCE_MS,
    RELEASE_MS,
    SAMPLE_RATE_HZ,
    ORTFSpectralAttenuator,
)


def tone_block(length, components, *, right_signs=None):
    """Build deterministic stereo tones from integer FFT-bin frequencies."""
    if right_signs is None:
        right_signs = [1.0] * len(components)
    block = []
    for sample_index in range(length):
        left = 0.0
        right = 0.0
        for (bin_index, amplitude), right_sign in zip(components, right_signs):
            value = amplitude * math.sin(
                2.0 * math.pi * bin_index * sample_index / FFT_SIZE
            )
            left += value
            right += value * right_sign
        block.append((left, right))
    return block


def silence(length):
    return [(0.0, 0.0)] * length


def projected_amplitude(block, channel, source_start, sample_count, bin_index):
    start = source_start + FFT_SIZE
    sine = 0.0
    cosine = 0.0
    for offset in range(sample_count):
        sample = block[start + offset][channel]
        phase = 2.0 * math.pi * bin_index * offset / FFT_SIZE
        sine += sample * math.sin(phase)
        cosine += sample * math.cos(phase)
    return 2.0 * math.hypot(sine, cosine) / sample_count


def process_in_blocks(processor, microphones, reference, block_sizes):
    output = []
    start = 0
    size_index = 0
    while start < len(microphones):
        size = block_sizes[size_index % len(block_sizes)]
        end = min(len(microphones), start + size)
        output.extend(processor.process(microphones[start:end], reference[start:end]))
        start = end
        size_index += 1
    return output


class ORTFAttenuationTests(unittest.TestCase):
    def test_first_build_settings_and_six_db_limit_are_explicit(self):
        processor = ORTFSpectralAttenuator()

        self.assertEqual(processor.sample_rate_hz, 48_000)
        self.assertEqual(processor.fft_size, 4_096)
        self.assertEqual(processor.overlap, 4)
        self.assertEqual(processor.hop_size, 1_024)
        self.assertEqual(processor.persistence_ms, 300)
        self.assertEqual(processor.persistence_frames, 15)
        self.assertEqual(processor.entry_smoothing_ms, 50)
        self.assertEqual(processor.release_ms, 200)
        self.assertEqual(processor.max_cut_db, 24.0)
        self.assertEqual(DEFAULT_MAX_CUT_DB, 24.0)
        self.assertEqual(OVERLAP, FFT_SIZE // HOP_SIZE)
        self.assertEqual(SAMPLE_RATE_HZ, 48_000)
        self.assertEqual(PERSISTENCE_MS, 300)
        self.assertEqual(ENTRY_SMOOTHING_MS, 50)
        self.assertEqual(RELEASE_MS, 200)
        self.assertEqual(MAX_STEREO_GAIN_DIFFERENCE_DB, 12.0)
        self.assertEqual(MIN_MIC_TO_REFERENCE_POWER_RATIO, 1e-4)

        with self.assertRaises(ValueError):
            ORTFSpectralAttenuator(max_cut_db=24.1)
        with self.assertRaises(ValueError):
            ORTFSpectralAttenuator(max_cut_db=float("nan"))

    def test_persistence_gate_and_50ms_entry_smoothing(self):
        processor = ORTFSpectralAttenuator()
        block = tone_block(18 * HOP_SIZE, [(40, 0.2)])
        reference = tone_block(
            18 * HOP_SIZE, [(40, 0.2)], right_signs=[-1.0]
        )

        for frame_index in range(15):
            start = frame_index * HOP_SIZE
            processor.process(
                block[start : start + HOP_SIZE],
                reference[start : start + HOP_SIZE],
            )
            self.assertEqual(max(processor.last_mask_reduction_db[0]), 0.0)

        processor.process(
            block[15 * HOP_SIZE : 16 * HOP_SIZE],
            reference[15 * HOP_SIZE : 16 * HOP_SIZE],
        )
        first_entry = processor.last_mask_reduction_db[0][40]
        self.assertGreater(first_entry, 0.0)
        self.assertLess(first_entry, DEFAULT_MAX_CUT_DB)

        processor.process(block[16 * HOP_SIZE :], reference[16 * HOP_SIZE :])
        second_entry = processor.last_mask_reduction_db[0][40]
        self.assertGreater(second_entry, first_entry)

    def test_impulse_measures_fixed_latency_and_ola_is_block_invariant(self):
        length = FFT_SIZE + 2_000
        microphones = [(0.0, 0.0)] * length
        microphones = list(microphones)
        microphones[17] = (1.0, 0.0)
        microphones[23] = (0.0, -0.5)
        reference = silence(length)

        whole = ORTFSpectralAttenuator()
        whole_output = whole.process(microphones, reference)
        chunked = ORTFSpectralAttenuator()
        chunked_output = process_in_blocks(
            chunked, microphones, reference, [1, 127, 1_023, 64, 2_048]
        )

        peak_index = max(
            range(len(whole_output)),
            key=lambda index: abs(whole_output[index][0]),
        )
        self.assertEqual(peak_index, FFT_SIZE + 17)
        self.assertAlmostEqual(whole_output[FFT_SIZE + 17][0], 1.0, places=10)
        self.assertAlmostEqual(whole_output[FFT_SIZE + 23][1], -0.5, places=10)
        self.assertEqual(whole.latency_samples, FFT_SIZE)
        self.assertEqual(whole_output, chunked_output)
        self.assertEqual(whole.frames_processed, length // HOP_SIZE)

    def test_anti_phase_reference_uses_power_and_local_harmonics_only(self):
        length = int(SAMPLE_RATE_HZ * 0.75)
        reference = tone_block(
            length,
            [(40, 0.20), (80, 0.08)],
            right_signs=[-1.0, -1.0],
        )
        microphones = tone_block(
            length,
            [(40, 0.20), (80, 0.08), (131, 0.15)],
        )
        processor = ORTFSpectralAttenuator()
        rendered = processor.process(microphones, reference)
        left_mask, right_mask = processor.last_mask_reduction_db
        flush_length = FFT_SIZE + HOP_SIZE
        rendered.extend(
            processor.process(silence(flush_length), silence(flush_length))
        )

        self.assertGreater(left_mask[40], 4.5)
        self.assertGreater(right_mask[40], 4.5)
        self.assertGreater(left_mask[80], 4.5)
        self.assertGreater(right_mask[80], 4.5)
        self.assertLess(left_mask[131], 0.01)
        self.assertLess(right_mask[131], 0.01)
        self.assertLessEqual(max(left_mask), DEFAULT_MAX_CUT_DB)
        self.assertLessEqual(max(right_mask), DEFAULT_MAX_CUT_DB)
        source_start = int(SAMPLE_RATE_HZ * 0.45)
        sample_count = 2 * FFT_SIZE
        for channel in (0, 1):
            fundamental_ratio = projected_amplitude(
                rendered, channel, source_start, sample_count, 40
            ) / 0.20
            harmonic_ratio = projected_amplitude(
                rendered, channel, source_start, sample_count, 80
            ) / 0.08
            unrelated_ratio = projected_amplitude(
                rendered, channel, source_start, sample_count, 131
            ) / 0.15
            self.assertLess(fundamental_ratio, 0.8)
            self.assertLess(harmonic_ratio, 0.8)
            self.assertAlmostEqual(unrelated_ratio, 1.0, places=5)

    def test_short_reference_event_does_not_open_the_mask(self):
        length = int(SAMPLE_RATE_HZ * 0.7)
        burst_end = int(SAMPLE_RATE_HZ * 0.08)
        active_reference = tone_block(burst_end, [(52, 0.2)])
        reference = active_reference + silence(length - burst_end)
        microphones = tone_block(length, [(52, 0.2)])

        processor = ORTFSpectralAttenuator()
        processor.process(microphones, reference)

        left_mask, right_mask = processor.last_mask_reduction_db
        self.assertEqual(max(left_mask), 0.0)
        self.assertEqual(max(right_mask), 0.0)

    def test_prominent_peak_gate_keeps_deterministic_broadband_noise_unmasked(self):
        random_source = random.Random(20261211)
        length = int(SAMPLE_RATE_HZ * 0.7)
        noise = [
            (
                random_source.uniform(-0.2, 0.2),
                random_source.uniform(-0.2, 0.2),
            )
            for _ in range(length)
        ]
        processor = ORTFSpectralAttenuator()
        processor.process(noise, noise)

        left_mask, right_mask = processor.last_mask_reduction_db
        active = [
            bin_index
            for bin_index in range(3, FFT_SIZE // 2)
            if max(left_mask[bin_index], right_mask[bin_index]) > 0.1
        ]
        longest_run = 0
        current_run = 0
        previous_bin = None
        for bin_index in active:
            current_run = current_run + 1 if previous_bin == bin_index - 1 else 1
            longest_run = max(longest_run, current_run)
            previous_bin = bin_index

        self.assertLessEqual(len(active), 20)
        self.assertLessEqual(longest_run, 5)

    def test_note_change_requires_fresh_persistence_for_new_peak(self):
        stable_frames = 32
        change_frames = 20
        warmup_length = stable_frames * HOP_SIZE
        warmup_mics = tone_block(warmup_length, [(40, 0.2)])
        warmup_reference = tone_block(
            warmup_length, [(40, 0.2)], right_signs=[-1.0]
        )
        changed_mics = tone_block(change_frames * HOP_SIZE, [(80, 0.2)])
        changed_reference = tone_block(
            change_frames * HOP_SIZE, [(80, 0.2)], right_signs=[-1.0]
        )
        processor = ORTFSpectralAttenuator()
        processor.process(warmup_mics, warmup_reference)
        self.assertGreater(processor.last_mask_reduction_db[0][40], 4.5)

        for frame_index in range(14):
            start = frame_index * HOP_SIZE
            processor.process(
                changed_mics[start : start + HOP_SIZE],
                changed_reference[start : start + HOP_SIZE],
            )
            self.assertEqual(processor.last_mask_reduction_db[0][80], 0.0)

        for frame_index in range(14, change_frames):
            start = frame_index * HOP_SIZE
            processor.process(
                changed_mics[start : start + HOP_SIZE],
                changed_reference[start : start + HOP_SIZE],
            )
        self.assertGreater(processor.last_mask_reduction_db[0][80], 0.0)

    def test_peak_persistence_anchor_does_not_chain_frequency_drift(self):
        processor = ORTFSpectralAttenuator()
        for peak_bin in range(40, 65):
            power = [0.0] * (FFT_SIZE // 2 + 1)
            power[peak_bin] = 100.0
            stable = processor._advance_peak_tracks(power)
            self.assertEqual(stable, ())
        self.assertLess(max(processor._peak_track_ages.values()), 4)

    def test_weak_or_unmatched_mic_energy_does_not_qualify_a_loud_reference(self):
        length = int(SAMPLE_RATE_HZ * 0.7)
        reference = tone_block(length, [(72, 0.5)], right_signs=[-1.0])
        weak_mic = tone_block(length, [(72, 0.001)])
        unmatched_mic = tone_block(length, [(180, 0.3)])

        for microphones in (weak_mic, unmatched_mic, silence(length)):
            with self.subTest(microphone=bool(any(any(pair) for pair in microphones))):
                processor = ORTFSpectralAttenuator()
                processor.process(microphones, reference)
                left_mask, right_mask = processor.last_mask_reduction_db
                self.assertEqual(max(left_mask), 0.0)
                self.assertEqual(max(right_mask), 0.0)

    def test_mics_qualify_independently_and_stronger_transient_eases_cut(self):
        warmup = int(SAMPLE_RATE_HZ * 0.7)
        transient_length = int(SAMPLE_RATE_HZ * 0.2)
        reference = tone_block(warmup, [(44, 0.2)], right_signs=[-1.0])
        microphones = tone_block(warmup, [(44, 0.2)])
        processor = ORTFSpectralAttenuator()
        processor.process(microphones, reference)
        before_left, before_right = processor.last_mask_reduction_db
        self.assertGreater(before_left[44], 4.5)
        self.assertGreater(before_right[44], 4.5)

        louder_mic = tone_block(transient_length, [(44, 0.8)])
        quiet_reference = tone_block(
            transient_length, [(44, 0.2)], right_signs=[-1.0]
        )
        processor.process(louder_mic, quiet_reference)
        after_left, after_right = processor.last_mask_reduction_db
        self.assertLess(after_left[44], before_left[44])
        self.assertLess(after_right[44], before_right[44])
        self.assertLessEqual(
            abs(after_left[44] - after_right[44]),
            MAX_STEREO_GAIN_DIFFERENCE_DB,
        )

        one_mic = ORTFSpectralAttenuator()
        mono_qualified = tone_block(warmup, [(44, 0.2)], right_signs=[-1.0])
        only_left_mic = [(left, 0.0) for left, _ in mono_qualified]
        one_mic.process(only_left_mic, reference)
        left_mask, right_mask = one_mic.last_mask_reduction_db
        self.assertGreater(left_mask[44], 2.0)
        self.assertEqual(right_mask[44], 0.0)
        self.assertLessEqual(
            left_mask[44] - right_mask[44],
            MAX_STEREO_GAIN_DIFFERENCE_DB,
        )

    def test_silent_reference_releases_slowly_then_returns_to_unity(self):
        active_length = int(SAMPLE_RATE_HZ * 0.7)
        release_length = int(SAMPLE_RATE_HZ * 0.9)
        active_reference = tone_block(
            active_length, [(48, 0.2)], right_signs=[-1.0]
        )
        active_mics = tone_block(active_length, [(48, 0.2)])
        processor = ORTFSpectralAttenuator()
        processor.process(active_mics, active_reference)
        initial_left, _ = processor.last_mask_reduction_db
        self.assertGreater(initial_left[48], 4.5)

        silent_ref = silence(release_length)
        still_sounding_mics = tone_block(release_length, [(48, 0.2)])
        after_100ms = int(SAMPLE_RATE_HZ * 0.1)
        after_300ms = int(SAMPLE_RATE_HZ * 0.3)
        recovery_output = processor.process(
            still_sounding_mics[:after_100ms], silent_ref[:after_100ms]
        )
        at_100ms, _ = processor.last_mask_reduction_db
        # A healthy silent reference stays valid; the mask does not hard-open.
        self.assertTrue(
            all(math.isfinite(sample) for pair in recovery_output for sample in pair)
        )
        self.assertGreater(at_100ms[48], 5.0)
        self.assertGreaterEqual(at_100ms[48], initial_left[48] - 0.1)
        self.assertLessEqual(at_100ms[48], DEFAULT_MAX_CUT_DB)

        recovery_output.extend(processor.process(
            still_sounding_mics[after_100ms:after_300ms],
            silent_ref[after_100ms:after_300ms],
        ))
        at_300ms, _ = processor.last_mask_reduction_db
        self.assertGreater(at_300ms[48], 0.0)
        self.assertLess(at_300ms[48], at_100ms[48])
        recovery_output.extend(
            processor.process(still_sounding_mics[after_300ms:], silent_ref[after_300ms:])
        )

        final_left, _ = processor.last_mask_reduction_db
        self.assertTrue(
            all(math.isfinite(sample) for pair in recovery_output for sample in pair)
        )
        self.assertLess(final_left[48], DEFAULT_MAX_CUT_DB * (0.2 / 6.0))

    def test_invalid_blocks_are_rejected_without_raw_audio_fallback(self):
        processor = ORTFSpectralAttenuator()
        with self.assertRaises(ValueError):
            processor.process([(1.0, 0.0)], [(float("nan"), 0.0)])
        self.assertEqual(processor.frames_processed, 0)

        with self.assertRaises(ValueError):
            processor.process([(1.0, 0.0)], [])
        self.assertEqual(processor.frames_processed, 0)

        with self.assertRaises(ValueError):
            processor.process([(float("inf"), 0.0)], [(0.0, 0.0)])
        self.assertEqual(processor.frames_processed, 0)

        with self.assertRaises(ValueError):
            processor.process([(1.0, 0.0)])
        self.assertEqual(processor.frames_processed, 0)

        with self.assertRaises(ValueError):
            processor.process([(1.0, 0.0)], [])
        self.assertEqual(processor.frames_processed, 0)

        with self.assertRaises(ValueError):
            processor.process([(MAX_ABS_SAMPLE_VALUE + 1.0, 0.0)], [(0.0, 0.0)])
        self.assertEqual(processor.frames_processed, 0)

        with self.assertRaises(ValueError):
            processor.process([(1e308, 0.0)], [(0.0, 0.0)])
        self.assertEqual(processor.frames_processed, 0)

        # Bounds are validated before any sample in the rejected block is consumed.
        processor.process(silence(HOP_SIZE), silence(HOP_SIZE))
        control = ORTFSpectralAttenuator()
        control.process(silence(HOP_SIZE), silence(HOP_SIZE))
        before_rejection = processor.frames_processed
        with self.assertRaises(ValueError):
            processor.process(
                [(MAX_ABS_SAMPLE_VALUE + 1.0, 0.0)] * HOP_SIZE,
                silence(HOP_SIZE),
            )
        self.assertEqual(processor.frames_processed, before_rejection)
        self.assertEqual(
            processor.process(silence(HOP_SIZE), silence(HOP_SIZE)),
            control.process(silence(HOP_SIZE), silence(HOP_SIZE)),
        )

        # The inclusive documented boundary is accepted without clipping.
        processor.process(
            [(MAX_ABS_SAMPLE_VALUE, -MAX_ABS_SAMPLE_VALUE)],
            [(0.0, 0.0)],
        )

    def test_causality_is_independent_of_unseen_future_blocks(self):
        prefix_length = int(SAMPLE_RATE_HZ * 0.55)
        future_length = int(SAMPLE_RATE_HZ * 0.25)
        prefix_mics = tone_block(prefix_length, [(60, 0.2)])
        prefix_reference = tone_block(
            prefix_length, [(60, 0.2)], right_signs=[-1.0]
        )
        future_mics = tone_block(future_length, [(60, 0.2)])
        future_reference = tone_block(
            future_length, [(60, 0.2)], right_signs=[-1.0]
        )
        silent_future = silence(future_length)

        with_future = ORTFSpectralAttenuator()
        output_a = with_future.process(
            prefix_mics + future_mics,
            prefix_reference + future_reference,
        )
        different_future = ORTFSpectralAttenuator()
        output_b = different_future.process(
            prefix_mics + future_mics,
            prefix_reference + silent_future,
        )

        self.assertEqual(output_a[:prefix_length], output_b[:prefix_length])


if __name__ == "__main__":
    unittest.main()
