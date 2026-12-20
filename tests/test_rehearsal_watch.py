from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import shutil
import unittest
import uuid

from euterpe.rehearsal_watch import (
    CUE_PORT,
    RehearsalWatch,
    RehearsalWatchError,
    main,
)
from euterpe.score_osc import SCORE_PORT, decode_cue, encode_alloff


class FakeClock:
    def __init__(self):
        self.monotonic = 0.0
        self.unix = 1000.0

    def now(self):
        return self.monotonic

    def now_unix(self):
        return self.unix

    def advance(self, seconds):
        self.monotonic += seconds
        self.unix += seconds


class RehearsalWatchTests(unittest.TestCase):
    def setUp(self):
        self.root = Path("tmp") / f"test-rehearsal-watch-{uuid.uuid4().hex}"
        self.root.mkdir(parents=True)
        self.clock = FakeClock()
        self.dissolution = self.root / "tmp" / "dissolution"
        self.analysis = self.root / "tmp" / "live-analysis"
        self.dissolution.mkdir(parents=True)
        self.analysis.mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def write_mode(self, **updates):
        mode = {
            "schema": "euterpe.macro-mode/1",
            "mode": "rehearsal",
            "set_name": "isolated-test-set",
            "scratch_authorized": True,
            "isolated": True,
            "verified": False,
            "owner_armed": False,
            "armed_set_name": None,
            "current_state": "active",
            "allowlisted_actions": [],
            "rehearsed_actions": [],
            "kill_latched": False,
        }
        mode.update(updates)
        (self.dissolution / "mode.json").write_text(
            json.dumps(mode), encoding="utf-8"
        )

    def write_runtime(
        self,
        *,
        flags=None,
        runaway=False,
        region="kleros",
        last_macro_tick=None,
        last_macro_seq=9,
        cue_seq=9,
    ):
        flags = flags or {
            "frozen": False,
            "silenced": False,
            "ending": False,
            "macro_stale": False,
        }
        now_unix = self.clock.now_unix()
        now_monotonic = self.clock.now()
        state = {
            "schema": "euterpe.dissolution-state/1",
            "updated_at_unix": now_unix,
            "updated_at_monotonic": now_monotonic,
            "region": region,
            "index": 0.8,
            "flags": flags,
            "runaway": {"alert": runaway},
            "last_macro_tick_monotonic": (
                now_monotonic if last_macro_tick is None else last_macro_tick
            ),
            "last_macro_seq": last_macro_seq,
            "capture_active": False,
            "last_speak": {"seq": 3, "t_unix": now_unix - 4},
            "layer_flags": {"choir": True},
            "sampler": {
                "counters": {
                    "triggered": {"2": 3, "4": 12, "6": 7},
                    "suppressed": {"2": 1, "4": 2, "6": 0},
                }
            },
            "cue": {"name": "next", "seq": cue_seq, "accepted": True},
        }
        summary = {
            "schema": "euterpe.feature-summary/4",
            "observed_at_unix": now_unix,
            "output": {"fresh": True},
            "room": {"fresh": True},
        }
        (self.dissolution / "state.json").write_text(
            json.dumps(state), encoding="utf-8"
        )
        (self.analysis / "feature-summary.json").write_text(
            json.dumps(summary), encoding="utf-8"
        )
        return state

    def make_watch(self, name, sender_factory=None):
        kwargs = {}
        if sender_factory is not None:
            kwargs["sender_factory"] = sender_factory
        return RehearsalWatch(
            name,
            repo_root=self.root,
            clock=self.clock.now,
            unix_clock=self.clock.now_unix,
            sleeper=lambda seconds: self.clock.advance(seconds),
            **kwargs,
        )

    def test_sustained_runaway_keeps_watch_running_without_cue(self):
        self.write_mode()
        watch = self.make_watch("runaway")
        watch.start()
        self.write_runtime(runaway=True, cue_seq=14)
        self.assertIsNone(watch.observe())
        reason = None
        for _ in range(13):
            self.clock.advance(1.0)
            self.write_runtime(runaway=True, cue_seq=14)
            reason = watch.observe()
        self.assertIsNone(reason)

        sent = []

        class Sender:
            def __init__(inner_self, port):
                inner_self.port = port

            def send(inner_self, packet):
                sent.append((inner_self.port, packet))
                if inner_self.port == CUE_PORT:
                    cue, sequence = decode_cue(packet)
                    self.assertEqual(cue, "freeze")
                    self.assertEqual(sequence, 15)
                    state = self.write_runtime(
                        flags={
                            "frozen": True,
                            "silenced": False,
                            "ending": False,
                            "macro_stale": False,
                        },
                        runaway=True,
                        cue_seq=sequence,
                    )
                    self.assertTrue(state["flags"]["frozen"])

            def close(inner_self):
                pass

        watch.sender_factory = Sender
        self.assertEqual(sent, [])
        observations = (
            self.dissolution / "rehearsal-runaway-observations.jsonl"
        ).read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(observations), 14)
        self.assertEqual(json.loads(observations[-1])["runaway"], True)
        self.assertEqual(watch.runaway_frames, 14)
        status_output = io.StringIO()
        with redirect_stdout(status_output):
            status = main(
                ["status", "--name", "runaway"],
                repo_root=self.root,
                clock=self.clock.now,
                unix_clock=self.clock.now_unix,
            )
        self.assertEqual(status, 0)
        status_payload = json.loads(status_output.getvalue())
        self.assertEqual(status_payload["runaway_alerts"], 14)
        self.assertEqual(status_payload["last_runaway_alert_at_unix"], 1013.0)

    def test_automatic_safety_stop_does_not_send_freeze_or_alloff(self):
        self.write_mode()
        self.write_runtime()
        watch = self.make_watch("mode-change")
        watch.start()
        self.write_mode(isolated=False)
        self.assertEqual(watch.observe(), "mode_safety_change")

        sent = []

        class Sender:
            def __init__(inner_self, port):
                inner_self.port = port

            def send(inner_self, packet):
                sent.append((inner_self.port, packet))

            def close(inner_self):
                pass

        watch.sender_factory = Sender
        result = watch.finish("mode_safety_change")
        self.assertEqual(result["stop_action"], "none")
        self.assertEqual(sent, [])

    def test_macro_stale_after_three_minutes_does_not_stop(self):
        self.write_mode()
        watch = self.make_watch("conductor-gap")
        watch.start()
        self.clock.advance(180)
        self.write_runtime(
            flags={
                "frozen": False,
                "silenced": False,
                "ending": False,
                "macro_stale": True,
            },
            last_macro_tick=0.0,
        )
        self.assertIsNone(watch.observe())
        self.assertEqual(watch.frames, 1)

    def test_stale_service_file_is_a_safety_stop(self):
        self.write_mode()
        self.write_runtime()
        watch = self.make_watch("stale-service")
        watch.start()
        self.clock.advance(3.01)
        self.assertEqual(watch.observe(), "state_stale")

    def test_stale_feature_summary_is_a_safety_stop(self):
        self.write_mode()
        self.write_runtime()
        watch = self.make_watch("stale-summary")
        watch.start()
        self.clock.advance(3.01)
        self.write_runtime()
        summary_path = self.analysis / "feature-summary.json"
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        summary["observed_at_unix"] = 1000.0
        summary_path.write_text(json.dumps(summary), encoding="utf-8")
        self.assertEqual(watch.observe(), "feature_summary_stale")

    def test_20_and_30_minute_elapsed_times_do_not_stop_or_end_frozen_run(self):
        for elapsed in (1200.0, 1800.0):
            with self.subTest(elapsed=elapsed):
                self.clock = FakeClock()
                self.dissolution.mkdir(parents=True, exist_ok=True)
                self.analysis.mkdir(parents=True, exist_ok=True)
                self.write_mode()
                watch = self.make_watch(f"landmark-{int(elapsed)}")
                watch.start()
                self.clock.advance(elapsed)
                self.write_runtime(
                    flags={
                        "frozen": True,
                        "silenced": False,
                        "ending": False,
                        "macro_stale": True,
                    },
                    last_macro_tick=0.0,
                )
                self.assertIsNone(watch.observe())
                self.assertEqual(watch.frames, 1)

    def test_operator_freeze_or_silence_alone_keeps_journaling(self):
        self.write_mode()
        watch = self.make_watch("operator-hold")
        watch.start()
        self.write_runtime(
            flags={
                "frozen": True,
                "silenced": False,
                "ending": False,
                "macro_stale": False,
            }
        )
        self.assertIsNone(watch.observe())
        self.clock.advance(1.0)
        self.write_runtime(
            flags={
                "frozen": False,
                "silenced": True,
                "ending": False,
                "macro_stale": False,
            }
        )
        self.assertIsNone(watch.observe())
        self.assertEqual(watch.frames, 2)

    def test_end_and_silence_held_for_30_seconds_finishes_quietly(self):
        self.write_mode()
        self.write_runtime(
            flags={
                "frozen": False,
                "silenced": True,
                "ending": True,
                "macro_stale": False,
            }
        )
        sent = []

        class Sender:
            def __init__(inner_self, port):
                inner_self.port = port

            def send(inner_self, packet):
                sent.append((inner_self.port, packet))

        watch = self.make_watch("quiet-coda", sender_factory=Sender)
        watch.start()
        self.assertIsNone(watch.observe())
        self.clock.advance(29.0)
        self.write_runtime(
            flags={
                "frozen": False,
                "silenced": True,
                "ending": True,
                "macro_stale": False,
            }
        )
        self.assertIsNone(watch.observe())
        self.clock.advance(1.0)
        self.write_runtime(
            flags={
                "frozen": False,
                "silenced": True,
                "ending": True,
                "macro_stale": False,
            }
        )
        reason = watch.observe()
        self.assertEqual(reason, "operator_silence_after_end")
        summary = watch.finish(reason)
        self.assertEqual(summary["stop_action"], "quiet")
        self.assertEqual(sent, [])

    def test_status_is_one_compact_line_with_recent_runtime_and_augury(self):
        self.write_mode()
        self.write_runtime(last_macro_tick=-7.0, last_macro_seq=42)
        watch = self.make_watch("quick-status")
        watch.start()
        ledger = self.dissolution / "ledger.jsonl"
        ledger.write_bytes(
            b"x" * (80 * 1024)
            + b"\n"
            + json.dumps(
                {
                    "kind": "augury",
                    "t": 999.0,
                    "tick": 6,
                    "outcome": "augury",
                    "rupture": "reveal_line",
                    "value": 0.01,
                    "seed_only": False,
                }
            ).encode()
            + b"\n"
        )
        output = io.StringIO()
        with redirect_stdout(output):
            result = main(
                ["status", "--name", "quick-status"],
                repo_root=self.root,
                clock=self.clock.now,
                unix_clock=self.clock.now_unix,
            )
        self.assertEqual(result, 0)
        lines = output.getvalue().splitlines()
        self.assertEqual(len(lines), 1)
        payload = json.loads(lines[0])
        self.assertEqual(payload["last_macro_seq"], 42)
        self.assertEqual(payload["seconds_since_last_macro_tick"], 7.0)
        self.assertTrue(payload["room_fresh"])
        self.assertTrue(payload["tap_fresh"])
        self.assertEqual(payload["sampler_counters"]["triggered"]["4"], 12)
        self.assertEqual(payload["last_augury"]["rupture"], "reveal_line")

    def test_start_refuses_unisolated_mode_and_existing_run_name(self):
        self.write_mode(isolated=False)
        with self.assertRaises(RehearsalWatchError):
            self.make_watch("unsafe").start()
        self.assertFalse((self.dissolution / "rehearsal-unsafe-run.json").exists())

        self.write_mode()
        first = self.make_watch("one-use")
        first.start()
        with self.assertRaises(RehearsalWatchError) as caught:
            self.make_watch("one-use").start()
        self.assertEqual(caught.exception.code, "run_already_exists")

    def test_start_rejects_a_mode_file_symlink(self):
        outside = self.root / "outside-mode.json"
        outside.write_text(
            json.dumps(
                {
                    "schema": "euterpe.macro-mode/1",
                    "mode": "rehearsal",
                    "set_name": "isolated-test-set",
                    "scratch_authorized": True,
                    "isolated": True,
                    "kill_latched": False,
                }
            ),
            encoding="utf-8",
        )
        (self.dissolution / "mode.json").symlink_to(outside)
        with self.assertRaises(RehearsalWatchError):
            self.make_watch("symlink-mode").start()

    def test_stop_subcommand_creates_project_local_marker(self):
        self.write_mode()
        watch = self.make_watch("operator-request")
        watch.start()
        output = io.StringIO()
        with redirect_stdout(output):
            result = main(
                ["stop", "--name", "operator-request"],
                repo_root=self.root,
            )
        self.assertEqual(result, 0)
        self.assertIn("stop requested", output.getvalue())
        marker = (
            self.dissolution
            / "control"
            / "rehearsal-operator-request.stop"
        )
        self.assertTrue(marker.is_file())
        self.write_runtime()
        self.assertEqual(watch.observe(), "operator_stop")


if __name__ == "__main__":
    unittest.main()
