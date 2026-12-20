"""Trusted, bounded snapshots of the current performance cue context.

The provider is a trust boundary for the future speech bridge, not a transport
authenticator or authorization gate. Only trusted project-state code may call
``publish`` or ``reset``; neither operation belongs on a model-facing surface.
Consumers should inject a read-only ``PerformanceContextSource`` and bind or
revalidate requests through the helpers below.
"""

from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
import threading
import unicodedata
from typing import Protocol


MAX_CONTEXT_IDENTIFIER_LENGTH = 128
MAX_CONTEXT_SEQUENCE = (1 << 63) - 1
MAX_CONTEXT_REVISION = (1 << 63) - 1
MAX_CONTEXT_EPOCH = (1 << 63) - 1
MAX_INVALIDATION_SUBSCRIBERS = 32

_CONTROL_CATEGORIES = frozenset({"Cc", "Cf", "Cs", "Zl", "Zp"})


class ContextError(ValueError):
    """A fail-closed rejection of an invalid or stale context."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


class ContextUnavailable(ContextError):
    """The injected trusted source has no valid current snapshot."""


class ContextMismatch(ContextError):
    """A request binding does not match trusted current state."""


class ContextInvalidationKind(str, Enum):
    CUE_ADVANCED = "cue_advanced"
    REVISION_CHANGED = "revision_changed"
    RESET = "reset"


def _validate_identifier(value: object, *, field: str) -> str:
    if (
        type(value) is not str
        or not value
        or len(value) > MAX_CONTEXT_IDENTIFIER_LENGTH
        or value != value.strip()
    ):
        raise ContextError(f"invalid_{field}")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise ContextError(f"invalid_{field}") from None
    if any(unicodedata.category(char) in _CONTROL_CATEGORIES for char in value):
        raise ContextError(f"invalid_{field}")
    return value


def _validate_counter(value: object, *, field: str, minimum: int, maximum: int):
    if (
        type(value) is not int
        or value < minimum
        or value > maximum
    ):
        raise ContextError(f"invalid_{field}")
    return value


@dataclass(frozen=True)
class PerformanceContextSnapshot:
    """Immutable trusted context bound to one cue and reset epoch.

    ``event_identity`` follows ``CueEvent`` semantics: session plus sequence.
    ``identity`` additionally includes cue ID, state revision, and epoch, so a
    reset cannot make an old binding current again by reusing the same tuple.
    """

    session_id: str
    cue_id: str
    sequence: int
    state_revision: int
    epoch: int

    def __post_init__(self):
        _validate_identifier(self.session_id, field="session_id")
        _validate_identifier(self.cue_id, field="cue_id")
        _validate_counter(
            self.sequence,
            field="sequence",
            minimum=1,
            maximum=MAX_CONTEXT_SEQUENCE,
        )
        _validate_counter(
            self.state_revision,
            field="revision",
            minimum=0,
            maximum=MAX_CONTEXT_REVISION,
        )
        _validate_counter(
            self.epoch,
            field="epoch",
            minimum=0,
            maximum=MAX_CONTEXT_EPOCH,
        )

    @property
    def event_identity(self) -> tuple[str, int]:
        """Return the session-scoped cue sequence identity."""
        return (self.session_id, self.sequence)

    @property
    def identity(self) -> tuple[str, str, int, int, int]:
        """Return the full immutable binding identity, including reset epoch."""
        return (
            self.session_id,
            self.cue_id,
            self.sequence,
            self.state_revision,
            self.epoch,
        )


@dataclass(frozen=True)
class ContextInvalidation:
    """A downstream notification that an earlier request binding is obsolete."""

    kind: ContextInvalidationKind
    epoch: int
    previous: PerformanceContextSnapshot | None
    current: PerformanceContextSnapshot | None


ContextListener = Callable[[ContextInvalidation], None]


class PerformanceContextSource(Protocol):
    """Read/notification-only provider contract for bridge consumers.

    Consumers receive this narrow interface by injection. Trusted publishing
    and reset authority remains on ``TrustedPerformanceContextProvider``.
    """

    def current_snapshot(self) -> PerformanceContextSnapshot | None:
        """Return the trusted current snapshot, or ``None`` when unavailable."""

    def subscribe(
        self, listener: ContextListener
    ) -> Callable[[], None]:
        """Register a bounded invalidation listener and return its remover."""


class ContextNotificationError(RuntimeError):
    """One or more invalidation listeners failed after state was updated."""

    def __init__(self, failure_count: int):
        self.failure_count = failure_count
        super().__init__("context invalidation listener failed")


class TrustedPerformanceContextProvider:
    """Single-snapshot trusted publisher with monotonic cue/revision state.

    The provider retains one current snapshot and a capped set of listeners; it
    does not keep cue history or authenticate the caller's transport. A
    duplicate publication is idempotent. Cue sequence and revision regressions
    are rejected. Session changes require an explicit reset, which advances the
    epoch and clears the current context before the next publication.

    Listener callbacks are copied while holding the state lock and invoked only
    after it is released, so downstream queue callbacks can safely re-enter the
    provider without lock-order coupling.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._epoch = 0
        self._current: PerformanceContextSnapshot | None = None
        self._listeners: dict[object, ContextListener] = {}
        self._epoch_exhausted = False

    @property
    def current_epoch(self) -> int:
        with self._lock:
            return self._epoch

    @property
    def subscriber_count(self) -> int:
        with self._lock:
            return len(self._listeners)

    def current_snapshot(self) -> PerformanceContextSnapshot | None:
        """Return the one current immutable snapshot, if trusted state exists."""
        with self._lock:
            return self._current

    def subscribe(self, listener: ContextListener) -> Callable[[], None]:
        """Register one bounded invalidation listener.

        Unsubscribing is idempotent. A callback already copied for notification
        may still run once if it races with removal.
        """
        if not callable(listener):
            raise ContextError("invalid_listener")
        token = object()
        with self._lock:
            if len(self._listeners) >= MAX_INVALIDATION_SUBSCRIBERS:
                raise ContextError("listener_limit")
            self._listeners[token] = listener

        def unsubscribe():
            with self._lock:
                self._listeners.pop(token, None)

        return unsubscribe

    def publish(
        self,
        *,
        session_id: str,
        cue_id: str,
        sequence: int,
        state_revision: int,
    ) -> PerformanceContextSnapshot:
        """Publish trusted project state or reject duplicates/regressions.

        This method must only be called by trusted local state integration. It
        is deliberately separate from request content and caller claims.
        """
        session_id = _validate_identifier(session_id, field="session_id")
        cue_id = _validate_identifier(cue_id, field="cue_id")
        sequence = _validate_counter(
            sequence,
            field="sequence",
            minimum=1,
            maximum=MAX_CONTEXT_SEQUENCE,
        )
        state_revision = _validate_counter(
            state_revision,
            field="revision",
            minimum=0,
            maximum=MAX_CONTEXT_REVISION,
        )

        change = None
        listeners = ()
        with self._lock:
            if self._epoch_exhausted:
                raise ContextUnavailable("epoch_exhausted")

            previous = self._current
            if previous is None:
                current = PerformanceContextSnapshot(
                    session_id=session_id,
                    cue_id=cue_id,
                    sequence=sequence,
                    state_revision=state_revision,
                    epoch=self._epoch,
                )
            else:
                if session_id != previous.session_id:
                    raise ContextError("session_change_requires_reset")
                if sequence < previous.sequence:
                    raise ContextError("stale_sequence")
                if state_revision < previous.state_revision:
                    raise ContextError("stale_revision")
                if sequence == previous.sequence:
                    if cue_id != previous.cue_id:
                        raise ContextError("cue_identity_conflict")
                    if state_revision == previous.state_revision:
                        # Same event and state: do not advance state or notify.
                        return previous
                    kind = ContextInvalidationKind.REVISION_CHANGED
                elif state_revision > previous.state_revision:
                    kind = ContextInvalidationKind.REVISION_CHANGED
                else:
                    kind = ContextInvalidationKind.CUE_ADVANCED

                current = PerformanceContextSnapshot(
                    session_id=session_id,
                    cue_id=cue_id,
                    sequence=sequence,
                    state_revision=state_revision,
                    epoch=self._epoch,
                )
                change = ContextInvalidation(
                    kind=kind,
                    epoch=self._epoch,
                    previous=previous,
                    current=current,
                )
                listeners = tuple(self._listeners.values())

            self._current = current

        if change is not None:
            self._notify(listeners, change)
        return current

    def reset(self) -> int:
        """Invalidate the current context and advance its non-reusable epoch."""
        listeners = ()
        with self._lock:
            previous = self._current
            if self._epoch == MAX_CONTEXT_EPOCH:
                # Exhaustion must not leave an old context live or permit reuse
                # of its epoch. Keep the provider permanently unavailable.
                self._current = None
                self._epoch_exhausted = True
                epoch = self._epoch
                exhausted = True
            else:
                self._epoch += 1
                self._current = None
                epoch = self._epoch
                exhausted = False

            change = ContextInvalidation(
                kind=ContextInvalidationKind.RESET,
                epoch=epoch,
                previous=previous,
                current=None,
            )
            listeners = tuple(self._listeners.values())

        self._notify(listeners, change)
        if exhausted:
            raise ContextUnavailable("epoch_exhausted")
        return epoch

    @staticmethod
    def _notify(
        listeners: tuple[ContextListener, ...],
        change: ContextInvalidation,
    ) -> None:
        failures = 0
        for listener in listeners:
            try:
                listener(change)
            except Exception:
                failures += 1
        if failures:
            # State has already advanced. Consumers must continue to re-check
            # their binding before dispatch even if cancellation notification
            # could not be delivered.
            raise ContextNotificationError(failures)


def _read_trusted_snapshot(
    provider: PerformanceContextSource,
) -> PerformanceContextSnapshot:
    try:
        current = provider.current_snapshot()
    except Exception:
        raise ContextUnavailable("trusted_context_unavailable") from None
    if type(current) is not PerformanceContextSnapshot:
        raise ContextUnavailable("trusted_context_unavailable")
    return current


def bind_current_context(
    provider: PerformanceContextSource,
    *,
    expected: PerformanceContextSnapshot | None = None,
) -> PerformanceContextSnapshot:
    """Bind a request to trusted state, optionally checking a caller claim.

    ``expected`` is only a consistency assertion. It can never create context:
    the provider must return a valid snapshot first, and a mismatch is rejected.
    When omitted, the returned binding still comes from the injected provider.
    """
    current = _read_trusted_snapshot(provider)
    if expected is not None:
        if (
            type(expected) is not PerformanceContextSnapshot
            or expected.identity != current.identity
        ):
            raise ContextMismatch("context_mismatch")
    return current


def require_current_context(
    provider: PerformanceContextSource,
    binding: PerformanceContextSnapshot,
) -> PerformanceContextSnapshot:
    """Return the provider snapshot only if a stored binding remains current."""
    if type(binding) is not PerformanceContextSnapshot:
        raise ContextMismatch("context_mismatch")
    current = _read_trusted_snapshot(provider)
    if binding.identity != current.identity:
        raise ContextMismatch("context_mismatch")
    return current
