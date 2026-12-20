import ast
from contextlib import contextmanager
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from euterpe.macro_candidates import (
    ALLOWLIST_SCHEMA,
    CURRENT_VALUES_SCHEMA,
    DISABLED_ALLOWLIST,
    MacroAllowlist,
    MacroCandidateError,
    MacroCurrentValues,
    MacroTarget,
    load_allowlist,
    load_current_values,
    parse_allowlist_json,
    propose_candidates,
    validate_summary_candidates,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
TEST_SCRATCH_DIR = REPO_ROOT / "tmp" / "test-macro-candidates"


def target(target_id, minimum, maximum, max_step, units):
    return MacroTarget(target_id, minimum, maximum, max_step, units)


def make_allowlist(*, tempo_max=180.0):
    targets = {
        "mnemosyne.resonator.freq_hz": target(
            "mnemosyne.resonator.freq_hz", 73.4, 294.0, 100.0, "Hz"
        ),
        "mnemosyne.grain.pitch_st": target(
            "mnemosyne.grain.pitch_st", -12, 12, 12, "st"
        ),
        "voice.vocoder.dry_wet": target(
            "voice.vocoder.dry_wet", 0.0, 1.0, 0.05, "ratio"
        ),
        "mnemosyne.grain.dry_wet": target(
            "mnemosyne.grain.dry_wet", 0.0, 1.0, 0.05, "ratio"
        ),
        "mnemosyne.resonator.dry_wet": target(
            "mnemosyne.resonator.dry_wet", 0.0, 1.0, 0.05, "ratio"
        ),
        "choir.reverb.dry_wet": target(
            "choir.reverb.dry_wet", 0.0, 1.0, 0.05, "ratio"
        ),
        "send.mnemosyne.A": target(
            "send.mnemosyne.A", 0.0, 0.6, 0.03, "ratio"
        ),
        "send.mnemosyne.B": target(
            "send.mnemosyne.B", 0.0, 0.6, 0.03, "ratio"
        ),
        "send.voice.A": target("send.voice.A", 0.0, 0.6, 0.03, "ratio"),
        "send.voice.B": target("send.voice.B", 0.0, 0.6, 0.03, "ratio"),
        "send.choir.A": target("send.choir.A", 0.0, 0.6, 0.03, "ratio"),
        "send.choir.B": target("send.choir.B", 0.0, 0.6, 0.03, "ratio"),
        "song.tempo_bpm": target(
            "song.tempo_bpm", 60.0, tempo_max, 10.0, "bpm"
        ),
    }
    return MacroAllowlist(targets)


def accepted_state(
    *,
    fresh=True,
    held=(),
    pitch_class=4,
    tempo=90.0,
    verified_tempo=72.0,
    loudness=-6.0,
    brightness=20_000.0,
    density=18.0,
    confidence=0.9,
):
    values = {
        "tempo": tempo,
        "pitch_class": pitch_class,
        "loudness": loudness,
        "brightness": brightness,
        "density": density,
    }
    return {
        "fresh": fresh,
        "held": list(held),
        "expires_at_unix": 105.0,
        "tempo_source": {"verified_bpm": verified_tempo},
        "accepted": {
            name: {"value": value, "confidence": confidence}
            for name, value in values.items()
        },
    }


def current_values(*, tempo=72.0, expires=104.0):
    values = {
        "mnemosyne.resonator.freq_hz": 98.0,
        "mnemosyne.grain.pitch_st": 7,
        "voice.vocoder.dry_wet": 0.5,
        "mnemosyne.grain.dry_wet": 0.5,
        "mnemosyne.resonator.dry_wet": 0.5,
        "choir.reverb.dry_wet": 0.5,
        "send.mnemosyne.A": 0.3,
        "send.mnemosyne.B": 0.3,
        "send.voice.A": 0.3,
        "send.voice.B": 0.3,
        "send.choir.A": 0.3,
        "send.choir.B": 0.3,
        "song.tempo_bpm": tempo,
    }
    return MacroCurrentValues(values, 99.0, expires, tempo)


class MacroCandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        TEST_SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def temporary_directory(self):
        with tempfile.TemporaryDirectory(
            prefix="test_macro_candidates_",
            dir=TEST_SCRATCH_DIR,
        ) as temporary:
            sandbox_root = Path(temporary)
            live_analysis_dir = sandbox_root / "tmp" / "live-analysis"
            live_analysis_dir.mkdir(parents=True)
            with patch("euterpe.macro_candidates._REPO_ROOT", sandbox_root):
                yield live_analysis_dir

    def test_allowlist_is_disabled_by_default_and_immutable(self):
        self.assertEqual(dict(DISABLED_ALLOWLIST.targets), {})
        self.assertIs(load_allowlist(None), DISABLED_ALLOWLIST)

        allowlist = make_allowlist()
        with self.assertRaises(TypeError):
            allowlist.targets["new.target"] = target(  # type: ignore[index]
                "mnemosyne.grain.pitch_st", -12, 12, 1, "st"
            )

    def test_example_rehearsal_ranges_parse_from_explicit_config_file(self):
        config = {
            "schema": ALLOWLIST_SCHEMA,
            "targets": [
                {
                    "id": "mnemosyne.resonator.freq_hz",
                    "min": 73.4,
                    "max": 294.0,
                    "max_step": 12.0,
                    "units": "Hz",
                },
                {
                    "id": "mnemosyne.grain.pitch_st",
                    "min": -12,
                    "max": 12,
                    "max_step": 1,
                    "units": "st",
                },
                {
                    "id": "voice.vocoder.dry_wet",
                    "min": 0.0,
                    "max": 1.0,
                    "max_step": 0.05,
                    "units": "ratio",
                },
                {
                    "id": "send.mnemosyne.A",
                    "min": 0.0,
                    "max": 0.6,
                    "max_step": 0.03,
                    "units": "ratio",
                },
                {
                    "id": "song.tempo_bpm",
                    "min": 60.0,
                    "max": 180.0,
                    "max_step": 3.0,
                    "units": "bpm",
                },
            ],
        }
        with self.temporary_directory() as temporary:
            path = Path(temporary) / "macro-allowlist.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            parsed = load_allowlist(path)

        self.assertEqual(
            (
                parsed.targets["mnemosyne.resonator.freq_hz"].minimum,
                parsed.targets["mnemosyne.resonator.freq_hz"].maximum,
            ),
            (73.4, 294.0),
        )
        self.assertEqual(
            (
                parsed.targets["mnemosyne.grain.pitch_st"].minimum,
                parsed.targets["mnemosyne.grain.pitch_st"].maximum,
            ),
            (-12, 12),
        )
        self.assertEqual(parsed.targets["send.mnemosyne.A"].maximum, 0.6)
        self.assertEqual(parsed.targets["song.tempo_bpm"].maximum, 180.0)

    def test_allowlist_rejects_unknown_protected_duplicate_and_extra_fields(self):
        for target_id in (
            "unknown.control",
            "input.gain",
            "live.kill",
            "live.arm",
            "program_bus.mute",
            "show.mode",
            "send.program_bus.A",
        ):
            with self.subTest(target_id=target_id):
                payload = json.dumps(
                    {
                        "schema": ALLOWLIST_SCHEMA,
                        "targets": [
                            {
                                "id": target_id,
                                "min": 0.0,
                                "max": 1.0,
                                "max_step": 0.1,
                                "units": "ratio",
                            }
                        ],
                    }
                )
                with self.assertRaises(MacroCandidateError):
                    parse_allowlist_json(payload)

        target_data = {
            "id": "song.tempo_bpm",
            "min": 60,
            "max": 180,
            "max_step": 2,
            "units": "bpm",
        }
        duplicate = {
            "schema": ALLOWLIST_SCHEMA,
            "targets": [target_data, target_data],
        }
        with self.assertRaisesRegex(MacroCandidateError, "duplicate_target_id"):
            parse_allowlist_json(json.dumps(duplicate))

        extra = dict(target_data, dispatch=True)
        with self.assertRaisesRegex(MacroCandidateError, "invalid_target_schema"):
            parse_allowlist_json(
                json.dumps(
                    {"schema": ALLOWLIST_SCHEMA, "targets": [extra]}
                )
            )

    def test_pitch_mapping_is_deterministic_and_clamped_to_each_step(self):
        allowlist = make_allowlist()
        state = accepted_state()
        values = current_values()
        first = propose_candidates(state, values, allowlist)
        second = propose_candidates(state, values, allowlist)

        self.assertEqual(first, second)
        self.assertAlmostEqual(
            first["mnemosyne.resonator.freq_hz"]["value"],
            82.4069,
            places=2,
        )
        self.assertEqual(first["mnemosyne.grain.pitch_st"]["value"], 4)
        for target_id, candidate in first.items():
            configured = allowlist.targets[target_id]
            self.assertGreaterEqual(candidate["value"], configured.minimum)
            self.assertLessEqual(candidate["value"], configured.maximum)
            self.assertLessEqual(
                abs(candidate["value"] - candidate["from"]),
                configured.max_step + 1e-9,
            )

    def test_pitch_candidates_use_accepted_class_with_raw_measured_class_retained(self):
        allowlist = make_allowlist()
        values = dict(current_values().values)
        values["mnemosyne.resonator.freq_hz"] = 82.4069
        values["mnemosyne.grain.pitch_st"] = 5

        measured = accepted_state(pitch_class=7)
        measured["pitch_mode"] = "measured"
        measured["raw"] = {"pitch_class": {"value": 7, "confidence": 0.9}}
        measured_candidates = propose_candidates(
            measured,
            values,
            allowlist,
        )
        self.assertAlmostEqual(
            measured_candidates["mnemosyne.resonator.freq_hz"]["value"],
            98.0,
            places=2,
        )
        self.assertEqual(
            measured_candidates["mnemosyne.grain.pitch_st"]["value"],
            7,
        )

        constructed = accepted_state(pitch_class=8)
        constructed["pitch_mode"] = "constructed"
        constructed["pitch_set"] = "eonta-archived-note-list"
        constructed["raw"] = {"pitch_class": {"value": 7, "confidence": 0.9}}
        constructed_candidates = propose_candidates(
            constructed,
            values,
            allowlist,
        )
        self.assertAlmostEqual(
            constructed_candidates["mnemosyne.resonator.freq_hz"]["value"],
            103.8262,
            places=2,
        )
        self.assertEqual(
            constructed_candidates["mnemosyne.grain.pitch_st"]["value"],
            8,
        )

    def test_tempo_step_is_two_percent_of_latest_verified_tempo(self):
        allowlist = make_allowlist()
        candidates = propose_candidates(
            accepted_state(tempo=90.0),
            current_values(tempo=72.0),
            allowlist,
        )
        tempo = candidates["song.tempo_bpm"]
        self.assertEqual(tempo["from"], 72.0)
        self.assertAlmostEqual(tempo["value"], 73.44)
        self.assertLessEqual(
            abs(tempo["value"] - tempo["from"]),
            0.02 * 72.0,
        )

    def test_tempo_absolute_limit_applies_and_none_verified_omits_candidate(self):
        allowlist = make_allowlist(tempo_max=73.0)
        candidates = propose_candidates(
            accepted_state(tempo=180.0),
            current_values(tempo=72.0),
            allowlist,
        )
        self.assertEqual(candidates["song.tempo_bpm"]["value"], 73.0)

        without_verified_tempo = propose_candidates(
            accepted_state(verified_tempo=None),
            current_values(tempo=72.0),
            allowlist,
        )
        self.assertNotIn("song.tempo_bpm", without_verified_tempo)

        mismatched_current_tempo = propose_candidates(
            accepted_state(verified_tempo=130.9),
            current_values(tempo=72.0),
            allowlist,
        )
        self.assertNotIn("song.tempo_bpm", mismatched_current_tempo)

    def test_stale_or_unaccepted_measures_do_not_produce_candidates(self):
        allowlist = make_allowlist()
        values = current_values()
        self.assertEqual(
            propose_candidates(
                accepted_state(fresh=False), values, allowlist
            ),
            {},
        )
        self.assertEqual(
            propose_candidates(
                accepted_state(held=("tempo", "pitch_class", "loudness",
                                      "brightness", "density")),
                values,
                allowlist,
            ),
            {},
        )
        self.assertEqual(
            propose_candidates(
                accepted_state(confidence=0.69), values, allowlist
            ),
            {},
        )

    def test_summary_candidate_validator_checks_absolute_and_step_bounds(self):
        allowlist = make_allowlist()
        candidates = propose_candidates(accepted_state(), current_values(), allowlist)
        self.assertTrue(
            validate_summary_candidates(
                candidates,
                summary_expires_at=105.0,
                now_unix=100.0,
                allowlist=allowlist,
            )
        )

        altered = json.loads(json.dumps(candidates))
        altered["song.tempo_bpm"]["value"] = 75.0
        self.assertFalse(
            validate_summary_candidates(
                altered,
                summary_expires_at=105.0,
                now_unix=100.0,
                allowlist=allowlist,
            )
        )

        outside = json.loads(json.dumps(candidates))
        outside["mnemosyne.grain.dry_wet"]["value"] = 1.1
        self.assertFalse(
            validate_summary_candidates(
                outside,
                summary_expires_at=105.0,
                now_unix=100.0,
                allowlist=allowlist,
            )
        )

    def test_current_values_file_is_strict_and_freshness_checked(self):
        allowlist = make_allowlist()
        values = dict(current_values().values)
        payload = {
            "schema": CURRENT_VALUES_SCHEMA,
            "observed_at_unix": 99.0,
            "expires_at_unix": 105.0,
            "values": values,
            "verified_tempo_bpm": 72.0,
        }
        with self.temporary_directory() as temporary:
            path = Path(temporary) / "current-values.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            loaded = load_current_values(path, allowlist, now_unix=100.0)
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded.verified_tempo_bpm, 72.0)

            payload["observed_at_unix"] = 60.0
            payload["expires_at_unix"] = 70.0
            path.write_text(json.dumps(payload), encoding="utf-8")
            self.assertIsNone(
                load_current_values(path, allowlist, now_unix=100.0)
            )

            payload["observed_at_unix"] = 99.0
            payload["expires_at_unix"] = 105.0
            payload["values"]["live.kill"] = 0
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(MacroCandidateError):
                load_current_values(path, allowlist, now_unix=100.0)

    def test_candidate_module_has_no_live_or_network_action_imports(self):
        source = Path(__file__).resolve().parents[1] / "euterpe" / "macro_candidates.py"
        module = ast.parse(source.read_text(encoding="utf-8"))
        forbidden_modules = {
            "ableton",
            "mcp",
            "http",
            "urllib",
            "requests",
            "socket",
        }
        imported = []
        called = []
        forbidden_actions = {
            "set_tempo",
            "record_arrangement",
            "send_midi",
            "create_audio_clip",
            "dispatch_live_action",
        }
        for node in ast.walk(module):
            if isinstance(node, ast.Import):
                imported.extend(alias.name.split(".")[0].lower() for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imported.append((node.module or "").split(".")[0].lower())
            elif isinstance(node, ast.Call):
                function = node.func
                called.append(
                    function.id
                    if isinstance(function, ast.Name)
                    else function.attr
                    if isinstance(function, ast.Attribute)
                    else ""
                )
        self.assertFalse(forbidden_modules.intersection(imported))
        self.assertFalse(forbidden_actions.intersection(called))


if __name__ == "__main__":
    unittest.main()
