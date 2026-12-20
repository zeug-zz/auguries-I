"""Hardware-independent, one-use authorization for just-in-time actions.

CueEventGate identity, freshness, and revision checks run once at ingress.
Dispatch never rechecks CueEventGate; it independently revalidates the permit
against the latest explicit context and clock immediately before invoking
work. This model-side gate is not a Live interlock and does not control Live's
independent safety authority.
"""

import math
from dataclasses import dataclass, field, replace

from .cue_events import CueEventDecision, CueEventGate
from .regions import CUE_POLICIES


MODE_ACTIVE = "active"
MODE_LISTENING = "listening"
MODE_HELD = "held"
_VALID_MODES = frozenset({MODE_ACTIVE, MODE_LISTENING, MODE_HELD})
_MAX_IDENTIFIER_LENGTH = 128
_MAX_COUNTER = (1 << 63) - 1
_MAX_REVISION = (1 << 63) - 1


def _finite_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, ValueError):
        return False


def _valid_revision(value):
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and 0 <= value <= _MAX_REVISION
    )


def _valid_event_identity(value):
    return (
        isinstance(value, tuple)
        and len(value) == 2
        and isinstance(value[0], str)
        and 0 < len(value[0]) <= _MAX_IDENTIFIER_LENGTH
        and isinstance(value[1], int)
        and not isinstance(value[1], bool)
        and 1 <= value[1] <= _MAX_COUNTER
    )


def _valid_context(context):
    return (
        isinstance(context, ActionContext)
        and isinstance(context.state, str)
        and 0 < len(context.state) <= _MAX_IDENTIFIER_LENGTH
        and isinstance(context.mode, str)
        and context.mode in _VALID_MODES
        and _valid_revision(context.revision)
    )


@dataclass(frozen=True)
class ActionContext:
    """The caller's explicit performance state at an action boundary."""

    state: str
    mode: str
    revision: int


@dataclass(frozen=True)
class ActionAuthorization:
    """Opaque, one-use permit; it contains no action or deferred work."""

    cue: str
    event_identity: tuple[str, int]
    context: ActionContext
    issued_at: float
    accepted_at: float
    generation: int
    serial: int
    _kind: str = field(repr=False)
    _gate_id: object = field(repr=False, compare=False)


@dataclass(frozen=True)
class ActionGateDecision:
    """Result of ingress, dispatch, or an explicit release attempt."""

    accepted: bool
    reason: str
    authorization: ActionAuthorization | None = None
    execution_result: object = None


class ActionGate:
    """Gate musical work against fresh, current, active-mode decisions.

    ``issue_action`` and ``issue_release`` are ingress operations. Each calls
    the supplied CueEventGate exactly once. ``dispatch`` and ``release`` only
    validate the resulting one-use permit and never revisit cue identity.

    The gate keeps only its current context, a generation counter, and
    authorization counters. It has no pending-action queue. An explicit
    release consumes a fresh, accepted cue but does not execute that cue's
    musical meaning; musical work requires a separate fresh cue afterward.
    """

    def __init__(self, *, cue_event_gate, context, max_age):
        if not isinstance(cue_event_gate, CueEventGate):
            raise ValueError("cue_event_gate must be a CueEventGate")
        if not _valid_context(context):
            raise ValueError(
                "context must contain a bounded state, valid mode, and revision"
            )
        if not _finite_number(max_age) or float(max_age) <= 0:
            raise ValueError("max_age must be a finite positive number")

        self._cue_event_gate = cue_event_gate
        self._context = context
        self._max_age = float(max_age)
        self._generation = 0
        self._last_issued_serial = 0
        self._last_consumed_serial = 0
        self._gate_id = object()

    @property
    def context(self):
        """Return the immutable current state/mode/revision snapshot."""
        return self._context

    def set_context(self, context):
        """Update state explicitly and invalidate permits after any transition.

        State or mode transitions must advance the public revision. The private
        generation also invalidates permits if any other context field changes.
        """
        if not _valid_context(context):
            raise ValueError(
                "context must contain a bounded state, valid mode, and revision"
            )
        if context.revision < self._context.revision:
            raise ValueError("context revision cannot move backwards")
        if context == self._context:
            return
        if (
            (context.state != self._context.state or context.mode != self._context.mode)
            and context.revision <= self._context.revision
        ):
            raise ValueError("a state or mode transition must advance the revision")
        if self._generation >= _MAX_COUNTER:
            raise OverflowError("action context generation exhausted")
        self._context = context
        self._generation += 1

    def issue_action(self, event, *, now):
        """Check one incoming cue and return an action permit only if active."""
        ingress = self._check_ingress(event, now=now)
        if not ingress.accepted:
            return ingress
        if self._context.mode != MODE_ACTIVE:
            return ActionGateDecision(False, "mode_blocked")
        return self._issue_authorization(event, kind="action", accepted_at=now)

    def issue_release(self, event, *, now):
        """Accept a fresh cue explicitly routed as release, without its action.

        There is no implicit release cue in the fixed musical vocabulary.
        The caller must deliberately route an accepted cue through this
        separate operation; arbitrary input and ordinary action ingress cannot
        release listen/hold.
        """
        ingress = self._check_ingress(event, now=now)
        if not ingress.accepted:
            return ingress
        if self._context.mode == MODE_ACTIVE:
            return ActionGateDecision(False, "not_blocked")
        return self._issue_authorization(event, kind="release", accepted_at=now)

    def dispatch(self, authorization, *, now, current_context, action):
        """Revalidate and synchronously invoke work if the permit is still valid."""
        if not self._consume(authorization):
            return ActionGateDecision(False, "invalid_or_used_authorization")
        if authorization._kind != "action":
            return ActionGateDecision(False, "wrong_operation")
        rejected = self._validate_authorization(
            authorization, now=now, current_context=current_context
        )
        if rejected is not None:
            return rejected
        if not callable(action):
            return ActionGateDecision(False, "invalid_action")
        result = action()
        return ActionGateDecision(True, "executed", execution_result=result)

    def release(self, authorization, *, now, current_context):
        """Consume a fresh release permit and return to active without work."""
        if not self._consume(authorization):
            return ActionGateDecision(False, "invalid_or_used_authorization")
        if authorization._kind != "release":
            return ActionGateDecision(False, "wrong_operation")
        rejected = self._validate_authorization(
            authorization,
            now=now,
            current_context=current_context,
            expected_kind="release",
        )
        if rejected is not None:
            return rejected

        if self._context.revision >= _MAX_REVISION:
            return ActionGateDecision(False, "revision_exhausted")
        self.set_context(
            replace(
                self._context,
                mode=MODE_ACTIVE,
                revision=self._context.revision + 1,
            )
        )
        return ActionGateDecision(True, "released")

    def _check_ingress(self, event, *, now):
        # This is the sole CueEventGate call for each ingress operation.
        decision = self._cue_event_gate.check(
            event, now=now, current_revision=self._context.revision
        )
        if not isinstance(decision, CueEventDecision):
            return ActionGateDecision(False, "invalid_ingress_decision")
        if not decision.accepted:
            return ActionGateDecision(False, decision.reason)
        return ActionGateDecision(True, "ingress_accepted")

    def _issue_authorization(self, event, *, kind, accepted_at):
        if self._last_issued_serial >= _MAX_COUNTER:
            return ActionGateDecision(False, "authorization_limit")
        self._last_issued_serial += 1
        authorization = ActionAuthorization(
            cue=event.cue,
            event_identity=event.identity,
            context=self._context,
            issued_at=float(event.issued_at),
            accepted_at=float(accepted_at),
            generation=self._generation,
            serial=self._last_issued_serial,
            _kind=kind,
            _gate_id=self._gate_id,
        )
        return ActionGateDecision(True, f"{kind}_authorized", authorization)

    def _consume(self, authorization):
        if (
            not isinstance(authorization, ActionAuthorization)
            or authorization._gate_id is not self._gate_id
            or not isinstance(authorization.serial, int)
            or isinstance(authorization.serial, bool)
            or authorization.serial <= self._last_consumed_serial
            or authorization.serial > self._last_issued_serial
        ):
            return False
        # A high-water mark gives bounded one-use/replay protection. If a later
        # permit is consumed first, earlier permits are superseded as well.
        self._last_consumed_serial = authorization.serial
        return True

    def _validate_authorization(
        self, authorization, *, now, current_context, expected_kind="action"
    ):
        if not _valid_context(current_context):
            return ActionGateDecision(False, "invalid_context")
        if current_context != self._context:
            return ActionGateDecision(False, "wrong_context")
        if expected_kind == "action" and self._context.mode != MODE_ACTIVE:
            return ActionGateDecision(False, "mode_blocked")
        if expected_kind == "release" and self._context.mode == MODE_ACTIVE:
            return ActionGateDecision(False, "not_blocked")
        if (
            authorization.context != self._context
            or authorization.generation != self._generation
        ):
            return ActionGateDecision(False, "context_changed")
        if (
            not _finite_number(now)
            or not _finite_number(authorization.issued_at)
            or not _finite_number(authorization.accepted_at)
        ):
            return ActionGateDecision(False, "invalid_clock")
        if float(now) < float(authorization.accepted_at):
            return ActionGateDecision(False, "clock_regressed")
        age = float(now) - float(authorization.issued_at)
        if age < 0:
            return ActionGateDecision(False, "future")
        if age > self._max_age:
            return ActionGateDecision(False, "stale")
        if (
            not isinstance(authorization.cue, str)
            or authorization.cue not in CUE_POLICIES
            or not _valid_event_identity(authorization.event_identity)
        ):
            return ActionGateDecision(False, "invalid_authorization")
        return None
