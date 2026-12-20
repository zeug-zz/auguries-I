import math
import unittest
from fractions import Fraction

from euterpe.rotations import (
    CEDRA, GOLDEN, ErosionState, LayerRegistry, RotationError, cast_free_rotation,
    convergents, current_rotation, desired_level, erode, gate, near_periods,
    resolve_rotation,
)


class RotationTests(unittest.TestCase):
    def test_convergents_and_cedra_periods(self):
        self.assertEqual(convergents(GOLDEN), [Fraction(a, b) for a, b in [
            (1, 2), (2, 3), (3, 5), (5, 8), (8, 13), (13, 21), (21, 34), (34, 55), (55, 89)
        ]])
        self.assertAlmostEqual(CEDRA, 0.617006, places=6)
        self.assertIn(13, near_periods(CEDRA))
        self.assertIn(47, near_periods(CEDRA))

    def test_palette_and_cast(self):
        for invalid in (0.5, 0.7, "pi", True, math.nan):
            with self.assertRaises(RotationError):
                resolve_rotation(invalid)
        for a in (0, 0.5, 0.999):
            self.assertTrue(any(lo <= cast_free_rotation(a, 0.7) <= hi for lo, hi in ((.6, .636), (.364, .4))))
        self.assertAlmostEqual(cast_free_rotation(0.25, 0.7), 1 - cast_free_rotation(0.25, 0.2))

    def test_erosion(self):
        self.assertEqual(desired_level(0.2, 10), 0)
        self.assertEqual(desired_level(1, 10), 9)
        state = ErosionState("a", GOLDEN, 0, 0)
        moved = erode(state, 1, 30)
        self.assertEqual(moved.level, 1)
        self.assertIs(erode(moved, 1, 59), moved)
        self.assertEqual(current_rotation(moved), Fraction(2, 3))

    def test_gates(self):
        sequence = [gate(Fraction(5, 8), 0, .5, n)[0] for n in range(64)]
        self.assertEqual(sequence[:56], sequence[8:])
        golden = [gate(GOLDEN, 0, .5, n)[0] for n in range(200)]
        self.assertTrue(all(any(golden[n] != golden[n + q] for n in range(200 - q)) for q in range(1, 90)))
        self.assertFalse(any(gate(GOLDEN, 0, 0, n)[0] for n in range(20)))
        self.assertTrue(all(gate(GOLDEN, 0, 1, n)[0] for n in range(20)))

    def test_registry(self):
        registry = LayerRegistry()
        registry.assign("one", Fraction(1, 2), .25)
        with self.assertRaises(RotationError):
            registry.assign("two", Fraction(1, 2), .25)
        registry.assign("one", Fraction(1, 3), .25)
        registry.assign("two", Fraction(1, 2), .25)


if __name__ == "__main__":
    unittest.main()
