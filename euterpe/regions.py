"""Open-form region state and fixed cue policy metadata."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping


@dataclass(frozen=True)
class Region:
    identifier: str
    persona_guidance: str
    guide_time: str


REGIONS = (
    Region("kleros", "Remain near-silent, listen, invoke, and begin Mnemosyne capture.", "0–3 min"),
    Region("mnemosyne", "Let collaborators' sound return transformed; answer rather than lead.", "3–10 min"),
    Region("auguries", "Speak and cut up Blake; use vocoding and phoneme-choir clouds.", "10–17 min"),
    Region("fearful_symmetry", "Build toward a dense stochastic peak with controlled feedback and noise.", "17–25 min"),
    Region("a_grain_of_sand", "Collapse to a single grain; deliver the final line, then silence.", "25–30 min"),
)

# Describes intended Euterpe response; handling/dispatch belongs to later tasks.
CUE_POLICIES: Mapping[str, str] = MappingProxyType({
    "next": "Adopt the next region's rules and materials.",
    "prev": "Adopt the previous region's rules and materials.",
    "speak": "Choose, render, and launch a Blake line.",
    "silence": "Stop initiating actions until another cue.",
    "capture": "Feed the Lottery In capture into Mnemosyne processing.",
    "denser": "Re-cast chance parameters toward greater density.",
    "sparser": "Re-cast chance parameters toward less density.",
    "freeze": "Hold and make no new moves.",
    "kill": "Stop everything; Live owns immediate latched silence.",
    "end": "Speak the final line, then silence.",
})


@dataclass(frozen=True)
class RegionState:
    region_index: int = 0

    @property
    def region(self) -> Region:
        return REGIONS[self.region_index]


INITIAL_STATE = RegionState()


def transition(state: RegionState, direction: str) -> RegionState:
    """Apply an explicit adjacent next/previous decision, clamped at endpoints."""
    if direction == "next":
        index = min(state.region_index + 1, len(REGIONS) - 1)
    elif direction == "prev":
        index = max(state.region_index - 1, 0)
    else:
        raise ValueError("direction must be 'next' or 'prev'")
    return RegionState(index)


def confirm_transition(state: RegionState, direction: str) -> RegionState:
    """Apply an explicitly performer-confirmed adjacent region change."""
    return transition(state, direction)


def guide_time_observed(state: RegionState, elapsed_minutes: float) -> RegionState:
    """Recordable guide-time observation with deliberately no progression effect."""
    return state
