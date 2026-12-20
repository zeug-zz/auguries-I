"""Isolated rehearsal journal and safety-only watchdog.

The watchdog observes the file-backed score; it never uses elapsed time,
region changes, macro silence, or the END coda as a reason to stop the music.
"""

from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import time
from typing import Callable, Mapping

from euterpe.regions import REGIONS
from euterpe.score_osc import (
    CUE_PORT,
    SCORE_PORT,
    ScoreSender,
    encode_alloff,
    encode_cue,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
MODE_PATH = Path("tmp/dissolution/mode.json")
STATE_PATH = Path("tmp/dissolution/state.json")
SUMMARY_PATH = Path("tmp/live-analysis/feature-summary.json")
LEDGER_PATH = Path("tmp/dissolution/ledger.jsonl")
STOP_DIRECTORY = Path("tmp/dissolution/control")

MODE_SCHEMA = "euterpe.macro-mode/1"
STATE_SCHEMA = "euterpe.dissolution-state/1"
FEATURE_SUMMARY_SCHEMA = "euterpe.feature-summary/4"
MODE_MAX_BYTES = 4 * 1024
STATE_MAX_BYTES = 1024 * 1024
SUMMARY_MAX_BYTES = 8 * 1024
LEDGER_TAIL_BYTES = 64 * 1024
SERVICE_STALE_SECONDS = 3.0
RUNAWAY_STOP_SECONDS = 12.0
END_SILENCE_STOP_SECONDS = 30.0
OBSERVATION_PERIOD_SECONDS = 1.0
FREEZE_ACK_TIMEOUT_SECONDS = 0.25
_NAME_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
_REGION_NAMES = frozenset(region.identifier for region in REGIONS)
_REQUIRED_FLAGS = ("frozen", "silenced", "ending", "macro_stale")
_OSC_INT32_MAX = (1 << 31) - 1


class RehearsalWatchError(ValueError):
    """A rehearsal-watch path, mode, or runtime contract error."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _finite_number(value: object) -> bool:
    if type(value) not in (int, float):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, TypeError, ValueError):
        return False


def _json_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _reject_json_constant(_value: str) -> None:
    raise ValueError("non-finite JSON value")


def _root_path(repo_root: str | os.PathLike[str]) -> Path:
    try:
        return Path(repo_root).resolve()
    except (OSError, TypeError, ValueError):
        raise RehearsalWatchError("invalid_repository_root") from None


def _resolve_tmp_path(
    path: str | os.PathLike[str],
    *,
    repo_root: str | os.PathLike[str],
) -> Path:
    """Resolve a path lexically below the project tmp tree, rejecting symlinks."""
    root = _root_path(repo_root)
    tmp_root = root / "tmp"
    try:
        supplied = Path(path)
        candidate = Path(
            os.path.abspath(supplied if supplied.is_absolute() else root / supplied)
        )
        candidate.relative_to(tmp_root)
        if candidate == tmp_root:
            raise ValueError
        relative = candidate.relative_to(root)
        current = root
        for index, part in enumerate(relative.parts):
            current = current / part
            try:
                info = current.lstat()
            except FileNotFoundError:
                continue
            if stat.S_ISLNK(info.st_mode):
                raise ValueError
            if index < len(relative.parts) - 1 and not stat.S_ISDIR(info.st_mode):
                raise ValueError
        candidate.resolve(strict=False).relative_to(tmp_root.resolve(strict=False))
    except (OSError, TypeError, ValueError):
        raise RehearsalWatchError("path_outside_or_through_tmp") from None
    return candidate


def _ensure_parent(
    path: Path,
    *,
    repo_root: str | os.PathLike[str],
) -> None:
    target = _resolve_tmp_path(path, repo_root=repo_root)
    root = _root_path(repo_root)
    try:
        relative = target.parent.relative_to(root)
    except ValueError:
        raise RehearsalWatchError("path_outside_repository") from None
    current = root
    for part in relative.parts:
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            try:
                current.mkdir(mode=0o700)
                info = current.lstat()
            except FileExistsError:
                info = current.lstat()
            except OSError:
                raise RehearsalWatchError("runtime_directory_unavailable") from None
        except OSError:
            raise RehearsalWatchError("runtime_directory_unavailable") from None
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            raise RehearsalWatchError("invalid_runtime_directory")
    _resolve_tmp_path(target, repo_root=repo_root)


def _read_json(
    path: Path,
    *,
    repo_root: str | os.PathLike[str],
    limit: int,
) -> dict[str, object]:
    target = _resolve_tmp_path(path, repo_root=repo_root)
    flags = (
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
    )
    descriptor = -1
    try:
        descriptor = os.open(target, flags)
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode):
            raise RehearsalWatchError("invalid_runtime_file")
        with os.fdopen(descriptor, "rb") as source:
            descriptor = -1
            raw = source.read(limit + 1)
    except RehearsalWatchError:
        raise
    except FileNotFoundError:
        raise RehearsalWatchError("runtime_file_missing") from None
    except OSError:
        raise RehearsalWatchError("runtime_file_unavailable") from None
    finally:
        if descriptor >= 0:
            os.close(descriptor)
    if len(raw) > limit:
        raise RehearsalWatchError("runtime_file_too_large")
    try:
        value = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_json_object,
            parse_constant=_reject_json_constant,
        )
    except (UnicodeDecodeError, TypeError, ValueError):
        raise RehearsalWatchError("invalid_runtime_json") from None
    if not isinstance(value, dict):
        raise RehearsalWatchError("invalid_runtime_document")
    return value


def _atomic_write_json(
    path: Path,
    payload: Mapping[str, object],
    *,
    repo_root: str | os.PathLike[str],
) -> None:
    target = _resolve_tmp_path(path, repo_root=repo_root)
    try:
        encoded = json.dumps(
            payload, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError):
        raise RehearsalWatchError("invalid_json_output") from None
    _ensure_parent(target, repo_root=repo_root)
    temporary: Path | None = None
    try:
        descriptor, name = tempfile.mkstemp(
            prefix=f".{target.name}.", suffix=".tmp", dir=target.parent
        )
        temporary = Path(name)
        with os.fdopen(descriptor, "wb") as output:
            if output.write(encoded) != len(encoded):
                raise OSError("short JSON write")
            output.flush()
            os.fsync(output.fileno())
        _resolve_tmp_path(target, repo_root=repo_root)
        os.replace(temporary, target)
        temporary = None
    except RehearsalWatchError:
        raise
    except OSError:
        raise RehearsalWatchError("runtime_json_write_failed") from None
    finally:
        if temporary is not None:
            try:
                temporary.unlink()
            except OSError:
                pass


def _write_exclusive_json(
    path: Path,
    payload: Mapping[str, object],
    *,
    repo_root: str | os.PathLike[str],
) -> None:
    target = _resolve_tmp_path(path, repo_root=repo_root)
    _ensure_parent(target, repo_root=repo_root)
    try:
        encoded = json.dumps(
            payload, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        descriptor = os.open(
            target,
            os.O_WRONLY
            | os.O_CREAT
            | os.O_EXCL
            | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
        with os.fdopen(descriptor, "wb") as output:
            if output.write(encoded) != len(encoded):
                raise OSError("short JSON write")
            output.flush()
            os.fsync(output.fileno())
    except FileExistsError:
        raise RehearsalWatchError("run_already_exists") from None
    except RehearsalWatchError:
        raise
    except OSError:
        raise RehearsalWatchError("run_file_create_failed") from None


def _append_json_line(
    path: Path,
    payload: Mapping[str, object],
    *,
    repo_root: str | os.PathLike[str],
) -> None:
    target = _resolve_tmp_path(path, repo_root=repo_root)
    _ensure_parent(target, repo_root=repo_root)
    try:
        encoded = (
            json.dumps(
                payload, sort_keys=True, separators=(",", ":"), allow_nan=False
            )
            + "\n"
        ).encode("utf-8")
        descriptor = os.open(
            target,
            os.O_WRONLY
            | os.O_CREAT
            | os.O_APPEND
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_NONBLOCK", 0),
            0o600,
        )
        try:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                raise RehearsalWatchError("invalid_observations_file")
            remaining = memoryview(encoded)
            while remaining:
                written = os.write(descriptor, remaining)
                if written <= 0:
                    raise OSError("short observations write")
                remaining = remaining[written:]
        finally:
            os.close(descriptor)
    except RehearsalWatchError:
        raise
    except (OSError, TypeError, ValueError):
        raise RehearsalWatchError("observations_write_failed") from None


def _validate_name(name: str) -> str:
    if (
        type(name) is not str
        or len(name) > 64
        or not _NAME_PATTERN.fullmatch(name)
    ):
        raise RehearsalWatchError("invalid_run_name")
    return name


def _mode_signature(
    path: Path,
    *,
    repo_root: str | os.PathLike[str],
) -> tuple[str, str, bool, bool, bool]:
    mode = _read_json(path, repo_root=repo_root, limit=MODE_MAX_BYTES)
    signature = (
        mode.get("mode"),
        mode.get("set_name"),
        mode.get("isolated"),
        mode.get("scratch_authorized"),
        mode.get("kill_latched"),
    )
    if (
        mode.get("schema") != MODE_SCHEMA
        or type(signature[0]) is not str
        or type(signature[1]) is not str
        or not signature[1]
        or type(signature[2]) is not bool
        or type(signature[3]) is not bool
        or type(signature[4]) is not bool
    ):
        raise RehearsalWatchError("invalid_mode_file")
    if signature[0] != "rehearsal":
        raise RehearsalWatchError("mode_not_rehearsal")
    if signature[2] is not True:
        raise RehearsalWatchError("mode_not_isolated")
    if signature[3] is not True:
        raise RehearsalWatchError("scratch_not_authorized")
    if signature[4] is not False:
        raise RehearsalWatchError("kill_latched")
    return signature  # type: ignore[return-value]


def _valid_state_document(state: Mapping[str, object]) -> bool:
    flags = state.get("flags")
    runaway = state.get("runaway")
    macro_seq = state.get("last_macro_seq")
    return (
        state.get("schema") == STATE_SCHEMA
        and _finite_number(state.get("updated_at_unix"))
        and type(state.get("region")) is str
        and state.get("region") in _REGION_NAMES
        and _finite_number(state.get("index"))
        and 0.0 <= float(state["index"]) <= 1.0
        and isinstance(flags, Mapping)
        and all(type(flags.get(name)) is bool for name in _REQUIRED_FLAGS)
        and isinstance(runaway, Mapping)
        and type(runaway.get("alert")) is bool
        and (
            macro_seq is None
            or (
                type(macro_seq) is int
                and 0 <= macro_seq <= _OSC_INT32_MAX
            )
        )
    )


def _valid_summary_document(summary: Mapping[str, object]) -> bool:
    output = summary.get("output")
    room = summary.get("room")
    return (
        summary.get("schema") == FEATURE_SUMMARY_SCHEMA
        and _finite_number(summary.get("observed_at_unix"))
        and isinstance(output, Mapping)
        and type(output.get("fresh")) is bool
        and isinstance(room, Mapping)
        and type(room.get("fresh")) is bool
    )


def _timestamp_fresh(
    timestamp: object,
    *,
    now_unix: float,
) -> bool:
    if not _finite_number(timestamp):
        return False
    age = now_unix - float(timestamp)
    return math.isfinite(age) and 0.0 <= age <= SERVICE_STALE_SECONDS


def _sampler_counters(state: Mapping[str, object] | None) -> dict[str, dict[str, int]]:
    sampler = state.get("sampler") if state is not None else None
    counters = sampler.get("counters") if isinstance(sampler, Mapping) else None
    result: dict[str, dict[str, int]] = {}
    if not isinstance(counters, Mapping):
        return result
    for category in ("triggered", "suppressed"):
        values = counters.get(category)
        if isinstance(values, Mapping):
            result[category] = {
                str(channel): value
                for channel, value in values.items()
                if type(value) is int and type(channel) in (int, str)
            }
    return result


def _runtime_snapshot(
    *,
    repo_root: str | os.PathLike[str],
    now_unix: float,
    now_monotonic: float,
) -> dict[str, object]:
    state: dict[str, object] | None = None
    summary: dict[str, object] | None = None
    state_fresh = False
    summary_fresh = False
    state_error: str | None = None
    summary_error: str | None = None
    try:
        state = _read_json(STATE_PATH, repo_root=repo_root, limit=STATE_MAX_BYTES)
        if not _valid_state_document(state):
            state_error = "invalid_state"
        else:
            state_fresh = _timestamp_fresh(
                state.get("updated_at_unix"), now_unix=now_unix
            )
    except RehearsalWatchError as exc:
        state_error = exc.code
    try:
        summary = _read_json(
            SUMMARY_PATH, repo_root=repo_root, limit=SUMMARY_MAX_BYTES
        )
        if not _valid_summary_document(summary):
            summary_error = "invalid_feature_summary"
        else:
            summary_fresh = _timestamp_fresh(
                summary.get("observed_at_unix"), now_unix=now_unix
            )
    except RehearsalWatchError as exc:
        summary_error = exc.code

    flags_value = state.get("flags") if state is not None else None
    flags = (
        {name: flags_value[name] for name in _REQUIRED_FLAGS}
        if isinstance(flags_value, Mapping)
        and all(type(flags_value.get(name)) is bool for name in _REQUIRED_FLAGS)
        else {}
    )
    runaway_value = state.get("runaway") if state is not None else None
    runaway = (
        runaway_value.get("alert") is True
        if isinstance(runaway_value, Mapping)
        else False
    )
    summary_output = summary.get("output") if summary is not None else None
    summary_room = summary.get("room") if summary is not None else None
    output_fresh = (
        summary_fresh
        and isinstance(summary_output, Mapping)
        and summary_output.get("fresh") is True
    )
    room_fresh = (
        summary_fresh
        and isinstance(summary_room, Mapping)
        and summary_room.get("fresh") is True
    )
    macro_tick = state.get("last_macro_tick_monotonic") if state is not None else None
    seconds_since_macro = None
    if _finite_number(macro_tick):
        age = now_monotonic - float(macro_tick)
        if math.isfinite(age) and age >= 0.0:
            seconds_since_macro = round(age, 3)

    failure = None
    if state_error is not None or not state_fresh:
        failure = "state_stale"
    elif summary_error is not None or not summary_fresh:
        failure = "feature_summary_stale"
    return {
        "state": state,
        "summary": summary,
        "state_fresh": state_fresh,
        "summary_fresh": summary_fresh,
        "room_fresh": room_fresh,
        "output_fresh": output_fresh,
        "flags": flags,
        "runaway": runaway,
        "service_failure": failure,
        "state_error": state_error,
        "summary_error": summary_error,
        "seconds_since_last_macro_tick": seconds_since_macro,
        "sampler_counters": _sampler_counters(state),
    }


def _last_augury(
    *,
    repo_root: str | os.PathLike[str],
) -> dict[str, object] | None:
    path = _resolve_tmp_path(LEDGER_PATH, repo_root=repo_root)
    flags = (
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
    )
    descriptor = -1
    try:
        descriptor = os.open(path, flags)
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode):
            return None
        start = max(0, info.st_size - LEDGER_TAIL_BYTES)
        os.lseek(descriptor, start, os.SEEK_SET)
        with os.fdopen(descriptor, "rb") as source:
            descriptor = -1
            raw = source.read(LEDGER_TAIL_BYTES)
    except (OSError, RehearsalWatchError):
        return None
    finally:
        if descriptor >= 0:
            os.close(descriptor)
    lines = raw.splitlines()
    if start > 0 and lines:
        lines = lines[1:]
    for line in reversed(lines):
        try:
            record = json.loads(
                line.decode("utf-8"),
                object_pairs_hook=_json_object,
                parse_constant=_reject_json_constant,
            )
        except (UnicodeDecodeError, TypeError, ValueError):
            continue
        if not isinstance(record, dict) or record.get("kind") != "augury":
            continue
        return {
            key: record[key]
            for key in (
                "t",
                "tick",
                "outcome",
                "rupture",
                "value",
                "seed_only",
                "execution",
            )
            if key in record
            and (
                record[key] is None
                or type(record[key]) in (str, int, bool)
                or (
                    type(record[key]) is float
                    and math.isfinite(record[key])
                )
            )
        }
    return None


def _run_paths(
    name: str,
    *,
    repo_root: str | os.PathLike[str],
) -> dict[str, Path]:
    _validate_name(name)
    base = Path("tmp/dissolution")
    prefix = f"rehearsal-{name}"
    paths = {
        "run": base / f"{prefix}-run.json",
        "observations": base / f"{prefix}-observations.jsonl",
        "summary": base / f"{prefix}-summary.json",
        "stop": STOP_DIRECTORY / f"rehearsal-{name}.stop",
    }
    return {
        key: _resolve_tmp_path(path, repo_root=repo_root)
        for key, path in paths.items()
    }


def _flags_are_stopped(flags: Mapping[str, object]) -> bool:
    return any(flags.get(name) is True for name in ("frozen", "silenced", "ending"))


class RehearsalWatch:
    """One isolated run; ``observe`` appends a frame and returns a stop reason."""

    def __init__(
        self,
        name: str,
        *,
        repo_root: str | os.PathLike[str] = REPO_ROOT,
        clock: Callable[[], float] = time.monotonic,
        unix_clock: Callable[[], float] = time.time,
        sleeper: Callable[[float], None] = time.sleep,
        sender_factory: Callable[..., ScoreSender] = ScoreSender,
    ):
        self.name = _validate_name(name)
        self.repo_root = _root_path(repo_root)
        self.clock = clock
        self.unix_clock = unix_clock
        self.sleeper = sleeper
        self.sender_factory = sender_factory
        self.paths = _run_paths(self.name, repo_root=self.repo_root)
        self.started_at_monotonic: float | None = None
        self.started_at_unix: float | None = None
        self.mode_signature: tuple[str, str, bool, bool, bool] | None = None
        self.latest_state: dict[str, object] | None = None
        self.regions: list[str] = []
        self.frames = 0
        self.fresh_frames = 0
        self.runaway_frames = 0
        self.runaway_since: float | None = None
        self.end_silence_since: float | None = None
        self.closed = False

    def start(self) -> None:
        """Validate rehearsal safety and reserve this name exclusively."""
        if self.started_at_monotonic is not None:
            raise RehearsalWatchError("run_already_started")
        self.mode_signature = _mode_signature(
            MODE_PATH, repo_root=self.repo_root
        )
        for key in ("run", "observations", "summary", "stop"):
            path = self.paths[key]
            try:
                info = path.lstat()
            except FileNotFoundError:
                continue
            except OSError:
                raise RehearsalWatchError("run_path_unavailable") from None
            if stat.S_ISLNK(info.st_mode):
                raise RehearsalWatchError("symlinked_run_path")
            raise RehearsalWatchError("run_already_exists")
        now = float(self.clock())
        now_unix = float(self.unix_clock())
        if not math.isfinite(now) or not math.isfinite(now_unix):
            raise RehearsalWatchError("invalid_clock")
        self.started_at_monotonic = now
        self.started_at_unix = now_unix
        _write_exclusive_json(
            self.paths["run"],
            {
                "schema": "euterpe.rehearsal-watch-run/1",
                "name": self.name,
                "status": "running",
                "started_at_unix": now_unix,
                "started_at_monotonic": now,
            },
            repo_root=self.repo_root,
        )

    def _observation(
        self,
        snapshot: Mapping[str, object],
        *,
        now_monotonic: float,
        now_unix: float,
    ) -> dict[str, object]:
        state = snapshot.get("state")
        state_doc = state if isinstance(state, Mapping) else {}
        flags = snapshot.get("flags")
        flags_doc = flags if isinstance(flags, Mapping) else {}
        started = (
            now_monotonic
            if self.started_at_monotonic is None
            else self.started_at_monotonic
        )
        age = max(0.0, now_monotonic - started)
        layer_flags = state_doc.get("layer_flags")
        choir_enabled = (
            layer_flags.get("choir")
            if isinstance(layer_flags, Mapping)
            and type(layer_flags.get("choir")) is bool
            else None
        )
        speak = state_doc.get("last_speak")
        speak_record = None
        if isinstance(speak, Mapping):
            speak_record = {
                "seq": (
                    speak.get("seq")
                    if type(speak.get("seq")) is int
                    else None
                ),
                "t_unix": (
                    float(speak["t_unix"])
                    if _finite_number(speak.get("t_unix"))
                    else None
                ),
            }
        return {
            "elapsed": round(age, 3),
            "observed_at_unix": now_unix,
            "region": state_doc.get("region"),
            "index": state_doc.get("index"),
            "flags": dict(flags_doc),
            "runaway": snapshot.get("runaway") is True,
            "room_fresh": snapshot.get("room_fresh") is True,
            "output_fresh": snapshot.get("output_fresh") is True,
            "state_fresh": snapshot.get("state_fresh") is True,
            "summary_fresh": snapshot.get("summary_fresh") is True,
            "sampler_counters": snapshot.get("sampler_counters", {}),
            "macro_seq": state_doc.get("last_macro_seq"),
            "seconds_since_last_macro_tick": snapshot.get(
                "seconds_since_last_macro_tick"
            ),
            "capture_active": state_doc.get("capture_active") is True,
            "last_speak": speak_record,
            "choir_layer_enabled": choir_enabled,
        }

    def _stop_marker_requested(self) -> bool:
        path = _resolve_tmp_path(self.paths["stop"], repo_root=self.repo_root)
        try:
            info = path.lstat()
        except FileNotFoundError:
            return False
        except OSError:
            return True
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
            return True
        try:
            path.unlink()
        except OSError:
            pass
        return True

    def observe(self) -> str | None:
        """Append one frame and return a safety/quiet-end reason, if any."""
        if self.started_at_monotonic is None or self.closed:
            raise RehearsalWatchError("run_not_active")
        now_monotonic = float(self.clock())
        now_unix = float(self.unix_clock())
        if not math.isfinite(now_monotonic) or not math.isfinite(now_unix):
            raise RehearsalWatchError("invalid_clock")
        snapshot = _runtime_snapshot(
            repo_root=self.repo_root,
            now_unix=now_unix,
            now_monotonic=now_monotonic,
        )
        state = snapshot.get("state")
        self.latest_state = state if isinstance(state, dict) else None
        observation = self._observation(
            snapshot,
            now_monotonic=now_monotonic,
            now_unix=now_unix,
        )
        _append_json_line(
            self.paths["observations"],
            observation,
            repo_root=self.repo_root,
        )
        self.frames += 1
        region = observation.get("region")
        if type(region) is str and (
            not self.regions or self.regions[-1] != region
        ):
            self.regions.append(region)
        if (
            snapshot.get("state_fresh") is True
            and snapshot.get("summary_fresh") is True
        ):
            self.fresh_frames += 1
        if snapshot.get("runaway") is True:
            self.runaway_frames += 1
            if self.runaway_since is None:
                self.runaway_since = now_monotonic
        else:
            self.runaway_since = None
        flags = snapshot.get("flags")
        flags_doc = flags if isinstance(flags, Mapping) else {}
        if flags_doc.get("ending") is True and flags_doc.get("silenced") is True:
            if self.end_silence_since is None:
                self.end_silence_since = now_monotonic
        else:
            self.end_silence_since = None

        if self._stop_marker_requested():
            return "operator_stop"
        try:
            current_mode = _mode_signature(
                MODE_PATH, repo_root=self.repo_root
            )
        except RehearsalWatchError:
            return "mode_safety_change"
        if current_mode != self.mode_signature:
            return "mode_safety_change"
        failure = snapshot.get("service_failure")
        if isinstance(failure, str):
            return failure
        if (
            self.end_silence_since is not None
            and now_monotonic - self.end_silence_since
            >= END_SILENCE_STOP_SECONDS
        ):
            return "operator_silence_after_end"
        return None

    def _freeze_sequence(self) -> int:
        cue = self.latest_state.get("cue") if self.latest_state is not None else None
        sequence = cue.get("seq") if isinstance(cue, Mapping) else None
        if type(sequence) is int and 0 <= sequence < _OSC_INT32_MAX:
            return sequence + 1
        return 1

    def _freeze_acknowledged(self) -> bool:
        deadline = float(self.clock()) + FREEZE_ACK_TIMEOUT_SECONDS
        for _poll in range(6):
            try:
                state = _read_json(
                    STATE_PATH, repo_root=self.repo_root, limit=STATE_MAX_BYTES
                )
            except RehearsalWatchError:
                state = None
            flags = state.get("flags") if isinstance(state, Mapping) else None
            if isinstance(flags, Mapping) and flags.get("frozen") is True:
                self.latest_state = (
                    state if isinstance(state, dict) else self.latest_state
                )
                return True
            remaining = deadline - float(self.clock())
            if remaining <= 0.0:
                return False
            self.sleeper(min(0.05, remaining))
        return False

    def _send_freeze_or_alloff(self) -> str:
        flags = (
            self.latest_state.get("flags")
            if isinstance(self.latest_state, Mapping)
            else None
        )
        flags_doc = flags if isinstance(flags, Mapping) else {}
        if _flags_are_stopped(flags_doc):
            return "already_stopped"
        cue_sender = self.sender_factory(port=CUE_PORT)
        alloff_sender = None
        try:
            packet = encode_cue("freeze", self._freeze_sequence())
            for _attempt in range(2):
                cue_sender.send(packet)
                if self._freeze_acknowledged():
                    return "freeze"
            alloff_sender = self.sender_factory(port=SCORE_PORT)
            alloff_sender.send(encode_alloff())
            return "alloff_fallback"
        finally:
            close = getattr(cue_sender, "close", None)
            if callable(close):
                close()
            if alloff_sender is not None:
                close = getattr(alloff_sender, "close", None)
                if callable(close):
                    close()

    def finish(self, stop_reason: str) -> dict[str, object]:
        """Write the final summary; quiet END/SILENCE completion sends nothing."""
        if self.started_at_monotonic is None or self.started_at_unix is None:
            raise RehearsalWatchError("run_not_started")
        if self.closed:
            raise RehearsalWatchError("run_already_finished")
        now_monotonic = float(self.clock())
        now_unix = float(self.unix_clock())
        quiet_end = stop_reason == "operator_silence_after_end"
        stop_action = (
            "quiet"
            if quiet_end
            else self._send_freeze_or_alloff()
            if stop_reason == "operator_stop"
            else "none"
        )
        elapsed = max(0.0, now_monotonic - self.started_at_monotonic)
        summary: dict[str, object] = {
            "schema": "euterpe.rehearsal-watch-summary/1",
            "name": self.name,
            "started_at_unix": self.started_at_unix,
            "ended_at_unix": now_unix,
            "elapsed": round(elapsed, 3),
            "regions": list(self.regions),
            "frames": self.frames,
            "fresh_frames": self.fresh_frames,
            "runaway_frames": self.runaway_frames,
            "stop_reason": stop_reason,
            "stop_action": stop_action,
        }
        _atomic_write_json(
            self.paths["summary"], summary, repo_root=self.repo_root
        )
        run_document = _read_json(
            self.paths["run"], repo_root=self.repo_root, limit=MODE_MAX_BYTES
        )
        run_document.update(
            {
                "status": "finished",
                "ended_at_unix": now_unix,
                "elapsed": round(elapsed, 3),
                "stop_reason": stop_reason,
                "observation_count": self.frames,
            }
        )
        _atomic_write_json(
            self.paths["run"], run_document, repo_root=self.repo_root
        )
        self.closed = True
        return summary


def _status_payload(
    name: str,
    *,
    repo_root: str | os.PathLike[str],
    clock: Callable[[], float],
    unix_clock: Callable[[], float],
) -> dict[str, object]:
    paths = _run_paths(name, repo_root=repo_root)
    run = _read_json(paths["run"], repo_root=repo_root, limit=MODE_MAX_BYTES)
    now_monotonic = float(clock())
    now_unix = float(unix_clock())
    if not math.isfinite(now_monotonic) or not math.isfinite(now_unix):
        raise RehearsalWatchError("invalid_clock")
    snapshot = _runtime_snapshot(
        repo_root=repo_root,
        now_unix=now_unix,
        now_monotonic=now_monotonic,
    )
    state = snapshot.get("state")
    state_doc = state if isinstance(state, Mapping) else {}
    started_monotonic = run.get("started_at_monotonic")
    if run.get("status") == "finished" and _finite_number(run.get("elapsed")):
        elapsed = float(run["elapsed"])
    elif _finite_number(started_monotonic):
        elapsed = max(0.0, now_monotonic - float(started_monotonic))
    else:
        elapsed = 0.0
    runaway_alerts = 0
    last_runaway_alert_at = None
    try:
        with paths["observations"].open(encoding="utf-8") as observations:
            for line in observations:
                try:
                    frame = json.loads(line)
                except (TypeError, ValueError):
                    continue
                if isinstance(frame, Mapping) and frame.get("runaway") is True:
                    runaway_alerts += 1
                    timestamp = frame.get("observed_at_unix")
                    if _finite_number(timestamp):
                        last_runaway_alert_at = float(timestamp)
    except OSError:
        pass
    return {
        "name": name,
        "status": run.get("status"),
        "elapsed": round(elapsed, 3),
        "region": state_doc.get("region"),
        "index": state_doc.get("index"),
        "flags": snapshot.get("flags", {}),
        "last_macro_seq": state_doc.get("last_macro_seq"),
        "seconds_since_last_macro_tick": snapshot.get(
            "seconds_since_last_macro_tick"
        ),
        "runaway": snapshot.get("runaway") is True,
        "runaway_alerts": runaway_alerts,
        "last_runaway_alert_at_unix": last_runaway_alert_at,
        "room_fresh": snapshot.get("room_fresh") is True,
        "tap_fresh": snapshot.get("output_fresh") is True,
        "state_fresh": snapshot.get("state_fresh") is True,
        "summary_fresh": snapshot.get("summary_fresh") is True,
        "sampler_counters": snapshot.get("sampler_counters", {}),
        "last_augury": _last_augury(repo_root=repo_root),
    }


def _request_stop(
    name: str,
    *,
    repo_root: str | os.PathLike[str],
) -> None:
    paths = _run_paths(name, repo_root=repo_root)
    run = _read_json(paths["run"], repo_root=repo_root, limit=MODE_MAX_BYTES)
    if run.get("status") != "running":
        raise RehearsalWatchError("run_not_active")
    marker = _resolve_tmp_path(paths["stop"], repo_root=repo_root)
    _ensure_parent(marker, repo_root=repo_root)
    try:
        descriptor = os.open(
            marker,
            os.O_WRONLY
            | os.O_CREAT
            | os.O_EXCL
            | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
        try:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                raise RehearsalWatchError("invalid_stop_marker")
            os.write(descriptor, b"stop\n")
        finally:
            os.close(descriptor)
    except FileExistsError:
        info = marker.lstat()
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
            raise RehearsalWatchError("invalid_stop_marker") from None
    except RehearsalWatchError:
        raise
    except OSError:
        raise RehearsalWatchError("stop_marker_write_failed") from None


def main(
    argv: list[str] | None = None,
    *,
    repo_root: str | os.PathLike[str] = REPO_ROOT,
    clock: Callable[[], float] = time.monotonic,
    unix_clock: Callable[[], float] = time.time,
    sleeper: Callable[[float], None] = time.sleep,
    sender_factory: Callable[..., ScoreSender] = ScoreSender,
) -> int:
    parser = argparse.ArgumentParser(description="Journal an isolated rehearsal.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command in ("start", "status", "stop"):
        subparser = subparsers.add_parser(command)
        subparser.add_argument("--name", required=True)
    args = parser.parse_args(argv)
    try:
        name = _validate_name(args.name)
        if args.command == "status":
            payload = _status_payload(
                name,
                repo_root=repo_root,
                clock=clock,
                unix_clock=unix_clock,
            )
            print(
                json.dumps(
                    payload,
                    sort_keys=True,
                    separators=(",", ":"),
                    allow_nan=False,
                )
            )
            return 0
        if args.command == "stop":
            _request_stop(name, repo_root=repo_root)
            print(f"stop requested: {name}")
            return 0

        watch = RehearsalWatch(
            name,
            repo_root=repo_root,
            clock=clock,
            unix_clock=unix_clock,
            sleeper=sleeper,
            sender_factory=sender_factory,
        )
        watch.start()
        print(f"rehearsal watch started: {name}", flush=True)
        next_observation = float(clock())
        while True:
            reason = watch.observe()
            if reason is not None:
                summary = watch.finish(reason)
                print(
                    f"rehearsal watch finished: {name} ({summary['stop_reason']})",
                    flush=True,
                )
                return 0
            next_observation += OBSERVATION_PERIOD_SECONDS
            delay = next_observation - float(clock())
            if delay > 0.0:
                sleeper(delay)
            else:
                next_observation = float(clock())
    except KeyboardInterrupt:
        try:
            if (
                "watch" in locals()
                and watch.started_at_monotonic is not None
                and not watch.closed
            ):
                watch.finish("operator_stop")
                return 0
        except RehearsalWatchError as exc:
            print(f"rehearsal_watch: {exc.code}", file=sys.stderr)
            return 2
        return 130
    except RehearsalWatchError as exc:
        print(f"rehearsal_watch: {exc.code}", file=sys.stderr)
        return 2
    except OSError:
        print("rehearsal_watch: runtime_io_failed", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
