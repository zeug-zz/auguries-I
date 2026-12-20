"""Bounded composition semantics for explicitly labelled cleaned ORTF evidence.

The analysis-service summary remains the legacy source until the cleaned Max
producer is wired in a later task. Future composition consumers should call
``select_composition_features`` with either ``cleaned_mode=True`` or a supplied
``cleaned_evidence`` envelope. A selected cleaned envelope is independently
validated for source identity, validity, timestamps, and expiry. If it is
missing, malformed, invalid, or stale, the selection is unavailable; the
legacy summary is never substituted for composition features.

``raw_protection_summary`` is returned as a separate, unchanged input for the
existing raw-dependent guards. It must not be used as a composition fallback.
Cleaned room response is derived only from cleaned residual features and has no
playback ratio or damping field. CC 108 remains disabled for cleaned evidence
until its mapping is explicitly verified. Omitting cleaned configuration keeps
the existing legacy summary as an identity-preserving pass-through.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import math


CLEANED_EVIDENCE_SCHEMA = "euterpe.ortf-cleaned-evidence/1"
CLEANED_EVIDENCE_SOURCE = "cleaned_ortf_residual"
LEGACY_FEATURE_SOURCE = "legacy_feature_summary"
CLEANED_EVIDENCE_MAX_AGE_SECONDS = 1.0
CLEANED_EVIDENCE_MAX_TTL_SECONDS = 5.0
COLLABORATOR_ACTIVITY_HOLD_SECONDS = 1.0
MIN_PITCH_CONFIDENCE = 0.70
_MIN_INDEPENDENT_ACTIVITY_CONFIDENCE = 0.50
_UNCONFIGURED = object()

_EVIDENCE_KEYS = frozenset(
    {
        "schema",
        "source",
        "observed_at_unix",
        "expires_at_unix",
        "valid",
        "activity",
        "collaborator_activity",
        "activity_confidence",
        "bed_dominated",
        "bed_pitch_class",
        "pitch_class",
        "pitch_confidence",
        "loudness_db",
        "brightness_hz",
        "density_per_second",
    }
)


class ORTFFeatureError(ValueError):
    """A stable, content-free cleaned-evidence or state validation error."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _finite_number(value: object, code: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ORTFFeatureError(code)
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError):
        raise ORTFFeatureError(code) from None
    if not math.isfinite(number):
        raise ORTFFeatureError(code)
    return number


def _bounded_number(value: object, low: float, high: float, code: str) -> float:
    number = _finite_number(value, code)
    if not low <= number <= high:
        raise ORTFFeatureError(code)
    return number


def _optional_pitch_class(value: object, code: str) -> int | None:
    if value is None:
        return None
    if type(value) is not int or not 0 <= value <= 11:
        raise ORTFFeatureError(code)
    return value


@dataclass(frozen=True)
class CleanedEvidenceState:
    """Small immutable carry state for collaborator activity and accepted pitch."""

    last_activity_at_unix: float | None = None
    last_activity_confidence: float = 0.0
    last_pitch_class: int | None = None
    last_pitch_at_unix: float | None = None
    last_observed_at_unix: float | None = None

    def __post_init__(self) -> None:
        timestamps = (
            self.last_activity_at_unix,
            self.last_pitch_at_unix,
            self.last_observed_at_unix,
        )
        for value in timestamps:
            if value is not None:
                if _finite_number(value, "invalid_cleaned_state") < 0.0:
                    raise ORTFFeatureError("invalid_cleaned_state")
        _bounded_number(
            self.last_activity_confidence,
            0.0,
            1.0,
            "invalid_cleaned_state",
        )
        if self.last_pitch_class is not None and (
            type(self.last_pitch_class) is not int
            or not 0 <= self.last_pitch_class <= 11
        ):
            raise ORTFFeatureError("invalid_cleaned_state")
        if (self.last_pitch_class is None) != (self.last_pitch_at_unix is None):
            raise ORTFFeatureError("invalid_cleaned_state")
        if self.last_observed_at_unix is None and any(
            value is not None for value in timestamps[:2]
        ):
            raise ORTFFeatureError("invalid_cleaned_state")
        if self.last_observed_at_unix is not None and any(
            value is not None and value > self.last_observed_at_unix
            for value in timestamps[:2]
        ):
            raise ORTFFeatureError("invalid_cleaned_state")
        if self.last_activity_at_unix is None and (
            self.last_pitch_class is not None or self.last_activity_confidence != 0.0
        ):
            raise ORTFFeatureError("invalid_cleaned_state")


EMPTY_CLEANED_STATE = CleanedEvidenceState()


@dataclass(frozen=True)
class CompositionRoomResponse:
    """Room-facing features from cleaned residual only; intentionally no damping."""

    source: str
    fresh: bool
    activity: bool
    activity_confidence: float
    loudness_db: float | None
    brightness_hz: float | None


@dataclass(frozen=True)
class CleanedCompositionFeatures:
    """Fresh composition evidence and bounded collaborator-state indicators."""

    source: str
    fresh: bool
    observed_at_unix: float
    activity: bool
    activity_observed: bool
    activity_confidence: float
    pitch_class: int | None
    pitch_confidence: float
    pitch_updated: bool
    held_pitch_class: int | None
    loudness_db: float | None
    brightness_hz: float | None
    density_per_second: float
    room_response: CompositionRoomResponse


@dataclass(frozen=True)
class CleanedFeatureStep:
    """Result of one pure cleaned-evidence state transition."""

    state: CleanedEvidenceState
    features: CleanedCompositionFeatures | None
    error: str | None = None

    @property
    def available(self) -> bool:
        return self.features is not None


@dataclass(frozen=True)
class CompositionFeatureSelection:
    """Separate composition selection from the unchanged raw-protection input."""

    mode: str
    source: str
    available: bool
    features: object | None
    cleaned_state: CleanedEvidenceState
    raw_protection_summary: object
    cc108_updates_enabled: bool | None
    error: str | None = None


@dataclass(frozen=True)
class _ParsedEvidence:
    observed_at_unix: float
    activity: bool
    collaborator_activity: bool
    activity_confidence: float
    bed_dominated: bool
    bed_pitch_class: int | None
    pitch_class: int | None
    pitch_confidence: float
    loudness_db: float
    brightness_hz: float
    density_per_second: float


def _parse_cleaned_evidence(value: object, now_unix: float) -> _ParsedEvidence:
    if not isinstance(value, Mapping) or set(value) != _EVIDENCE_KEYS:
        raise ORTFFeatureError("invalid_cleaned_evidence")
    if (
        value.get("schema") != CLEANED_EVIDENCE_SCHEMA
        or value.get("source") != CLEANED_EVIDENCE_SOURCE
        or type(value.get("valid")) is not bool
    ):
        raise ORTFFeatureError("invalid_cleaned_evidence")
    if value["valid"] is not True:
        raise ORTFFeatureError("cleaned_evidence_invalid")

    observed = _finite_number(
        value.get("observed_at_unix"), "invalid_cleaned_timestamp"
    )
    expires = _finite_number(
        value.get("expires_at_unix"), "invalid_cleaned_timestamp"
    )
    if (
        observed < 0.0
        or observed > now_unix
        or expires <= now_unix
        or expires <= observed
        or expires - observed > CLEANED_EVIDENCE_MAX_TTL_SECONDS
        or now_unix - observed >= CLEANED_EVIDENCE_MAX_AGE_SECONDS
    ):
        raise ORTFFeatureError("cleaned_evidence_stale")

    activity = value.get("activity")
    collaborator_activity = value.get("collaborator_activity")
    bed_dominated = value.get("bed_dominated")
    if (
        type(activity) is not bool
        or type(collaborator_activity) is not bool
        or type(bed_dominated) is not bool
        or (collaborator_activity and not activity)
    ):
        raise ORTFFeatureError("invalid_cleaned_activity")

    return _ParsedEvidence(
        observed_at_unix=observed,
        activity=activity,
        collaborator_activity=collaborator_activity,
        activity_confidence=_bounded_number(
            value.get("activity_confidence"),
            0.0,
            1.0,
            "invalid_cleaned_confidence",
        ),
        bed_dominated=bed_dominated,
        bed_pitch_class=_optional_pitch_class(
            value.get("bed_pitch_class"), "invalid_cleaned_pitch"
        ),
        pitch_class=_optional_pitch_class(
            value.get("pitch_class"), "invalid_cleaned_pitch"
        ),
        pitch_confidence=_bounded_number(
            value.get("pitch_confidence"),
            0.0,
            1.0,
            "invalid_cleaned_confidence",
        ),
        loudness_db=_bounded_number(
            value.get("loudness_db"),
            -120.0,
            6.0,
            "invalid_cleaned_loudness",
        ),
        brightness_hz=_bounded_number(
            value.get("brightness_hz"),
            0.0,
            24_000.0,
            "invalid_cleaned_brightness",
        ),
        density_per_second=_bounded_number(
            value.get("density_per_second"),
            0.0,
            20.0,
            "invalid_cleaned_density",
        ),
    )


def _expired_state(state: CleanedEvidenceState, now_unix: float) -> CleanedEvidenceState:
    last_observed = state.last_observed_at_unix
    if last_observed is not None and now_unix < last_observed:
        return state

    activity_at = state.last_activity_at_unix
    if activity_at is None or now_unix < activity_at:
        return CleanedEvidenceState(last_observed_at_unix=last_observed)
    if now_unix - activity_at >= COLLABORATOR_ACTIVITY_HOLD_SECONDS:
        return CleanedEvidenceState(last_observed_at_unix=last_observed)
    pitch_class = state.last_pitch_class
    pitch_at = state.last_pitch_at_unix
    if (
        pitch_class is not None
        and (
            pitch_at is None
            or now_unix < pitch_at
            or now_unix - pitch_at >= COLLABORATOR_ACTIVITY_HOLD_SECONDS
        )
    ):
        pitch_class = None
        pitch_at = None
    return CleanedEvidenceState(
        last_activity_at_unix=activity_at,
        last_activity_confidence=state.last_activity_confidence,
        last_pitch_class=pitch_class,
        last_pitch_at_unix=pitch_at,
        last_observed_at_unix=last_observed,
    )


def step_cleaned_evidence(
    state: CleanedEvidenceState,
    evidence: object,
    *,
    now_unix: float,
) -> CleanedFeatureStep:
    """Apply one independently fresh frame; invalid evidence fails closed.

    Bed-dominated pitch estimates are accepted only when a separate, credible
    collaborator-activity flag corroborates them. Bed matches alone neither
    refresh activity nor refresh/trigger pitch. Unpitched collaborator activity
    remains observable with the current low pitch confidence.
    """
    if not isinstance(state, CleanedEvidenceState):
        return CleanedFeatureStep(EMPTY_CLEANED_STATE, None, "invalid_cleaned_state")
    try:
        now = _finite_number(now_unix, "invalid_cleaned_timestamp")
    except ORTFFeatureError as exc:
        return CleanedFeatureStep(EMPTY_CLEANED_STATE, None, exc.code)
    expired = _expired_state(state, now)
    try:
        frame = _parse_cleaned_evidence(evidence, now)
    except ORTFFeatureError as exc:
        return CleanedFeatureStep(expired, None, exc.code)

    previous_observation = state.last_observed_at_unix
    if (
        previous_observation is not None
        and frame.observed_at_unix < previous_observation
    ):
        return CleanedFeatureStep(
            expired,
            None,
            "cleaned_evidence_out_of_order",
        )
    is_new_observation = (
        previous_observation is None
        or frame.observed_at_unix > previous_observation
    )
    independent_activity = bool(
        frame.activity
        and frame.collaborator_activity
        and frame.activity_confidence >= _MIN_INDEPENDENT_ACTIVITY_CONFIDENCE
        and is_new_observation
    )
    next_state = CleanedEvidenceState(
        last_activity_at_unix=expired.last_activity_at_unix,
        last_activity_confidence=expired.last_activity_confidence,
        last_pitch_class=expired.last_pitch_class,
        last_pitch_at_unix=expired.last_pitch_at_unix,
        last_observed_at_unix=(
            frame.observed_at_unix
            if is_new_observation
            else expired.last_observed_at_unix
        ),
    )
    pitch_updated = bool(
        independent_activity
        and frame.pitch_class is not None
        and frame.pitch_confidence >= MIN_PITCH_CONFIDENCE
    )
    if independent_activity:
        next_state = CleanedEvidenceState(
            last_activity_at_unix=frame.observed_at_unix,
            last_activity_confidence=frame.activity_confidence,
            last_pitch_class=(
                frame.pitch_class if pitch_updated else expired.last_pitch_class
            ),
            last_pitch_at_unix=(
                frame.observed_at_unix if pitch_updated else expired.last_pitch_at_unix
            ),
            last_observed_at_unix=frame.observed_at_unix,
        )
    next_state = _expired_state(next_state, now)
    active = next_state.last_activity_at_unix is not None
    current_pitch_class = frame.pitch_class if pitch_updated else None
    current_pitch_confidence = (
        frame.pitch_confidence if independent_activity else 0.0
    )
    room_response = CompositionRoomResponse(
        source=CLEANED_EVIDENCE_SOURCE,
        fresh=True,
        activity=active,
        activity_confidence=(
            next_state.last_activity_confidence if active else 0.0
        ),
        loudness_db=frame.loudness_db if independent_activity else None,
        brightness_hz=frame.brightness_hz if independent_activity else None,
    )
    return CleanedFeatureStep(
        state=next_state,
        features=CleanedCompositionFeatures(
            source=CLEANED_EVIDENCE_SOURCE,
            fresh=True,
            observed_at_unix=frame.observed_at_unix,
            activity=active,
            activity_observed=independent_activity,
            activity_confidence=(
                next_state.last_activity_confidence if active else 0.0
            ),
            pitch_class=current_pitch_class,
            pitch_confidence=current_pitch_confidence,
            pitch_updated=pitch_updated,
            held_pitch_class=(
                next_state.last_pitch_class if active else None
            ),
            loudness_db=frame.loudness_db if independent_activity else None,
            brightness_hz=frame.brightness_hz if independent_activity else None,
            density_per_second=(
                frame.density_per_second if independent_activity else 0.0
            ),
            room_response=room_response,
        ),
    )


def select_composition_features(
    legacy_summary: object,
    *,
    now_unix: float,
    cleaned_mode: bool = False,
    cleaned_evidence: object = _UNCONFIGURED,
    cleaned_state: CleanedEvidenceState = EMPTY_CLEANED_STATE,
) -> CompositionFeatureSelection:
    """Select the composition source without changing legacy behavior by default.

    Supplying an evidence value, including ``None``, opts into cleaned mode.
    A configured cleaned mode with no usable evidence returns unavailable
    composition features, never the legacy summary. The legacy summary is
    returned separately and unchanged for existing raw-dependent protection.
    """
    if type(cleaned_mode) is not bool:
        raise ORTFFeatureError("invalid_cleaned_mode")
    configured = cleaned_mode or cleaned_evidence is not _UNCONFIGURED
    if not configured:
        return CompositionFeatureSelection(
            mode="legacy",
            source=LEGACY_FEATURE_SOURCE,
            available=legacy_summary is not None,
            features=legacy_summary,
            cleaned_state=cleaned_state,
            raw_protection_summary=legacy_summary,
            cc108_updates_enabled=None,
        )

    step = step_cleaned_evidence(
        cleaned_state,
        None if cleaned_evidence is _UNCONFIGURED else cleaned_evidence,
        now_unix=now_unix,
    )
    return CompositionFeatureSelection(
        mode="cleaned",
        source=CLEANED_EVIDENCE_SOURCE,
        available=step.available,
        features=step.features,
        cleaned_state=step.state,
        raw_protection_summary=legacy_summary,
        cc108_updates_enabled=False,
        error=step.error,
    )


__all__ = [
    "CLEANED_EVIDENCE_MAX_AGE_SECONDS",
    "CLEANED_EVIDENCE_MAX_TTL_SECONDS",
    "CLEANED_EVIDENCE_SCHEMA",
    "CLEANED_EVIDENCE_SOURCE",
    "COLLABORATOR_ACTIVITY_HOLD_SECONDS",
    "CompositionFeatureSelection",
    "CompositionRoomResponse",
    "CleanedCompositionFeatures",
    "CleanedEvidenceState",
    "CleanedFeatureStep",
    "EMPTY_CLEANED_STATE",
    "LEGACY_FEATURE_SOURCE",
    "MIN_PITCH_CONFIDENCE",
    "ORTFFeatureError",
    "select_composition_features",
    "step_cleaned_evidence",
]
