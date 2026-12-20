import math
import unittest

from euterpe.action_gate import (
    MODE_ACTIVE,
    MODE_HELD,
    MODE_LISTENING,
    ActionContext,
    ActionGate,
)
from euterpe.cue_events import CueEvent, CueEventGate


SESSION = "session-a"
CONTEXT = ActionContext(state="kleros", mode=MODE_ACTIVE, revision=7)


def event(sequence, cue="speak", *, revision=7, issued_at=10.0, session=SESSION):
    return CueEvent(
        session_id=session,
        sequence=sequence,
        cue=cue,
        state_revision=revision,
        issued_at=issued_at,
    )


class CountingCueEventGate(CueEventGate):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.check_count = 0

    def check(self, event, *, now, current_revision):
        self.check_count += 1
        return super().check(event, now=now, current_revision=current_revision)


class ActionGateTests(unittest.TestCase):
    def setUp(self):
        self.cue_gate = CueEventGate(session_id=SESSION, max_age=5.0)
        self.gate = ActionGate(
            cue_event_gate=self.cue_gate,
            context=CONTEXT,
            max_age=5.0,
        )

    def test_fresh_active_decision_runs_once(self):
        issued = self.gate.issue_action(event(1), now=10.0)
        calls = []

        result = self.gate.dispatch(
            issued.authorization,
            now=10.5,
            current_context=CONTEXT,
            action=lambda: calls.append("ran") or "result",
        )

        self.assertTrue(issued.accepted)
        self.assertTrue(result.accepted)
        self.assertEqual(result.reason, "executed")
        self.assertEqual(result.execution_result, "result")
        self.assertEqual(calls, ["ran"])

    def test_stale_decision_is_not_dispatched(self):
        issued = self.gate.issue_action(event(1), now=10.0)
        calls = []

        result = self.gate.dispatch(
            issued.authorization,
            now=15.01,
            current_context=CONTEXT,
            action=lambda: calls.append("ran"),
        )

        self.assertFalse(result.accepted)
        self.assertEqual(result.reason, "stale")
        self.assertEqual(calls, [])

    def test_hold_blocks_dispatch_and_leaving_hold_does_not_revive_it(self):
        held_context = ActionContext("kleros", MODE_HELD, 8)
        active_after_hold = ActionContext("kleros", MODE_ACTIVE, 9)
        held_permit = self.gate.issue_action(event(1), now=10.0)
        exit_permit = self.gate.issue_action(event(2), now=10.0)
        calls = []

        self.gate.set_context(held_context)
        while_held = self.gate.dispatch(
            held_permit.authorization,
            now=10.1,
            current_context=held_context,
            action=lambda: calls.append("while-held"),
        )
        self.gate.set_context(active_after_hold)
        after_release = self.gate.dispatch(
            exit_permit.authorization,
            now=10.2,
            current_context=active_after_hold,
            action=lambda: calls.append("after-release"),
        )

        self.assertEqual(while_held.reason, "mode_blocked")
        self.assertEqual(after_release.reason, "context_changed")
        self.assertEqual(calls, [])

    def test_busy_listen_invalidates_decisions_even_after_listen_ends(self):
        permit = self.gate.issue_action(event(1), now=10.0)
        listening_context = ActionContext("kleros", MODE_LISTENING, 8)
        active_after_listen = ActionContext("kleros", MODE_ACTIVE, 9)
        calls = []

        self.gate.set_context(listening_context)
        self.gate.set_context(active_after_listen)
        result = self.gate.dispatch(
            permit.authorization,
            now=10.1,
            current_context=active_after_listen,
            action=lambda: calls.append("ran"),
        )

        self.assertEqual(result.reason, "context_changed")
        self.assertEqual(calls, [])

    def test_first_delivery_after_listen_rejects_old_revisions_but_accepts_fresh(self):
        listening_context = ActionContext("kleros", MODE_LISTENING, 8)
        active_after_listen = ActionContext("kleros", MODE_ACTIVE, 9)
        self.gate.set_context(listening_context)
        self.gate.set_context(active_after_listen)

        before_listen = self.gate.issue_action(
            event(1, revision=7, issued_at=10.0), now=10.2
        )
        during_listen = self.gate.issue_action(
            event(2, revision=8, issued_at=10.1), now=10.2
        )
        fresh = self.gate.issue_action(
            event(3, revision=9, issued_at=10.2), now=10.2
        )
        calls = []
        dispatched = self.gate.dispatch(
            fresh.authorization,
            now=10.2,
            current_context=active_after_listen,
            action=lambda: calls.append("ran"),
        )

        self.assertEqual(before_listen.reason, "wrong_revision")
        self.assertEqual(during_listen.reason, "wrong_revision")
        self.assertTrue(fresh.accepted)
        self.assertTrue(dispatched.accepted)
        self.assertEqual(calls, ["ran"])

    def test_first_delivery_after_hold_rejects_revision_stamped_during_hold(self):
        held_context = ActionContext("kleros", MODE_HELD, 8)
        active_after_hold = ActionContext("kleros", MODE_ACTIVE, 9)
        self.gate.set_context(held_context)
        self.gate.set_context(active_after_hold)

        delayed = self.gate.issue_action(
            event(1, revision=8, issued_at=10.0), now=10.2
        )

        self.assertEqual(delayed.reason, "wrong_revision")
        self.assertEqual(self.gate.context, active_after_hold)

    def test_action_ingress_while_held_neither_runs_nor_releases(self):
        held_context = ActionContext("kleros", MODE_HELD, 8)
        self.gate.set_context(held_context)

        blocked = self.gate.issue_action(
            event(1, "next", revision=8), now=10.0
        )

        self.assertFalse(blocked.accepted)
        self.assertEqual(blocked.reason, "mode_blocked")
        self.assertEqual(self.gate.context, held_context)
        self.assertIsNone(blocked.authorization)

    def test_only_fresh_explicit_release_unholds_and_needs_new_action_cue(self):
        held_context = ActionContext("kleros", MODE_HELD, 8)
        self.gate.set_context(held_context)

        # The action endpoint, an unknown cue, and a stale cue cannot release.
        self.assertEqual(
            self.gate.issue_action(
                event(1, "next", revision=8), now=10.0
            ).reason,
            "mode_blocked",
        )
        self.assertEqual(
            self.gate.issue_release(
                event(1, "next", revision=8), now=10.0
            ).reason,
            "duplicate",
        )
        self.assertEqual(
            self.gate.issue_release(
                event(2, "arbitrary", revision=8), now=10.0
            ).reason,
            "unknown_cue",
        )
        self.assertEqual(
            self.gate.issue_release(
                event(3, "next", revision=8, issued_at=1.0), now=10.0
            ).reason,
            "stale",
        )
        self.assertEqual(self.gate.context, held_context)

        release_request = self.gate.issue_release(
            event(4, "next", revision=8), now=10.0
        )
        released = self.gate.release(
            release_request.authorization,
            now=10.5,
            current_context=held_context,
        )

        self.assertTrue(released.accepted)
        self.assertEqual(released.reason, "released")
        self.assertEqual(self.gate.context.mode, MODE_ACTIVE)
        self.assertEqual(self.gate.context.revision, 9)

        # The release cue was consumed by release and cannot also do its
        # musical work. A separate, fresh event is required.
        self.assertEqual(
            self.gate.issue_action(
                event(4, "next", revision=8), now=10.5
            ).reason,
            "duplicate",
        )
        fresh_action = self.gate.issue_action(
            event(5, "speak", revision=9, issued_at=10.5), now=10.5
        )
        calls = []
        dispatched = self.gate.dispatch(
            fresh_action.authorization,
            now=10.5,
            current_context=self.gate.context,
            action=lambda: calls.append("ran"),
        )
        self.assertTrue(dispatched.accepted)
        self.assertEqual(calls, ["ran"])

    def test_release_is_revalidated_for_age_and_mode(self):
        held_context = ActionContext("kleros", MODE_HELD, 8)
        self.gate.set_context(held_context)
        release_request = self.gate.issue_release(
            event(1, "next", revision=8), now=10.0
        )

        stale = self.gate.release(
            release_request.authorization,
            now=15.01,
            current_context=held_context,
        )

        self.assertEqual(stale.reason, "stale")
        self.assertEqual(self.gate.context, held_context)

    def test_release_fails_closed_when_revision_is_exhausted(self):
        max_revision = (1 << 63) - 1
        held_context = ActionContext("kleros", MODE_HELD, max_revision)
        gate = ActionGate(
            cue_event_gate=CueEventGate(session_id=SESSION, max_age=5.0),
            context=held_context,
            max_age=5.0,
        )
        release_request = gate.issue_release(
            event(1, "next", revision=max_revision), now=10.0
        )

        released = gate.release(
            release_request.authorization,
            now=10.1,
            current_context=held_context,
        )

        self.assertFalse(released.accepted)
        self.assertEqual(released.reason, "revision_exhausted")
        self.assertEqual(gate.context, held_context)

    def test_duplicate_dispatch_is_one_use_and_identity_is_checked_only_at_ingress(
        self,
    ):
        cue_gate = CountingCueEventGate(session_id=SESSION, max_age=5.0)
        gate = ActionGate(
            cue_event_gate=cue_gate,
            context=CONTEXT,
            max_age=5.0,
        )
        issued = gate.issue_action(event(1), now=10.0)
        calls = []

        first = gate.dispatch(
            issued.authorization,
            now=10.1,
            current_context=CONTEXT,
            action=lambda: calls.append("ran"),
        )
        second = gate.dispatch(
            issued.authorization,
            now=10.2,
            current_context=CONTEXT,
            action=lambda: calls.append("ran-again"),
        )

        self.assertTrue(first.accepted)
        self.assertFalse(second.accepted)
        self.assertEqual(second.reason, "invalid_or_used_authorization")
        self.assertEqual(cue_gate.check_count, 1)
        self.assertEqual(calls, ["ran"])

    def test_wrong_context_fails_closed(self):
        permit = self.gate.issue_action(event(1), now=10.0)
        wrong_context = ActionContext("mnemosyne", MODE_ACTIVE, 8)
        calls = []

        result = self.gate.dispatch(
            permit.authorization,
            now=10.1,
            current_context=wrong_context,
            action=lambda: calls.append("ran"),
        )

        self.assertEqual(result.reason, "wrong_context")
        self.assertEqual(calls, [])

    def test_state_revision_change_invalidates_decision(self):
        permit = self.gate.issue_action(event(1), now=10.0)
        updated_context = ActionContext("kleros", MODE_ACTIVE, 8)
        self.gate.set_context(updated_context)
        calls = []

        result = self.gate.dispatch(
            permit.authorization,
            now=10.1,
            current_context=updated_context,
            action=lambda: calls.append("ran"),
        )

        self.assertEqual(result.reason, "context_changed")
        self.assertEqual(calls, [])

    def test_invalid_clock_metadata_fails_closed(self):
        invalid_ingress = self.gate.issue_action(event(1), now=math.nan)
        self.assertEqual(invalid_ingress.reason, "invalid_context")

        permit = self.gate.issue_action(event(1), now=10.0)
        calls = []
        invalid_dispatch = self.gate.dispatch(
            permit.authorization,
            now=math.inf,
            current_context=CONTEXT,
            action=lambda: calls.append("ran"),
        )
        malformed_event = self.gate.issue_action(
            event(2, issued_at=math.nan), now=10.0
        )

        self.assertEqual(invalid_dispatch.reason, "invalid_clock")
        self.assertEqual(malformed_event.reason, "malformed")
        self.assertEqual(calls, [])

    def test_dispatch_rejects_a_clock_earlier_than_ingress(self):
        permit = self.gate.issue_action(event(1), now=10.5)
        calls = []

        result = self.gate.dispatch(
            permit.authorization,
            now=10.25,
            current_context=CONTEXT,
            action=lambda: calls.append("ran"),
        )

        self.assertEqual(result.reason, "clock_regressed")
        self.assertEqual(calls, [])

    def test_invalid_context_and_configuration_are_rejected(self):
        for context in (
            ActionContext("", MODE_ACTIVE, 0),
            ActionContext("kleros", "unknown", 0),
            ActionContext("kleros", MODE_ACTIVE, True),
            ActionContext("kleros", MODE_ACTIVE, -1),
        ):
            with self.subTest(context=context):
                with self.assertRaises(ValueError):
                    ActionGate(
                        cue_event_gate=self.cue_gate,
                        context=context,
                        max_age=5.0,
                    )

        for max_age in (0, -1, math.nan, math.inf, True, "5"):
            with self.subTest(max_age=max_age):
                with self.assertRaises(ValueError):
                    ActionGate(
                        cue_event_gate=self.cue_gate,
                        context=CONTEXT,
                        max_age=max_age,
                    )

        with self.assertRaises(ValueError):
            self.gate.set_context(ActionContext("mnemosyne", MODE_ACTIVE, 7))
        with self.assertRaises(ValueError):
            self.gate.set_context(ActionContext("kleros", MODE_HELD, 7))


if __name__ == "__main__":
    unittest.main()
