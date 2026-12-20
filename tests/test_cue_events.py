import math
import unittest

from euterpe.cue_events import (
    DEFAULT_REPEAT_INTERVALS,
    CueEvent,
    CueEventGate,
)
from euterpe.regions import CUE_POLICIES


SESSION = "session-a"


def event(sequence, cue="next", *, revision=0, issued_at=10.0, session=SESSION):
    return CueEvent(
        session_id=session,
        sequence=sequence,
        cue=cue,
        state_revision=revision,
        issued_at=issued_at,
    )


class CueEventGateTests(unittest.TestCase):
    def setUp(self):
        self.gate = CueEventGate(session_id=SESSION, max_age=5.0)

    def check(self, cue_event, *, now=10.0, revision=0, gate=None):
        return (gate or self.gate).check(
            cue_event, now=now, current_revision=revision
        )

    def test_every_known_cue_has_an_explicit_repeat_policy(self):
        self.assertEqual(set(DEFAULT_REPEAT_INTERVALS), set(CUE_POLICIES))
        for cue in CUE_POLICIES:
            with self.subTest(cue=cue):
                self.assertEqual(DEFAULT_REPEAT_INTERVALS[cue], 0.0)

    def test_duplicate_delivery_is_rejected_but_fresh_press_can_repeat(self):
        first = event(1, "speak")
        self.assertTrue(self.check(first).accepted)
        self.assertEqual(self.check(first).reason, "duplicate")

        fresh_press = event(2, "speak")
        self.assertTrue(self.check(fresh_press).accepted)
        self.assertEqual(self.check(fresh_press).reason, "duplicate")

    def test_same_sequence_with_changed_payload_is_an_identity_conflict(self):
        self.assertTrue(self.check(event(1, "next")).accepted)
        self.assertEqual(self.check(event(1, "prev")).reason, "identity_conflict")

    def test_each_cue_allows_a_fresh_repeat_under_its_declared_default_policy(self):
        for index, cue in enumerate(CUE_POLICIES, start=1):
            gate = CueEventGate(session_id=SESSION, max_age=5.0)
            with self.subTest(cue=cue):
                self.assertTrue(
                    self.check(event(index, cue), gate=gate).accepted
                )
                self.assertTrue(
                    self.check(event(index + len(CUE_POLICIES), cue), gate=gate).accepted
                )

    def test_configured_repeat_interval_rejects_redelivery_and_early_new_press(self):
        gate = CueEventGate(
            session_id=SESSION,
            max_age=5.0,
            repeat_intervals={"capture": 3.0},
        )
        first = event(1, "capture")
        self.assertTrue(self.check(first, gate=gate, now=10.0).accepted)
        self.assertEqual(self.check(first, gate=gate, now=11.0).reason, "duplicate")
        self.assertEqual(
            self.check(
                event(2, "capture", issued_at=11.0), gate=gate, now=11.0
            ).reason,
            "repeat_interval",
        )
        # A cooldown rejection consumes its sequence; a later fresh press is
        # eligible at the exact interval boundary.
        self.assertTrue(
            self.check(
                event(3, "capture", issued_at=13.0), gate=gate, now=13.0
            ).accepted
        )

    def test_out_of_order_delivery_is_rejected(self):
        self.assertTrue(self.check(event(4)).accepted)
        self.assertEqual(self.check(event(3)).reason, "out_of_order")

    def test_stale_and_future_events_are_rejected_and_cannot_be_replayed(self):
        stale = event(1, issued_at=1.0)
        self.assertEqual(self.check(stale, now=10.0).reason, "stale")
        self.assertEqual(self.check(stale, now=10.0).reason, "duplicate")

        future = event(2, issued_at=11.0)
        self.assertEqual(self.check(future, now=10.0).reason, "future")
        self.assertEqual(self.check(event(1), now=10.0).reason, "out_of_order")

    def test_cue_delayed_across_state_change_is_not_applied(self):
        delayed = event(1, "next", revision=7, issued_at=20.0)
        self.assertEqual(
            self.check(delayed, now=20.5, revision=8).reason, "wrong_revision"
        )
        # The same delivery cannot become valid by retrying it against its old
        # revision; a new press is tied to the current revision instead.
        self.assertEqual(
            self.check(delayed, now=20.5, revision=7).reason, "duplicate"
        )
        self.assertTrue(
            self.check(
                event(2, "next", revision=8, issued_at=20.5),
                now=20.5,
                revision=8,
            ).accepted
        )

    def test_unknown_cue_consumes_its_well_formed_identity(self):
        self.assertEqual(self.check(event(2, "free_text")).reason, "unknown_cue")
        self.assertEqual(self.check(event(1, "next")).reason, "out_of_order")

    def test_wrong_session_and_malformed_metadata_do_not_consume_sequence(self):
        self.assertEqual(
            self.check(event(5, session="another-session")).reason, "wrong_session"
        )
        malformed = (
            event(True),
            event(0),
            event(1, revision=True),
            event(1, issued_at=math.nan),
            event(1, issued_at=math.inf),
            event(1, cue=None),
            event(1, session=""),
            object(),
        )
        for item in malformed:
            with self.subTest(item=item):
                self.assertEqual(self.check(item).reason, "malformed")
        self.assertTrue(self.check(event(1)).accepted)

    def test_monotonic_clock_origin_may_be_negative(self):
        self.assertTrue(
            self.check(event(1, issued_at=-20.0), now=-20.0).accepted
        )

    def test_invalid_gate_configuration_is_rejected(self):
        for max_age in (0, -1, math.nan, math.inf, True, "5"):
            with self.subTest(max_age=max_age):
                with self.assertRaises(ValueError):
                    CueEventGate(session_id=SESSION, max_age=max_age)

        for intervals in (
            {"capture": -1},
            {"capture": math.nan},
            {"capture": math.inf},
            {"unknown": 1},
            {"capture": True},
        ):
            with self.subTest(intervals=intervals):
                with self.assertRaises(ValueError):
                    CueEventGate(
                        session_id=SESSION,
                        max_age=5.0,
                        repeat_intervals=intervals,
                    )

    def test_state_remains_bounded_after_many_events(self):
        for sequence in range(1, 10_001):
            decision = self.check(
                event(sequence, "denser", issued_at=0.0),
                now=0.0,
            )
            self.assertTrue(decision.accepted)

        self.assertEqual(self.gate.last_sequence, 10_000)
        self.assertEqual(len(self.gate._last_accepted_at), len(CUE_POLICIES))
        self.assertFalse(hasattr(self.gate, "_seen_events"))


if __name__ == "__main__":
    unittest.main()
