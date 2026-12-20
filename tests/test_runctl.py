from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import shutil
import unittest
import uuid

from euterpe.runctl import main


class RunControlTests(unittest.TestCase):
    def setUp(self):
        self.root = Path("tmp") / f"runctl-test-{uuid.uuid4().hex}"
        (self.root / "tmp").mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_stop_touches_only_the_runner_marker(self):
        marker = (
            self.root
            / "tmp"
            / "dissolution"
            / "control"
            / "analysis_service.stop"
        )
        marker.parent.mkdir(parents=True)
        marker.write_text("existing", encoding="utf-8")
        before = marker.stat().st_mtime_ns
        output = io.StringIO()

        with redirect_stdout(output):
            result = main(
                ["stop", "analysis_service"],
                repo_root=self.root,
                clock=lambda: 1000.0,
            )

        self.assertEqual(result, 0)
        self.assertGreaterEqual(marker.stat().st_mtime_ns, before)
        self.assertEqual(marker.read_text(encoding="utf-8"), "existing")
        self.assertIn("stop requested: analysis_service", output.getvalue())
        self.assertFalse(
            (
                self.root
                / "tmp"
                / "dissolution"
                / "control"
                / "meso.stop"
            ).exists()
        )

    def test_status_reports_freshness_from_required_state_sources(self):
        dissolution = self.root / "tmp" / "dissolution"
        live_analysis = self.root / "tmp" / "live-analysis"
        dissolution.mkdir(parents=True)
        live_analysis.mkdir(parents=True)
        (dissolution / "state.json").write_text(
            json.dumps({"updated_at_unix": 999.0}),
            encoding="utf-8",
        )
        voice_state = dissolution / "voice-engine-state.json"
        voice_state.write_text("{}", encoding="utf-8")
        os.utime(voice_state, (996.0, 996.0))
        summary = live_analysis / "feature-summary.json"
        summary.write_text("{}", encoding="utf-8")
        os.utime(summary, (1000.0, 1000.0))
        output = io.StringIO()

        with redirect_stdout(output):
            result = main(
                ["status"],
                repo_root=self.root,
                clock=lambda: 1000.0,
            )

        self.assertEqual(result, 0)
        self.assertEqual(
            output.getvalue().splitlines(),
            [
                "meso: fresh",
                "voice_engine: stale",
                "analysis_service: fresh",
            ],
        )

    def test_symlink_control_directory_is_rejected_without_writing_through_it(self):
        dissolution = self.root / "tmp" / "dissolution"
        dissolution.mkdir(parents=True)
        outside = self.root / "outside-control"
        outside.mkdir()
        (dissolution / "control").symlink_to(outside, target_is_directory=True)
        stderr = io.StringIO()

        with redirect_stderr(stderr):
            result = main(
                ["stop", "meso"],
                repo_root=self.root,
                clock=lambda: 1000.0,
            )

        self.assertEqual(result, 2)
        self.assertIn("symlinked_control_path", stderr.getvalue())
        self.assertEqual(list(outside.iterdir()), [])

    def test_status_rejects_symlinked_runtime_state_without_following_it(self):
        dissolution = self.root / "tmp" / "dissolution"
        dissolution.mkdir(parents=True)
        target = self.root / "outside-state.json"
        target.write_text(json.dumps({"updated_at_unix": 1000.0}), encoding="utf-8")
        (dissolution / "state.json").symlink_to(target)
        stderr = io.StringIO()
        output = io.StringIO()

        with redirect_stderr(stderr), redirect_stdout(output):
            result = main(
                ["status"],
                repo_root=self.root,
                clock=lambda: 1000.0,
            )

        self.assertEqual(result, 0)
        self.assertIn("symlinked_status_file", stderr.getvalue())
        self.assertIn("meso: stale", output.getvalue())
        self.assertEqual(
            target.read_text(encoding="utf-8"),
            json.dumps({"updated_at_unix": 1000.0}),
        )


if __name__ == "__main__":
    unittest.main()
