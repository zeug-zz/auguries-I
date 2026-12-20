"""Deterministic score lots and append-only performance ledger."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path


_REPO_ROOT = Path(__file__).resolve().parents[1]
_KINDS = frozenset({
    "lot", "considered", "index", "region", "action", "augury",
    "rejected", "tempo", "capture", "status",
})
AUGURY_RATES = {
    "kleros": 0.15,
    "mnemosyne": 0.2,
    "auguries": 0.3,
    "fearful_symmetry": 0.3,
    "a_grain_of_sand": 0.0,
}
AUGURY_MIN_GAP_SECONDS = 120.0
RUPTURES = (
    "silence", "reveal_line", "reverse_index", "lone_fragment", "register_leap",
)


class ChanceLedgerError(ValueError):
    """Invalid chance-ledger input, identified by a stable error code."""


def quantise_frame(frame: Mapping[str, float] | None) -> str | None:
    if frame is None or not frame:
        return None
    if not isinstance(frame, Mapping):
        raise ChanceLedgerError("invalid_frame")
    pairs = []
    for key in sorted(frame):
        value = frame[key]
        if not isinstance(key, str) or isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ChanceLedgerError("invalid_frame")
        try:
            number = float(value)
        except (OverflowError, TypeError, ValueError):
            raise ChanceLedgerError("invalid_frame") from None
        if not math.isfinite(number):
            raise ChanceLedgerError("invalid_frame")
        pairs.append(f"{key}={number:.3f}")
    return ";".join(pairs)


@dataclass(frozen=True)
class Lot:
    value: float
    seed_only: bool
    frame_key: str | None
    tick: int


def _cast_lot_key(
    seed: str, key: str, frame: Mapping[str, float] | None, tick: int
) -> Lot:
    frame_key = quantise_frame(frame)
    digest = hashlib.sha256(
        f"{seed}|{key}|{frame_key or ''}".encode("utf-8")
    ).digest()
    return Lot(int.from_bytes(digest[:8], "big") / 2**64, frame_key is None, frame_key, tick)


def cast_lot(seed: str, tick: int, frame: Mapping[str, float] | None) -> Lot:
    return _cast_lot_key(seed, str(tick), frame, tick)


@dataclass(frozen=True)
class AuguryDecision:
    outcome: str
    rupture: str | None
    lot: Lot


def cast_augury(
    seed: str,
    tick: int,
    frame: Mapping[str, float] | None,
    region: str,
    now: float,
    last_augury_at: float | None,
) -> AuguryDecision:
    if region not in AUGURY_RATES:
        raise ChanceLedgerError("unknown_region")
    lot = _cast_lot_key(seed, f"augury:{tick}", frame, tick)
    if lot.value >= AUGURY_RATES[region]:
        return AuguryDecision("none", None, lot)
    if last_augury_at is not None and now - last_augury_at < AUGURY_MIN_GAP_SECONDS:
        return AuguryDecision("suppressed", None, lot)
    rupture_lot = _cast_lot_key(seed, f"rupture:{tick}", frame, tick)
    return AuguryDecision(
        "augury", RUPTURES[int(rupture_lot.value * len(RUPTURES))], lot
    )


def _resolve_path(path: str | Path) -> Path:
    try:
        supplied = Path(path)
        candidate = (supplied if supplied.is_absolute() else _REPO_ROOT / supplied).resolve()
        candidate.relative_to((_REPO_ROOT / "tmp").resolve())
        if candidate == (_REPO_ROOT / "tmp").resolve():
            raise ValueError
    except (OSError, TypeError, ValueError):
        raise ChanceLedgerError("ledger_path_outside_tmp") from None
    return candidate


class ChanceLedger:
    def __init__(self, path: str | Path):
        self.path = _resolve_path(path)
        self.last_error: str | None = None

    def append(self, kind: str, record: Mapping) -> bool:
        if kind not in _KINDS:
            self.last_error = "unknown_kind"
            return False
        try:
            payload = {"t": record["t"], "kind": kind, **record}
            line = json.dumps(payload, sort_keys=True, allow_nan=False)
            with self.path.open("a", encoding="utf-8") as output:
                output.write(line + "\n")
                output.flush()
        except (OSError, ValueError, TypeError, KeyError) as exc:
            self.last_error = str(exc)[:120] or "ledger_write_failed"
            return False
        self.last_error = None
        return True

    def record_lot(self, lot: Lot, frame: Mapping[str, float] | None, now: float) -> bool:
        return self.append("lot", {
            "t": now, "tick": lot.tick, "frame": frame,
            "frame_key": lot.frame_key, "value": lot.value,
            "seed_only": lot.seed_only,
        })


def replay_lots(lines: Iterable[str], seed: str) -> list[tuple[int, bool]]:
    results = []
    for line in lines:
        record = json.loads(line)
        if record.get("kind") != "lot" or not all(
            key in record for key in ("tick", "frame", "value")
        ):
            continue
        lot = cast_lot(seed, record["tick"], record["frame"])
        results.append((record["tick"], lot.value == record["value"]))
    return results
