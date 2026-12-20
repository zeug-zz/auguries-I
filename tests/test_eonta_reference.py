"""Tests for the explicit, score-derived Eonta reference fixtures."""

import unittest

from euterpe import eonta_reference


class EontaReferenceTests(unittest.TestCase):
    def test_fixture_values_and_immutability(self):
        self.assertEqual(eonta_reference.EONTA_REFERENCE_PITCH_CLASSES, {0, 4, 5, 8, 9, 11})
        self.assertEqual(eonta_reference.EONTA_CC_RAMP_SECONDS, (1.0, 1.5, 2.0, 3.0, 5.0))
        with self.assertRaises(AttributeError):
            eonta_reference.EONTA_REFERENCE_PITCH_CLASSES.add(2)
        with self.assertRaises(TypeError):
            eonta_reference.PROVENANCE["pitch_classes"] = "changed"
        with self.assertRaises(TypeError):
            eonta_reference.EONTA_CC_RAMP_SECONDS[0] = 99.0

    def test_provenance_names_archived_sources(self):
        self.assertIn("plans/eonta/eonta_ableton_implementation.md", eonta_reference.PROVENANCE["pitch_classes"])
        self.assertIn("plans/eonta/cline-control/prompts/eonta_sequences.json", eonta_reference.PROVENANCE["cc_ramp_seconds"])

    def test_nearest_pitch_class_circular_distance_and_lower_ties(self):
        self.assertEqual(eonta_reference.nearest_reference_pitch_class(1), 0)
        self.assertEqual(eonta_reference.nearest_reference_pitch_class(2), 0)
        self.assertEqual(eonta_reference.nearest_reference_pitch_class(6), 5)
        self.assertEqual(eonta_reference.nearest_reference_pitch_class(10), 9)
        self.assertEqual(eonta_reference.nearest_reference_pitch_class(11), 11)

    def test_nearest_pitch_class_rejects_invalid_input(self):
        for pc in (-1, 12, 1.5, "4", True):
            with self.subTest(pc=pc), self.assertRaises(ValueError):
                eonta_reference.nearest_reference_pitch_class(pc)

    def test_module_docstring_states_fixture_limits(self):
        doc = eonta_reference.__doc__.lower()
        self.assertIn("not an exhaustive", doc)
        self.assertIn("not measured rhythm", doc)


if __name__ == "__main__":
    unittest.main()
