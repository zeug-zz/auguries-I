import inspect
import random
import unittest

from euterpe.tempo_follow import TempoFollowError, decide, tempo_target
from euterpe.tempo_source import TempoSourceConfig


class TempoFollowTests(unittest.TestCase):
    def test_operator_selected_target(self):
        summary = {"tempo_source": {"verified_bpm": 120}}
        self.assertEqual(
            tempo_target(TempoSourceConfig(tempo_source="manual", manual_bpm=130.9), summary),
            130.9,
        )
        self.assertEqual(
            tempo_target(TempoSourceConfig(
                tempo_source="measured-within-band",
                manual_bpm=128.3,
                band_percent=5,
            ), {
                "tempo_source": {"verified_bpm": 128.3}
            }),
            128.3,
        )

    def test_no_verified_target(self):
        decision = decide(
            TempoSourceConfig(tempo_source="measured"), {}, 120,
            capture_active=False,
        )
        self.assertEqual(decision.action, "no-target")
        self.assertIsNone(decision.new_bpm)

    def test_steps_converge_within_two_percent(self):
        config = TempoSourceConfig(tempo_source="manual", manual_bpm=130.9)
        live = 72.0
        stopped = False
        steps = 0
        for _ in range(40):
            decision = decide(config, None, live, capture_active=False)
            if decision.action == "deadband":
                stopped = True
                break
            self.assertEqual(decision.action, "step")
            self.assertLessEqual(abs(decision.new_bpm - live), live * 0.02)
            live = decision.new_bpm
            steps += 1
        self.assertTrue(stopped)
        self.assertLessEqual(steps, 40)
        self.assertLessEqual(abs(live - 130.9), 0.5)

    def test_step_rounds_toward_live_and_respects_exact_bound(self):
        config = TempoSourceConfig(tempo_source="manual", manual_bpm=124.6)
        decision = decide(config, None, 73.44, capture_active=False)
        self.assertLessEqual(decision.new_bpm - 73.44, 73.44 * 0.02)

    def test_step_bound_property_for_random_tempo_pairs(self):
        rng = random.Random(5505)
        for _ in range(1000):
            live = rng.uniform(40, 200)
            target = rng.uniform(40, 200)
            if abs(target - live) < 0.5:
                continue
            decision = decide(
                TempoSourceConfig(tempo_source="manual", manual_bpm=target),
                None, live, capture_active=False,
            )
            self.assertLessEqual(abs(decision.new_bpm - live), live * 0.02)

    def test_deadband_and_capture_freeze(self):
        config = TempoSourceConfig(tempo_source="manual", manual_bpm=130.9)
        self.assertEqual(
            decide(config, None, 130.6, capture_active=False).action, "deadband"
        )
        self.assertEqual(
            decide(config, None, 72, capture_active=True).action, "frozen"
        )

    def test_range_clamps_target_and_step(self):
        decision = decide(
            TempoSourceConfig(tempo_source="manual", manual_bpm=250),
            None, 199, capture_active=False,
        )
        self.assertEqual(decision.target, 200)
        self.assertEqual(decision.new_bpm, 200)

    def test_invalid_live_tempo(self):
        with self.assertRaises(TempoFollowError) as caught:
            decide(TempoSourceConfig(), None, float("nan"), capture_active=False)
        self.assertEqual(caught.exception.code, "invalid_live_tempo")

    def test_source_cannot_be_model_selected(self):
        self.assertEqual(
            set(inspect.signature(decide).parameters),
            {"config", "summary", "live_bpm", "capture_active", "bpm_range"},
        )


if __name__ == "__main__":
    unittest.main()
