import json
from pathlib import Path
import tempfile
import unittest

from euterpe.eonta_reference import (
    EONTA_REFERENCE_PITCH_CLASSES,
    PROVENANCE,
)
from euterpe.pitch_sets import (
    DEFAULT_PITCH_SET_REGISTRY,
    EONTA_ARCHIVED_NOTE_LIST,
    PITCH_SET_SCHEMA,
    ConstructedPitchSet,
    PitchSetError,
    PitchSetRegistry,
    load_pitch_sets,
    parse_pitch_sets_json,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
TEST_SCRATCH_DIR = REPO_ROOT / "tmp" / "test-pitch-sets"


def set_document():
    return {
        "schema": PITCH_SET_SCHEMA,
        "sets": [
            {
                "id": "custom-example",
                "name": "Custom example",
                "pitch_classes": [0, 2, 5, 7, 9],
                "provenance": "Owner-authored constructed set.",
            }
        ],
    }


class PitchSetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        TEST_SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    def test_archived_eonta_set_retains_reference_values_and_provenance(self):
        self.assertEqual(
            EONTA_ARCHIVED_NOTE_LIST.pitch_classes,
            EONTA_REFERENCE_PITCH_CLASSES,
        )
        self.assertEqual(
            EONTA_ARCHIVED_NOTE_LIST.provenance,
            PROVENANCE["pitch_classes"],
        )
        self.assertIn(
            "not every Eonta set",
            EONTA_ARCHIVED_NOTE_LIST.provenance,
        )
        self.assertIs(
            DEFAULT_PITCH_SET_REGISTRY.get("eonta-archived-note-list"),
            EONTA_ARCHIVED_NOTE_LIST,
        )

    def test_nearest_class_uses_circular_distance_and_lower_ties(self):
        eonta = DEFAULT_PITCH_SET_REGISTRY.get("eonta-archived-note-list")
        self.assertEqual(eonta.nearest_class(7), 8)
        self.assertEqual(eonta.nearest_class(2), 0)
        self.assertEqual(eonta.nearest_class(11), 11)

        wraparound = ConstructedPitchSet(
            "wraparound",
            "Wraparound tie",
            [1, 11],
            "Test fixture.",
        )
        self.assertEqual(wraparound.nearest_class(0), 1)
        for invalid in (-1, 12, 1.5, True):
            with self.subTest(invalid=invalid), self.assertRaises(PitchSetError):
                wraparound.nearest_class(invalid)

    def test_registry_registration_is_immutable_and_rejects_duplicate_ids(self):
        custom = ConstructedPitchSet(
            "custom-example",
            "Custom example",
            [0, 2, 5, 7, 9],
            "Owner-authored constructed set.",
        )
        extended = DEFAULT_PITCH_SET_REGISTRY.register(custom)

        self.assertIsNone(DEFAULT_PITCH_SET_REGISTRY.get("custom-example"))
        self.assertIs(extended.get("custom-example"), custom)
        self.assertEqual(extended.get("custom-example").nearest_class(6), 5)
        with self.assertRaises(PitchSetError):
            extended.register(custom)
        with self.assertRaises(TypeError):
            extended.sets["other"] = custom

    def test_pitch_set_registration_rejects_invalid_values(self):
        invalid_sets = (
            ("Bad ID", "bad ID", "Set", [0], "source"),
            ("Empty", "empty", "Set", [], "source"),
            ("Duplicate class", "duplicate", "Set", [1, 1], "source"),
            ("Boolean class", "boolean", "Set", [True], "source"),
            ("Out-of-range class", "range", "Set", [12], "source"),
            ("Missing name", "missing-name", "", [0], "source"),
            ("Missing provenance", "missing-source", "Set", [0], ""),
        )
        for label, set_id, name, classes, provenance in invalid_sets:
            with self.subTest(label=label), self.assertRaises(PitchSetError):
                ConstructedPitchSet(set_id, name, classes, provenance)

    def test_strict_json_parser_registers_a_custom_set(self):
        registry = parse_pitch_sets_json(json.dumps(set_document()))
        custom = registry.get("custom-example")
        self.assertIsNotNone(custom)
        self.assertEqual(custom.pitch_classes, frozenset({0, 2, 5, 7, 9}))
        self.assertEqual(custom.nearest_class(6), 5)

    def test_strict_json_parser_rejects_duplicates_unknown_fields_and_bad_classes(self):
        invalid_documents = (
            '{"schema":"euterpe.pitch-sets/1","schema":"other","sets":[]}',
            json.dumps(dict(set_document(), extra=True)),
            json.dumps(
                {
                    "schema": PITCH_SET_SCHEMA,
                    "sets": [
                        dict(set_document()["sets"][0], extra=True)
                    ],
                }
            ),
            json.dumps(
                {
                    "schema": PITCH_SET_SCHEMA,
                    "sets": [
                        set_document()["sets"][0],
                        set_document()["sets"][0],
                    ],
                }
            ),
            json.dumps(
                {
                    "schema": PITCH_SET_SCHEMA,
                    "sets": [
                        {
                            **set_document()["sets"][0],
                            "pitch_classes": [0, True],
                        }
                    ],
                }
            ),
            '{"schema":"euterpe.pitch-sets/1","sets":[],"number":NaN}',
        )
        for payload in invalid_documents:
            with self.subTest(payload=payload), self.assertRaises(PitchSetError):
                parse_pitch_sets_json(payload)

        with self.assertRaises(PitchSetError):
            parse_pitch_sets_json(
                json.dumps(
                    {
                        "schema": PITCH_SET_SCHEMA,
                        "sets": [
                            {
                                **set_document()["sets"][0],
                                "id": "eonta-archived-note-list",
                            }
                        ],
                    }
                )
            )

    def test_strict_json_loader_is_project_local_and_bounded(self):
        with tempfile.TemporaryDirectory(
            prefix="test_pitch_sets_",
            dir=TEST_SCRATCH_DIR,
        ) as temporary:
            sandbox_root = Path(temporary)
            live_analysis_dir = sandbox_root / "tmp" / "live-analysis"
            live_analysis_dir.mkdir(parents=True)
            path = live_analysis_dir / "pitch-sets.json"
            path.write_text(json.dumps(set_document()), encoding="utf-8")
            registry = load_pitch_sets(path, repo_root=sandbox_root)
            self.assertIsNotNone(registry.get("custom-example"))

            link = live_analysis_dir / "linked.json"
            link.symlink_to(path)
            with self.assertRaises(PitchSetError):
                load_pitch_sets(link, repo_root=sandbox_root)

        with self.assertRaises(PitchSetError):
            load_pitch_sets(REPO_ROOT / "euterpe" / "pitch_sets.py")


if __name__ == "__main__":
    unittest.main()
