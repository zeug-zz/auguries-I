import unittest

from euterpe.ortf_capture_policy import (
    CLEANED_CAPTURE_BITS_PER_SAMPLE,
    CLEANED_CAPTURE_CHANNELS,
    CLEANED_CAPTURE_LABEL,
    CLEANED_CAPTURE_SAMPLE_FORMAT,
    CLEANED_CAPTURE_SCHEMA,
    CLEANED_CAPTURE_SOURCE,
    MAX_CAPTURE_BYTES,
    MAX_CAPTURE_SECONDS,
    PRE_ROLL_SECONDS,
    STEREO_INT24_FRAME_BYTES,
    WAV_HEADER_BUDGET_BYTES,
    CapturePolicyError,
    CleanedCapturePolicy,
    FrameInterval,
)
from euterpe.ortf_attenuation import FFT_SIZE


class CleanedCapturePolicyTests(unittest.TestCase):
    RATE = 48_000
    EPOCH = "dsp-session-a"

    def observe(
        self,
        policy,
        start,
        count,
        *,
        epoch=EPOCH,
        rate=RATE,
        reference_healthy=True,
        processor_output_valid=True,
    ):
        return policy.observe_block(
            start,
            count,
            epoch=epoch,
            sample_rate_hz=rate,
            reference_healthy=reference_healthy,
            processor_output_valid=processor_output_valid,
        )

    def plan(
        self,
        policy,
        cue,
        seconds,
        *,
        epoch=EPOCH,
        rate=RATE,
        generation=None,
        delay=0,
        ring_frames=None,
        inhibited=(),
    ):
        if ring_frames is None:
            ring_frames = PRE_ROLL_SECONDS * rate
        return policy.plan_capture(
            cue,
            seconds,
            raw_epoch=epoch,
            raw_sample_rate_hz=rate,
            raw_generation=(
                policy.generation if generation is None else generation
            ),
            measured_processing_delay_frames=delay,
            existing_ring_frame_count=ring_frames,
            inhibited_intervals=inhibited,
        )

    def test_healthy_silent_reference_keeps_cleaned_capture_valid(self):
        policy = CleanedCapturePolicy()
        # Zero-valued reference samples are described by health, not amplitude.
        observation = self.observe(policy, 0, self.RATE, reference_healthy=True)

        self.assertTrue(observation.valid)
        self.assertEqual(observation.interval, FrameInterval(0, self.RATE))
        result = self.plan(policy, self.RATE, 0.25)
        self.assertTrue(result.ready)
        self.assertEqual(result.metadata.source, CLEANED_CAPTURE_SOURCE)
        self.assertEqual(result.metadata.label, CLEANED_CAPTURE_LABEL)

    def test_reference_failure_invalidates_and_never_uses_raw_fallback(self):
        policy = CleanedCapturePolicy()
        rate = 100
        self.observe(policy, 0, 100, rate=rate)
        failure = self.observe(
            policy, 100, 20, rate=rate, reference_healthy=False
        )
        resumed = self.observe(policy, 120, 100, rate=rate)

        self.assertFalse(failure.valid)
        self.assertEqual(failure.reason, "reference_unavailable")
        self.assertEqual(resumed.interval, FrameInterval(120, 220))
        result = self.plan(policy, 200, 1.0, rate=rate)
        self.assertEqual(result.status, "rejected")
        self.assertEqual(result.reason, "window_crosses_invalid_samples")

    def test_processor_failure_invalidates_and_blocks_affected_window(self):
        policy = CleanedCapturePolicy()
        rate = 100
        self.observe(policy, 0, 100, rate=rate)
        failure = self.observe(
            policy, 100, 10, rate=rate, processor_output_valid=False
        )
        self.observe(policy, 110, 100, rate=rate)

        self.assertFalse(failure.valid)
        self.assertEqual(failure.reason, "processor_output_invalid")
        blocked = self.plan(policy, 200, 1.0, rate=rate)
        self.assertEqual(blocked.reason, "window_crosses_invalid_samples")

    def test_latency_maps_raw_endpoint_and_waits_for_delayed_cleaned_frames(self):
        policy = CleanedCapturePolicy()
        first = self.observe(policy, 0, 100, rate=100)
        cue_generation = first.generation

        pending = self.plan(
            policy,
            100,
            0.1,
            rate=100,
            generation=cue_generation,
            delay=8,
        )
        self.assertEqual(pending.status, "pending")
        self.assertEqual(pending.reason, "processing_delay_pending")
        self.assertEqual(pending.cleaned_endpoint_frame, 108)
        self.assertEqual(pending.ready_after_frame, 108)

        self.observe(policy, 100, 8, rate=100)
        ready = self.plan(
            policy,
            100,
            0.1,
            rate=100,
            generation=cue_generation,
            delay=8,
        )
        self.assertTrue(ready.ready)
        self.assertEqual((ready.start_frame, ready.end_frame_exclusive), (98, 108))

    def test_maps_using_the_measured_offline_attenuator_latency(self):
        policy = CleanedCapturePolicy()
        latency_frames = FFT_SIZE
        # The first FFT_SIZE output frames are padding, not valid cleaned audio.
        observation = self.observe(
            policy,
            0,
            latency_frames,
            processor_output_valid=False,
        )
        self.assertFalse(observation.valid)
        cue_generation = observation.generation

        pending = self.plan(
            policy,
            1_000,
            0.01,
            generation=cue_generation,
            delay=latency_frames,
        )
        self.assertEqual(pending.status, "pending")
        self.assertEqual(
            pending.cleaned_endpoint_frame, 1_000 + latency_frames
        )

        self.observe(policy, latency_frames, latency_frames)
        ready = self.plan(
            policy,
            1_000,
            0.01,
            generation=cue_generation,
            delay=latency_frames,
        )
        self.assertTrue(ready.ready)
        self.assertEqual(ready.end_frame_exclusive, 1_000 + latency_frames)

    def test_a_discontinuity_epoch_change_and_rate_change_break_intervals(self):
        policy = CleanedCapturePolicy()
        first = self.observe(policy, 0, 100)
        jumped = self.observe(policy, 105, 100)
        self.assertEqual(jumped.reset_reason, "discontinuity")
        self.assertGreater(jumped.generation, first.generation)
        old_cue = self.plan(
            policy, 200, 0.001, generation=first.generation
        )
        self.assertEqual(old_cue.reason, "stream_generation_changed")

        old_generation = jumped.generation
        changed_epoch = self.observe(
            policy, 0, 100, epoch="dsp-session-b"
        )
        self.assertEqual(changed_epoch.reset_reason, "epoch_changed")
        self.assertGreater(changed_epoch.generation, old_generation)
        wrong_epoch = self.plan(
            policy, 100, 0.001, epoch=self.EPOCH, rate=self.RATE
        )
        self.assertEqual(wrong_epoch.reason, "stream_epoch_changed")

        prior_generation = changed_epoch.generation
        changed_rate = self.observe(
            policy, 0, 100, epoch="dsp-session-b", rate=44_100
        )
        self.assertEqual(changed_rate.reset_reason, "sample_rate_changed")
        self.assertGreater(changed_rate.generation, prior_generation)
        wrong_rate = self.plan(
            policy,
            100,
            0.001,
            epoch="dsp-session-b",
            rate=self.RATE,
        )
        self.assertEqual(wrong_rate.reason, "sample_rate_changed")

    def test_invalid_samples_crossing_circular_wrap_are_rejected(self):
        policy = CleanedCapturePolicy()
        rate = 8_000
        capacity = PRE_ROLL_SECONDS * rate
        self.observe(policy, 0, 2 * capacity - 100, rate=rate)
        self.observe(
            policy,
            2 * capacity - 100,
            200,
            rate=rate,
            reference_healthy=False,
        )
        self.observe(policy, 2 * capacity + 100, 90_000, rate=rate)

        crossing = self.plan(
            policy,
            2 * capacity + 4_100,
            1.0,
            rate=rate,
        )
        self.assertEqual(crossing.reason, "window_crosses_invalid_samples")

    def test_valid_window_is_split_at_circular_ring_wrap(self):
        policy = CleanedCapturePolicy()
        rate = 8_000
        capacity = PRE_ROLL_SECONDS * rate
        endpoint = 4 * capacity + 50_000
        self.observe(policy, 0, endpoint, rate=rate)

        result = self.plan(
            policy, endpoint, MAX_CAPTURE_SECONDS, rate=rate
        )

        self.assertTrue(result.ready)
        self.assertEqual(result.ring_capacity_frames, capacity)
        self.assertEqual(result.ring_origin_frame, 0)
        self.assertEqual(result.ring_start_frame, 74_000)
        self.assertEqual(result.first_segment_frames, 22_000)
        self.assertEqual(result.second_segment_frames, 50_000)

    def test_nonzero_stream_and_reset_origins_rebase_ring_indices_before_wrap(self):
        cases = (
            (
                "nonzero stream start",
                250,
                False,
                "stream_start",
                self.EPOCH,
                100,
            ),
            (
                "nonzero discontinuity reset",
                5_000,
                True,
                "discontinuity",
                self.EPOCH,
                100,
            ),
            (
                "nonzero epoch reset",
                5_000,
                True,
                "epoch_changed",
                "dsp-session-b",
                100,
            ),
            (
                "nonzero sample-rate reset",
                5_000,
                True,
                "sample_rate_changed",
                self.EPOCH,
                200,
            ),
        )
        for label, origin, reset_first, expected_reset, epoch, rate in cases:
            with self.subTest(case=label):
                policy = CleanedCapturePolicy()
                if reset_first:
                    self.observe(
                        policy, 0, 100, epoch=self.EPOCH, rate=100
                    )
                capacity = PRE_ROLL_SECONDS * rate
                observation = self.observe(
                    policy,
                    origin,
                    2 * capacity + rate,
                    epoch=epoch,
                    rate=rate,
                )
                self.assertEqual(observation.reset_reason, expected_reset)
                self.assertEqual(observation.ring_origin_frame, origin)

                endpoint = origin + 2 * capacity + rate
                result = self.plan(
                    policy,
                    endpoint,
                    2.0,
                    epoch=epoch,
                    rate=rate,
                )

                self.assertTrue(result.ready)
                self.assertEqual(result.ring_capacity_frames, capacity)
                self.assertEqual(result.ring_origin_frame, origin)
                self.assertEqual(result.ring_start_frame, capacity - rate)
                self.assertEqual(result.first_segment_frames, rate)
                self.assertEqual(result.second_segment_frames, rate)

    def test_return_and_tail_inhibit_capture_and_contaminate_retained_pre_roll(self):
        policy = CleanedCapturePolicy()
        latest = 24 * self.RATE
        self.observe(policy, 0, latest)
        # The supplied interval includes both playback and its audible tail.
        return_and_tail = FrameInterval(10 * self.RATE, 12 * self.RATE)

        while_active = self.plan(
            policy,
            11 * self.RATE,
            1.0,
            inhibited=(return_and_tail,),
        )
        self.assertEqual(while_active.reason, "capture_inhibited")

        cue_at_interval_start = self.plan(
            policy,
            11 * self.RATE,
            1.0,
            inhibited=(FrameInterval(11 * self.RATE, 11 * self.RATE + 1),),
        )
        self.assertEqual(cue_at_interval_start.reason, "capture_inhibited")

        tail_retained_in_export = self.plan(
            policy,
            12 * self.RATE + 1_000,
            3.0,
            inhibited=(return_and_tail,),
        )
        self.assertEqual(
            tail_retained_in_export.reason, "pre_roll_contaminated"
        )

        after_contamination = self.plan(
            policy,
            15 * self.RATE,
            3.0,
            inhibited=(return_and_tail,),
        )
        self.assertTrue(after_contamination.ready)

    def test_positive_latency_checks_return_tail_in_raw_pre_roll_coordinates(self):
        policy = CleanedCapturePolicy()
        rate = 100
        self.observe(policy, 0, 2_300, rate=rate)
        # The tail overlaps the raw window's oldest frame boundary (2,000)
        # but is earlier than the delayed cleaned-ring window (2,100..2,300).
        returned_tail = FrameInterval(1_995, 2_005)

        result = self.plan(
            policy,
            2_200,
            2.0,
            rate=rate,
            delay=100,
            inhibited=(returned_tail,),
        )

        self.assertEqual(result.cleaned_endpoint_frame, 2_300)
        self.assertEqual((result.start_frame, result.end_frame_exclusive), (2_100, 2_300))
        self.assertFalse(
            returned_tail.intersects(
                result.start_frame, result.end_frame_exclusive
            )
        )
        self.assertTrue(returned_tail.intersects(2_000, 2_200))
        self.assertEqual(result.reason, "pre_roll_contaminated")

    def test_48khz_export_keeps_12s_ring_and_24bit_stereo_metadata(self):
        policy = CleanedCapturePolicy()
        self.observe(policy, 0, 12 * self.RATE)
        result = self.plan(policy, 12 * self.RATE, MAX_CAPTURE_SECONDS)

        self.assertTrue(result.ready)
        self.assertEqual(result.ring_capacity_frames, 12 * self.RATE)
        self.assertEqual(result.frame_count, 9 * self.RATE)
        self.assertEqual(
            result.payload_bytes,
            result.frame_count * STEREO_INT24_FRAME_BYTES,
        )
        self.assertEqual(
            result.bounded_file_bytes,
            result.payload_bytes + WAV_HEADER_BUDGET_BYTES,
        )
        self.assertLessEqual(result.bounded_file_bytes, MAX_CAPTURE_BYTES)
        self.assertEqual(
            result.metadata.as_dict(),
            {
                "schema": CLEANED_CAPTURE_SCHEMA,
                "label": CLEANED_CAPTURE_LABEL,
                "source": CLEANED_CAPTURE_SOURCE,
                "sample_rate_hz": self.RATE,
                "channels": CLEANED_CAPTURE_CHANNELS,
                "bits_per_sample": CLEANED_CAPTURE_BITS_PER_SAMPLE,
                "sample_format": CLEANED_CAPTURE_SAMPLE_FORMAT,
            },
        )

    def test_existing_ring_must_remain_exactly_12_seconds_at_running_rate(self):
        policy = CleanedCapturePolicy()
        self.observe(policy, 0, 12 * self.RATE)

        result = self.plan(
            policy,
            12 * self.RATE,
            1.0,
            ring_frames=11 * self.RATE,
        )

        self.assertEqual(result.reason, "pre_roll_capacity_mismatch")
        self.assertEqual(result.ring_capacity_frames, 12 * self.RATE)

    def test_running_rate_export_is_capped_by_wav_budget_without_fixed_rate(self):
        rate = 192_000
        policy = CleanedCapturePolicy()
        self.observe(policy, 0, 12 * rate, rate=rate)
        result = self.plan(policy, 12 * rate, MAX_CAPTURE_SECONDS, rate=rate)
        byte_limited_frames = (
            MAX_CAPTURE_BYTES - WAV_HEADER_BUDGET_BYTES
        ) // STEREO_INT24_FRAME_BYTES

        self.assertTrue(result.ready)
        self.assertEqual(result.metadata.sample_rate_hz, rate)
        self.assertEqual(result.frame_count, byte_limited_frames)
        self.assertEqual(result.bounded_file_bytes, MAX_CAPTURE_BYTES)
        self.assertLessEqual(
            result.frame_count / rate, MAX_CAPTURE_SECONDS
        )

    def test_duration_and_frame_bounds_fail_closed(self):
        policy = CleanedCapturePolicy()
        self.observe(policy, 0, 12 * self.RATE)
        for seconds in (0, -1, MAX_CAPTURE_SECONDS + 0.01, True):
            with self.subTest(seconds=seconds):
                with self.assertRaises(CapturePolicyError):
                    self.plan(policy, 12 * self.RATE, seconds)

        with self.assertRaises(CapturePolicyError):
            self.observe(
                policy,
                12 * self.RATE,
                1,
                reference_healthy=1,
            )


if __name__ == "__main__":
    unittest.main()
