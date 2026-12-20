import shutil
import subprocess
import unittest
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]


class MaxSamplerV8Tests(unittest.TestCase):
    def test_max_v8_scripts_do_not_use_node_apis_or_node_modules(self):
        forbidden = re.compile(
            r"\brequire\s*\(|\b(?:dgram|fs|path|net|child_process)\b",
            re.IGNORECASE,
        )
        scripts = sorted((ROOT / "max").glob("*.js"))
        self.assertTrue(scripts)
        for script in scripts:
            with self.subTest(script=script.name):
                self.assertNotRegex(
                    script.read_text(encoding="utf-8"),
                    forbidden,
                )

    @unittest.skipUnless(shutil.which("node"), "Node.js is unavailable for the V8 harness")
    def test_sampler_protocol_behavior(self):
        result = subprocess.run(
            [shutil.which("node"), "tests/max_v8_sampler_harness.js"],
            capture_output=True,
            check=False,
            text=True,
        )
        self.assertEqual(
            result.returncode,
            0,
            msg=f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}",
        )
        self.assertIn("Max V8 sampler harness passed", result.stdout)


if __name__ == "__main__":
    unittest.main()
