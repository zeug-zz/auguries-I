"""Bounded identity, ordering, freshness, and repeat checks for cue events.

This module is a decision check only. It does not authenticate a transport,
manage hold/reset/kill authority, dispatch work, or gate direct Live controls.
In particular, Live's immediate emergency controls stay independent of this
freshness check. A caller must supply the current state revision and a
monotonic timestamp from the same clock domain used to stamp each event.
"""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from .regions import CUE_POLICIES


_MAX_IDENTIFIER_LENGTH = 128
_MAX_SEQUENCE = (1 << 63) - 1
_MAX_REVISION = (1 << 63) - 1

# No per-cue interval has been calibrated from measured handling latency yet.
# Zero is an explicit "allow a fresh press immediately" policy; callers may
# configure positive intervals without changing event identity semantics.
DEFAULT_REPEAT_INTERVALS = MappingProxyType({
    "next": 0.0,
    "prev": 0.0,
    "speak": 0.0,
    "silence": 0.0,
    "capture": 0.0,
    "denser": 0.0,
    "sparser": 0.0,
    "freeze": 0.0,
    "kill": 0.0,
    "end": 0.0,
})


@dataclass(frozen=True)
class CueEvent:
    """A single cue press or its redelivery.

    ``(session_id, sequence)`` is the stable event identity. A redelivery
    retains the same identity and metadata; an intentional new press uses a
    strictly higher sequence, even when its cue text is unchanged.

    ``issued_at`` is a monotonic timestamp, not wall-clock time.
    """

    session_id: str
    sequence: int
    cue: str
    state_revision: int
    issued_at: float

    @property
    def identity(self):
        """Return this event's session-scoped stable identity."""
        return (self.session_id, self.sequence)


@dataclass(frozen=True)
class CueEventDecision:
    """The result of checking one event; accepted events are not queued."""

    accepted: bool
    reason: str


def _finite_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, ValueError):
        return False


def _validate_duration(value, *, name, allow_zero):
    if not _finite_number(value):
        raise ValueError(f"{name} must be a finite number")
    duration = float(value)
    if duration < 0 or (not allow_zero and duration == 0):
        comparator = "nonnegative" if allow_zero else "positive"
        raise ValueError(f"{name} must be {comparator}")
    return duration


def _valid_integer(value, *, minimum, maximum):
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and minimum <= value <= maximum
    )


class CueEventGate:
    """Check cue event identity and policy with fixed-size session state.

    The gate stores one sequence high-water mark, one fingerprint for that
    mark, and one last-accepted time per known cue. It keeps no event history
    and creates no pending queue. A well-formed, current-session event consumes
    its sequence before cue, freshness, revision, or repeat-policy checks, so a
    rejected event cannot later be replayed as a different press.

    The session identifier is a binding check, not transport authentication.
    Authentication, state mutation, hold/reset/kill authority, and Live's
    direct emergency path belong to separate gates.
    """

    def __init__(
        self,
        *,
        session_id,
        max_age,
        repeat_intervals=DEFAULT_REPEAT_INTERVALS,
    ):
        if (
            not isinstance(session_id, str)
            or not session_id
            or len(session_id) > _MAX_IDENTIFIER_LENGTH
        ):
            raise ValueError("session_id must be a non-empty bounded string")
        self._session_id = session_id
        self._max_age = _validate_duration(
            max_age, name="max_age", allow_zero=False
        )
        self._repeat_intervals = self._normalize_repeat_intervals(
            repeat_intervals
        )

        self._last_sequence = 0
        self._last_fingerprint = None
        self._last_accepted_at = {cue: None for cue in CUE_POLICIES}

    @staticmethod
    def _normalize_repeat_intervals(repeat_intervals):
        if not isinstance(repeat_intervals, Mapping):
            raise ValueError("repeat_intervals must be a mapping")
        unknown = set(repeat_intervals) - set(CUE_POLICIES)
        if unknown:
            raise ValueError("repeat_intervals contains unknown cue keys")

        intervals = dict(DEFAULT_REPEAT_INTERVALS)
        for cue, interval in repeat_intervals.items():
            intervals[cue] = _validate_duration(
                interval,
                name=f"repeat interval for {cue!r}",
                allow_zero=True,
            )
        if set(intervals) != set(CUE_POLICIES):
            raise ValueError("every known cue must have a repeat policy")
        return MappingProxyType(intervals)

    @property
    def last_sequence(self):
        """Highest well-formed sequence observed for this session."""
        return self._last_sequence

    def check(self, event, *, now, current_revision):
        """Return whether ``event`` may proceed under the current cue state.

        A rejection never yields deferred work. Sequence identity/order is
        checked before content freshness and state revision, and the sequence
        is consumed before those later checks. Invalid event metadata, invalid
        caller context, and events for another session do not consume it.
        """
        if not self._valid_context(now=now, current_revision=current_revision):
            return CueEventDecision(False, "invalid_context")
        if not self._valid_event_metadata(event):
            return CueEventDecision(False, "malformed")
        if event.session_id != self._session_id:
            return CueEventDecision(False, "wrong_session")

        fingerprint = (event.cue, event.state_revision, float(event.issued_at))
        if event.sequence < self._last_sequence:
            return CueEventDecision(False, "out_of_order")
        if event.sequence == self._last_sequence:
            reason = (
                "duplicate"
                if fingerprint == self._last_fingerprint
                else "identity_conflict"
            )
            return CueEventDecision(False, reason)

        # Sequence numbers are one-way even for validly identified events that
        # fail later checks. This prevents stale/rejected deliveries from being
        # retried after a state or freshness change.
        self._last_sequence = event.sequence
        self._last_fingerprint = fingerprint

        if event.cue not in CUE_POLICIES:
            return CueEventDecision(False, "unknown_cue")

        age = float(now) - float(event.issued_at)
        if age < 0:
            return CueEventDecision(False, "future")
        if age > self._max_age:
            return CueEventDecision(False, "stale")
        if event.state_revision != current_revision:
            return CueEventDecision(False, "wrong_revision")

        previous_acceptance = self._last_accepted_at[event.cue]
        interval = self._repeat_intervals[event.cue]
        if (
            previous_acceptance is not None
            and float(now) - previous_acceptance < interval
        ):
            return CueEventDecision(False, "repeat_interval")

        self._last_accepted_at[event.cue] = float(now)
        return CueEventDecision(True, "accepted")

    @staticmethod
    def _valid_context(*, now, current_revision):
        return _finite_number(now) and _valid_integer(
            current_revision, minimum=0, maximum=_MAX_REVISION
        )

    @staticmethod
    def _valid_event_metadata(event):
        if not isinstance(event, CueEvent):
            return False
        return (
            isinstance(event.session_id, str)
            and 0 < len(event.session_id) <= _MAX_IDENTIFIER_LENGTH
            and _valid_integer(event.sequence, minimum=1, maximum=_MAX_SEQUENCE)
            and isinstance(event.cue, str)
            and 0 < len(event.cue) <= _MAX_IDENTIFIER_LENGTH
            and _valid_integer(
                event.state_revision, minimum=0, maximum=_MAX_REVISION
            )
            and _finite_number(event.issued_at)
        )
