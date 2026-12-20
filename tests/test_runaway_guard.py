import unittest
from pathlib import Path

from euterpe.analysis_features import FeatureFrame, SOURCE_LOTTERY_IN, SOURCE_VOICE
from euterpe.analysis_mapper import AnalysisMapper
from euterpe.analysis_service import AnalysisService
from euterpe.runaway_guard import (
    RunawayGuardState,
    RunawayObservation,
    observation_from_summary,
    output_loudness_from_summary,
    step,
)


class RunawayGuardTests(unittest.TestCase):
    def test_guard_reads_output_from_a_real_v4_service_summary(self):
        mapper = AnalysisMapper()
        state = None
        for sequence in range(6):
            at = sequence / 10.0
            for source, loudness, brightness in (
                (SOURCE_LOTTERY_IN, -30.0, 1400.0),
                (SOURCE_VOICE, -20.0, 3200.0),
            ):
                mapper.observe(
                    FeatureFrame(
                        sequence=sequence,
                        source=source,
                        loudness_db=loudness,
                        brightness_hz=brightness,
                        onset=0,
                        pitch_midi=-1.0,
                        pitch_salience=0.0,
                        received_at=at,
                    )
                )
            if sequence >= 3:
                state = mapper.evaluate(at)

        summaries = []
        repo_root = Path(__file__).resolve().parents[1] / "tmp" / "test-runaway-guard"
        service = AnalysisService(
            receiver=object(),
            mapper=mapper,
            summary_path=repo_root / "tmp" / "live-analysis" / "summary.json",
            repo_root=repo_root,
            operator_config_path=repo_root
            / "tmp"
            / "live-analysis"
            / "operator.json",
            monotonic_clock=lambda: 0.5,
            unix_clock=lambda: 100.5,
            writer=lambda _path, summary: summaries.append(summary),
        )
        service._publish(state, 0.5)
        summary = summaries[-1]

        self.assertEqual(summary["schema"], "euterpe.feature-summary/4")
        self.assertTrue(summary["output"]["fresh"])
        self.assertEqual(summary["output"]["loudness_db"], -20.0)
        observation = observation_from_summary(
            summary,
            0.5,
            summary_fresh=summary["fresh"],
        )
        self.assertIsNotNone(observation)
        self.assertEqual(observation.mic_loudness_db, -30.0)
        self.assertEqual(observation.out_loudness_db, -20.0)

    def test_correlated_rise_triggers_on_the_third_window(self):
        state = RunawayGuardState()
        frames = (
            RunawayObservation(-40.0, -42.0, 0.0),
            RunawayObservation(-38.5, -40.5, 0.5),
            RunawayObservation(-37.0, -39.0, 1.0),
        )
        for frame in frames[:-1]:
            state = step(state, frame.t, frame, tap_available=True)
            self.assertFalse(state.alert)

        state = step(state, frames[-1].t, frames[-1], tap_available=True)
        self.assertTrue(state.alert)
        self.assertEqual(state.reason, "correlated-rise")
        self.assertEqual(state.factor, 1.0)

    def test_uncorrelated_and_only_mic_rising_frames_do_not_trigger(self):
        uncorrelated = RunawayGuardState()
        frames = (
            (-40.0, -40.0),
            (-39.0, -30.0),
            (-38.0, -40.0),
            (-37.0, -30.0),
            (-36.0, -28.0),
            (-33.0, -25.0),
        )
        for index, (mic, output) in enumerate(frames):
            timestamp = float(index)
            uncorrelated = step(
                uncorrelated,
                timestamp,
                RunawayObservation(mic, output, timestamp),
                tap_available=True,
            )
        self.assertFalse(uncorrelated.alert)
        self.assertEqual(uncorrelated.factor, 1.0)

        only_mic = RunawayGuardState()
        for index, mic in enumerate((-40.0, -38.0, -34.0)):
            timestamp = float(index)
            only_mic = step(
                only_mic,
                timestamp,
                RunawayObservation(mic, -40.0 - index, timestamp),
                tap_available=True,
            )
        self.assertFalse(only_mic.alert)
        self.assertEqual(only_mic.factor, 1.0)

    def test_missing_or_stale_output_tap_is_inactive(self):
        missing = {
            "fresh": True,
            "accepted": {"loudness": {"value": -30.0}},
            "output": {"fresh": False, "loudness_db": -20.0},
        }
        self.assertIsNone(output_loudness_from_summary(missing))
        self.assertIsNone(observation_from_summary(missing, 1.0, summary_fresh=True))
        self.assertIsNone(
            observation_from_summary(
                {
                    **missing,
                    "output": {"fresh": True, "loudness_db": -20.0},
                },
                1.0,
                summary_fresh=False,
            )
        )

        state = step(
            RunawayGuardState(),
            1.0,
            None,
            tap_available=False,
        )
        self.assertEqual(state.reason, "guard-no-tap")
        self.assertFalse(state.alert)
        self.assertEqual(state.factor, 1.0)
        self.assertEqual(state.history, ())

    def test_ramp_reaches_half_within_one_second(self):
        state = RunawayGuardState()
        for timestamp, loudness in (
            (0.0, -40.0),
            (0.5, -38.5),
            (1.0, -37.0),
        ):
            state = step(
                state,
                timestamp,
                RunawayObservation(loudness, loudness - 2.0, timestamp),
                tap_available=True,
            )
        self.assertTrue(state.alert)
        halfway = step(state, 1.5, tap_available=True)
        self.assertAlmostEqual(halfway.factor, 0.75)
        minimum = step(halfway, 2.0, tap_available=True)
        self.assertEqual(minimum.factor, 0.5)
        self.assertTrue(minimum.alert)

    def test_recovery_waits_for_five_quiet_seconds(self):
        state = RunawayGuardState()
        for timestamp, loudness in (
            (0.0, -40.0),
            (0.5, -38.5),
            (1.0, -37.0),
        ):
            state = step(
                state,
                timestamp,
                RunawayObservation(loudness, loudness - 2.0, timestamp),
                tap_available=True,
            )
        state = step(state, 2.0, tap_available=True)
        self.assertEqual(state.factor, 0.5)

        # Output stops rising with the mic, starting the quiet interval.
        state = step(
            state,
            2.1,
            RunawayObservation(-30.0, -50.0, 2.1),
            tap_available=True,
        )
        before_recovery = step(state, 7.09, tap_available=True)
        self.assertEqual(before_recovery.factor, 0.5)
        at_recovery_start = step(before_recovery, 7.1, tap_available=True)
        self.assertEqual(at_recovery_start.factor, 0.5)
        after_recovery = step(at_recovery_start, 8.1, tap_available=True)
        self.assertAlmostEqual(after_recovery.factor, 0.6)
        self.assertTrue(after_recovery.alert)


if __name__ == "__main__":
    unittest.main()
