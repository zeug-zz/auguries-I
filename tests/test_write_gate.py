import unittest
from dataclasses import replace

from euterpe.write_gate import (
    OperatingMode,
    OperatorContextFixture,
    PerformanceState,
    TargetFixture,
    TargetRole,
    WriteAction,
    WriteRequest,
    evaluate_write,
)


SHOW_SET = "fixture://show-set"
SCRATCH_SET = "fixture://scratch-set"
WORKING_SET = "fixture://working-set"


def context(
    *,
    mode=OperatingMode.PERFORMANCE,
    targets=None,
    show_target_identity=SHOW_SET,
    owner_armed=True,
    armed_target_identity=SHOW_SET,
    current_state=PerformanceState.ACTIVE,
    allowlisted_actions=frozenset({WriteAction.PLAY_REHEARSED_CLIP}),
    rehearsed_actions=frozenset({WriteAction.PLAY_REHEARSED_CLIP}),
    kill_latched=False,
):
    if targets is None:
        targets = (
            TargetFixture(SHOW_SET, TargetRole.SHOW_SET, verified=True),
            TargetFixture(
                SCRATCH_SET,
                TargetRole.SCRATCH_SET,
                owner_authorized=True,
                isolated=True,
            ),
        )
    return OperatorContextFixture(
        mode=mode,
        targets=targets,
        show_target_identity=show_target_identity,
        owner_armed=owner_armed,
        armed_target_identity=armed_target_identity,
        current_state=current_state,
        allowlisted_actions=allowlisted_actions,
        rehearsed_actions=rehearsed_actions,
        kill_latched=kill_latched,
    )


def request(target=SHOW_SET, action=WriteAction.PLAY_REHEARSED_CLIP):
    return WriteRequest(target_identity=target, action=action)


class WriteGateTests(unittest.TestCase):
    def test_undesignated_working_set_can_be_scratch_then_promoted_to_show(self):
        scratch_fixture = TargetFixture(
            WORKING_SET,
            TargetRole.SCRATCH_SET,
            owner_authorized=True,
            isolated=True,
        )
        for mode in (OperatingMode.DEVELOPMENT, OperatingMode.REHEARSAL):
            with self.subTest(mode=mode):
                undesignated = context(
                    mode=mode,
                    targets=(scratch_fixture,),
                    show_target_identity=None,
                    owner_armed=False,
                    armed_target_identity=None,
                )
                scratch_decision = evaluate_write(
                    undesignated,
                    request(WORKING_SET, WriteAction.SCRATCH_WRITE),
                )
                self.assertTrue(scratch_decision.accepted)

        show_fixture = TargetFixture(
            WORKING_SET,
            TargetRole.SHOW_SET,
            verified=True,
        )
        promoted = context(
            mode=OperatingMode.PERFORMANCE,
            targets=(show_fixture,),
            show_target_identity=WORKING_SET,
            owner_armed=True,
            armed_target_identity=WORKING_SET,
            allowlisted_actions=frozenset({WriteAction.PLAY_REHEARSED_CLIP}),
            rehearsed_actions=frozenset({WriteAction.PLAY_REHEARSED_CLIP}),
        )
        show_decision = evaluate_write(
            promoted,
            request(WORKING_SET, WriteAction.PLAY_REHEARSED_CLIP),
        )
        scratch_after_promotion = evaluate_write(
            promoted,
            request(WORKING_SET, WriteAction.SCRATCH_WRITE),
        )
        designated_during_rehearsal = context(
            mode=OperatingMode.REHEARSAL,
            targets=(show_fixture,),
            show_target_identity=WORKING_SET,
            owner_armed=False,
            armed_target_identity=None,
        )
        scratch_on_designated_set = evaluate_write(
            designated_during_rehearsal,
            request(WORKING_SET, WriteAction.SCRATCH_WRITE),
        )

        self.assertTrue(scratch_decision.accepted)
        self.assertTrue(show_decision.accepted)
        self.assertEqual(scratch_after_promotion.reason, "not_a_show_action")
        self.assertEqual(scratch_on_designated_set.reason, "show_set_write_blocked")

    def test_undesignated_scratch_write_is_blocked_by_live_kill_in_both_modes(self):
        scratch_fixture = TargetFixture(
            WORKING_SET,
            TargetRole.SCRATCH_SET,
            owner_authorized=True,
            isolated=True,
        )
        for mode in (OperatingMode.DEVELOPMENT, OperatingMode.REHEARSAL):
            with self.subTest(mode=mode):
                decision = evaluate_write(
                    context(
                        mode=mode,
                        targets=(scratch_fixture,),
                        show_target_identity=None,
                        owner_armed=False,
                        armed_target_identity=None,
                        kill_latched=True,
                    ),
                    request(WORKING_SET, WriteAction.SCRATCH_WRITE),
                )
                self.assertFalse(decision.accepted)
                self.assertEqual(decision.reason, "kill_latched")

        show_killed = evaluate_write(
            context(kill_latched=True),
            request(SHOW_SET, WriteAction.PLAY_REHEARSED_CLIP),
        )
        self.assertFalse(show_killed.accepted)
        self.assertEqual(show_killed.reason, "kill_latched")

    def test_owner_authorized_isolated_scratch_write_passes_in_development(self):
        decision = evaluate_write(
            context(
                mode=OperatingMode.DEVELOPMENT,
                owner_armed=False,
                armed_target_identity=None,
            ),
            request(SCRATCH_SET, WriteAction.SCRATCH_WRITE),
        )

        self.assertTrue(decision.accepted)
        self.assertEqual(decision.reason, "scratch_write_allowed")

    def test_owner_authorized_isolated_scratch_write_passes_in_rehearsal(self):
        decision = evaluate_write(
            context(
                mode=OperatingMode.REHEARSAL,
                owner_armed=False,
                armed_target_identity=None,
            ),
            request(SCRATCH_SET, WriteAction.SCRATCH_WRITE),
        )

        self.assertTrue(decision.accepted)
        self.assertEqual(decision.reason, "scratch_write_allowed")

    def test_development_and_rehearsal_writes_to_show_set_fail(self):
        for mode in (OperatingMode.DEVELOPMENT, OperatingMode.REHEARSAL):
            with self.subTest(mode=mode):
                decision = evaluate_write(
                    context(mode=mode, owner_armed=False, armed_target_identity=None),
                    request(SHOW_SET, WriteAction.SCRATCH_WRITE),
                )

                self.assertFalse(decision.accepted)
                self.assertEqual(decision.reason, "show_set_write_blocked")

    def test_scratch_write_requires_owner_authorization_and_isolation(self):
        fixtures = (
            (
                TargetFixture(
                    SCRATCH_SET,
                    TargetRole.SCRATCH_SET,
                    owner_authorized=False,
                    isolated=True,
                ),
                "scratch_not_owner_authorized",
            ),
            (
                TargetFixture(
                    SCRATCH_SET,
                    TargetRole.SCRATCH_SET,
                    owner_authorized=True,
                    isolated=False,
                ),
                "scratch_not_isolated",
            ),
        )
        for scratch, expected_reason in fixtures:
            with self.subTest(reason=expected_reason):
                decision = evaluate_write(
                    context(
                        mode=OperatingMode.DEVELOPMENT,
                        owner_armed=False,
                        armed_target_identity=None,
                        targets=(
                            TargetFixture(SHOW_SET, TargetRole.SHOW_SET),
                            scratch,
                        ),
                    ),
                    request(SCRATCH_SET, WriteAction.SCRATCH_WRITE),
                )

                self.assertFalse(decision.accepted)
                self.assertEqual(decision.reason, expected_reason)

    def test_armed_verified_fixture_allows_rehearsed_allowlisted_action(self):
        decision = evaluate_write(context(), request())

        self.assertTrue(decision.accepted)
        self.assertEqual(decision.reason, "show_action_allowed")

    def test_disarmed_show_mode_rejects_action(self):
        decision = evaluate_write(
            context(owner_armed=False, armed_target_identity=None),
            request(),
        )

        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reason, "show_mode_disarmed")

    def test_owner_arm_does_not_override_an_unverified_show_set(self):
        valid = context()
        unverified_targets = (
            TargetFixture(SHOW_SET, TargetRole.SHOW_SET, verified=False),
            valid.targets[1],
        )
        decision = evaluate_write(
            replace(valid, targets=unverified_targets),
            request(),
        )

        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reason, "show_set_unverified")

    def test_show_mode_rejects_a_mismatched_target(self):
        decision = evaluate_write(
            context(),
            request(SCRATCH_SET, WriteAction.PLAY_REHEARSED_CLIP),
        )

        self.assertFalse(decision.accepted)
        self.assertEqual(decision.reason, "mismatched_target")

    def test_show_action_must_be_allowlisted_and_rehearsed(self):
        not_allowlisted = evaluate_write(
            context(
                allowlisted_actions=frozenset({WriteAction.PLAY_REHEARSED_CLIP}),
                rehearsed_actions=frozenset(
                    {WriteAction.PLAY_REHEARSED_CLIP, WriteAction.SET_MUSICAL_PARAMETER}
                ),
            ),
            request(action=WriteAction.SET_MUSICAL_PARAMETER),
        )
        not_rehearsed = evaluate_write(
            context(
                allowlisted_actions=frozenset(
                    {WriteAction.PLAY_REHEARSED_CLIP, WriteAction.SET_MUSICAL_PARAMETER}
                ),
                rehearsed_actions=frozenset({WriteAction.PLAY_REHEARSED_CLIP}),
            ),
            request(action=WriteAction.SET_MUSICAL_PARAMETER),
        )

        self.assertEqual(not_allowlisted.reason, "not_allowlisted")
        self.assertEqual(not_rehearsed.reason, "not_rehearsed")
        self.assertFalse(not_allowlisted.accepted)
        self.assertFalse(not_rehearsed.accepted)

    def test_show_action_requires_permissive_current_state_and_inactive_kill(self):
        for state in (PerformanceState.HELD, PerformanceState.LISTENING):
            with self.subTest(state=state):
                decision = evaluate_write(context(current_state=state), request())
                self.assertFalse(decision.accepted)
                self.assertEqual(decision.reason, "current_state_blocks_action")

        killed = evaluate_write(context(kill_latched=True), request())
        self.assertFalse(killed.accepted)
        self.assertEqual(killed.reason, "kill_latched")

    def test_gain_and_kill_bypass_or_reset_are_never_supported_effects(self):
        for action in (
            WriteAction.SET_INPUT_GAIN,
            WriteAction.BYPASS_LIVE_KILL,
            WriteAction.RESET_LIVE_KILL,
        ):
            with self.subTest(action=action):
                decision = evaluate_write(context(), request(action=action))
                self.assertFalse(decision.accepted)
                self.assertEqual(decision.reason, "unsupported_effect")

    def test_current_context_is_evaluated_at_the_write_boundary_without_tokens(self):
        approved_context = context()
        approved_request = request()
        earlier_result = evaluate_write(approved_context, approved_request)
        now_killed = evaluate_write(
            replace(approved_context, kill_latched=True),
            approved_request,
        )

        self.assertTrue(earlier_result.accepted)
        self.assertFalse(now_killed.accepted)
        self.assertEqual(now_killed.reason, "kill_latched")
        self.assertFalse(hasattr(earlier_result, "authorization"))

    def test_unknown_malformed_and_ambiguous_contexts_fail_closed(self):
        valid = context()
        malformed_contexts = (
            replace(valid, mode="performance"),
            replace(valid, current_state="active"),
            replace(valid, show_target_identity=None),
            replace(valid, show_target_identity=SCRATCH_SET),
            replace(
                valid,
                targets=valid.targets
                + (TargetFixture(SHOW_SET, TargetRole.SCRATCH_SET, True, True),),
            ),
            replace(
                valid,
                targets=(
                    TargetFixture(SCRATCH_SET, TargetRole.SCRATCH_SET, True, True),
                ),
            ),
            replace(
                valid,
                targets=(
                    TargetFixture(
                        SHOW_SET,
                        "show_set",
                        verified=True,
                    ),
                    valid.targets[1],
                ),
            ),
            replace(
                valid,
                targets=(
                    valid.targets[0],
                    TargetFixture(" ", TargetRole.SCRATCH_SET, True, True),
                ),
            ),
            replace(valid, armed_target_identity=SCRATCH_SET),
            replace(
                valid,
                mode=OperatingMode.DEVELOPMENT,
                owner_armed=False,
                armed_target_identity=None,
                targets=(valid.targets[1],),
            ),
            replace(
                valid,
                mode=OperatingMode.DEVELOPMENT,
                owner_armed=False,
                armed_target_identity=None,
                show_target_identity=None,
            ),
            replace(
                valid,
                mode=OperatingMode.DEVELOPMENT,
                owner_armed=False,
                armed_target_identity=None,
                show_target_identity=SCRATCH_SET,
            ),
            replace(
                valid,
                mode=OperatingMode.DEVELOPMENT,
                owner_armed=False,
                armed_target_identity=None,
                targets=valid.targets
                + (TargetFixture("fixture://other-show", TargetRole.SHOW_SET),),
            ),
        )
        for malformed in malformed_contexts:
            with self.subTest(context=malformed):
                decision = evaluate_write(malformed, request())
                self.assertFalse(decision.accepted)
                self.assertEqual(decision.reason, "invalid_context")

    def test_unknown_or_malformed_targets_and_actions_fail_closed(self):
        self.assertEqual(
            evaluate_write(context(), request("fixture://unknown")).reason,
            "unknown_target",
        )
        self.assertEqual(
            evaluate_write(
                context(),
                WriteRequest(" ", WriteAction.PLAY_REHEARSED_CLIP),
            ).reason,
            "malformed_request",
        )
        self.assertEqual(
            evaluate_write(
                context(),
                WriteRequest(SHOW_SET, "play_rehearsed_clip"),
            ).reason,
            "malformed_request",
        )


if __name__ == "__main__":
    unittest.main()
