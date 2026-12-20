"""Named constructed pitch sets, separate from measured pitch evidence.

The archived Eonta collection is registered as ``eonta-archived-note-list``;
it is optional and represents the archived note-list reference, not every
Eonta set. Register another set by creating a :class:`ConstructedPitchSet` and
calling :meth:`PitchSetRegistry.register`, or load a strict JSON file with
``load_pitch_sets``. The service CLI accepts ``--pitch-set-file`` for a JSON
file under ``docs/`` or ``tmp/live-analysis/`` with this shape::

    {
      "schema": "euterpe.pitch-sets/1",
      "sets": [{
        "id": "example-set",
        "name": "Example constructed set",
        "pitch_classes": [0, 2, 5, 7, 9],
        "provenance": "Composition and source for this set"
      }]
    }

Pitch classes are snapped by circular distance modulo 12; equal-distance ties
choose the lower class. The JSON loader rejects duplicate keys, unknown
fields, non-finite constants, invalid classes, symlinks, and paths outside
those project-local configuration roots.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
from types import MappingProxyType

from euterpe.eonta_reference import (
    EONTA_REFERENCE_PITCH_CLASSES,
    PROVENANCE as EONTA_PROVENANCE,
)


PITCH_SET_SCHEMA = "euterpe.pitch-sets/1"
MAX_PITCH_SET_FILE_BYTES = 16 * 1024
MAX_PITCH_SETS = 32
MAX_PITCH_SET_NAME_LENGTH = 80
MAX_PITCH_SET_PROVENANCE_LENGTH = 1024
_REPO_ROOT = Path(__file__).resolve().parents[1]
_SET_ID = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}\Z")


class PitchSetError(ValueError):
    """A stable, content-free pitch-set registration or loading error."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _valid_text(value: object, *, maximum: int) -> bool:
    return (
        type(value) is str
        and bool(value.strip())
        and len(value) <= maximum
        and not any(ord(character) < 0x20 or ord(character) == 0x7F for character in value)
    )


@dataclass(frozen=True)
class ConstructedPitchSet:
    """A named, provenance-bearing collection of pitch classes."""

    set_id: str
    name: str
    pitch_classes: Iterable[int]
    provenance: str

    def __post_init__(self) -> None:
        if type(self.set_id) is not str or not _SET_ID.fullmatch(self.set_id):
            raise PitchSetError("invalid_pitch_set_id")
        if not _valid_text(self.name, maximum=MAX_PITCH_SET_NAME_LENGTH):
            raise PitchSetError("invalid_pitch_set_name")
        if not _valid_text(
            self.provenance, maximum=MAX_PITCH_SET_PROVENANCE_LENGTH
        ):
            raise PitchSetError("invalid_pitch_set_provenance")

        try:
            iterator = iter(self.pitch_classes)
        except TypeError:
            raise PitchSetError("invalid_pitch_classes") from None
        classes: list[int] = []
        for pitch_class in iterator:
            if (
                len(classes) >= 12
                or type(pitch_class) is not int
                or not 0 <= pitch_class <= 11
                or pitch_class in classes
            ):
                raise PitchSetError("invalid_pitch_classes")
            classes.append(pitch_class)
        if not classes:
            raise PitchSetError("invalid_pitch_classes")
        object.__setattr__(self, "pitch_classes", frozenset(classes))

    def nearest_class(self, pitch_class: int) -> int:
        """Snap one measured class by circular distance, tying downward."""
        if type(pitch_class) is not int or not 0 <= pitch_class <= 11:
            raise PitchSetError("invalid_pitch_class")
        return min(
            self.pitch_classes,
            key=lambda candidate: (
                min((candidate - pitch_class) % 12, (pitch_class - candidate) % 12),
                candidate,
            ),
        )


@dataclass(frozen=True)
class PitchSetRegistry:
    """Immutable registry; ``register`` returns a new registry."""

    sets: Mapping[str, ConstructedPitchSet]

    def __init__(
        self,
        sets: Iterable[ConstructedPitchSet] = (),
    ) -> None:
        registered: dict[str, ConstructedPitchSet] = {}
        try:
            iterator = iter(sets)
        except TypeError:
            raise PitchSetError("invalid_pitch_set_registry") from None
        for pitch_set in iterator:
            if not isinstance(pitch_set, ConstructedPitchSet):
                raise PitchSetError("invalid_pitch_set_registry")
            if pitch_set.set_id in registered:
                raise PitchSetError("duplicate_pitch_set_id")
            if len(registered) >= MAX_PITCH_SETS:
                raise PitchSetError("too_many_pitch_sets")
            registered[pitch_set.set_id] = pitch_set
        object.__setattr__(
            self,
            "sets",
            MappingProxyType(dict(sorted(registered.items()))),
        )

    def get(self, set_id: str) -> ConstructedPitchSet | None:
        """Return a registered set without exposing a mutable registry."""
        if type(set_id) is not str:
            return None
        return self.sets.get(set_id)

    def register(self, pitch_set: ConstructedPitchSet) -> PitchSetRegistry:
        """Return a new registry containing ``pitch_set``."""
        if not isinstance(pitch_set, ConstructedPitchSet):
            raise PitchSetError("invalid_pitch_set_registry")
        if pitch_set.set_id in self.sets:
            raise PitchSetError("duplicate_pitch_set_id")
        if len(self.sets) >= MAX_PITCH_SETS:
            raise PitchSetError("too_many_pitch_sets")
        return PitchSetRegistry((*self.sets.values(), pitch_set))


EONTA_ARCHIVED_NOTE_LIST = ConstructedPitchSet(
    set_id="eonta-archived-note-list",
    name="Eonta archived note-list collection",
    pitch_classes=EONTA_REFERENCE_PITCH_CLASSES,
    provenance=EONTA_PROVENANCE["pitch_classes"],
)
DEFAULT_PITCH_SET_REGISTRY = PitchSetRegistry((EONTA_ARCHIVED_NOTE_LIST,))


def _reject_json_constant(_value: str) -> None:
    raise ValueError("non-finite JSON constant")


def _reject_duplicate_keys(
    pairs: list[tuple[str, object]],
) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _make_pitch_set(value: object) -> ConstructedPitchSet:
    if not isinstance(value, dict) or set(value) != {
        "id",
        "name",
        "pitch_classes",
        "provenance",
    }:
        raise PitchSetError("invalid_pitch_set_schema")
    if not isinstance(value["pitch_classes"], list):
        raise PitchSetError("invalid_pitch_classes")
    return ConstructedPitchSet(
        set_id=value["id"],
        name=value["name"],
        pitch_classes=value["pitch_classes"],
        provenance=value["provenance"],
    )


def parse_pitch_sets_json(
    payload: str,
    *,
    registry: PitchSetRegistry = DEFAULT_PITCH_SET_REGISTRY,
) -> PitchSetRegistry:
    """Parse a strict pitch-set document and return an extended registry."""
    if (
        type(payload) is not str
        or not isinstance(registry, PitchSetRegistry)
    ):
        raise PitchSetError("invalid_pitch_set_json")
    try:
        encoded = payload.encode("utf-8")
        if len(encoded) > MAX_PITCH_SET_FILE_BYTES:
            raise PitchSetError("pitch_set_file_too_large")
        data = json.loads(
            payload,
            parse_constant=_reject_json_constant,
            object_pairs_hook=_reject_duplicate_keys,
        )
    except PitchSetError:
        raise
    except (UnicodeEncodeError, TypeError, ValueError):
        raise PitchSetError("invalid_pitch_set_json") from None

    if (
        not isinstance(data, dict)
        or set(data) != {"schema", "sets"}
        or data["schema"] != PITCH_SET_SCHEMA
        or not isinstance(data["sets"], list)
        or not data["sets"]
        or len(data["sets"]) > MAX_PITCH_SETS
    ):
        raise PitchSetError("invalid_pitch_set_schema")

    result = registry
    for value in data["sets"]:
        result = result.register(_make_pitch_set(value))
    return result


def _resolve_pitch_set_path(
    path: str | os.PathLike[str],
    *,
    repo_root: str | os.PathLike[str] | None,
) -> Path:
    try:
        root = Path(repo_root if repo_root is not None else _REPO_ROOT).resolve()
        supplied = Path(path)
        candidate = Path(
            os.path.abspath(supplied if supplied.is_absolute() else root / supplied)
        )
    except (OSError, TypeError, ValueError):
        raise PitchSetError("invalid_pitch_set_path") from None

    probe = candidate
    while probe != root:
        if probe.is_symlink():
            raise PitchSetError("symlinked_pitch_set_path")
        if probe.parent == probe:
            raise PitchSetError("pitch_set_path_outside_repository")
        probe = probe.parent

    try:
        resolved = candidate.resolve(strict=True)
    except (OSError, RuntimeError, ValueError):
        raise PitchSetError("pitch_set_file_unavailable") from None
    allowed_roots = (root / "docs", root / "tmp" / "live-analysis")
    if not any(
        resolved != allowed_root and allowed_root in resolved.parents
        for allowed_root in allowed_roots
    ):
        raise PitchSetError("pitch_set_path_outside_allowed_roots")
    if not resolved.is_file():
        raise PitchSetError("pitch_set_file_unavailable")
    return resolved


def load_pitch_sets(
    path: str | os.PathLike[str],
    *,
    repo_root: str | os.PathLike[str] | None = None,
    registry: PitchSetRegistry = DEFAULT_PITCH_SET_REGISTRY,
) -> PitchSetRegistry:
    """Load a bounded strict JSON registry from ``docs/`` or ``tmp/live-analysis/``."""
    resolved = _resolve_pitch_set_path(path, repo_root=repo_root)
    try:
        with resolved.open("rb") as source:
            payload = source.read(MAX_PITCH_SET_FILE_BYTES + 1)
    except OSError:
        raise PitchSetError("pitch_set_file_unavailable") from None
    if len(payload) > MAX_PITCH_SET_FILE_BYTES:
        raise PitchSetError("pitch_set_file_too_large")
    try:
        decoded = payload.decode("utf-8")
    except UnicodeDecodeError:
        raise PitchSetError("invalid_pitch_set_json") from None
    return parse_pitch_sets_json(decoded, registry=registry)


__all__ = [
    "DEFAULT_PITCH_SET_REGISTRY",
    "EONTA_ARCHIVED_NOTE_LIST",
    "MAX_PITCH_SET_FILE_BYTES",
    "PITCH_SET_SCHEMA",
    "ConstructedPitchSet",
    "PitchSetError",
    "PitchSetRegistry",
    "load_pitch_sets",
    "parse_pitch_sets_json",
]
