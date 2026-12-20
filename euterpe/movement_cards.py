"""Render the short conductor card for a score region."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Sequence

from euterpe.regions import REGIONS


MOVEMENT_CARDS_DIR = Path(__file__).resolve().parents[1] / "goals" / "movements"
REGION_IDS = frozenset(region.identifier for region in REGIONS)


def card_text(region: str) -> str:
    """Return a movement header and card, or a no-card header if unavailable."""
    if region not in REGION_IDS:
        return f"--- movement: {region} (no card) ---\n"

    try:
        content = (MOVEMENT_CARDS_DIR / f"{region}.md").read_text(
            encoding="utf-8"
        ).strip()
    except (OSError, UnicodeError):
        content = ""
    if not content:
        return f"--- movement: {region} (no card) ---\n"
    return f"--- movement: {region} ---\n{content}\n"


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    region = args[0] if args else "unknown"
    sys.stdout.write(card_text(region))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
