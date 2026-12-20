"""Quasiperiodic rotations, erosion levels, and layer gates."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import math


GOLDEN = (math.sqrt(5) - 1) / 2
CEDRA = math.log(math.sqrt(3) + 1.5 * math.sqrt(2) - 2)
SILVER = math.sqrt(2) - 1
FREE_BANDS = ((0.600, 0.636), (0.364, 0.400))
MIN_LEVEL_CHANGE_SECONDS = 30.0
DEFAULT_EROSION_THRESHOLD = 0.3
MAX_DENOMINATOR = 89


class RotationError(ValueError):
    """Invalid rotation input with a stable error code."""


def resolve_rotation(spec: str | float) -> float:
    if isinstance(spec, bool):
        raise RotationError("rotation_outside_palette")
    if isinstance(spec, str):
        named = {"golden": GOLDEN, "cedra": CEDRA, "silver": SILVER}
        if spec in named:
            return named[spec]
        raise RotationError("rotation_outside_palette")
    if isinstance(spec, (int, float)):
        value = float(spec)
        if math.isfinite(value) and any(low <= value <= high for low, high in FREE_BANDS):
            return value
    raise RotationError("rotation_outside_palette")


def cast_free_rotation(lot_a: float, lot_b: float) -> float:
    if (isinstance(lot_a, bool) or isinstance(lot_b, bool)
            or not isinstance(lot_a, (int, float)) or not isinstance(lot_b, (int, float))
            or not math.isfinite(lot_a) or not math.isfinite(lot_b)
            or not 0 <= lot_a < 1 or not 0 <= lot_b < 1):
        raise RotationError("rotation_outside_palette")
    value = 0.600 + lot_a * 0.036
    if lot_b < 0.5:
        value = 1 - value
    return resolve_rotation(value)


def continued_fraction(x: float, terms: int = 12) -> list[int]:
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or not 0 < x < 1:
        raise ValueError("x_outside_unit_interval")
    if isinstance(terms, bool) or not isinstance(terms, int) or terms < 0:
        raise ValueError("invalid_terms")
    remainder = float(x)
    result = []
    for _ in range(terms):
        integer = math.floor(remainder)
        result.append(integer)
        remainder -= integer
        if remainder < 1e-12:
            break
        remainder = 1 / remainder
    return result


def _convergents(x: float, max_denominator: int) -> list[Fraction]:
    terms = continued_fraction(x, 64)
    p_prev, p = 0, 1
    q_prev, q = 1, 0
    result = []
    for term in terms:
        numerator = term * p + p_prev
        denominator = term * q + q_prev
        if denominator > max_denominator:
            break
        if denominator >= 2:
            fraction = Fraction(numerator, denominator)
            if not result or result[-1] != fraction:
                result.append(fraction)
        p_prev, p = p, numerator
        q_prev, q = q, denominator
    return result


def convergents(x: float, max_denominator: int = MAX_DENOMINATOR) -> list[Fraction]:
    return _convergents(x, max_denominator)


def near_periods(x: float, max_denominator: int = 2000) -> list[int]:
    return [fraction.denominator for fraction in _convergents(x, max_denominator)]


def levels(theta: float) -> list[Fraction | float]:
    return [*convergents(theta), theta]


def desired_level(index: float, n_levels: int, threshold: float = DEFAULT_EROSION_THRESHOLD) -> int:
    if isinstance(index, bool) or not isinstance(index, (int, float)) or not math.isfinite(index) or not 0 <= index <= 1:
        raise ValueError("index_outside_unit_interval")
    if isinstance(n_levels, bool) or not isinstance(n_levels, int) or n_levels < 1:
        raise ValueError("invalid_level_count")
    if not 0 <= threshold < 1:
        raise ValueError("invalid_threshold")
    if index < threshold:
        return 0
    if n_levels == 1:
        return 0
    return min(n_levels - 1, max(0, 1 + math.floor((index - threshold) / (1 - threshold) * (n_levels - 1))))


@dataclass(frozen=True)
class ErosionState:
    layer: str
    theta_target: float
    level: int
    changed_at: float


def erode(state: ErosionState, index: float, now: float) -> ErosionState:
    choices = levels(state.theta_target)
    target = desired_level(index, len(choices))
    if now - state.changed_at < MIN_LEVEL_CHANGE_SECONDS or target == state.level:
        return state
    step = state.level + (1 if target > state.level else -1)
    return ErosionState(state.layer, state.theta_target, step, now)


def current_rotation(state: ErosionState) -> Fraction | float:
    return levels(state.theta_target)[state.level]


def gate(rotation: Fraction | float, phase: float, density: float, n: int) -> tuple[bool, float]:
    if (isinstance(phase, bool) or not isinstance(phase, (int, float))
            or not math.isfinite(phase) or not 0 <= phase < 1
            or isinstance(density, bool) or not isinstance(density, (int, float))
            or not math.isfinite(density) or not 0 <= density <= 1
            or isinstance(n, bool) or not isinstance(n, int)):
        raise ValueError("invalid_gate_input")
    if isinstance(rotation, Fraction):
        x = ((n * rotation.numerator) % rotation.denominator) / rotation.denominator + phase
    else:
        x = n * rotation + phase
    x %= 1
    return x < density, x


def velocity(x: float, low: int = 50, high: int = 95) -> int:
    return min(127, max(1, round(low + x * (high - low))))


class LayerRegistry:
    def __init__(self) -> None:
        self._layers: dict[str, tuple[Fraction | float, float]] = {}

    def assign(self, layer: str, rotation: Fraction | float, phase: float) -> None:
        for other, pair in self._layers.items():
            if other == layer:
                continue
            old_rotation, old_phase = pair
            same_rotation = (
                old_rotation == rotation if isinstance(old_rotation, Fraction) and isinstance(rotation, Fraction)
                else math.isclose(old_rotation, rotation, abs_tol=1e-9)
            )
            if same_rotation and math.isclose(old_phase, phase, abs_tol=1e-9):
                raise RotationError("shared_rotation_phase")
        self._layers[layer] = (rotation, phase)
