import importlib.util
import re
import unittest
from pathlib import Path

from euterpe import score_osc


ROOT = Path(__file__).resolve().parents[1]
DOC = (ROOT / "docs/dissolution-engine.md").read_text()


def table_rows(header):
    lines = DOC.splitlines()
    start = next(i for i, line in enumerate(lines) if line == header)
    rows = []
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        rows.append([cell.strip() for cell in line.strip("|").split("|")])
    return rows


class DissolutionMapDocTests(unittest.TestCase):
    def test_note_channel_map_matches_score(self):
        rows = table_rows("| Ch | Role | Suggested Live target |")
        self.assertEqual(
            {int(channel): role for channel, role, _target in rows},
            dict(score_osc.NOTE_CHANNELS),
        )

    def test_control_cc_map_matches_score(self):
        rows = table_rows(
            "| CC | Meaning | Source | Suggested Live target |"
        )
        self.assertEqual(
            {int(cc): meaning for cc, meaning, _source, _target in rows},
            {cc: f"`{meaning}`" for cc, meaning in score_osc.CONTROL_CCS.items()},
        )
        self.assertEqual(
            {int(cc) for cc, _meaning, source, _target in rows if source == "Max"},
            set(score_osc.MAX_FEATURE_CCS),
        )
        self.assertTrue(
            all(source == "Max" for cc, _meaning, source, _target in rows
                if int(cc) in score_osc.MAX_FEATURE_CCS)
        )
        self.assertTrue(
            all(source == "meso" for cc, _meaning, source, _target in rows
                if int(cc) not in score_osc.MAX_FEATURE_CCS)
        )

    def test_iac_port_and_map_version(self):
        generator_path = ROOT / "scripts/max/gen_euterpe_listen.py"
        spec = importlib.util.spec_from_file_location(
            "gen_euterpe_listen", generator_path
        )
        generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(generator)
        self.assertIn("IAC Driver Euterpe", DOC)
        self.assertEqual("IAC Driver Euterpe", generator.IAC_PORT_NAME)
        self.assertEqual(1, score_osc.MAP_VERSION)
        self.assertRegex(DOC, r"(?i)\bmap v1\b")


if __name__ == "__main__":
    unittest.main()
