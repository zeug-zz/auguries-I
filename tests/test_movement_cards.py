import json
import contextlib
import io
import re
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from euterpe import movement_cards
from euterpe.macro_tick import FORBIDDEN_ROLES
from euterpe.regions import REGIONS


ROOT = Path(__file__).resolve().parents[1]
CARDS_DIR = ROOT / "goals" / "movements"
ALLOWLIST_PATH = ROOT / "docs" / "dissolution-allowlist.json"
NON_ROLE_SOURCES = {"natural lines", "robotic text", "room/captures"}
CARD_HEADINGS = ("Character", "Cast", "Tendencies", "Entering", "Licence")
ROLE_TOKEN = re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b")


def _allowlist() -> dict[str, object]:
    return json.loads(ALLOWLIST_PATH.read_text(encoding="utf-8"))


def _capability_roles(allowlist: dict[str, object]) -> set[str]:
    roles = set(allowlist["roles"])
    capabilities: set[str] = set()
    for section in ("device_params", "sends", "faders"):
        capabilities.update(item["role"] for item in allowlist[section])
    for section in ("clip_roles", "rhythm_roles"):
        capabilities.update(allowlist[section])
    capabilities.update(allowlist["gestures"]["roles"])
    capabilities.add(allowlist["ring"]["role"])
    return roles & capabilities


def _cast_sections(text: str) -> dict[str, str]:
    cast = text.split("## Cast\n", 1)[1].split("\n## ", 1)[0]
    sections = {}
    for line in cast.splitlines():
        match = re.match(r"- (Lead|Available|Resting): (.*)", line)
        if match:
            sections[match.group(1)] = match.group(2)
    return sections


class MovementCardsTest(unittest.TestCase):
    def test_every_region_has_exactly_one_card(self):
        expected = {region.identifier for region in REGIONS}
        actual = {path.stem for path in CARDS_DIR.glob("*.md")}
        self.assertEqual(actual, expected)
        self.assertEqual(len(list(CARDS_DIR.glob("*.md"))), len(expected))

    def test_cards_have_required_headings_and_known_cast_names(self):
        allowlist_roles = set(_allowlist()["roles"])
        for region in REGIONS:
            with self.subTest(region=region.identifier):
                text = (CARDS_DIR / f"{region.identifier}.md").read_text(
                    encoding="utf-8"
                )
                self.assertLessEqual(len(text.splitlines()), 25)
                headings = {
                    line.removeprefix("## ")
                    for line in text.splitlines()
                    if line.startswith("## ")
                }
                self.assertTrue(set(CARD_HEADINGS) <= headings)

                cast = _cast_sections(text)
                self.assertEqual(set(cast), {"Lead", "Available", "Resting"})
                cast_text = "\n".join(cast.values())
                role_tokens = set(ROLE_TOKEN.findall(cast_text))
                self.assertLessEqual(role_tokens, allowlist_roles)

                named_tokens = set(re.findall(r"`([^`]+)`", cast_text))
                self.assertLessEqual(
                    named_tokens, allowlist_roles | NON_ROLE_SOURCES
                )

    def test_every_conductor_capable_role_leads_or_is_available(self):
        allowlist = _allowlist()
        controllable = _capability_roles(allowlist)
        controllable -= FORBIDDEN_ROLES | {"karen"}
        lead_or_available = set()

        for region in REGIONS:
            text = (CARDS_DIR / f"{region.identifier}.md").read_text(
                encoding="utf-8"
            )
            cast = _cast_sections(text)
            for section in ("Lead", "Available"):
                lead_or_available.update(
                    token
                    for token in re.findall(r"`([^`]+)`", cast[section])
                    if token in allowlist["roles"]
                )

        self.assertEqual(controllable - lead_or_available, set())

    def test_cli_prints_requested_card_and_missing_card_header(self):
        region = "fearful_symmetry"
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "euterpe.movement_cards",
                region,
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        expected_card = (CARDS_DIR / f"{region}.md").read_text(
            encoding="utf-8"
        ).strip()
        self.assertEqual(
            result.stdout,
            f"--- movement: {region} ---\n{expected_card}\n",
        )

        missing_dir = ROOT / "tmp" / "missing-movement-cards-for-test"
        with patch.object(movement_cards, "MOVEMENT_CARDS_DIR", missing_dir):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                exit_code = movement_cards.main(["kleros"])
        self.assertEqual(exit_code, 0)
        self.assertEqual(
            output.getvalue(), "--- movement: kleros (no card) ---\n"
        )


if __name__ == "__main__":
    unittest.main()
