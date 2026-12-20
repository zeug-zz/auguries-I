import unittest
from dataclasses import FrozenInstanceError

from euterpe.mac_say_context import (
    MAX_CONTEXT_EPOCH,
    MAX_CONTEXT_REVISION,
    MAX_CONTEXT_SEQUENCE,
    MAX_INVALIDATION_SUBSCRIBERS,
    ContextError,
    ContextInvalidationKind,
    ContextMismatch,
    ContextUnavailable,
    PerformanceContextSnapshot,
    TrustedPerformanceContextProvider,
    bind_current_context,
    require_current_context,
)


class InjectedContextSource:
    """Read-only fixture standing in for trusted project-state integration."""

    def __init__(self, snapshot=None, *, error=None):
        self.snapshot = snapshot
        self.error = error

    def current_snapshot(self):
        if self.error is not None:
            raise self.error
        return self.snapshot


class PerformanceContextSnapshotTests(unittest.TestCase):
    def test_snapshot_is_immutable_validated_and_has_epoch_scoped_identity(self):
        snapshot = PerformanceContextSnapshot(
            session_id="session-a",
            cue_id="cue-next",
            sequence=3,
            state_revision=8,
            epoch=2,
        )
        self.assertEqual(snapshot.event_identity, ("session-a", 3))
        self.assertEqual(
            snapshot.identity,
            ("session-a", "cue-next", 3, 8, 2),
        )
        with self.assertRaises(FrozenInstanceError):
            snapshot.epoch = 4

        for values in (
            {"session_id": "", "cue_id": "cue", "sequence": 1, "state_revision": 0, "epoch": 0},
            {"session_id": "session", "cue_id": "\n", "sequence": 1, "state_revision": 0, "epoch": 0},
            {"session_id": "session", "cue_id": "cue", "sequence": True, "state_revision": 0, "epoch": 0},
            {"session_id": "session", "cue_id": "cue", "sequence": 0, "state_revision": 0, "epoch": 0},
            {"session_id": "session", "cue_id": "cue", "sequence": 1, "state_revision": True, "epoch": 0},
            {"session_id": "session", "cue_id": "cue", "sequence": 1, "state_revision": 0, "epoch": True},
        ):
            with self.subTest(values=values):
                with self.assertRaises(ContextError):
                    PerformanceContextSnapshot(**values)

    def test_snapshot_counters_are_bounded(self):
        for field, value in (
            ("sequence", MAX_CONTEXT_SEQUENCE + 1),
            ("state_revision", MAX_CONTEXT_REVISION + 1),
            ("epoch", MAX_CONTEXT_EPOCH + 1),
        ):
            values = {
                "session_id": "session",
                "cue_id": "cue",
                "sequence": 1,
                "state_revision": 0,
                "epoch": 0,
            }
            values[field] = value
            with self.subTest(field=field):
                with self.assertRaises(ContextError):
                    PerformanceContextSnapshot(**values)


class TrustedPerformanceContextProviderTests(unittest.TestCase):
    def setUp(self):
        self.provider = TrustedPerformanceContextProvider()

    def publish(self, *, sequence=1, revision=2, session="session-a", cue="cue-next"):
        return self.provider.publish(
            session_id=session,
            cue_id=cue,
            sequence=sequence,
            state_revision=revision,
        )

    def test_same_context_duplicate_does_not_advance_or_notify(self):
        first = self.publish()
        notifications = []
        self.provider.subscribe(notifications.append)

        duplicate = self.publish()

        self.assertIs(duplicate, first)
        self.assertIs(self.provider.current_snapshot(), first)
        self.assertEqual(self.provider.current_epoch, first.epoch)
        self.assertEqual(notifications, [])

    def test_stale_sequence_and_regressing_revision_fail_without_mutation(self):
        current = self.publish(sequence=4, revision=8)
        for values, code in (
            ({"sequence": 3, "revision": 9}, "stale_sequence"),
            ({"sequence": 5, "revision": 7}, "stale_revision"),
            ({"sequence": 4, "revision": 7}, "stale_revision"),
        ):
            with self.subTest(values=values):
                with self.assertRaises(ContextError) as raised:
                    self.publish(**values)
                self.assertEqual(raised.exception.code, code)
                self.assertIs(self.provider.current_snapshot(), current)

    def test_same_sequence_cannot_be_reused_for_a_different_cue_identity(self):
        current = self.publish(sequence=4, cue="cue-next")
        with self.assertRaises(ContextError) as raised:
            self.publish(sequence=4, revision=9, cue="cue-prev")
        self.assertEqual(raised.exception.code, "cue_identity_conflict")
        self.assertIs(self.provider.current_snapshot(), current)

    def test_session_change_requires_explicit_reset(self):
        current = self.publish()
        with self.assertRaises(ContextError) as raised:
            self.publish(session="session-b")
        self.assertEqual(raised.exception.code, "session_change_requires_reset")
        self.assertIs(self.provider.current_snapshot(), current)

    def test_cue_advance_notifies_downstream_after_state_lock_is_released(self):
        previous = self.publish(sequence=1, revision=2)
        observations = []

        def on_invalidation(change):
            observations.append(self.provider._lock.locked())
            observations.append(self.provider.current_snapshot())
            observations.append(change)

        self.provider.subscribe(on_invalidation)
        current = self.publish(sequence=2, revision=2, cue="cue-next")

        self.assertEqual(observations[0], False)
        self.assertIs(observations[1], current)
        self.assertEqual(observations[2].kind, ContextInvalidationKind.CUE_ADVANCED)
        self.assertIs(observations[2].previous, previous)
        self.assertIs(observations[2].current, current)

    def test_revision_advance_invalidates_existing_binding(self):
        previous = self.publish(sequence=2, revision=5)
        bound = bind_current_context(self.provider)
        notifications = []
        self.provider.subscribe(notifications.append)

        current = self.publish(sequence=2, revision=6)

        self.assertEqual(
            notifications[0].kind,
            ContextInvalidationKind.REVISION_CHANGED,
        )
        self.assertIs(notifications[0].previous, previous)
        self.assertIs(notifications[0].current, current)
        with self.assertRaises(ContextMismatch):
            require_current_context(self.provider, bound)
        self.assertIs(require_current_context(self.provider, current), current)

    def test_reset_invalidates_and_same_tuple_gets_a_new_epoch(self):
        previous = self.publish(sequence=3, revision=7)
        bound = bind_current_context(self.provider)
        notifications = []
        self.provider.subscribe(notifications.append)

        reset_epoch = self.provider.reset()

        self.assertEqual(reset_epoch, previous.epoch + 1)
        self.assertIsNone(self.provider.current_snapshot())
        self.assertEqual(notifications[0].kind, ContextInvalidationKind.RESET)
        self.assertIs(notifications[0].previous, previous)
        self.assertIsNone(notifications[0].current)
        self.assertEqual(notifications[0].epoch, reset_epoch)
        with self.assertRaises(ContextUnavailable):
            require_current_context(self.provider, bound)

        reused = self.publish(sequence=3, revision=7)
        self.assertEqual(reused.event_identity, previous.event_identity)
        self.assertNotEqual(reused.epoch, previous.epoch)
        with self.assertRaises(ContextMismatch):
            require_current_context(self.provider, bound)

    def test_reset_when_empty_still_notifies_and_advances_epoch(self):
        notifications = []
        self.provider.subscribe(notifications.append)

        new_epoch = self.provider.reset()

        self.assertEqual(new_epoch, 1)
        self.assertEqual(len(notifications), 1)
        self.assertEqual(notifications[0].kind, ContextInvalidationKind.RESET)
        self.assertIsNone(notifications[0].previous)
        self.assertIsNone(notifications[0].current)

    def test_subscriber_state_is_bounded(self):
        removers = [
            self.provider.subscribe(lambda change: None)
            for _ in range(MAX_INVALIDATION_SUBSCRIBERS)
        ]
        self.assertEqual(
            self.provider.subscriber_count, MAX_INVALIDATION_SUBSCRIBERS
        )
        with self.assertRaises(ContextError) as raised:
            self.provider.subscribe(lambda change: None)
        self.assertEqual(raised.exception.code, "listener_limit")

        for unsubscribe in removers:
            unsubscribe()
        self.assertEqual(self.provider.subscriber_count, 0)
        self.assertFalse(hasattr(self.provider, "_history"))


class ContextBindingTests(unittest.TestCase):
    def test_binding_comes_from_injected_provider_not_claimed_context(self):
        provider = TrustedPerformanceContextProvider()
        trusted = provider.publish(
            session_id="session-a",
            cue_id="cue-next",
            sequence=2,
            state_revision=3,
        )
        source = InjectedContextSource(trusted)
        matching_claim = PerformanceContextSnapshot(
            session_id=trusted.session_id,
            cue_id=trusted.cue_id,
            sequence=trusted.sequence,
            state_revision=trusted.state_revision,
            epoch=trusted.epoch,
        )

        bound = bind_current_context(source, expected=matching_claim)

        self.assertIs(bound, trusted)
        self.assertIsNot(bound, matching_claim)

    def test_forged_or_mismatched_claim_cannot_bind(self):
        provider = TrustedPerformanceContextProvider()
        trusted = provider.publish(
            session_id="session-a",
            cue_id="cue-next",
            sequence=2,
            state_revision=3,
        )
        forged = PerformanceContextSnapshot(
            session_id="session-forged",
            cue_id=trusted.cue_id,
            sequence=trusted.sequence,
            state_revision=trusted.state_revision,
            epoch=trusted.epoch,
        )

        with self.assertRaises(ContextMismatch):
            bind_current_context(provider, expected=forged)
        self.assertIs(provider.current_snapshot(), trusted)

    def test_missing_or_broken_injected_context_fails_closed_even_with_claim(self):
        claim = PerformanceContextSnapshot(
            session_id="session-a",
            cue_id="cue-next",
            sequence=1,
            state_revision=0,
            epoch=0,
        )
        sources = (
            InjectedContextSource(None),
            InjectedContextSource(error=RuntimeError("provider unavailable")),
            object(),
        )
        for source in sources:
            with self.subTest(source=source):
                with self.assertRaises(ContextUnavailable):
                    bind_current_context(source, expected=claim)

    def test_missing_stored_binding_cannot_be_revalidated(self):
        provider = TrustedPerformanceContextProvider()
        provider.publish(
            session_id="session-a",
            cue_id="cue-next",
            sequence=1,
            state_revision=0,
        )
        with self.assertRaises(ContextMismatch):
            require_current_context(provider, None)


if __name__ == "__main__":
    unittest.main()
