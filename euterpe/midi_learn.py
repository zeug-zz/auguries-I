"""One-shot OSC commands for owner-performed Live MIDI-learn checks."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time
from typing import Any, Callable

from euterpe.score_osc import ScoreOscError, ScoreSender


DEFAULT_STATE_PATH = Path("tmp/dissolution/state.json")
MESO_FRESH_SECONDS = 3.0
MAX_STATE_BYTES = 64 * 1024


def meso_is_running(
    state_path: str | Path = DEFAULT_STATE_PATH,
    *,
    now: float | None = None,
) -> bool:
    """Return whether a recent, non-stopped meso heartbeat is on disk."""
    try:
        path = Path(state_path)
        stat = path.stat()
        if stat.st_size > MAX_STATE_BYTES:
            return False
        with path.open("rb") as source:
            payload = source.read(MAX_STATE_BYTES + 1)
        state = json.loads(payload.decode("utf-8"))
        if not isinstance(state, dict):
            return False
        heartbeat = state.get("heartbeat_seq")
        status = state.get("status")
        if (
            type(heartbeat) is not int
            or heartbeat < 0
            or not isinstance(status, list)
            or any(type(item) is not str for item in status)
            or "stopped" in status
        ):
            return False
        current_time = time.time() if now is None else now
        age = current_time - stat.st_mtime
        return 0.0 <= age < MESO_FRESH_SECONDS
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError):
        return False


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m euterpe.midi_learn")
    commands = parser.add_subparsers(dest="command", required=True)

    cc = commands.add_parser("cc", help="sweep one mapped control CC")
    cc.add_argument("number", type=int, metavar="n")
    cc.add_argument("--seconds", type=int, default=10)

    note = commands.add_parser("note", help="play one note for a channel check")
    note.add_argument("channel", type=int)
    note.add_argument("--pitch", type=int, default=55)
    return parser


def main(
    argv: list[str] | None = None,
    *,
    sender_factory: Callable[[], Any] = ScoreSender,
    state_path: str | Path = DEFAULT_STATE_PATH,
    now: float | None = None,
) -> int:
    args = _build_parser().parse_args(argv)
    if meso_is_running(state_path, now=now):
        print(
            "MIDI-learn refused: stop meso first; a fresh heartbeat is present.",
            file=sys.stderr,
        )
        return 2

    sender = None
    try:
        sender = sender_factory()
        if args.command == "cc":
            sender.learn(args.number, args.seconds)
        else:
            sender.learn_note(args.channel, args.pitch)
    except ScoreOscError as exc:
        print(f"MIDI-learn failed: {exc.code}", file=sys.stderr)
        return 2
    finally:
        if sender is not None:
            close = getattr(sender, "close", None)
            if callable(close):
                close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
