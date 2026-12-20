import hashlib
import json
from pathlib import Path
import re
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from io import StringIO

from euterpe.analysis_service import LEGACY_SCHEMA_VERSION, SCHEMA_VERSION
from euterpe.steering_overlay import (
    CONDUCTOR_VOICES,
    SteeringConfig,
    SteeringOverlayError,
    _resolve_tmp_path,
    main,
    overlay,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
TMP_ROOT = REPO_ROOT / "tmp"
MEASURES = ("tempo", "pitch_class", "loudness", "brightness", "density")
NOW = 1_700_000_000.0
CONFIG = SteeringConfig(now_unix=NOW + 2.0)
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


def feature_summary(
    *,
    values=None,
    raw_values=None,
    confidences=None,
    pitch_mode="measured",
    pitch_set=None,
    pitch_set_provenance=None,
    fresh=True,
    observed_at=NOW,
    expires_at=NOW + 30.0,
):
    values = {
        "tempo": 120.0,
        "pitch_class": 9,
        "loudness": 6.0,
        "brightness": 1200.0,
        "density": 0.0,
        **(values or {}),
    }
    raw_values = values | (raw_values or {})
    confidences = {measure: 0.9 for measure in MEASURES} | (confidences or {})
    raw = {}
    accepted = {}
    for measure in MEASURES:
        value = values[measure]
        confidence = confidences[measure]
        item = {
            "value": raw_values[measure],
            "confidence": confidence,
            "observed_at_monotonic": 1.0,
        }
        raw[measure] = item
        accepted[measure] = {"value": value, "confidence": confidence}

    return {
        "schema": SCHEMA_VERSION,
        "pitch_mode": pitch_mode,
        "pitch_set": pitch_set,
        "pitch_set_provenance": pitch_set_provenance,
        "tempo_source": {
            "mode": "measured",
            "manual_bpm": None,
            "band_percent": None,
            "verified_bpm": (
                values["tempo"] if confidences["tempo"] >= 0.70 else None
            ),
            "raw_bpm": raw["tempo"]["value"],
            "raw_confidence": raw["tempo"]["confidence"],
            "config_error": None,
        },
        "observed_at_monotonic": 1.0,
        "observed_at_unix": observed_at,
        "expires_at_unix": expires_at,
        "fresh": fresh,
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
                "fresh": fresh,
                "raw": json.loads(json.dumps(raw)),
            }
            for source in ("lottery_in", "voice")
        },
        "candidates": {},
    }


class SteeringOverlayTests(unittest.TestCase):
    def temporary_directory(self, parent=TMP_ROOT):
        parent.mkdir(parents=True, exist_ok=True)
        return tempfile.TemporaryDirectory(prefix="test_steering_overlay_", dir=parent)

    def test_only_allowed_steering_values_change_and_other_preset_values_are_copied(self):
        before = dict(line.split("=", 1) for line in PRESET.splitlines())
        merged = overlay(PRESET, feature_summary(), CONFIG)
        changed = {key for key in before if before[key] != merged[key]}

        self.assertLessEqual(
            changed,
            {"pbas_lo", "pbas_hi", "rate_lo", "rate_hi", "gap_ms", "voice"},
        )
        for key in before.keys() - {"pbas_lo", "pbas_hi", "rate_lo", "rate_hi", "gap_ms", "voice"}:
            self.assertEqual(merged[key], before[key])
        self.assertEqual(merged["voice"], "Fred")

    def test_pitch_and_tempo_mapping_is_deterministic_and_preserves_range_spans(self):
        summary = feature_summary(
            values={"pitch_class": 9, "tempo": 120.0, "density": 20.0}
        )
        first = overlay(PRESET, summary, CONFIG)
        second = overlay(PRESET, summary, CONFIG)

        self.assertEqual(first, second)
        pbas_low = float(first["pbas_lo"])
        pbas_high = float(first["pbas_hi"])
        self.assertEqual((pbas_low + pbas_high) / 2.0 % 12, 9)
        self.assertEqual(pbas_high - pbas_low, 46.0)
        self.assertEqual((float(first["rate_lo"]) + float(first["rate_hi"])) / 2, 240.0)
        self.assertEqual(float(first["rate_hi"]) - float(first["rate_lo"]), 180.0)
        self.assertEqual(float(first["gap_ms"]), 300.0)
        self.assertGreaterEqual(pbas_low, 20.0)
        self.assertLessEqual(pbas_high, 90.0)
        self.assertGreaterEqual(float(first["rate_lo"]), 60.0)
        self.assertLessEqual(float(first["rate_hi"]), 400.0)

    def test_legacy_v3_summary_without_output_block_still_steers(self):
        current = feature_summary()
        legacy = feature_summary()
        legacy["schema"] = LEGACY_SCHEMA_VERSION
        legacy.pop("output")
        self.assertEqual(
            overlay(PRESET, legacy, CONFIG),
            overlay(PRESET, current, CONFIG),
        )

    def test_overlay_uses_accepted_pitch_class_not_raw_measurement(self):
        measured = feature_summary(
            values={"pitch_class": 7},
            raw_values={"pitch_class": 7},
        )
        constructed = feature_summary(
            values={"pitch_class": 8},
            raw_values={"pitch_class": 7},
            pitch_mode="constructed",
            pitch_set="eonta-archived-note-list",
            pitch_set_provenance=(
                "Pitch classes from the archived note list; reference collection."
            ),
        )

        measured_result = overlay(PRESET, measured, CONFIG)
        constructed_result = overlay(PRESET, constructed, CONFIG)
        measured_center = (
            float(measured_result["pbas_lo"])
            + float(measured_result["pbas_hi"])
        ) / 2.0
        constructed_center = (
            float(constructed_result["pbas_lo"])
            + float(constructed_result["pbas_hi"])
        ) / 2.0

        self.assertEqual(measured_center % 12, 7)
        self.assertEqual(constructed_center % 12, 8)

    def test_low_loudness_lengthens_gap_and_bounds_clamp_mapped_values(self):
        low_loudness = feature_summary(
            values={"pitch_class": None, "tempo": 120.0, "loudness": -120.0},
            confidences={"pitch_class": 0.0, "density": 0.0},
        )
        merged = overlay(PRESET, low_loudness, CONFIG)
        self.assertEqual(float(merged["gap_ms"]), 625.0)

        fast_tempo = feature_summary(values={"pitch_class": None, "tempo": 180.0})
        bounded = overlay(PRESET, fast_tempo, CONFIG)
        self.assertEqual(float(bounded["rate_hi"]), 400.0)
        self.assertEqual(float(bounded["gap_ms"]), 333.333333)

    def test_absent_expired_stale_and_low_confidence_summaries_leave_preset_unchanged(self):
        expected = dict(line.split("=", 1) for line in PRESET.splitlines())
        summaries = (
            None,
            feature_summary(expires_at=NOW + 1.0),
            feature_summary(fresh=False),
            feature_summary(
                confidences={measure: 0.69 for measure in MEASURES}
            ),
        )
        for summary in summaries:
            with self.subTest(summary=summary is not None):
                self.assertEqual(overlay(PRESET, summary, CONFIG), expected)

    def test_invalid_summary_values_are_rejected_without_partial_overlay(self):
        expected = dict(line.split("=", 1) for line in PRESET.splitlines())
        invalid_values = (
            {"tempo": 181.0},
            {"pitch_class": 12},
            {"density": 20.1},
        )
        for values in invalid_values:
            with self.subTest(values=values):
                self.assertEqual(
                    overlay(PRESET, feature_summary(values=values), CONFIG),
                    expected,
                )

    def test_invalid_preset_numbers_and_non_allowlisted_voices_are_rejected(self):
        with self.assertRaises(SteeringOverlayError):
            overlay(PRESET.replace("rate_lo=80", "rate_lo=49"), feature_summary(), CONFIG)
        with self.assertRaises(SteeringOverlayError):
            overlay(PRESET.replace("voice=Fred", "voice=Unknown"), feature_summary(), CONFIG)
        with self.assertRaises(SteeringOverlayError):
            overlay(
                PRESET.replace("voice=Fred", "voice=Zarvox"),
                feature_summary(),
                SteeringConfig(now_unix=NOW + 2.0, allowed_voices=frozenset({"Fred"})),
            )

    def test_all_eight_conductor_voices_are_allowlisted(self):
        for voice in CONDUCTOR_VOICES:
            with self.subTest(voice=voice):
                merged = overlay(
                    PRESET.replace("voice=Fred", f"voice={voice}"),
                    None,
                    CONFIG,
                )
                self.assertEqual(merged["voice"], voice)

    def test_malformed_and_duplicate_preset_lines_are_rejected(self):
        for malformed in ("not-a-key-value\n", "state=run\nstate=stop\n" + PRESET):
            with self.subTest(malformed=malformed[:20]):
                with self.assertRaises(SteeringOverlayError):
                    overlay(malformed, feature_summary(), CONFIG)

    def test_cli_invalid_summary_copies_original_preset_bytes_exactly(self):
        with self.temporary_directory(REPO_ROOT / "tmp" / "live-analysis") as temporary:
            directory = Path(temporary)
            preset = directory / "steer.tmp"
            summary = directory / "invalid-summary.json"
            output = directory / "steer.tmp2"
            original = b"state=run\r\nvoice=Fred\r\npbas_lo=30\r\npbas_hi=76\r\nrate_lo=80\r\nrate_hi=260\r\ngap_ms=700"
            preset.write_bytes(original)
            summary.write_text("{not json", encoding="utf-8")

            with redirect_stdout(StringIO()):
                result = main(
                    [
                        "--preset",
                        str(preset),
                        "--summary",
                        str(summary),
                        "--out",
                        str(output),
                    ]
                )

            self.assertEqual(result, 0)
            self.assertEqual(output.read_bytes(), original)

    def test_cli_malformed_preset_is_copied_byte_for_byte(self):
        with self.temporary_directory() as temporary:
            directory = Path(temporary)
            preset = directory / "steer.tmp"
            summary = directory / "summary.json"
            output = directory / "steer.tmp2"
            original = b"state=run\r\nthis is malformed\r\n"
            preset.write_bytes(original)
            summary.write_text("{not json", encoding="utf-8")

            with redirect_stdout(StringIO()):
                result = main(
                    [
                        "--preset",
                        str(preset),
                        "--summary",
                        str(summary),
                        "--out",
                        str(output),
                    ]
                )

            self.assertEqual(result, 0)
            self.assertEqual(output.read_bytes(), original)

    def test_cli_applies_valid_summary_to_a_new_conductor_temp_file(self):
        with self.temporary_directory(REPO_ROOT / "tmp" / "live-analysis") as temporary:
            directory = Path(temporary)
            preset = directory / "steer.tmp"
            summary = directory / "summary.json"
            output = directory / "steer.tmp2"
            now = time.time()
            preset.write_text(PRESET, encoding="utf-8")
            summary.write_text(
                json.dumps(
                    feature_summary(
                        values={"pitch_class": 9, "tempo": 120.0, "density": 20.0},
                        observed_at=now,
                        expires_at=now + 30.0,
                    )
                ),
                encoding="utf-8",
            )

            with redirect_stdout(StringIO()):
                result = main(
                    [
                        "--preset",
                        str(preset),
                        "--summary",
                        str(summary),
                        "--out",
                        str(output),
                    ]
                )

            merged = dict(
                line.split("=", 1)
                for line in output.read_text(encoding="utf-8").splitlines()
            )
            self.assertEqual(result, 0)
            self.assertEqual(merged["pbas_lo"], "34")
            self.assertEqual(merged["pbas_hi"], "80")
            self.assertEqual(merged["rate_lo"], "150")
            self.assertEqual(merged["rate_hi"], "330")
            self.assertEqual(merged["gap_ms"], "300")
            self.assertEqual(merged["text"], "Tyger Tyger burning bright")

    def test_cli_refuses_to_write_a_steer_txt_target(self):
        with self.temporary_directory() as temporary:
            directory = Path(temporary)
            preset = directory / "steer.tmp"
            output = directory / "steer.txt"
            preset.write_text(PRESET, encoding="utf-8")
            output.write_bytes(b"manual steering sentinel\r\n")
            with redirect_stdout(StringIO()):
                result = main(
                    [
                        "--preset",
                        str(preset),
                        "--summary",
                        str(REPO_ROOT / "tmp" / "live-analysis" / "absent.json"),
                        "--out",
                        str(output),
                    ]
                )
            self.assertEqual(result, 0)
            self.assertEqual(output.read_bytes(), b"manual steering sentinel\r\n")
            with self.assertRaises(SteeringOverlayError):
                _resolve_tmp_path(output)

    def test_cli_does_not_overwrite_an_existing_conductor_temp(self):
        with self.temporary_directory() as temporary:
            directory = Path(temporary)
            preset = directory / "steer.tmp"
            summary = directory / "summary.json"
            output = directory / "steer.tmp2"
            preset.write_text(PRESET, encoding="utf-8")
            summary.write_text("{not json", encoding="utf-8")
            output.write_bytes(b"retained temp sentinel")

            with redirect_stdout(StringIO()):
                result = main(
                    [
                        "--preset",
                        str(preset),
                        "--summary",
                        str(summary),
                        "--out",
                        str(output),
                    ]
                )

            self.assertEqual(result, 0)
            self.assertEqual(output.read_bytes(), b"retained temp sentinel")

    def test_hold_gate_contains_the_only_conductor_steer_writer(self):
        source = (REPO_ROOT / "scripts" / "rehearsal" / "conduct.sh").read_text(
            encoding="utf-8"
        )
        lines = source.splitlines()
        hold_index = lines.index("  if [[ ! -e $dir/hold ]]; then")
        hold_end = next(index for index in range(hold_index + 1, len(lines)) if lines[index] == "  fi")
        writer_lines = [
            index
            for index, line in enumerate(lines)
            if "steer.txt" in line
            and (
                re.search(r"\bmv\b.*steer\.txt", line)
                or re.search(r"(?:^|\s)>{1,2}\s*[\"']?\$dir/steer\.txt", line)
            )
        ]

        self.assertEqual(len(writer_lines), 1)
        self.assertLess(hold_index, writer_lines[0])
        self.assertLess(writer_lines[0], hold_end)
        overlay_source = (REPO_ROOT / "euterpe" / "steering_overlay.py").read_text(
            encoding="utf-8"
        )
        self.assertNotIn('open("steer.txt"', overlay_source)
        self.assertNotIn('Path("steer.txt").open', overlay_source)

    def test_tracked_conductor_matches_independent_active_hash(self):
        tracked = (REPO_ROOT / "scripts" / "rehearsal" / "conduct.sh").read_bytes()
        self.assertEqual(
            hashlib.sha256(tracked).hexdigest(),
            "308a7313b6ba6690cd54cbb6f09b341043f309fbf9fd45020d913364de6faa2e",
        )

    def test_local_active_copy_matches_tracked_script_when_present(self):
        active_path = REPO_ROOT / "tmp" / "euterpe-voc" / "conduct.sh"
        if active_path.is_file():
            active = active_path.read_bytes()
            tracked = (REPO_ROOT / "scripts" / "rehearsal" / "conduct.sh").read_bytes()
            self.assertEqual(active, tracked)


if __name__ == "__main__":
    unittest.main()
