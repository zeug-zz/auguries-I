"""Pure fragment capture decisions and bounded-ring bookkeeping."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
import math
from pathlib import Path
import re
import wave


MAX_FRAGMENT_SECONDS = 9.0
MAX_FRAGMENT_BYTES = 4 * 1024 * 1024
DEFAULT_RING_SIZE = 6
DEFAULT_COOLDOWN_SECONDS = 20.0
FRAGMENT_DIR = "tmp/dissolution/fragments"
CLEANED_CAPTURE_LABEL = "cleaned"
CLEANED_CAPTURE_SOURCE = "cleaned_ortf_residual"
REGION_TRIGGERS = {
    "kleros": {"cue", "loudness_rise"},
    "mnemosyne": {"cue", "onset_burst", "loudness_rise"},
    "auguries": {"cue"},
    "fearful_symmetry": {"cue", "onset_burst", "loudness_rise"},
    "a_grain_of_sand": {"cue"},
}
_REPO_ROOT = Path(__file__).resolve().parents[1]
_LEGACY_CAPTURE_FILENAME = re.compile(
    r"frag-[0-9]{10,16}-[0-9]{1,9}\.wav\Z"
)
_CLEANED_CAPTURE_FILENAME = re.compile(
    r"frag-[0-9]{10,16}-cleaned-[0-9]{1,9}\.wav\Z"
)


class FragmentError(ValueError):
    """Fragment error with a stable machine-readable code."""


def is_capture_filename(filename: object) -> bool:
    """Accept only legacy or explicitly cleaned local capture names."""
    return (
        type(filename) is str
        and (
            _LEGACY_CAPTURE_FILENAME.fullmatch(filename) is not None
            or _CLEANED_CAPTURE_FILENAME.fullmatch(filename) is not None
        )
    )


def capture_filename_metadata(filename: str) -> tuple[str | None, str | None]:
    """Return source/label from the strict cleaned name, or legacy defaults."""
    if type(filename) is not str:
        raise FragmentError("invalid_capture_filename")
    if _CLEANED_CAPTURE_FILENAME.fullmatch(filename):
        return CLEANED_CAPTURE_SOURCE, CLEANED_CAPTURE_LABEL
    if _LEGACY_CAPTURE_FILENAME.fullmatch(filename):
        return None, None
    raise FragmentError("invalid_capture_filename")


@dataclass(frozen=True)
class FragmentRecord:
    id: str
    path: str
    created_at: float
    seconds: float
    bytes: int
    generation: int
    parent_generations: tuple[int, ...]
    playing: bool = False
    source: str | None = None
    label: str | None = None


@dataclass(frozen=True)
class FragmentState:
    records: tuple[FragmentRecord, ...] = ()
    last_capture_at: float | None = None
    capture_active: bool = False
    ring_size: int = DEFAULT_RING_SIZE
    cooldown: float = DEFAULT_COOLDOWN_SECONDS


def _number(value: object, code: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise FragmentError(code)
    result = float(value)
    if not math.isfinite(result):
        raise FragmentError(code)
    return result


def _measure(frame: Mapping, key: str, alternatives: tuple[str, ...] = ()) -> tuple[float | None, float, bool]:
    item = frame
    for name in ("accepted", key):
        if isinstance(item, Mapping) and name in item and name == "accepted":
            item = item[name]
    if isinstance(item, Mapping) and key in item:
        item = item[key]
    elif isinstance(frame, Mapping):
        for name in (key, *alternatives):
            if name in frame:
                item = frame[name]
                break
    if isinstance(item, Mapping):
        value = item.get("value")
        confidence = item.get("confidence", 0.0)
        fresh = bool(item.get("fresh", frame.get("fresh", False)))
    else:
        value = item
        confidence = frame.get(f"{key}_confidence", frame.get("confidence", 0.0))
        fresh = bool(frame.get(f"{key}_fresh", frame.get("fresh", False)))
    if value is None:
        return None, 0.0, False
    try:
        return _number(value, "invalid_frame"), _number(confidence, "invalid_frame"), fresh
    except FragmentError:
        return None, 0.0, False


def detect_trigger(prev_frame: Mapping, frame: Mapping) -> str | None:
    """Return the first newly evidenced analysis trigger, if any."""
    if not isinstance(prev_frame, Mapping) or not isinstance(frame, Mapping):
        return None
    old_density, old_dc, old_df = _measure(prev_frame, "density", ("density_per_second",))
    density, dc, df = _measure(frame, "density", ("density_per_second",))
    if (old_density is not None and density is not None and old_df and df
            and min(old_dc, dc) >= 0.5 and density - old_density >= 2.0):
        return "onset_burst"
    old_loud, old_lc, old_lf = _measure(prev_frame, "loudness", ("loudness_db",))
    loud, lc, lf = _measure(frame, "loudness", ("loudness_db",))
    if (old_loud is not None and loud is not None and old_lf and lf
            and min(old_lc, lc) >= 0.5 and loud - old_loud >= 6.0):
        return "loudness_rise"
    return None


def request_capture(state: FragmentState, trigger: str, region: str, now: float) -> tuple[FragmentState, str]:
    if not isinstance(state, FragmentState):
        raise FragmentError("invalid_state")
    now = _number(now, "invalid_time")
    if trigger not in {"cue", "onset_burst", "loudness_rise"}:
        raise FragmentError("invalid_trigger")
    if region not in REGION_TRIGGERS:
        raise FragmentError("unknown_region")
    if trigger != "cue" and trigger not in REGION_TRIGGERS[region]:
        return state, "not-allowed-in-region"
    if state.capture_active:
        return state, "busy"
    if trigger != "cue" and state.last_capture_at is not None and now - state.last_capture_at < state.cooldown:
        return state, "cooldown"
    return replace(state, capture_active=True, last_capture_at=now), "start"


def complete_capture(
    state: FragmentState, path: str, seconds: float, bytes: int, now: float,
    playing_generations: Iterable[int],
    *,
    source: str | None = None,
    label: str | None = None,
) -> tuple[FragmentState, FragmentRecord | None, str | tuple[str, ...]]:
    active = replace(state, capture_active=False)
    seconds = _number(seconds, "invalid_duration")
    now = _number(now, "invalid_time")
    if seconds <= 0 or seconds > MAX_FRAGMENT_SECONDS:
        return active, None, "invalid-duration"
    if isinstance(bytes, bool) or not isinstance(bytes, int) or bytes <= 0 or bytes > MAX_FRAGMENT_BYTES:
        return active, None, "invalid-size"
    try:
        generations = tuple(playing_generations)
        if any(type(g) is not int or g < 0 for g in generations):
            raise ValueError
    except (TypeError, ValueError):
        raise FragmentError("invalid_generation") from None
    filename = Path(path).name
    if is_capture_filename(filename):
        expected_source, expected_label = capture_filename_metadata(filename)
        if source is None and label is None:
            source, label = expected_source, expected_label
        elif (source, label) != (expected_source, expected_label):
            raise FragmentError("invalid_capture_metadata")
    elif source is not None or label is not None:
        raise FragmentError("invalid_capture_metadata")
    generation = max(generations) + 1 if generations else 0
    record = FragmentRecord(
        id=Path(path).stem, path=str(path), created_at=now, seconds=seconds,
        bytes=bytes, generation=generation, parent_generations=generations,
        source=source, label=label,
    )
    records = (*state.records, record)
    evicted = []
    while len(records) > state.ring_size:
        index = next((i for i, existing in enumerate(records[:-1]) if not existing.playing), None)
        if index is None:
            break
        evicted.append(records[index].path)
        records = records[:index] + records[index + 1:]
    reason = "ring-overflow" if len(records) > state.ring_size else tuple(evicted)
    return replace(active, records=records), record, reason


def abort_capture(state: FragmentState) -> FragmentState:
    return replace(state, capture_active=False)


def processing_depth(index: float, generation: int) -> float:
    index = _number(index, "invalid_index")
    if not 0 <= index <= 1 or type(generation) is not int or generation < 0:
        raise FragmentError("invalid_processing_depth")
    return min(1.0, index + 0.1 * generation)


def set_playing(state: FragmentState, id: str, playing: bool) -> FragmentState:
    if not isinstance(playing, bool):
        raise FragmentError("invalid_playing")
    found = False
    records = []
    for record in state.records:
        if record.id == id:
            record = replace(record, playing=playing)
            found = True
        records.append(record)
    if not found:
        raise FragmentError("unknown_fragment")
    return replace(state, records=tuple(records))


def ledger_record(trigger: str, outcome: str, generation: int | None = None,
                  lineage: Iterable[int] = (), *, now: float | None = None) -> dict:
    result = {"trigger": trigger, "outcome": outcome, "generation": generation,
              "lineage": list(lineage)}
    if now is not None:
        result["t"] = _number(now, "invalid_time")
    return result


def check_fragment_file(
    path: str | Path,
    *,
    directory: str | Path | None = None,
    require_24_bit: bool = False,
) -> tuple[float, int]:
    try:
        supplied = Path(path)
        candidate = (supplied if supplied.is_absolute() else _REPO_ROOT / supplied).resolve()
        supplied_base = (
            _REPO_ROOT / FRAGMENT_DIR if directory is None else Path(directory)
        )
        base = supplied_base.resolve()
        candidate.relative_to(base)
        size = candidate.stat().st_size
        if not candidate.is_file():
            raise FragmentError("fragment_not_file")
        if size > MAX_FRAGMENT_BYTES:
            raise FragmentError("fragment_too_large")
        if size <= 0:
            raise FragmentError("fragment_invalid_size")
        with wave.open(str(candidate), "rb") as audio:
            seconds = audio.getnframes() / audio.getframerate()
            channels = audio.getnchannels()
            sample_width = audio.getsampwidth()
        if channels != 2:
            raise FragmentError("fragment_not_stereo")
        if require_24_bit and sample_width != 3:
            raise FragmentError("fragment_not_24_bit")
        if seconds <= 0 or seconds > MAX_FRAGMENT_SECONDS:
            raise FragmentError("fragment_too_long")
        return seconds, size
    except FragmentError:
        raise
    except (OSError, EOFError, wave.Error, ValueError, TypeError):
        raise FragmentError("invalid_fragment_file") from None
