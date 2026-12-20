import math
import unittest
from dataclasses import FrozenInstanceError

from euterpe.capture import MAX_CAPTURE_BYTES, MAX_CAPTURE_DURATION_MS
from euterpe.capture_planner import (
    CapturePlanError,
    HEADER_MARGIN_BYTES,
    plan_capture,
)
import euterpe.capture_planner as planner


class CapturePlannerTests(unittest.TestCase):
    def test_imports_the_capture_limits_by_identity(self):
        self.assertIs(planner.MAX_CAPTURE_DURATION_MS, MAX_CAPTURE_DURATION_MS)
        self.assertIs(planner.MAX_CAPTURE_BYTES, MAX_CAPTURE_BYTES)

    def test_returns_exact_bounded_plan(self):
        plan = plan_capture(8, 72, start_beat=4)
        seconds = 8 * 60 / 72
        self.assertEqual(plan.start_beat, 4)
        self.assertEqual(plan.end_beat, 12)
        self.assertEqual(plan.beats, 8)
        self.assertEqual(plan.seconds, seconds)
        self.assertEqual(plan.tempo_bpm, 72)
        self.assertEqual(
            plan.estimated_bytes,
            math.ceil(seconds * 48_000) * 2 * 3 + HEADER_MARGIN_BYTES,
        )
        with self.assertRaises(FrozenInstanceError):
            plan.beats = 1

    def test_duration_boundary_is_inclusive(self):
        plan = plan_capture(12, 72, start_beat=0)
        self.assertEqual(plan.seconds, MAX_CAPTURE_DURATION_MS / 1_000)
        with self.assertRaises(CapturePlanError) as raised:
            plan_capture(12.01, 72, start_beat=0)
        self.assertEqual(raised.exception.code, "exceeds_duration")

    def test_unverified_tempo_is_rejected(self):
        for tempo in (None, math.nan, 0, 1_000, True):
            with self.subTest(tempo=tempo):
                with self.assertRaises(CapturePlanError) as raised:
                    plan_capture(1, tempo, start_beat=0)
                self.assertEqual(raised.exception.code, "tempo_unverified")

    def test_size_bound_is_enforced_independently(self):
        with self.assertRaises(CapturePlanError) as raised:
            plan_capture(
                6,
                120,
                start_beat=0,
                sample_rate=192_000,
                channels=2,
                bytes_per_sample=4,
            )
        self.assertEqual(raised.exception.code, "exceeds_size")

    def test_nonpositive_beats_are_rejected(self):
        for beats in (0, -1):
            with self.subTest(beats=beats):
                with self.assertRaises(CapturePlanError) as raised:
                    plan_capture(beats, 72, start_beat=0)
                self.assertEqual(raised.exception.code, "invalid_beats")


if __name__ == "__main__":
    unittest.main()
