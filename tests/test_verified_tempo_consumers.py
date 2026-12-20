import json
import unittest

from euterpe.analysis_service import SCHEMA_VERSION
from euterpe.capture_planner import CapturePlanError, plan_capture
from euterpe.macro_candidates import (
    MacroAllowlist,
    MacroCurrentValues,
    MacroTarget,
    propose_candidates,
)
from euterpe.steering_overlay import SteeringConfig, overlay
from euterpe.tempo_source import verified_tempo_from_summary


NOW = 100.0
PRESET = (
    "state=run\n"
    "out=blackhole\n"
    "voice=Fred\n"
    "mode=sprech\n"
    "text=Tyger Tyger burning bright\n"
    "pbas_lo=30\n"
    "pbas_hi=76\n"
    "rate_lo=80\n"
    "rate_hi=260\n"
    "pmod=100\n"
    "volm=0.3\n"
    "gap_ms=700\n"
    "words=4\n"
    "device=108\n"
)


def feature_summary(*, verified_bpm):
    values = {
        "tempo": 136.0,
        "pitch_class": 4,
        "loudness": 6.0,
        "brightness": 1200.0,
        "density": 0.0,
    }
    raw = {
        measure: {
            "value": value,
            "confidence": 0.9,
            "observed_at_monotonic": 1.0,
        }
        for measure, value in values.items()
    }
    accepted = {
        measure: {
            "value": value,
            "confidence": 0.9,
        }
        for measure, value in values.items()
    }
    tempo_source = {
        "mode": "manual" if verified_bpm is not None else "measured",
        "manual_bpm": verified_bpm,
        "band_percent": None,
        "verified_bpm": verified_bpm,
        "raw_bpm": values["tempo"],
        "raw_confidence": 0.9,
        "config_error": None,
    }
    return {
        "schema": SCHEMA_VERSION,
        "pitch_mode": "measured",
        "pitch_set": None,
        "pitch_set_provenance": None,
        "tempo_source": tempo_source,
        "observed_at_monotonic": 1.0,
        "observed_at_unix": NOW,
        "expires_at_unix": 200.0,
        "fresh": True,
        "raw": raw,
        "accepted": accepted,
        "held": [],
        "changed": [],
        "output": {
            "fresh": False,
            "loudness_db": None,
            "brightness_hz": None,
            "observed_at_unix": None,
        },
        "sources": {
            source: {
                "fresh": True,
                "raw": json.loads(json.dumps(raw)),
            }
            for source in ("lottery_in", "voice")
        },
        "candidates": {},
    }


class VerifiedTempoConsumerTests(unittest.TestCase):
    def setUp(self):
        self.allowlist = MacroAllowlist(
            {
                "song.tempo_bpm": MacroTarget(
                    "song.tempo_bpm", 60.0, 180.0, 10.0, "bpm"
                )
            }
        )
        self.steering_config = SteeringConfig(now_unix=NOW + 1.0)

    def test_consumers_share_verified_tempo_not_raw_measurement(self):
        summary = feature_summary(verified_bpm=130.9)

        self.assertEqual(summary["tempo_source"]["raw_bpm"], 136.0)
        self.assertEqual(verified_tempo_from_summary(summary), 130.9)

        steered = overlay(PRESET, summary, self.steering_config)
        self.assertAlmostEqual(
            (float(steered["rate_lo"]) + float(steered["rate_hi"])) / 2.0,
            2.0 * 130.9,
        )
        self.assertAlmostEqual(float(steered["gap_ms"]), 60_000 / 130.9, places=5)

        current = MacroCurrentValues(
            {"song.tempo_bpm": 130.9},
            observed_at_unix=NOW,
            expires_at_unix=200.0,
            verified_tempo_bpm=130.9,
        )
        candidates = propose_candidates(summary, current, self.allowlist)
        tempo_candidate = candidates["song.tempo_bpm"]
        self.assertEqual(tempo_candidate["from"], 130.9)
        self.assertAlmostEqual(tempo_candidate["value"], 133.518)
        self.assertLessEqual(
            tempo_candidate["value"] - tempo_candidate["from"],
            0.02 * 130.9,
        )

        capture = plan_capture(
            8,
            verified_tempo_from_summary(summary),
            start_beat=4,
        )
        self.assertEqual(capture.tempo_bpm, 130.9)
        self.assertAlmostEqual(capture.seconds, 8 * 60 / 130.9)

    def test_missing_verified_tempo_has_no_tempo_outputs_but_keeps_pitch(self):
        summary = feature_summary(verified_bpm=None)
        self.assertEqual(verified_tempo_from_summary(summary), None)

        before = dict(line.split("=", 1) for line in PRESET.splitlines())
        steered = overlay(PRESET, summary, self.steering_config)
        self.assertEqual(steered["rate_lo"], before["rate_lo"])
        self.assertEqual(steered["rate_hi"], before["rate_hi"])
        self.assertEqual(steered["gap_ms"], before["gap_ms"])
        self.assertNotEqual(
            (steered["pbas_lo"], steered["pbas_hi"]),
            (before["pbas_lo"], before["pbas_hi"]),
        )

        current = MacroCurrentValues(
            {"song.tempo_bpm": 130.9},
            observed_at_unix=NOW,
            expires_at_unix=200.0,
            verified_tempo_bpm=130.9,
        )
        candidates = propose_candidates(summary, current, self.allowlist)
        self.assertNotIn("song.tempo_bpm", candidates)

        with self.assertRaises(CapturePlanError) as raised:
            plan_capture(
                8,
                verified_tempo_from_summary(summary),
                start_beat=4,
            )
        self.assertEqual(raised.exception.code, "tempo_unverified")


if __name__ == "__main__":
    unittest.main()
