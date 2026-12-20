import json
from pathlib import Path
import tempfile
import unittest

from euterpe.chance_ledger import (
    AUGURY_MIN_GAP_SECONDS,
    ChanceLedger,
    ChanceLedgerError,
    cast_augury,
    cast_lot,
    quantise_frame,
    replay_lots,
)


ROOT = Path(__file__).resolve().parents[1]


class ChanceLedgerTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp(dir=ROOT / "tmp"))

    def tearDown(self):
        for path in self.directory.iterdir():
            if path.is_dir():
                path.rmdir()
            else:
                path.unlink()
        self.directory.rmdir()

    def test_determinism_and_replay(self):
        path = self.directory / "ledger.jsonl"
        ledger = ChanceLedger(path)
        for tick in range(20):
            frame = {"density": tick / 20}
            lot = cast_lot("seed", tick, frame)
            self.assertTrue(ledger.record_lot(lot, frame, float(tick)))
        self.assertEqual(replay_lots(path.read_text().splitlines(), "seed"), [(i, True) for i in range(20)])

    def test_frame_seed_only_and_quantisation(self):
        self.assertNotEqual(cast_lot("s", 1, {"x": 0.1}).value, cast_lot("s", 1, {"x": 0.2}).value)
        self.assertTrue(cast_lot("s", 1, None).seed_only)
        self.assertEqual(quantise_frame({"x": 0.12349}), quantise_frame({"x": 0.1235}))

    def test_augury_suppression_is_logged(self):
        tick = next(i for i in range(1000) if cast_augury("s", i, None, "kleros", 200, None).outcome == "augury")
        decision = cast_augury("s", tick, None, "kleros", 200, 100.0)
        self.assertEqual(decision.outcome, "suppressed")
        ledger = ChanceLedger(self.directory / "ledger.jsonl")
        self.assertTrue(ledger.append("augury", {"t": 200, "outcome": decision.outcome}))
        self.assertEqual(json.loads(ledger.path.read_text())["outcome"], "suppressed")
        self.assertEqual(AUGURY_MIN_GAP_SECONDS, 120.0)

    def test_grain_never_auguries(self):
        self.assertTrue(all(
            cast_augury("s", tick, None, "a_grain_of_sand", tick, None).outcome == "none"
            for tick in range(1000)
        ))

    def test_write_failures_and_path_confinement(self):
        parent = self.directory / "file"
        parent.write_text("x")
        self.assertFalse(ChanceLedger(parent / "ledger").append("lot", {"t": 0}))
        directory = self.directory / "is-dir"
        directory.mkdir()
        self.assertFalse(ChanceLedger(directory).append("lot", {"t": 0}))
        with self.assertRaises(ChanceLedgerError):
            ChanceLedger(ROOT / "outside.jsonl")

    def test_invalid_frame(self):
        with self.assertRaises(ChanceLedgerError):
            quantise_frame({"x": float("nan")})


if __name__ == "__main__":
    unittest.main()
