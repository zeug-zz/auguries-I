import unittest

from euterpe.ortf_features import (
    CLEANED_EVIDENCE_SCHEMA,
    CLEANED_EVIDENCE_SOURCE,
    COLLABORATOR_ACTIVITY_HOLD_SECONDS,
    EMPTY_CLEANED_STATE,
    select_composition_features,
    step_cleaned_evidence,
)


def evidence(at, **changes):
    value = {
        "schema": CLEANED_EVIDENCE_SCHEMA,
        "source": CLEANED_EVIDENCE_SOURCE,
        "observed_at_unix": at,
        "expires_at_unix": at + 2.0,
        "valid": True,
        "activity": False,
        "collaborator_activity": False,
        "activity_confidence": 0.0,
        "bed_dominated": False,
        "bed_pitch_class": None,
        "pitch_class": None,
        "pitch_confidence": 0.0,
        "loudness_db": -120.0,
        "brightness_hz": 0.0,
        "density_per_second": 0.0,
    }
    value.update(changes)
    return value


class ORTFFeatureTests(unittest.TestCase):
    def test_unconfigured_selection_is_legacy_identity_passthrough(self):
        legacy = {
            "schema": "euterpe.feature-summary/4",
            "fresh": True,
            "accepted": {"pitch_class": {"value": 4, "confidence": 0.9}},
        }

        selected = select_composition_features(legacy, now_unix=100.0)

        self.assertEqual(selected.mode, "legacy")
        self.assertEqual(selected.source, "legacy_feature_summary")
        self.assertTrue(selected.available)
        self.assertIs(selected.features, legacy)
        self.assertIs(selected.raw_protection_summary, legacy)
        self.assertIsNone(selected.cc108_updates_enabled)

    def test_cleaned_mode_is_source_labelled_fresh_and_never_falls_back(self):
        legacy = {"fresh": True, "accepted": {"pitch_class": {"value": 4}}}
        stale = evidence(
            90.0,
            expires_at_unix=95.0,
            activity=True,
            collaborator_activity=True,
            activity_confidence=0.9,
            pitch_class=4,
            pitch_confidence=0.9,
        )

        selected = select_composition_features(
            legacy,
            now_unix=100.0,
            cleaned_mode=True,
            cleaned_evidence=stale,
        )

        self.assertEqual(selected.mode, "cleaned")
        self.assertEqual(selected.source, CLEANED_EVIDENCE_SOURCE)
        self.assertFalse(selected.available)
        self.assertIsNone(selected.features)
        self.assertEqual(selected.error, "cleaned_evidence_stale")
        self.assertIs(selected.raw_protection_summary, legacy)
        self.assertFalse(selected.cc108_updates_enabled)

    def test_cleaned_evidence_presence_selects_cleaned_mode_even_if_invalid(self):
        legacy = {"fresh": True, "accepted": {"pitch_class": {"value": 4}}}

        selected = select_composition_features(
            legacy,
            now_unix=100.0,
            cleaned_evidence=None,
        )

        self.assertEqual(selected.mode, "cleaned")
        self.assertFalse(selected.available)
        self.assertIsNone(selected.features)
        self.assertIs(selected.raw_protection_summary, legacy)

    def test_wrong_cleaned_source_label_is_unavailable_without_raw_fallback(self):
        legacy = {"fresh": True, "accepted": {"pitch_class": {"value": 4}}}
        mislabelled = evidence(100.0, source="lottery_in")

        selected = select_composition_features(
            legacy,
            now_unix=100.0,
            cleaned_evidence=mislabelled,
        )

        self.assertEqual(selected.mode, "cleaned")
        self.assertFalse(selected.available)
        self.assertIsNone(selected.features)
        self.assertEqual(selected.error, "invalid_cleaned_evidence")
        self.assertIs(selected.raw_protection_summary, legacy)

    def test_valid_silence_is_available_but_invalid_and_stale_frames_are_not(self):
        silence = step_cleaned_evidence(
            EMPTY_CLEANED_STATE,
            evidence(100.0),
            now_unix=100.1,
        )
        invalid = step_cleaned_evidence(
            EMPTY_CLEANED_STATE,
            evidence(100.0, valid=False),
            now_unix=100.1,
        )
        stale = step_cleaned_evidence(
            EMPTY_CLEANED_STATE,
            evidence(90.0, expires_at_unix=95.0),
            now_unix=100.0,
        )
        boundary_stale = step_cleaned_evidence(
            EMPTY_CLEANED_STATE,
            evidence(100.0),
            now_unix=100.0 + 1.0,
        )

        self.assertTrue(silence.available)
        self.assertTrue(silence.features.fresh)
        self.assertFalse(silence.features.activity)
        self.assertFalse(silence.features.room_response.activity)
        self.assertIsNone(silence.features.pitch_class)
        self.assertFalse(invalid.available)
        self.assertEqual(invalid.error, "cleaned_evidence_invalid")
        self.assertFalse(stale.available)
        self.assertEqual(stale.error, "cleaned_evidence_stale")
        self.assertFalse(boundary_stale.available)
        self.assertEqual(boundary_stale.error, "cleaned_evidence_stale")

    def test_persistent_bed_only_pitch_never_triggers_or_refreshes_collaborator(self):
        state = EMPTY_CLEANED_STATE
        for at in (100.0, 100.25, 100.5, 100.75, 101.0, 101.5):
            result = step_cleaned_evidence(
                state,
                evidence(
                    at,
                    activity=True,
                    collaborator_activity=False,
                    activity_confidence=0.0,
                    bed_dominated=True,
                    bed_pitch_class=4,
                    pitch_class=4,
                    pitch_confidence=0.98,
                    loudness_db=-24.0,
                    brightness_hz=440.0,
                    density_per_second=20.0,
                ),
                now_unix=at,
            )
            self.assertTrue(result.available)
            self.assertFalse(result.features.activity)
            self.assertFalse(result.features.pitch_updated)
            self.assertIsNone(result.features.pitch_class)
            self.assertIsNone(result.features.held_pitch_class)
            self.assertFalse(result.features.room_response.activity)
            self.assertIsNone(result.features.room_response.loudness_db)
            self.assertEqual(result.features.density_per_second, 0.0)
            state = result.state

        self.assertIsNone(state.last_activity_at_unix)
        self.assertIsNone(state.last_pitch_class)
        self.assertEqual(state.last_observed_at_unix, 101.5)

    def test_same_pitch_is_accepted_only_with_independent_collaborator_activity(self):
        result = step_cleaned_evidence(
            EMPTY_CLEANED_STATE,
            evidence(
                110.0,
                activity=True,
                collaborator_activity=True,
                activity_confidence=0.9,
                bed_dominated=True,
                bed_pitch_class=4,
                pitch_class=4,
                pitch_confidence=0.82,
                loudness_db=-28.0,
                brightness_hz=1200.0,
            ),
            now_unix=110.0,
        )

        self.assertTrue(result.features.activity)
        self.assertTrue(result.features.pitch_updated)
        self.assertEqual(result.features.pitch_class, 4)
        self.assertEqual(result.features.held_pitch_class, 4)
        self.assertTrue(result.features.room_response.activity)
        self.assertEqual(result.state.last_pitch_class, 4)

    def test_ambiguous_noisy_activity_is_retained_at_low_pitch_confidence(self):
        result = step_cleaned_evidence(
            EMPTY_CLEANED_STATE,
            evidence(
                120.0,
                activity=True,
                collaborator_activity=True,
                activity_confidence=0.85,
                pitch_class=None,
                pitch_confidence=0.22,
                loudness_db=-30.0,
                brightness_hz=7_500.0,
            ),
            now_unix=120.0,
        )

        self.assertTrue(result.features.activity)
        self.assertTrue(result.features.activity_observed)
        self.assertFalse(result.features.pitch_updated)
        self.assertIsNone(result.features.pitch_class)
        self.assertEqual(result.features.pitch_confidence, 0.22)
        self.assertTrue(result.features.room_response.activity)
        self.assertEqual(result.features.room_response.loudness_db, -30.0)
        self.assertEqual(result.features.room_response.brightness_hz, 7_500.0)

    def test_collaborator_activity_and_pitch_expire_after_quiet(self):
        active = step_cleaned_evidence(
            EMPTY_CLEANED_STATE,
            evidence(
                130.0,
                activity=True,
                collaborator_activity=True,
                activity_confidence=0.9,
                pitch_class=7,
                pitch_confidence=0.9,
            ),
            now_unix=130.0,
        )
        early_quiet = step_cleaned_evidence(
            active.state,
            evidence(130.5),
            now_unix=130.5,
        )
        expired_quiet = step_cleaned_evidence(
            early_quiet.state,
            evidence(130.0 + COLLABORATOR_ACTIVITY_HOLD_SECONDS),
            now_unix=130.0 + COLLABORATOR_ACTIVITY_HOLD_SECONDS,
        )

        self.assertTrue(active.features.activity)
        self.assertTrue(early_quiet.features.activity)
        self.assertFalse(early_quiet.features.activity_observed)
        self.assertFalse(early_quiet.features.pitch_updated)
        self.assertEqual(early_quiet.features.held_pitch_class, 7)
        self.assertFalse(expired_quiet.features.activity)
        self.assertIsNone(expired_quiet.features.held_pitch_class)
        self.assertIsNone(expired_quiet.state.last_activity_at_unix)
        self.assertEqual(
            expired_quiet.state.last_observed_at_unix,
            130.0 + COLLABORATOR_ACTIVITY_HOLD_SECONDS,
        )

    def test_duplicate_evidence_does_not_refresh_and_older_frames_fail_closed(self):
        active_evidence = evidence(
            135.0,
            activity=True,
            collaborator_activity=True,
            activity_confidence=0.9,
            pitch_class=6,
            pitch_confidence=0.9,
        )
        active = step_cleaned_evidence(
            EMPTY_CLEANED_STATE,
            active_evidence,
            now_unix=135.0,
        )
        duplicate = step_cleaned_evidence(
            active.state,
            active_evidence,
            now_unix=135.25,
        )
        older = step_cleaned_evidence(
            duplicate.state,
            evidence(
                134.9,
                activity=True,
                collaborator_activity=True,
                activity_confidence=0.9,
                pitch_class=2,
                pitch_confidence=0.95,
            ),
            now_unix=135.3,
        )

        self.assertFalse(duplicate.features.activity_observed)
        self.assertFalse(duplicate.features.pitch_updated)
        self.assertEqual(duplicate.state.last_activity_at_unix, 135.0)
        self.assertFalse(older.available)
        self.assertEqual(older.error, "cleaned_evidence_out_of_order")
        self.assertEqual(older.state.last_activity_at_unix, 135.0)
        self.assertEqual(older.state.last_observed_at_unix, 135.0)
        self.assertEqual(older.state.last_pitch_class, 6)

    def test_room_response_uses_only_fresh_residual_and_never_exposes_damping(self):
        clean = evidence(
            140.0,
            activity=True,
            collaborator_activity=True,
            activity_confidence=0.9,
            pitch_class=None,
            pitch_confidence=0.2,
            loudness_db=-35.0,
            brightness_hz=3_200.0,
        )
        raw_quiet_playback = {
            "fresh": True,
            "output": {"loudness_db": -90.0, "brightness_hz": 200.0},
        }
        raw_loud_playback = {
            "fresh": True,
            "output": {"loudness_db": -6.0, "brightness_hz": 18_000.0},
        }

        quiet = select_composition_features(
            raw_quiet_playback,
            now_unix=140.0,
            cleaned_mode=True,
            cleaned_evidence=clean,
        )
        loud = select_composition_features(
            raw_loud_playback,
            now_unix=140.0,
            cleaned_mode=True,
            cleaned_evidence=clean,
        )

        self.assertEqual(quiet.features, loud.features)
        self.assertEqual(
            quiet.features.room_response.loudness_db,
            -35.0,
        )
        self.assertEqual(
            quiet.features.room_response.brightness_hz,
            3_200.0,
        )
        self.assertNotIn("damping", quiet.features.room_response.__dict__)
        self.assertFalse(quiet.cc108_updates_enabled)
        self.assertIs(quiet.raw_protection_summary, raw_quiet_playback)
        self.assertIs(loud.raw_protection_summary, raw_loud_playback)

    def test_cleaned_room_values_are_not_copied_into_raw_protection_summary(self):
        legacy = {
            "output": {"fresh": True, "loudness_db": -15.0},
            "accepted": {"loudness": {"value": -25.0, "confidence": 0.8}},
        }
        clean = evidence(
            150.0,
            activity=True,
            collaborator_activity=True,
            activity_confidence=0.8,
            loudness_db=-50.0,
        )

        selected = select_composition_features(
            legacy,
            now_unix=150.0,
            cleaned_evidence=clean,
        )

        self.assertIs(selected.raw_protection_summary, legacy)
        self.assertEqual(
            selected.raw_protection_summary["accepted"]["loudness"]["value"],
            -25.0,
        )
        self.assertEqual(selected.features.loudness_db, -50.0)
        self.assertNotIn("cleaned", selected.raw_protection_summary)


if __name__ == "__main__":
    unittest.main()
