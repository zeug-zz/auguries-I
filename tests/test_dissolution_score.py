import json
from pathlib import Path
import shutil
import unittest
import uuid
from unittest.mock import patch

from euterpe.dissolution_score import (
    REGION_BANDS,
    ScoreInputs,
    initial_state,
    publish,
    step,
)


class DissolutionScoreTests(unittest.TestCase):
    def test_target_and_index_clamp_to_current_band(self):
        state = initial_state(now=0.0, index=0.94)
        state = step(
            state,
            20.0,
            ScoreInputs(considered_nudge=0.10, room_coupling=1.0),
        )
        lower, upper = REGION_BANDS["kleros"]
        self.assertEqual(state.target, upper)
        self.assertGreaterEqual(state.index, lower)
        self.assertLessEqual(state.index, upper)
        self.assertEqual(state.index, upper)

    def test_region_change_glides_into_band_no_faster_than_limits(self):
        state = initial_state(now=0.0, index=0.95)
        state = step(state, 0.0, ScoreInputs(cue="next"))
        self.assertEqual(state.region, "mnemosyne")
        self.assertEqual(state.index, 0.95)

        first_in_band_at = None
        previous_index = state.index
        for second in range(1, 13):
            state = step(state, float(second))
            self.assertLessEqual(abs(state.index - previous_index), 0.02 + 1e-12)
            previous_index = state.index
            if state.index <= REGION_BANDS["mnemosyne"][1]:
                first_in_band_at = second
                break

        self.assertIsNotNone(first_in_band_at)
        self.assertGreaterEqual(first_in_band_at, 10)
        self.assertAlmostEqual(state.index, REGION_BANDS["mnemosyne"][1])

    def test_freeze_holds_index_target_and_palettes_until_another_cue(self):
        state = initial_state(now=0.0, active_palettes={"voice": {"mode": "line"}})
        state = step(
            state,
            1.0,
            ScoreInputs(
                cue="freeze",
                active_palettes={"voice": {"mode": "drone"}},
                considered_nudge=-0.1,
            ),
        )
        frozen_values = (state.index, state.target, state.active_palettes)
        state = step(
            state,
            50.0,
            ScoreInputs(
                active_palettes={"voice": {"mode": "changed"}},
                considered_nudge=-0.1,
            ),
            lot_source=lambda: 0.0,
        )
        self.assertTrue(state.frozen)
        self.assertEqual(
            (state.index, state.target, state.active_palettes), frozen_values
        )

        state = step(state, 51.0, ScoreInputs(cue="denser"))
        self.assertFalse(state.frozen)
        self.assertAlmostEqual(state.density_bias, 0.1)

    def test_silence_and_density_cues_are_bounded(self):
        state = initial_state(now=0.0, index=0.80)
        state = step(state, 1.0, ScoreInputs(cue="silence"))
        self.assertTrue(state.silenced)
        self.assertGreater(state.index, 0.80)
        state = step(state, 1.0, ScoreInputs(cue="denser"))
        self.assertFalse(state.silenced)
        for _ in range(20):
            state = step(state, state.updated_at, ScoreInputs(cue="denser"))
        self.assertEqual(state.density_bias, 1.0)
        for _ in range(30):
            state = step(state, state.updated_at, ScoreInputs(cue="sparser"))
        self.assertEqual(state.density_bias, -1.0)

    def test_stale_macro_draws_bounded_drift_and_reports_status(self):
        state = initial_state(now=0.0, index=0.90)
        draws = []

        def lot():
            draws.append(True)
            return 0.0

        state = step(state, 121.0, lot_source=lot)
        self.assertTrue(state.macro_stale)
        self.assertEqual(len(draws), 1)
        lower, upper = REGION_BANDS[state.region]
        self.assertGreaterEqual(state.index, lower)
        self.assertLessEqual(state.index, upper)
        self.assertLess(state.target, 0.90)

    def test_a_grain_of_sand_tends_to_one(self):
        state = initial_state(now=0.0)
        for _ in range(4):
            state = step(state, 0.0, ScoreInputs(cue="next", macro_tick=True))
        self.assertEqual(state.region, "a_grain_of_sand")
        state = step(state, 300.0, ScoreInputs(macro_tick=True))
        self.assertEqual(state.target, 1.0)
        self.assertEqual(state.index, 1.0)

    def test_pacing_landmarks_do_not_transition_or_start_an_ending(self):
        state = initial_state(now=0.0, index=0.90)

        for second in (1199.99, 1200.0, 1799.99, 1800.0):
            with self.subTest(second=second):
                state = step(state, second, lot_source=lambda: 0.5)
                self.assertEqual(state.region, "kleros")
                self.assertEqual(state.region_started_at, 0.0)
                self.assertFalse(state.ending)
                self.assertFalse(state.silenced)
                self.assertFalse(state.frozen)

    def test_end_targets_band_maximum_and_marks_ending(self):
        state = initial_state(now=0.0, index=0.80)
        state = step(state, 0.0, ScoreInputs(cue="end"))
        self.assertTrue(state.ending)
        self.assertEqual(state.target, REGION_BANDS[state.region][1])
        state = step(state, 1.0)
        self.assertGreater(state.index, 0.80)

    def test_end_preserves_stop_flags_and_stop_cues_latch_during_coda(self):
        state = step(initial_state(now=0.0), 0.0, ScoreInputs(cue="silence"))
        self.assertTrue(state.silenced)

        state = step(state, 0.0, ScoreInputs(cue="end"))
        self.assertTrue(state.ending)
        self.assertTrue(state.silenced)
        self.assertFalse(state.frozen)

        state = step(state, 0.1, ScoreInputs(cue="denser"))
        self.assertTrue(state.ending)
        self.assertTrue(state.silenced)

        state = step(state, 0.2, ScoreInputs(cue="freeze"))
        self.assertTrue(state.silenced)
        self.assertTrue(state.frozen)

        frozen_before_end = step(
            initial_state(now=0.5),
            0.5,
            ScoreInputs(cue="freeze"),
        )
        frozen_after_end = step(
            frozen_before_end,
            0.5,
            ScoreInputs(cue="end"),
        )
        self.assertTrue(frozen_after_end.ending)
        self.assertTrue(frozen_after_end.frozen)
        self.assertFalse(frozen_after_end.silenced)

        state = step(
            initial_state(now=1.0),
            1.0,
            ScoreInputs(cue="end"),
        )
        self.assertTrue(state.ending)
        self.assertFalse(state.silenced)
        self.assertFalse(state.frozen)

        state = step(state, 1.1, ScoreInputs(cue="silence"))
        self.assertTrue(state.silenced)
        self.assertFalse(state.frozen)
        state = step(state, 1.2, ScoreInputs(cue="denser"))
        self.assertTrue(state.silenced)
        self.assertFalse(state.frozen)
        state = step(state, 1.3, ScoreInputs(cue="freeze"))
        self.assertTrue(state.silenced)
        self.assertTrue(state.frozen)

    def test_unknown_cue_is_rejected(self):
        with self.assertRaises(ValueError):
            ScoreInputs(cue="not-a-cue")

    def test_publish_atomically_writes_state_json_under_project_tmp(self):
        state = step(
            initial_state(now=12.0),
            13.0,
            ScoreInputs(active_palettes={"voice": ["line", "drone"]}),
        )
        isolated_root = Path("tmp") / f"test-score-{uuid.uuid4().hex}"
        scratch = isolated_root / "tmp" / "dissolution"
        scratch.mkdir(parents=True)
        try:
            target = Path("tmp") / "dissolution" / "state.json"
            output_target = scratch / "state.json"
            with patch("euterpe.dissolution_score._REPO_ROOT", isolated_root.resolve()):
                publish(state, target)
            payload = json.loads(output_target.read_text())
            self.assertEqual(payload["index"], state.index)
            self.assertEqual(payload["region"], state.region)
            self.assertEqual(payload["age_seconds"], 1.0)
            self.assertEqual(payload["active_palettes"]["voice"], ["line", "drone"])
            self.assertFalse(payload["flags"]["macro_stale"])
            self.assertEqual(list(scratch.iterdir()), [output_target])
        finally:
            shutil.rmtree(isolated_root)


if __name__ == "__main__":
    unittest.main()
