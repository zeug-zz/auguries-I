"""File-based controls for the long-running dissolution runners.

This module deliberately does not signal or otherwise inspect process IDs.
"""

from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import stat
import sys
import time
from typing import Callable


REPO_ROOT = Path(__file__).resolve().parents[1]
RUNNERS = {
    "meso": Path("tmp/dissolution/state.json"),
    "voice_engine": Path("tmp/dissolution/voice-engine-state.json"),
    "analysis_service": Path("tmp/live-analysis/feature-summary.json"),
}
CONTROL_DIRECTORY = Path("tmp/dissolution/control")


class RunControlError(ValueError):
    """A control path is unsafe or unavailable."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _root_path(repo_root: str | os.PathLike[str]) -> Path:
    try:
        return Path(repo_root).resolve()
    except (OSError, TypeError, ValueError):
        raise RunControlError("invalid_repository_root") from None


def _candidate_path(
    path: str | os.PathLike[str],
    *,
    root: Path,
) -> Path:
    try:
        supplied = Path(path)
        candidate = Path(
            os.path.abspath(supplied if supplied.is_absolute() else root / supplied)
        )
        candidate.relative_to(root / "tmp")
    except (OSError, TypeError, ValueError):
        raise RunControlError("path_outside_tmp") from None
    if candidate == root / "tmp":
        raise RunControlError("invalid_tmp_path")
    return candidate


def _prepare_parent(path: Path, *, root: Path, create: bool) -> None:
    """Validate every component below root without traversing symlinks."""
    try:
        relative = path.relative_to(root)
    except ValueError:
        raise RunControlError("path_outside_repository") from None

    current = root
    parts = relative.parts
    for part in parts[:-1]:
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            if not create:
                raise RunControlError("control_directory_missing") from None
            try:
                current.mkdir(mode=0o700)
                info = current.lstat()
            except FileExistsError:
                info = current.lstat()
            except OSError:
                raise RunControlError("control_directory_unavailable") from None
        except OSError:
            raise RunControlError("control_directory_unavailable") from None
        if stat.S_ISLNK(info.st_mode):
            raise RunControlError("symlinked_control_path")
        if not stat.S_ISDIR(info.st_mode):
            raise RunControlError("invalid_control_directory")


def control_path(
    name: str,
    *,
    repo_root: str | os.PathLike[str] = REPO_ROOT,
    stop_file_path: str | os.PathLike[str] | None = None,
) -> Path:
    """Return the safe stop-file path, creating its parent directories."""
    if name not in RUNNERS:
        raise RunControlError("unknown_runner")
    root = _root_path(repo_root)
    supplied = CONTROL_DIRECTORY / f"{name}.stop" if stop_file_path is None else stop_file_path
    path = _candidate_path(supplied, root=root)
    if path.name != f"{name}.stop":
        raise RunControlError("invalid_stop_file_name")
    _prepare_parent(path, root=root, create=True)
    try:
        info = path.lstat()
    except FileNotFoundError:
        return path
    except OSError:
        raise RunControlError("stop_file_unavailable") from None
    if stat.S_ISLNK(info.st_mode):
        raise RunControlError("symlinked_stop_file")
    if not stat.S_ISREG(info.st_mode):
        raise RunControlError("invalid_stop_file")
    return path


def stop_requested(
    name: str,
    *,
    repo_root: str | os.PathLike[str] = REPO_ROOT,
    stop_file_path: str | os.PathLike[str] | None = None,
) -> bool:
    """Check for a regular stop marker without opening or following it."""
    path = control_path(
        name,
        repo_root=repo_root,
        stop_file_path=stop_file_path,
    )
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    except OSError:
        raise RunControlError("stop_file_unavailable") from None
    if stat.S_ISLNK(info.st_mode):
        raise RunControlError("symlinked_stop_file")
    if not stat.S_ISREG(info.st_mode):
        raise RunControlError("invalid_stop_file")
    return True


def clear_stop_file(
    name: str,
    *,
    repo_root: str | os.PathLike[str] = REPO_ROOT,
    stop_file_path: str | os.PathLike[str] | None = None,
) -> bool:
    """Clear a stale marker at startup and report that it was removed."""
    if not stop_requested(
        name,
        repo_root=repo_root,
        stop_file_path=stop_file_path,
    ):
        return False
    path = control_path(
        name,
        repo_root=repo_root,
        stop_file_path=stop_file_path,
    )
    try:
        path.unlink()
    except OSError:
        raise RunControlError("stop_file_remove_failed") from None
    print(f"cleared stale stop file: {path}", file=sys.stderr)
    return True


def remove_stop_file(
    name: str,
    *,
    repo_root: str | os.PathLike[str] = REPO_ROOT,
    stop_file_path: str | os.PathLike[str] | None = None,
) -> bool:
    """Remove a consumed regular marker without following symlinks."""
    if not stop_requested(
        name,
        repo_root=repo_root,
        stop_file_path=stop_file_path,
    ):
        return False
    path = control_path(
        name,
        repo_root=repo_root,
        stop_file_path=stop_file_path,
    )
    try:
        path.unlink()
    except OSError:
        raise RunControlError("stop_file_remove_failed") from None
    return True


def _safe_status_file(
    relative_path: Path,
    *,
    repo_root: str | os.PathLike[str],
) -> os.stat_result:
    root = _root_path(repo_root)
    path = _candidate_path(relative_path, root=root)
    _prepare_parent(path, root=root, create=False)
    try:
        info = path.lstat()
    except FileNotFoundError:
        raise RunControlError("status_file_missing") from None
    except OSError:
        raise RunControlError("status_file_unavailable") from None
    if stat.S_ISLNK(info.st_mode):
        raise RunControlError("symlinked_status_file")
    if not stat.S_ISREG(info.st_mode):
        raise RunControlError("invalid_status_file")
    return info


def _read_meso_timestamp(
    *,
    repo_root: str | os.PathLike[str],
) -> float:
    root = _root_path(repo_root)
    relative = RUNNERS["meso"]
    _safe_status_file(relative, repo_root=root)
    path = root / relative
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
        try:
            info = os.fstat(descriptor)
            if not stat.S_ISREG(info.st_mode):
                raise RunControlError("invalid_status_file")
            with os.fdopen(descriptor, "r", encoding="utf-8") as source:
                descriptor = -1
                payload = source.read(64 * 1024 + 1)
        finally:
            if descriptor >= 0:
                os.close(descriptor)
    except RunControlError:
        raise
    except OSError:
        raise RunControlError("status_file_unavailable") from None
    if len(payload) > 64 * 1024:
        raise RunControlError("status_file_too_large")
    try:
        updated = json.loads(payload).get("updated_at_unix")
    except (AttributeError, json.JSONDecodeError, TypeError, ValueError):
        raise RunControlError("invalid_status_file") from None
    if type(updated) not in (float, int):
        raise RunControlError("invalid_status_timestamp")
    try:
        timestamp = float(updated)
    except (OverflowError, TypeError, ValueError):
        raise RunControlError("invalid_status_timestamp") from None
    if not math.isfinite(timestamp):
        raise RunControlError("invalid_status_timestamp")
    return timestamp


def _fresh(
    name: str,
    *,
    now: float,
    repo_root: str | os.PathLike[str],
) -> bool:
    if name == "meso":
        updated = _read_meso_timestamp(repo_root=repo_root)
    else:
        info = _safe_status_file(RUNNERS[name], repo_root=repo_root)
        updated = info.st_mtime
    age = now - updated
    return math.isfinite(age) and 0.0 <= age < 3.0


def main(
    argv: list[str] | None = None,
    *,
    repo_root: str | os.PathLike[str] = REPO_ROOT,
    clock: Callable[[], float] = time.time,
) -> int:
    parser = argparse.ArgumentParser(description="Control dissolution runners.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    stop = subparsers.add_parser("stop")
    stop.add_argument("name", choices=tuple(RUNNERS))
    subparsers.add_parser("status")
    args = parser.parse_args(argv)

    if args.command == "stop":
        try:
            path = control_path(args.name, repo_root=repo_root)
            flags = (
                os.O_WRONLY
                | os.O_CREAT
                | os.O_APPEND
                | getattr(os, "O_NOFOLLOW", 0)
            )
            descriptor = os.open(path, flags, 0o600)
            try:
                if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                    raise RunControlError("invalid_stop_file")
                os.utime(descriptor, None)
            finally:
                os.close(descriptor)
        except (OSError, RunControlError) as exc:
            code = getattr(exc, "code", str(exc))
            print(f"runctl: {code}", file=sys.stderr)
            return 2
        print(f"stop requested: {args.name}")
        return 0

    try:
        now = float(clock())
        if not math.isfinite(now):
            raise ValueError
    except (TypeError, ValueError, OverflowError, OSError):
        print("runctl: invalid_clock", file=sys.stderr)
        return 2
    for name in RUNNERS:
        try:
            fresh = _fresh(name, now=now, repo_root=repo_root)
        except RunControlError as exc:
            print(f"runctl: {name}: {exc}", file=sys.stderr)
            fresh = False
        print(f"{name}: {'fresh' if fresh else 'stale'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
