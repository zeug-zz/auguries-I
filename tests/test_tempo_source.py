import json
import random
import unittest

from euterpe.tempo_source import (
    MAX_OPERATOR_CONFIG_BYTES,
    OPERATOR_CONFIG_SCHEMA,
    TempoSourceConfig,
    TempoSourceConfigError,
    TempoSourceOverrides,
    TempoSourceResolver,
    parse_operator_config_json,
)


class TempoSourceConfigTests(unittest.TestCase):
    def test_unset_source_defaults_from_manual_bpm_availability(self):
        measured = parse_operator_config_json(
            json.dumps({"schema": OPERATOR_CONFIG_SCHEMA})
        )
        manual = parse_operator_config_json(
            json.dumps(
                {
                    "schema": OPERATOR_CONFIG_SCHEMA,
                    "manual_bpm": 130.9,
                }
            )
        )

        self.assertEqual(measured.mode, "measured")
        self.assertEqual(manual.mode, "manual")
        self.assertEqual(manual.manual_bpm, 130.9)
        self.assertEqual(manual.band_confidence, 0.25)
        # An 8-beat, 3668 ms DP4 loop gives 8 * 60000 / 3668 ~= 130.9 BPM.
        self.assertAlmostEqual(8 * 60000 / 3668, 130.9, places=1)

    def test_cli_overrides_apply_only_explicit_fields(self):
        file_config = TempoSourceConfig(
            tempo_source="manual",
            manual_bpm=120.0,
            band_percent=5.0,
            band_confidence=0.4,
        )
        effective = TempoSourceOverrides(
            tempo_source="measured-within-band",
            manual_bpm=130.9,
            band_confidence=0.3,
        ).apply(file_config)

        self.assertEqual(effective.mode, "measured-within-band")
        self.assertEqual(effective.manual_bpm, 130.9)
        self.assertEqual(effective.band_percent, 5.0)
        self.assertEqual(effective.band_confidence, 0.3)

        cli_manual = TempoSourceOverrides(manual_bpm=130.9).apply(
            TempoSourceConfig()
        )
        self.assertEqual(cli_manual.mode, "manual")

    def test_config_rejects_missing_requirements_bad_ranges_and_nonfinite_values(self):
        invalid_payloads = (
            {"schema": OPERATOR_CONFIG_SCHEMA, "tempo_source": "manual"},
            {
                "schema": OPERATOR_CONFIG_SCHEMA,
                "tempo_source": "measured-within-band",
                "manual_bpm": 130.9,
            },
            {
                "schema": OPERATOR_CONFIG_SCHEMA,
                "manual_bpm": 130.9,
                "band_percent": 0,
            },
            {
                "schema": OPERATOR_CONFIG_SCHEMA,
                "tempo_source": "measured-within-band",
                "manual_bpm": 130.9,
                "band_percent": 20.01,
            },
            {
                "schema": OPERATOR_CONFIG_SCHEMA,
                "manual_bpm": True,
            },
            {
                "schema": OPERATOR_CONFIG_SCHEMA,
                "manual_bpm": 1000,
            },
            {
                "schema": OPERATOR_CONFIG_SCHEMA,
                "band_confidence": -0.01,
            },
            {
                "schema": OPERATOR_CONFIG_SCHEMA,
                "band_confidence": 1.01,
            },
            {
                "schema": OPERATOR_CONFIG_SCHEMA,
                "tempo_source": "model",
            },
            {
                "schema": OPERATOR_CONFIG_SCHEMA,
                "unexpected": 1,
            },
            {
                "schema": OPERATOR_CONFIG_SCHEMA,
                "model_output": {
                    "tempo_source": "manual",
                    "manual_bpm": 120,
                },
            },
        )
        for data in invalid_payloads:
            with self.subTest(data=data), self.assertRaises(TempoSourceConfigError):
                parse_operator_config_json(json.dumps(data))

        for payload in (
            '{"schema":"euterpe.operator/1","schema":"other"}',
            '{"schema":"euterpe.operator/1","manual_bpm":NaN}',
            "{not json",
            " " * (MAX_OPERATOR_CONFIG_BYTES + 1),
        ):
            with self.subTest(payload=payload), self.assertRaises(
                TempoSourceConfigError
            ):
                parse_operator_config_json(payload)

    def test_config_bounds_include_manual_endpoints_and_band_upper_endpoint(self):
        minimum = TempoSourceConfig(manual_bpm=20)
        maximum = TempoSourceConfig(
            tempo_source="measured-within-band",
            manual_bpm=999,
            band_percent=20,
        )
        self.assertEqual(minimum.manual_bpm, 20.0)
        self.assertEqual(maximum.manual_bpm, 999.0)
        self.assertEqual(maximum.band_percent, 20.0)


class TempoSourceResolverTests(unittest.TestCase):
    def test_manual_tempo_is_verified_regardless_of_tracker_output(self):
        resolver = TempoSourceResolver()
        result = resolver.evaluate(
            TempoSourceConfig(manual_bpm=130.9),
            raw_bpm=178.0,
            raw_confidence=0.99,
            accepted_bpm=None,
            fresh=True,
        )

        self.assertEqual(result.mode, "manual")
        self.assertEqual(result.verified_bpm, 130.9)
        self.assertEqual(result.raw_bpm, 178.0)
        self.assertEqual(result.raw_confidence, 0.99)

    def test_measured_mode_waits_for_mapper_strictly_accepted_tempo(self):
        resolver = TempoSourceResolver()
        config = TempoSourceConfig(tempo_source="measured")
        noisy = resolver.evaluate(
            config,
            raw_bpm=133.0,
            raw_confidence=0.3,
            accepted_bpm=None,
            fresh=True,
        )
        accepted = resolver.evaluate(
            config,
            raw_bpm=133.0,
            raw_confidence=0.70,
            accepted_bpm=133.0,
            fresh=True,
        )
        stale = resolver.evaluate(
            config,
            raw_bpm=None,
            raw_confidence=0.0,
            accepted_bpm=None,
            fresh=False,
        )

        self.assertIsNone(noisy.verified_bpm)
        self.assertEqual(accepted.verified_bpm, 133.0)
        self.assertEqual(stale.verified_bpm, 133.0)

    def test_band_follows_low_confidence_stable_estimates_in_bounded_steps(self):
        resolver = TempoSourceResolver()
        config = TempoSourceConfig(
            tempo_source="measured-within-band",
            manual_bpm=130.9,
            band_percent=5.0,
            band_confidence=0.25,
        )
        verified = 130.9
        snapshots = []
        for bpm in (133.0, 133.5, 136.0, 137.0):
            previous = verified
            result = resolver.evaluate(
                config,
                raw_bpm=bpm,
                raw_confidence=0.3,
                accepted_bpm=None,
                fresh=True,
            )
            verified = result.verified_bpm
            snapshots.append(result)
            self.assertLessEqual(
                abs(verified - previous),
                previous * 0.02 + 1e-9,
            )

        self.assertEqual(snapshots[0].verified_bpm, 130.9)
        self.assertGreater(snapshots[1].verified_bpm, 130.9)
        self.assertGreater(snapshots[2].verified_bpm, snapshots[1].verified_bpm)
        self.assertGreater(snapshots[3].verified_bpm, snapshots[2].verified_bpm)
        self.assertLessEqual(snapshots[-1].verified_bpm, 137.0)

        out_of_band = resolver.evaluate(
            config,
            raw_bpm=178.0,
            raw_confidence=0.99,
            accepted_bpm=None,
            fresh=True,
        )
        stale = resolver.evaluate(
            config,
            raw_bpm=136.0,
            raw_confidence=0.3,
            accepted_bpm=None,
            fresh=False,
        )
        self.assertEqual(out_of_band.verified_bpm, snapshots[-1].verified_bpm)
        self.assertEqual(stale.verified_bpm, snapshots[-1].verified_bpm)

    def test_seeded_in_band_noise_below_threshold_never_updates_verified_tempo(self):
        resolver = TempoSourceResolver()
        config = TempoSourceConfig(
            tempo_source="measured-within-band",
            manual_bpm=130.9,
            band_percent=5.0,
        )
        rng = random.Random(51302)
        for _ in range(500):
            result = resolver.evaluate(
                config,
                raw_bpm=rng.uniform(124.5, 137.0),
                raw_confidence=0.249,
                accepted_bpm=None,
                fresh=True,
            )
            self.assertEqual(result.verified_bpm, 130.9)

    def test_out_of_band_low_confidence_stale_or_disagreeing_windows_break_pair(self):
        resolver = TempoSourceResolver()
        config = TempoSourceConfig(
            tempo_source="measured-within-band",
            manual_bpm=130.9,
            band_percent=5.0,
            band_confidence=0.25,
        )

        def evaluate(bpm, confidence=0.3, fresh=True):
            return resolver.evaluate(
                config,
                raw_bpm=bpm,
                raw_confidence=confidence,
                accepted_bpm=None,
                fresh=fresh,
            )

        evaluate(134.0)
        self.assertEqual(evaluate(178.0).verified_bpm, 130.9)
        evaluate(134.0)
        self.assertEqual(evaluate(134.1, confidence=0.24).verified_bpm, 130.9)
        evaluate(134.0)
        self.assertEqual(evaluate(134.1, fresh=False).verified_bpm, 130.9)
        evaluate(133.0)
        self.assertEqual(evaluate(137.0).verified_bpm, 130.9)
        self.assertGreater(evaluate(137.1).verified_bpm, 130.9)


if __name__ == "__main__":
    unittest.main()
