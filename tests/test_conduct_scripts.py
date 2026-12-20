import subprocess
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ConductScriptsTest(unittest.TestCase):
    def test_scripts_are_executable_and_valid_zsh(self):
        for name in ("tick.sh", "commit.sh"):
            path = ROOT / "scripts/conduct" / name
            self.assertTrue(path.is_file())
            self.assertTrue(path.stat().st_mode & 0o111)
            text = path.read_text()
            self.assertNotIn("/Users/", text)
            subprocess.run(["zsh", "-n", str(path)], check=True)


if __name__ == "__main__":
    unittest.main()
