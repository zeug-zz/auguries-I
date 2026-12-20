"""In-memory Live safety stand-in and a narrow Euterpe effect adapter.

This is a deterministic test double only: it makes no MCP, UI, network, or
Ableton calls and is not a physical safety interlock. Live's operator-side
kill/reset methods are independent of the Euterpe adapter. The adapter keeps
at most one pending one-use ticket; preparing another effect supersedes it.
"""

from dataclasses import dataclass
from enum import Enum
from threading import Lock


class Effect(Enum):
    """The complete set of effects currently exposed to Euterpe."""

    ACTIVATE_OUTPUTS = "activate_outputs"


class EffectTicket:
    """Opaque one-use token; constructing another token grants no authority."""

    __slots__ = ()


@dataclass(frozen=True)
class EffectDecision:
    """Result of preparing or applying one effect."""

    accepted: bool
    reason: str
    ticket: EffectTicket | None = None


def _rejected(reason):
    return EffectDecision(False, reason)


class LiveSafetyStub:
    """Pure in-memory model of Live-owned output and kill state.

    The operator calls ``operator_kill`` and ``operator_reset`` directly on
    this stand-in. Reset clears the latch but never reactivates outputs, and
    every kill/reset advances a generation to invalidate outstanding tickets.
    """

    def __init__(self):
        self._lock = Lock()
        self._outputs_active = False
        self._kill_latched = False
        self._generation = 0
        self._input_gain = 1.0

    @property
    def outputs_active(self):
        with self._lock:
            return self._outputs_active

    @property
    def kill_latched(self):
        with self._lock:
            return self._kill_latched

    @property
    def generation(self):
        with self._lock:
            return self._generation

    @property
    def input_gain(self):
        """Operator-owned read-only input-gain value in this test double."""
        with self._lock:
            return self._input_gain

    @property
    def kill_protection(self):
        """Live-owned kill protection is permanently enabled in the stub."""
        return True

    def operator_kill(self):
        """Latch kill and immediately mute outputs, independent of Euterpe."""
        with self._lock:
            self._generation += 1
            self._kill_latched = True
            self._outputs_active = False

    def operator_reset(self):
        """Explicit operator reset; it clears the latch but remains muted."""
        with self._lock:
            self._generation += 1
            self._kill_latched = False
            self._outputs_active = False

    def _effect_snapshot(self):
        with self._lock:
            return self._generation, self._kill_latched

    def _apply_effect(self, effect, *, generation):
        """Recheck the Live-owned latch and generation at the effect boundary."""
        if type(effect) is not Effect or effect is not Effect.ACTIVATE_OUTPUTS:
            return _rejected("unsupported_effect")
        if type(generation) is not int or generation < 0:
            return _rejected("malformed_ticket")

        with self._lock:
            if self._kill_latched:
                return _rejected("kill_latched")
            if generation != self._generation:
                return _rejected("generation_changed")
            self._outputs_active = True
            return EffectDecision(True, "applied")


class StubbedLiveAdapter:
    """Synchronous, one-slot Euterpe interface to ``LiveSafetyStub`` only."""

    def __init__(self, live):
        if type(live) is not LiveSafetyStub:
            raise TypeError("live must be a LiveSafetyStub")
        self._live = live
        self._lock = Lock()
        self._pending = None

    def prepare(self, effect):
        """Prepare one supported effect, superseding any previous ticket."""
        with self._lock:
            # This is a single pending slot, not a command queue. Invalid
            # requests also discard any older, not-yet-dispatched command.
            self._pending = None
            if type(effect) is not Effect or effect is not Effect.ACTIVATE_OUTPUTS:
                return _rejected("unsupported_effect")

            generation, kill_latched = self._live._effect_snapshot()
            if kill_latched:
                return _rejected("kill_latched")

            ticket = EffectTicket()
            self._pending = (ticket, effect, generation)
            return EffectDecision(True, "prepared", ticket)

    def dispatch(self, ticket):
        """Synchronously apply the current one-use ticket, rechecked by Live."""
        with self._lock:
            pending = self._pending
            # Every dispatch attempt consumes the sole slot, including forged
            # or malformed attempts, so they cannot leave delayed work behind.
            self._pending = None
            if (
                pending is None
                or type(ticket) is not EffectTicket
                or ticket is not pending[0]
            ):
                return _rejected("invalid_ticket")

            _, effect, generation = pending
            return self._live._apply_effect(effect, generation=generation)
