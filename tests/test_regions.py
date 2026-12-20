import unittest

from euterpe.regions import (
    INITIAL_STATE,
    REGIONS,
    RegionState,
    confirm_transition,
    guide_time_observed,
    transition,
)


class RegionStateTests(unittest.TestCase):
    def test_regions_have_stable_open_form_order(self):
        self.assertEqual(
            [region.identifier for region in REGIONS],
            ["kleros", "mnemosyne", "auguries", "fearful_symmetry", "a_grain_of_sand"],
        )
        self.assertEqual(INITIAL_STATE, RegionState(0))
        self.assertEqual(INITIAL_STATE.region.identifier, "kleros")

    def test_explicit_adjacent_transitions_and_endpoint_clamping(self):
        state = INITIAL_STATE
        for _ in REGIONS[1:]:
            state = transition(state, "next")
        self.assertEqual(state.region.identifier, "a_grain_of_sand")
        self.assertEqual(transition(state, "next"), state)
        for _ in REGIONS[1:]:
            state = confirm_transition(state, "prev")
        self.assertEqual(state, INITIAL_STATE)
        self.assertEqual(transition(state, "prev"), state)

    def test_elapsed_guide_time_never_advances_region(self):
        state = RegionState(1)
        for observed_minutes in (3, 10, 17, 25, 30, 10_000):
            self.assertIs(guide_time_observed(state, observed_minutes), state)
            self.assertEqual(state.region.identifier, "mnemosyne")


if __name__ == "__main__":
    unittest.main()
