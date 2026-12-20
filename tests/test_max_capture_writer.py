import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("node"), "Node.js is unavailable for the V8 harness")
class MaxCaptureWriterHarnessTests(unittest.TestCase):
    def test_cleaned_capture_writer_contract_in_fake_max_v8(self):
        result = subprocess.run(
            ["node", "tests/max_capture_writer_harness.js"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Max cleaned capture writer harness passed", result.stdout)


if __name__ == "__main__":
    unittest.main()
