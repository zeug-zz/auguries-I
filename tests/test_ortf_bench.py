import unittest

from euterpe.ortf_attenuation import DEFAULT_MAX_CUT_DB, FFT_SIZE
from euterpe.ortf_bench import _fixture, run_bench


class ORTFBenchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = run_bench()

    def test_fixture_keeps_clean_bed_and_reference_as_separate_sources(self):
        fixture = _fixture()

        self.assertEqual(fixture.reference, fixture.bed)
        self.assertTrue(
            all(
                pair == (0.0, 0.0)
                for pair in fixture.clean[: fixture.calibration_end]
            )
        )
        for scene in ("voice_3_4_transient", "memory_5_6_transient"):
            start, end = next(
                (start, end)
                for name, start, end in fixture.labels
                if name == scene
            )
            self.assertTrue(
                all(pair == (0.0, 0.0) for pair in fixture.reference[start:end])
            )
            self.assertTrue(
                any(pair != (0.0, 0.0) for pair in fixture.clean[start:end])
            )

        self.assertNotEqual(fixture.delays[0], fixture.delays[1])
        self.assertNotEqual(fixture.gains[0], fixture.gains[1])
        self.assertNotEqual(fixture.filters[0], fixture.filters[1])

    def test_microphones_are_clean_source_plus_independent_causal_bed_paths(self):
        fixture = _fixture()
        check_indices = (
            fixture.calibration_end + 5_000,
            fixture.bed_level_step + 5_000,
            fixture.mic_gain_step + 5_000,
        )

        for sample_index in check_indices:
            for channel in (0, 1):
                filtered = 0.0
                for tap_index, tap in enumerate(fixture.filters[channel]):
                    source_index = (
                        sample_index - fixture.delays[channel] - tap_index
                    )
                    if source_index >= 0:
                        filtered += tap * fixture.reference[source_index][channel]
                side_gain = (
                    fixture.mic_gain_after_step[channel]
                    if sample_index >= fixture.mic_gain_step
                    and sample_index < next(
                        end
                        for name, _, end in fixture.labels
                        if name == "mic_gain_step"
                    )
                    else 1.0
                )
                expected = (
                    fixture.clean[sample_index][channel]
                    + fixture.gains[channel] * side_gain * filtered
                )
                self.assertAlmostEqual(
                    fixture.microphones[sample_index][channel], expected, places=12
                )

    def test_report_verifies_comparison_metrics_and_keeps_9db_deferred(self):
        report = self.report

        self.assertTrue(report["synthetic_only"])
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["readiness"], "not_evaluated")
        self.assertEqual(report["spectral_latency_samples"], FFT_SIZE)
        self.assertEqual(report["default_cap_db"], DEFAULT_MAX_CUT_DB)
        self.assertEqual(DEFAULT_MAX_CUT_DB, 24.0)
        self.assertEqual(report["consider_9_db"]["decision"], "deferred")
        self.assertFalse(report["consider_9_db"]["enabled"])

        checks = {check["name"]: check for check in report["checks"]}
        self.assertTrue(checks)
        self.assertTrue(all(check["status"] == "PASS" for check in checks.values()))
        self.assertTrue(
            {
                "reference_contains_bed_only",
                "independent_fixed_fit_is_measurable",
                "bed_level_change_reaches_reference_and_mics",
                "mic_side_gain_step_leaves_prefader_reference_stable",
                "default_spectral_cut_is_bounded_at_24_db",
                "stable_bed_tone_is_attenuated_after_warmup",
                "same_pitch_and_unpitched_collaborator_onsets_remain_active",
                "off_peak_collaborator_energy_is_not_blanket_attenuated",
                "zero_bed_excluded_pair_transients_survive_release_in_order",
                "collaborator_stereo_order_is_preserved",
            }
            <= set(checks)
        )

        calibration = report["fixture"]["calibration"]
        self.assertEqual(calibration["clean_source_rms"], 0.0)
        self.assertTrue(calibration["disjoint_from_evaluation"])
        fitted = report["fixture"]["fitted_delay_gain"]
        self.assertEqual(
            [item["delay_samples"] for item in fitted],
            report["fixture"]["true_delay_samples"],
        )
        self.assertNotEqual(fitted[0]["gain"], fitted[1]["gain"])

        windows = {window["name"]: window for window in report["windows"]}
        self.assertTrue(
            {
                "bed_level_change",
                "mic_gain_step",
                "same_pitch_collaborator",
                "unpitched_collaborator",
                "voice_3_4_transient",
                "memory_5_6_transient",
            }
            <= set(windows)
        )
        for window in report["windows"]:
            self.assertEqual(set(window["channels"]), {"L", "R"})
            for side in ("L", "R"):
                self.assertEqual(
                    set(window["channels"][side]), {"raw", "fixed", "spectral"}
                )

        onset_checks = report["summary_metrics"]["collaborator_onsets_and_activity"]
        for scene in ("same_pitch_collaborator", "unpitched_collaborator"):
            for mode in ("raw", "fixed", "spectral"):
                for side in ("L", "R"):
                    metrics = onset_checks[scene][mode][side]
                    self.assertGreaterEqual(metrics["activity_ratio"], 1.2)
                    self.assertLessEqual(
                        metrics["onset_detected_after_samples"], int(0.02 * 48_000)
                    )

        transients = report["summary_metrics"]["excluded_pair_transients"]
        for scene in ("voice_3_4_transient", "memory_5_6_transient"):
            self.assertEqual(transients[scene]["reference_rms"], 0.0)
            for mode in ("raw", "fixed", "spectral"):
                metrics = transients[scene]["modes"][mode]
                self.assertEqual(
                    metrics["dominant_channel"],
                    "L" if scene.startswith("voice") else "R",
                )
                self.assertTrue(
                    all(
                        0.85 <= ratio <= 1.15
                        for ratio in metrics["peak_ratio_to_clean_by_channel"]
                    )
                )

    def test_every_window_reports_raw_fixed_and_spectral_error_to_clean(self):
        for window in self.report["windows"]:
            for side in ("L", "R"):
                for mode in ("raw", "fixed", "spectral"):
                    metrics = window["channels"][side][mode]
                    self.assertGreaterEqual(metrics["rms"], 0.0)
                    self.assertGreaterEqual(metrics["error_rms_vs_clean"], 0.0)


if __name__ == "__main__":
    unittest.main()
