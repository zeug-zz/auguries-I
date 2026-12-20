import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import time
import unittest

from euterpe.midi_learn import main, meso_is_running


class _Sender:
    def __init__(self):
        self.calls = []
        self.closed = False

    def learn(self, cc, seconds):
        self.calls.append(("learn", cc, seconds))

    def learn_note(self, channel, pitch):
        self.calls.append(("learn_note", channel, pitch))

    def close(self):
        self.closed = True


class MidiLearnTests(unittest.TestCase):
    def make_state_file(self, directory, *, heartbeat=3, status=None, mtime=None):
        path = Path(directory) / "state.json"
        path.write_text(
            json.dumps(
                {
                    "heartbeat_seq": heartbeat,
                    "status": [] if status is None else status,
                }
            ),
            encoding="utf-8",
        )
        if mtime is not None:
            os.utime(path, (mtime, mtime))
        return path

    def test_meso_detection_requires_a_fresh_heartbeat_and_not_stopped(self):
        now = time.time()
        with tempfile.TemporaryDirectory(prefix="midi-learn-", dir="tmp") as directory:
            fresh = self.make_state_file(directory, mtime=now - 2.0)
            self.assertTrue(meso_is_running(fresh, now=now))

            old = self.make_state_file(directory, mtime=now - 3.0)
            self.assertFalse(meso_is_running(old, now=now))

            stopped = self.make_state_file(
                directory, status=["stopped"], mtime=now - 0.1
            )
            self.assertFalse(meso_is_running(stopped, now=now))

            invalid = self.make_state_file(
                directory, heartbeat=True, mtime=now - 0.1
            )
            self.assertFalse(meso_is_running(invalid, now=now))

            missing = Path(directory) / "missing.json"
            self.assertFalse(meso_is_running(missing, now=now))

    def test_cli_sends_cc_and_note_commands_through_score_sender(self):
        sender = _Sender()
        with tempfile.TemporaryDirectory(prefix="midi-learn-", dir="tmp") as directory:
            stale_state = Path(directory) / "missing.json"
            self.assertEqual(
                main(
                    ["cc", "102", "--seconds", "7"],
                    sender_factory=lambda: sender,
                    state_path=stale_state,
                ),
                0,
            )
            self.assertEqual(
                main(
                    ["note", "4", "--pitch", "60"],
                    sender_factory=lambda: sender,
                    state_path=stale_state,
                ),
                0,
            )
            self.assertEqual(
                main(
                    ["cc", "106"],
                    sender_factory=lambda: sender,
                    state_path=stale_state,
                ),
                0,
            )
            self.assertEqual(
                main(
                    ["note", "6"],
                    sender_factory=lambda: sender,
                    state_path=stale_state,
                ),
                0,
            )
        self.assertEqual(
            sender.calls,
            [
                ("learn", 102, 7),
                ("learn_note", 4, 60),
                ("learn", 106, 10),
                ("learn_note", 6, 55),
            ],
        )
        self.assertTrue(sender.closed)

    def test_cli_refuses_both_commands_during_a_fresh_meso_heartbeat(self):
        now = time.time()
        with tempfile.TemporaryDirectory(prefix="midi-learn-", dir="tmp") as directory:
            state = self.make_state_file(directory, mtime=now - 0.2)
            calls = []

            def create_sender():
                calls.append("created")
                return _Sender()

            for command in (["cc", "107"], ["note", "1"]):
                with self.subTest(command=command), contextlib.redirect_stderr(
                    io.StringIO()
                ) as output:
                    self.assertEqual(
                        main(
                            command,
                            sender_factory=create_sender,
                            state_path=state,
                            now=now,
                        ),
                        2,
                    )
                self.assertIn("stop meso first", output.getvalue())
            self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
