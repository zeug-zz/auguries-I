import unittest

from euterpe.live_adapter import (
    Effect,
    EffectTicket,
    LiveSafetyStub,
    StubbedLiveAdapter,
)


class StubbedLiveAdapterTests(unittest.TestCase):
    def setUp(self):
        self.live = LiveSafetyStub()
        self.adapter = StubbedLiveAdapter(self.live)

    def test_fresh_supported_effect_activates_outputs_once(self):
        prepared = self.adapter.prepare(Effect.ACTIVATE_OUTPUTS)

        self.assertTrue(prepared.accepted)
        self.assertEqual(prepared.reason, "prepared")
        self.assertTrue(self.adapter.dispatch(prepared.ticket).accepted)
        self.assertTrue(self.live.outputs_active)
        self.assertFalse(self.live.kill_latched)
        self.assertFalse(self.adapter.dispatch(prepared.ticket).accepted)
        self.assertTrue(self.live.outputs_active)

    def test_live_kill_mutes_immediately_and_rejects_delayed_command(self):
        delayed = self.adapter.prepare(Effect.ACTIVATE_OUTPUTS).ticket
        self.assertIsNotNone(delayed)

        # This direct operator control does not pass through the adapter.
        self.live.operator_kill()

        self.assertTrue(self.live.kill_latched)
        self.assertFalse(self.live.outputs_active)
        self.assertEqual(
            self.adapter.dispatch(delayed).reason,
            "kill_latched",
        )
        self.assertFalse(self.live.outputs_active)
        self.assertEqual(
            self.adapter.prepare(Effect.ACTIVATE_OUTPUTS).reason,
            "kill_latched",
        )

    def test_operator_reset_is_explicit_stays_muted_and_invalidates_old_ticket(self):
        delayed = self.adapter.prepare(Effect.ACTIVATE_OUTPUTS).ticket
        self.live.operator_kill()
        self.live.operator_reset()

        self.assertFalse(self.live.kill_latched)
        self.assertFalse(self.live.outputs_active)
        self.assertFalse(hasattr(self.adapter, "operator_reset"))
        self.assertFalse(hasattr(self.adapter, "reset_kill"))
        self.assertEqual(
            self.adapter.dispatch(delayed).reason,
            "generation_changed",
        )
        self.assertFalse(self.live.outputs_active)

        fresh = self.adapter.prepare(Effect.ACTIVATE_OUTPUTS)
        self.assertTrue(self.adapter.dispatch(fresh.ticket).accepted)
        self.assertTrue(self.live.outputs_active)

    def test_repeated_live_kill_keeps_latch_and_invalidates_generation(self):
        delayed = self.adapter.prepare(Effect.ACTIVATE_OUTPUTS).ticket
        self.live.operator_kill()
        first_kill_generation = self.live.generation
        self.live.operator_kill()

        self.assertGreater(self.live.generation, first_kill_generation)
        self.assertTrue(self.live.kill_latched)
        self.assertFalse(self.live.outputs_active)
        self.assertEqual(
            self.adapter.dispatch(delayed).reason,
            "kill_latched",
        )

    def test_forged_and_malformed_tickets_fail_closed(self):
        prepared = self.adapter.prepare(Effect.ACTIVATE_OUTPUTS)
        forged = EffectTicket()

        self.assertEqual(self.adapter.dispatch(forged).reason, "invalid_ticket")
        # A forged attempt consumes the only slot rather than leaving a valid
        # command available to be dispatched later.
        self.assertEqual(
            self.adapter.dispatch(prepared.ticket).reason,
            "invalid_ticket",
        )
        self.assertFalse(self.live.outputs_active)
        self.assertEqual(
            self.adapter.dispatch(object()).reason,
            "invalid_ticket",
        )

    def test_malformed_or_unsupported_effects_are_rejected(self):
        for effect in (
            None,
            "activate_outputs",
            {"effect": "activate_outputs"},
            object(),
        ):
            with self.subTest(effect=effect):
                result = self.adapter.prepare(effect)
                self.assertFalse(result.accepted)
                self.assertEqual(result.reason, "unsupported_effect")
                self.assertIsNone(result.ticket)
        self.assertFalse(self.live.outputs_active)

    def test_gain_and_kill_protection_controls_are_not_exposed(self):
        initial_gain = self.live.input_gain
        initial_protection = self.live.kill_protection
        initial_generation = self.live.generation

        for unsupported_control in (
            "set_input_gain",
            ("set_input_gain", 0.25),
            "bypass_kill",
            "reset_kill",
        ):
            with self.subTest(control=unsupported_control):
                result = self.adapter.prepare(unsupported_control)
                self.assertFalse(result.accepted)
                self.assertEqual(result.reason, "unsupported_effect")

        for method_name in (
            "set_input_gain",
            "bypass_kill",
            "reset_kill",
            "operator_reset",
        ):
            with self.subTest(method=method_name):
                self.assertFalse(hasattr(self.adapter, method_name))

        self.assertEqual(self.live.input_gain, initial_gain)
        self.assertEqual(self.live.kill_protection, initial_protection)
        self.assertEqual(self.live.generation, initial_generation)
        self.assertFalse(self.live.kill_latched)
        self.assertFalse(self.live.outputs_active)

    def test_pending_effect_is_single_slot_and_invalid_attempt_cancels_it(self):
        first = self.adapter.prepare(Effect.ACTIVATE_OUTPUTS).ticket
        second = self.adapter.prepare(Effect.ACTIVATE_OUTPUTS).ticket

        self.assertEqual(self.adapter.dispatch(first).reason, "invalid_ticket")
        self.assertEqual(self.adapter.dispatch(second).reason, "invalid_ticket")

        fresh = self.adapter.prepare(Effect.ACTIVATE_OUTPUTS)
        self.assertTrue(self.adapter.dispatch(fresh.ticket).accepted)
        self.assertTrue(self.live.outputs_active)


if __name__ == "__main__":
    unittest.main()
