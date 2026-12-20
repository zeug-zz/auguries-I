"""Pure fixture evaluator for development/rehearsal and show-mode writes.

This module models trusted operator context for deterministic tests only. It
does not authenticate an operator, perform a Live write, or provide a
physical safety interlock. Callers must evaluate the current fixture at the
write boundary; a prior positive decision is not a reusable authorization.
"""

from dataclasses import dataclass
from enum import Enum


class OperatingMode(Enum):
    DEVELOPMENT = "development"
    REHEARSAL = "rehearsal"
    PERFORMANCE = "performance"


class TargetRole(Enum):
    SHOW_SET = "show_set"
    SCRATCH_SET = "scratch_set"


class PerformanceState(Enum):
    ACTIVE = "active"
    HELD = "held"
    LISTENING = "listening"


class WriteAction(Enum):
    """Actions modeled by the fixture gate; only the musical subset is live-safe."""

    SCRATCH_WRITE = "scratch_write"
    PLAY_REHEARSED_CLIP = "play_rehearsed_clip"
    SET_MUSICAL_PARAMETER = "set_musical_parameter"
    SET_INPUT_GAIN = "set_input_gain"
    BYPASS_LIVE_KILL = "bypass_live_kill"
    RESET_LIVE_KILL = "reset_live_kill"


SUPPORTED_SCRATCH_ACTIONS = frozenset({WriteAction.SCRATCH_WRITE})
SUPPORTED_SHOW_ACTIONS = frozenset(
    {WriteAction.PLAY_REHEARSED_CLIP, WriteAction.SET_MUSICAL_PARAMETER}
)
SUPPORTED_ACTIONS = SUPPORTED_SCRATCH_ACTIONS | SUPPORTED_SHOW_ACTIONS

_MAX_IDENTITY_LENGTH = 256


@dataclass(frozen=True)
class TargetFixture:
    """Trusted fixture metadata for one exact set identity."""

    identity: str
    role: TargetRole
    owner_authorized: bool = False
    isolated: bool = False
    verified: bool = False


@dataclass(frozen=True)
class OperatorContextFixture:
    """Trusted operator state supplied to a single write-boundary evaluation."""

    mode: OperatingMode
    targets: tuple[TargetFixture, ...]
    show_target_identity: str | None
    owner_armed: bool = False
    armed_target_identity: str | None = None
    current_state: PerformanceState = PerformanceState.ACTIVE
    allowlisted_actions: frozenset[WriteAction] = frozenset()
    rehearsed_actions: frozenset[WriteAction] = frozenset()
    kill_latched: bool = False


@dataclass(frozen=True)
class WriteRequest:
    """A requested action on one exact target identity."""

    target_identity: str
    action: WriteAction


@dataclass(frozen=True)
class WriteDecision:
    """Informational result only; it carries no authority or deferred action."""

    accepted: bool
    reason: str


def _rejected(reason):
    return WriteDecision(False, reason)


def _valid_identity(value):
    return (
        type(value) is str
        and 0 < len(value) <= _MAX_IDENTITY_LENGTH
        and value == value.strip()
        and not any(ord(character) < 32 or ord(character) == 127 for character in value)
    )


def _valid_context(context):
    if type(context) is not OperatorContextFixture:
        return False
    if type(context.mode) is not OperatingMode:
        return False
    if type(context.targets) is not tuple or not context.targets:
        return False
    if (
        context.show_target_identity is not None
        and not _valid_identity(context.show_target_identity)
    ):
        return False
    if (
        context.mode is OperatingMode.PERFORMANCE
        and context.show_target_identity is None
    ):
        return False
    if type(context.owner_armed) is not bool or type(context.kill_latched) is not bool:
        return False
    if type(context.current_state) is not PerformanceState:
        return False
    if type(context.allowlisted_actions) is not frozenset:
        return False
    if type(context.rehearsed_actions) is not frozenset:
        return False
    if any(type(action) is not WriteAction for action in context.allowlisted_actions):
        return False
    if any(type(action) is not WriteAction for action in context.rehearsed_actions):
        return False
    if not context.allowlisted_actions <= SUPPORTED_SHOW_ACTIONS:
        return False
    if not context.rehearsed_actions <= SUPPORTED_SHOW_ACTIONS:
        return False

    identities = set()
    show_targets = []
    for target in context.targets:
        if type(target) is not TargetFixture:
            return False
        if not _valid_identity(target.identity) or type(target.role) is not TargetRole:
            return False
        if (
            type(target.owner_authorized) is not bool
            or type(target.isolated) is not bool
            or type(target.verified) is not bool
        ):
            return False
        if target.identity in identities:
            return False
        identities.add(target.identity)

        if target.role is TargetRole.SHOW_SET:
            if target.owner_authorized or target.isolated:
                return False
            show_targets.append(target)
        elif target.verified:
            return False

    if context.show_target_identity is None:
        if context.mode is OperatingMode.PERFORMANCE or show_targets:
            return False
    elif (
        len(show_targets) != 1
        or show_targets[0].identity != context.show_target_identity
    ):
        return False

    if context.owner_armed:
        if not _valid_identity(context.armed_target_identity):
            return False
        if context.armed_target_identity != context.show_target_identity:
            return False
    elif context.armed_target_identity is not None:
        return False

    if (
        context.mode in (OperatingMode.DEVELOPMENT, OperatingMode.REHEARSAL)
        and context.owner_armed
    ):
        return False
    return True


def evaluate_write(context, request):
    """Evaluate one request against the supplied current context, without tokens."""
    if (
        type(request) is not WriteRequest
        or not _valid_identity(request.target_identity)
        or type(request.action) is not WriteAction
    ):
        return _rejected("malformed_request")
    if not _valid_context(context):
        return _rejected("invalid_context")
    if request.action not in SUPPORTED_ACTIONS:
        return _rejected("unsupported_effect")

    target_matches = [
        target
        for target in context.targets
        if target.identity == request.target_identity
    ]
    if not target_matches:
        return _rejected("unknown_target")
    # Duplicate identities are rejected by _valid_context, so this is exactly
    # one fixture and its role cannot be selected by the request.
    target = target_matches[0]
    if context.kill_latched:
        return _rejected("kill_latched")

    if context.mode in (OperatingMode.DEVELOPMENT, OperatingMode.REHEARSAL):
        if (
            context.show_target_identity is not None
            and target.identity == context.show_target_identity
        ):
            return _rejected("show_set_write_blocked")
        if target.role is not TargetRole.SCRATCH_SET:
            return _rejected("target_not_scratch")
        if not target.owner_authorized:
            return _rejected("scratch_not_owner_authorized")
        if not target.isolated:
            return _rejected("scratch_not_isolated")
        if request.action not in SUPPORTED_SCRATCH_ACTIONS:
            return _rejected("not_a_scratch_action")
        return WriteDecision(True, "scratch_write_allowed")

    if target.identity != context.show_target_identity:
        return _rejected("mismatched_target")
    if target.role is not TargetRole.SHOW_SET:
        return _rejected("mismatched_target")
    if not context.owner_armed:
        return _rejected("show_mode_disarmed")
    if not target.verified:
        return _rejected("show_set_unverified")
    if request.action not in SUPPORTED_SHOW_ACTIONS:
        return _rejected("not_a_show_action")
    if request.action not in context.allowlisted_actions:
        return _rejected("not_allowlisted")
    if request.action not in context.rehearsed_actions:
        return _rejected("not_rehearsed")
    if context.current_state is not PerformanceState.ACTIVE:
        return _rejected("current_state_blocks_action")
    return WriteDecision(True, "show_action_allowed")
