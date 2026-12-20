import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import signal
import unittest
import uuid
from unittest.mock import patch

from euterpe.chance_ledger import Lot
from euterpe.blake_voice import TEXT_QUEUE_SCHEMA
from euterpe.voice_engine import (
    EXCEPTION_BACKOFF_SECONDS,
    MAX_CONSECUTIVE_LOOP_ERRORS,
    MAX_SEEN_IDS,
    MAX_STATE_BYTES,
    SayRenderer,
    SoxStreamPlayer,
    VoiceEngine,
    VoiceEngineError,
    main,
    _write_stdout_json,
)


class FakeClock:
    def __init__(self, value=100.0):
        self.value = value

    def __call__(self):
        return self.value


class NoPlayback:
    available = False


class FailOnceRenderer:
    def __init__(self, root):
        self.root = root
        self.calls = 0

    def render(self, _text, _voice, destination):
        self.calls += 1
        if self.calls == 1:
            raise RuntimeError("transient renderer failure")
        target = self.root / destination
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"mock-render")
        return destination


class SuccessRenderer:
    def __init__(self, root):
        self.root = root

    def render(self, _text, _voice, destination):
        target = self.root / destination
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"mock-render")
        return destination


class AlwaysFailRenderer:
    def __init__(self):
        self.calls = 0

    def render(self, *_args):
        self.calls += 1
        raise RuntimeError("persistent renderer failure")


class VoiceEngineRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path("tmp") / f"voice-engine-test-{uuid.uuid4().hex}"
        self.root.mkdir(parents=True)
        self.queue_path = self.root / "text-queue.json"
        self.state_path = self.root / "state.json"
        self.summary_path = self.root / "summary.json"
        self.ledger_path = self.root / "ledger.jsonl"
        self.engine_state_path = self.root / "engine-state.json"
        self.render_directory = self.root / "renders"
        self.cutup_directory = self.root / "cutups"
        self.voice_state_path = self.root / "voice-state.json"
        self.config_path = self.root / "missing-config.json"
        self.stop_file_path = self.root / "control" / "voice_engine.stop"
        self.write_runtime()

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def write_runtime(self, entries=None):
        self.state_path.write_text(
            json.dumps({"index": 0.1, "region": "kleros", "flags": {}, "speak_seq": 0}),
            encoding="utf-8",
        )
        self.queue_path.write_text(
            json.dumps(
                {
                    "schema": TEXT_QUEUE_SCHEMA,
                    "entries": [] if entries is None else entries,
                }
            ),
            encoding="utf-8",
        )

    def runtime_args(self, *extra):
        args = [
            "--queue", self.queue_path.as_posix(),
            "--state", self.state_path.as_posix(),
            "--summary", self.summary_path.as_posix(),
            "--ledger", self.ledger_path.as_posix(),
            "--engine-state", self.engine_state_path.as_posix(),
            "--render-dir", self.render_directory.as_posix(),
            "--cutup-dir", self.cutup_directory.as_posix(),
            "--voice-state", self.voice_state_path.as_posix(),
            "--config", self.config_path.as_posix(),
        ]
        return args + list(extra)

    def run_main(self, *args, **kwargs):
        kwargs.setdefault("stop_file_path", self.stop_file_path)
        return main(*args, **kwargs)

    def build_engine(
        self,
        *,
        renderer=None,
        spelled_texture_probability=0.15,
        available_voices=("Fred",),
        preferred_voice="Fred",
    ):
        return VoiceEngine(
            renderer=renderer or FailOnceRenderer(Path.cwd()),
            queue_path=self.queue_path,
            state_path=self.state_path,
            summary_path=self.summary_path,
            ledger_path=self.ledger_path,
            engine_state_path=self.engine_state_path,
            render_directory=self.render_directory,
            cutup_directory=self.cutup_directory,
            voice_state_path=self.voice_state_path,
            config_path=self.config_path,
            available_voices=available_voices,
            preferred_voice=preferred_voice,
            spelled_texture_probability=spelled_texture_probability,
            clock=FakeClock(),
            unix_clock=lambda: 1000.0,
            seed="voice-engine-test",
        )
    def ledger_rows(self):
        if not self.ledger_path.exists():
            return []
        return [
            json.loads(line)
            for line in self.ledger_path.read_text(encoding="utf-8").splitlines()
        ]

    def test_normal_exit_logs_final_json_and_ledger_status(self):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            result = self.run_main(
                self.runtime_args("--once"),
                available_voices=["Fred"],
                stream_player=NoPlayback(),
                clock=FakeClock(),
                unix_clock=lambda: 1000.0,
            )

        self.assertEqual(result, 0)
        exit_record = json.loads(stderr.getvalue().splitlines()[-1])
        self.assertEqual(exit_record, {"event": "exit", "reason": "once"})
        self.assertTrue(
            any(
                row.get("kind") == "status"
                and row.get("event") == "exit"
                and row.get("reason") == "once"
                for row in self.ledger_rows()
            )
        )

    def test_missing_runtime_state_exits_with_reason_and_ledger_status(self):
        self.state_path.unlink()
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            result = self.run_main(
                self.runtime_args("--once"),
                available_voices=["Fred"],
                stream_player=NoPlayback(),
                clock=FakeClock(),
                unix_clock=lambda: 1000.0,
            )

        self.assertEqual(result, 2)
        exit_record = json.loads(stderr.getvalue().splitlines()[-1])
        self.assertEqual(
            exit_record,
            {"event": "exit", "reason": "runtime_file_missing"},
        )
        self.assertTrue(
            any(
                row.get("kind") == "status"
                and row.get("event") == "exit"
                and row.get("reason") == "runtime_file_missing"
                for row in self.ledger_rows()
            )
        )

    def test_stdout_json_ignores_broken_pipe(self):
        class BrokenStdout:
            def write(self, _value):
                raise BrokenPipeError

            def flush(self):
                raise BrokenPipeError

        with patch("euterpe.voice_engine.sys.stdout", BrokenStdout()):
            self.assertFalse(_write_stdout_json({"id": "stdout-entry"}))

    def test_failed_stdout_record_falls_back_to_exit_event_on_stderr(self):
        self.write_runtime(
            [
                {
                    "id": "stdout-entry",
                    "level": "whole_line",
                    "passage": "the-tyger",
                    "line": 0,
                    "mode": "considered",
                }
            ]
        )
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), patch(
            "euterpe.voice_engine._write_stdout_json",
            return_value=False,
        ):
            result = self.run_main(
                self.runtime_args("--once"),
                renderer=SuccessRenderer(Path.cwd()),
                available_voices=["Fred"],
                stream_player=NoPlayback(),
                clock=FakeClock(),
                unix_clock=lambda: 1000.0,
            )

        self.assertEqual(result, 0)
        exit_record = json.loads(stderr.getvalue().splitlines()[-1])
        self.assertEqual(exit_record, {"event": "exit", "reason": "stdout_closed"})
        self.assertTrue(
            any(
                row.get("kind") == "status"
                and row.get("event") == "exit"
                and row.get("reason") == "stdout_closed"
                for row in self.ledger_rows()
            )
        )

    @unittest.skipUnless(hasattr(signal, "SIGHUP"), "SIGHUP is unavailable")
    def test_sighup_logs_exit_and_records_status(self):
        stderr = io.StringIO()

        def send_hup(_seconds):
            os.kill(os.getpid(), signal.SIGHUP)

        with contextlib.redirect_stderr(stderr):
            result = self.run_main(
                self.runtime_args(),
                available_voices=["Fred"],
                stream_player=NoPlayback(),
                clock=FakeClock(),
                unix_clock=lambda: 1000.0,
                sleep_fn=send_hup,
                max_iterations=5,
            )

        self.assertEqual(result, 0)
        exit_record = json.loads(stderr.getvalue().splitlines()[-1])
        self.assertEqual(exit_record, {"event": "exit", "reason": "signal_sighup"})
        self.assertTrue(
            any(
                row.get("kind") == "status"
                and row.get("event") == "exit"
                and row.get("reason") == "signal_sighup"
                for row in self.ledger_rows()
            )
        )

    def test_seen_ids_and_engine_state_size_are_bounded_and_reload_recovers(self):
        engine = self.build_engine()
        for index in range(MAX_SEEN_IDS + 100):
            engine._remember(f"entry:{index}")
        engine._persist()

        document = json.loads(self.engine_state_path.read_text(encoding="utf-8"))
        self.assertEqual(len(document["seen_ids"]), MAX_SEEN_IDS)
        self.assertEqual(document["seen_ids"][0], "entry:100")
        self.assertLessEqual(self.engine_state_path.stat().st_size, MAX_STATE_BYTES)

        oversized = dict(document)
        oversized["sequence"] = 42
        oversized["seen_ids"] = [f"old-entry:{index}" for index in range(6000)]
        self.engine_state_path.write_text(
            json.dumps(oversized, separators=(",", ":")),
            encoding="utf-8",
        )
        recovered = self.build_engine()
        self.assertEqual(len(recovered._seen_ids), MAX_SEEN_IDS)
        self.assertEqual(recovered._seen_ids[0], "old-entry:5488")
        self.assertEqual(recovered.sequence, 42)
        self.assertLessEqual(self.engine_state_path.stat().st_size, MAX_STATE_BYTES)
        self.assertTrue(
            any(
                row.get("kind") == "status"
                and row.get("event") == "engine-state-recovered"
                and row.get("reason") == "seen_ids_truncated"
                for row in self.ledger_rows()
            )
        )
        oversized["seen_ids"] = [f"very-old-entry:{index}" for index in range(100000)]
        self.engine_state_path.write_text(
            json.dumps(oversized, separators=(",", ":")),
            encoding="utf-8",
        )
        reset = self.build_engine()
        self.assertEqual(reset._seen_ids, [])
        self.assertLessEqual(self.engine_state_path.stat().st_size, MAX_STATE_BYTES)
        self.assertTrue(
            any(
                row.get("kind") == "status"
                and row.get("event") == "engine-state-reset"
                and row.get("reason") == "runtime_file_too_large"
                for row in self.ledger_rows()
            )
        )

    def test_speak_sequence_reset_after_meso_restart_is_honoured(self):
        self.write_runtime()
        engine = self.build_engine(renderer=SuccessRenderer(Path.cwd()))
        engine.handled_speak_seq = 7
        self.state_path.write_text(
            json.dumps(
                {"index": 0.5, "region": "kleros", "flags": {}, "speak_seq": 1}
            ),
            encoding="utf-8",
        )
        spoken = engine.handle_speak_cue()
        self.assertIsNotNone(spoken)
        self.assertEqual(spoken.id, "speak:1")
        self.assertEqual(engine.handled_speak_seq, 1)

    def test_long_line_realisation_stays_inside_render_text_bound(self):
        from euterpe.voice_engine import MAX_RENDER_TEXT_BYTES

        seen = []

        class RecordingRenderer:
            def render(self, text, _voice, destination):
                seen.append(len(text.encode("utf-8")))
                target = Path.cwd() / destination
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b"mock-render")
                return destination

        self.write_runtime(
            [
                {
                    "id": "long-breath",
                    "level": "breath",
                    "passage": "proverbs-of-hell",
                    "line": 26,
                    "mode": "considered",
                }
            ]
        )
        self.state_path.write_text(
            json.dumps(
                {"index": 0.95, "region": "kleros", "flags": {}, "speak_seq": 0}
            ),
            encoding="utf-8",
        )
        engine = self.build_engine(renderer=RecordingRenderer())
        produced = engine.fill_ahead(max_new_renders=6)
        self.assertTrue(produced)
        self.assertTrue(seen)
        self.assertLessEqual(max(seen), MAX_RENDER_TEXT_BYTES)

    def test_render_text_failure_rejects_one_entry_and_keeps_the_queue(self):
        class RejectingRenderer:
            def render(self, _text, _voice, _destination):
                raise VoiceEngineError("invalid_render_text")

        self.write_runtime(
            [
                {
                    "id": "bad",
                    "level": "auto",
                    "passage": "the-tyger",
                    "mode": "considered",
                },
                {
                    "id": "good",
                    "level": "auto",
                    "passage": "the-tyger",
                    "mode": "considered",
                },
            ]
        )
        engine = self.build_engine(renderer=RejectingRenderer())
        produced = engine.fill_ahead(max_new_renders=1)
        self.assertEqual(produced, [])
        rejected = [row for row in self.ledger_rows() if row.get("kind") == "rejected"]
        self.assertTrue(rejected)
        self.assertEqual(rejected[-1]["code"], "invalid_render_text")

    def test_speak_sequence_renders_whole_line_at_queue_front_once(self):
        self.write_runtime([{
            "id": "queued", "level": "auto", "passage": "the-tyger",
            "mode": "considered",
        }])
        engine = self.build_engine(renderer=SuccessRenderer(Path.cwd()))
        engine.fill_ahead(max_new_renders=1)
        original = engine.ready[0]
        self.assertIsNone(engine.handle_speak_cue())
        self.state_path.write_text(json.dumps({
            "index": 0.99, "region": "kleros", "flags": {}, "speak_seq": 1,
        }))
        spoken = engine.handle_speak_cue()
        self.assertIsNotNone(spoken)
        self.assertEqual(engine.ready[0].id, spoken.id)
        self.assertEqual(engine.ready[0].level, "whole_line")
        self.assertEqual(engine.ready[1].id, original.id)
        self.assertIsNone(engine.handle_speak_cue())
        rows = self.ledger_rows()
        action = next(row for row in rows if row.get("trigger") == "speak_cue")
        self.assertEqual(action["seq"], 1)
        self.assertEqual(action["passage"], "the-tyger")
        self.assertIsNotNone(action["line"])

    def test_lot_selected_natural_voice_forces_whole_line(self):
        class RecordingRenderer(SuccessRenderer):
            def __init__(self, root):
                super().__init__(root)
                self.calls = []

            def render(self, text, voice, destination):
                self.calls.append((text, voice))
                return super().render(text, voice, destination)

        self.write_runtime([
            {
                "id": "natural-lot-entry",
                "level": "auto",
                "passage": "the-tyger",
                "line": 0,
                "mode": "considered",
            },
            {
                "id": "natural-whole-line-entry",
                "level": "whole_line",
                "passage": "the-tyger",
                "line": 0,
                "mode": "considered",
            },
        ])
        self.state_path.write_text(
            json.dumps({"index": 0.9, "region": "auguries", "flags": {}}),
            encoding="utf-8",
        )
        renderer = RecordingRenderer(Path.cwd())
        engine = self.build_engine(
            renderer=renderer,
            available_voices=["Fred", "Fiona"],
            preferred_voice=None,
        )

        with patch(
            "euterpe.voice_engine.cast_lot",
            side_effect=[
                Lot(0.99, False, "fixture", 1),
                Lot(0.99, False, "fixture", 2),
            ],
        ):
            produced = engine.fill_ahead(max_new_renders=2)

        self.assertEqual(len(produced), 2)
        self.assertTrue(all(utterance.voice == "Fiona" for utterance in produced))
        self.assertTrue(all(utterance.level == "whole_line" for utterance in produced))
        self.assertTrue(all(call[1] == "Fiona" for call in renderer.calls))
        self.assertTrue(
            all("[[inpt PHON]]" not in call[0] for call in renderer.calls)
        )

    def test_lot_selected_robotic_voice_keeps_whole_line_band_rejection(self):
        self.write_runtime([{
            "id": "robotic-lot-entry",
            "level": "whole_line",
            "passage": "the-tyger",
            "line": 0,
            "mode": "considered",
        }])
        self.state_path.write_text(
            json.dumps({"index": 0.9, "region": "auguries", "flags": {}}),
            encoding="utf-8",
        )
        engine = self.build_engine(
            renderer=SuccessRenderer(Path.cwd()),
            available_voices=["Fred"],
            preferred_voice=None,
        )

        with patch(
            "euterpe.voice_engine.cast_lot",
            return_value=Lot(0.5, False, "fixture", 1),
        ):
            produced = engine.fill_ahead(max_new_renders=1)

        self.assertEqual(produced, [])
        rejected = [
            row for row in self.ledger_rows() if row.get("kind") == "rejected"
        ]
        self.assertEqual(rejected[-1]["code"], "text_level_outside_band")

    def test_configured_spelled_texture_is_recorded_with_corpus_sources(self):
        class RecordingRenderer(SuccessRenderer):
            def __init__(self, root):
                super().__init__(root)
                self.texts = []

            def render(self, text, voice, destination):
                self.texts.append((text, voice))
                return super().render(text, voice, destination)

        self.write_runtime(
            [
                {
                    "id": "texture-queue-entry",
                    "level": "phoneme",
                    "passage": "the-tyger",
                    "tokens": ["Tyger"],
                    "mode": "considered",
                }
            ]
        )
        self.state_path.write_text(
            json.dumps({"index": 0.94, "region": "auguries", "flags": {}}),
            encoding="utf-8",
        )
        renderer = RecordingRenderer(Path.cwd())
        engine = self.build_engine(
            renderer=renderer,
            spelled_texture_probability=1.0,
        )
        engine.fill_ahead(max_new_renders=1)

        self.assertIn("[[inpt PHON]]", renderer.texts[0][0])
        action = next(
            row for row in self.ledger_rows()
            if row.get("action") == "blake_voice_render"
        )
        self.assertEqual(action["texture"], "spelled")
        self.assertEqual(action["source_tokens"], ["Tyger"])
        self.assertTrue(action["token_sources"])
        self.assertTrue(
            all(item["source_word"] == "Tyger" for item in action["token_sources"])
        )

    def test_speak_sequence_suppressed_when_frozen_silenced_or_ending(self):
        engine = self.build_engine(renderer=SuccessRenderer(Path.cwd()))
        self.assertIsNone(engine.handle_speak_cue())
        for seq, flag in ((1, "frozen"), (2, "silenced"), (3, "ending")):
            self.state_path.write_text(json.dumps({
                "index": 0.5, "region": "kleros", "speak_seq": seq,
                "flags": {flag: True},
            }))
            engine.handle_speak_cue()
        suppressed = [
            row for row in self.ledger_rows()
            if row.get("trigger") == "speak_cue" and row.get("action") == "suppressed"
        ]
        self.assertEqual([row["seq"] for row in suppressed], [1, 2, 3])
        self.assertEqual(suppressed[-1]["reason"], "ending")
        self.assertEqual(engine.ready, [])

    def test_ending_blocks_render_and_playback_claims_but_keeps_ready_item(self):
        self.write_runtime(
            [
                {
                    "id": "queued-before-end",
                    "level": "whole_line",
                    "passage": "the-tyger",
                    "line": 0,
                    "mode": "considered",
                }
            ]
        )

        class CountingRenderer(SuccessRenderer):
            def __init__(self, root):
                super().__init__(root)
                self.calls = 0

            def render(self, *args):
                self.calls += 1
                return super().render(*args)

        renderer = CountingRenderer(Path.cwd())
        engine = self.build_engine(renderer=renderer)
        self.assertIsNone(engine.handle_speak_cue())
        self.assertEqual(len(engine.fill_ahead(max_new_renders=1)), 1)
        self.assertEqual(renderer.calls, 1)
        ready_before_end = engine.ready[0]
        self.state_path.write_text(
            json.dumps(
                {
                    "index": 0.5,
                    "region": "kleros",
                    "flags": {"ending": True},
                    "speak_seq": 1,
                }
            ),
            encoding="utf-8",
        )

        self.assertIsNone(engine.handle_speak_cue())
        self.assertEqual(engine.fill_ahead(), [])
        self.assertIsNone(engine.next_render_for_playback())
        self.assertEqual(engine.ready, [ready_before_end])
        self.assertEqual(renderer.calls, 1)
        suppressed = [
            row for row in self.ledger_rows()
            if row.get("trigger") == "speak_cue" and row.get("action") == "suppressed"
        ]
        self.assertEqual(suppressed[-1]["reason"], "ending")

    def test_main_does_not_start_queued_voice_after_end(self):
        self.write_runtime(
            [
                {
                    "id": "queued-at-end",
                    "level": "whole_line",
                    "passage": "the-tyger",
                    "line": 0,
                    "mode": "considered",
                }
            ]
        )
        self.state_path.write_text(
            json.dumps(
                {
                    "index": 0.5,
                    "region": "kleros",
                    "flags": {"ending": True},
                    "speak_seq": 0,
                }
            ),
            encoding="utf-8",
        )

        class CountingRenderer(SuccessRenderer):
            def __init__(self, root):
                super().__init__(root)
                self.calls = 0

            def render(self, *args):
                self.calls += 1
                return super().render(*args)

        renderer = CountingRenderer(Path.cwd())
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(io.StringIO()):
            result = self.run_main(
                self.runtime_args("--once"),
                renderer=renderer,
                available_voices=["Fred"],
                stream_player=NoPlayback(),
                clock=FakeClock(),
                unix_clock=lambda: 1000.0,
            )

        self.assertEqual(result, 0)
        self.assertEqual(renderer.calls, 0)

    def test_unexpected_loop_exception_logs_traceback_backs_off_and_recovers(self):
        self.write_runtime(
            [
                {
                    "id": "retry-entry",
                    "level": "whole_line",
                    "passage": "the-tyger",
                    "line": 0,
                    "mode": "considered",
                }
            ]
        )
        renderer = FailOnceRenderer(Path.cwd())
        sleeps = []
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(io.StringIO()):
            result = self.run_main(
                self.runtime_args("--once"),
                renderer=renderer,
                available_voices=["Fred"],
                stream_player=NoPlayback(),
                clock=FakeClock(),
                unix_clock=lambda: 1000.0,
                sleep_fn=sleeps.append,
            )

        self.assertEqual(result, 0)
        self.assertEqual(renderer.calls, 2)
        self.assertEqual(sleeps, [EXCEPTION_BACKOFF_SECONDS])
        records = [json.loads(line) for line in stderr.getvalue().splitlines()]
        error = next(record for record in records if record.get("event") == "error")
        self.assertIn("RuntimeError", error["traceback"])
        self.assertTrue(
            any(
                row.get("kind") == "status" and row.get("event") == "loop-error"
                for row in self.ledger_rows()
            )
        )

    def test_repeated_unexpected_loop_exceptions_exit_after_limit(self):
        self.write_runtime(
            [
                {
                    "id": "persistent-entry",
                    "level": "whole_line",
                    "passage": "the-tyger",
                    "line": 0,
                    "mode": "considered",
                }
            ]
        )
        renderer = AlwaysFailRenderer()
        sleeps = []
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(io.StringIO()):
            result = self.run_main(
                self.runtime_args(),
                renderer=renderer,
                available_voices=["Fred"],
                stream_player=NoPlayback(),
                clock=FakeClock(),
                unix_clock=lambda: 1000.0,
                sleep_fn=sleeps.append,
                max_iterations=MAX_CONSECUTIVE_LOOP_ERRORS + 2,
            )

        self.assertEqual(result, 2)
        self.assertEqual(renderer.calls, MAX_CONSECUTIVE_LOOP_ERRORS)
        self.assertEqual(len(sleeps), MAX_CONSECUTIVE_LOOP_ERRORS - 1)
        exit_record = json.loads(stderr.getvalue().splitlines()[-1])
        self.assertEqual(
            exit_record,
            {"event": "exit", "reason": "repeated_loop_errors"},
        )
        self.assertTrue(
            any(
                row.get("kind") == "status"
                and row.get("event") == "exit"
                and row.get("reason") == "repeated_loop_errors"
                for row in self.ledger_rows()
            )
        )

    def test_stop_file_stops_runner_cleans_marker_and_records_exit(self):
        stderr = io.StringIO()
        requests = []

        def request_stop(_seconds):
            if not requests:
                requests.append(True)
                self.stop_file_path.touch()

        with contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(
            io.StringIO()
        ):
            result = self.run_main(
                self.runtime_args("--poll-seconds", "0.01"),
                available_voices=["Fred"],
                stream_player=NoPlayback(),
                clock=FakeClock(),
                unix_clock=lambda: 1000.0,
                sleep_fn=request_stop,
                max_iterations=10,
            )

        self.assertEqual(result, 0)
        self.assertFalse(self.stop_file_path.exists())
        self.assertEqual(
            json.loads(stderr.getvalue().splitlines()[-1]),
            {"event": "exit", "reason": "stop-file"},
        )
        self.assertTrue(
            any(
                row.get("kind") == "status"
                and row.get("event") == "exit"
                and row.get("reason") == "stop-file"
                for row in self.ledger_rows()
            )
        )

    def test_stale_stop_file_is_cleared_at_startup(self):
        self.stop_file_path.parent.mkdir(parents=True)
        self.stop_file_path.touch()
        stderr = io.StringIO()

        with contextlib.redirect_stderr(stderr):
            result = self.run_main(
                self.runtime_args("--once"),
                available_voices=["Fred"],
                stream_player=NoPlayback(),
                clock=FakeClock(),
                unix_clock=lambda: 1000.0,
            )

        self.assertEqual(result, 0)
        self.assertFalse(self.stop_file_path.exists())
        self.assertIn("cleared stale stop file", stderr.getvalue())
        self.assertEqual(
            json.loads(stderr.getvalue().splitlines()[-1]),
            {"event": "exit", "reason": "once"},
        )

    def test_symlink_stop_file_is_rejected_without_following_target(self):
        self.stop_file_path.parent.mkdir(parents=True)
        target = self.root / "external-target"
        target.write_text("untouched", encoding="utf-8")
        self.stop_file_path.symlink_to(target)
        stderr = io.StringIO()

        with contextlib.redirect_stderr(stderr):
            result = self.run_main(
                self.runtime_args("--once"),
                available_voices=["Fred"],
                stream_player=NoPlayback(),
                clock=FakeClock(),
                unix_clock=lambda: 1000.0,
            )

        self.assertEqual(result, 0)
        self.assertTrue(self.stop_file_path.is_symlink())
        self.assertEqual(target.read_text(encoding="utf-8"), "untouched")
        self.assertIn("symlinked_stop_file", stderr.getvalue())

    def test_stop_file_interrupts_active_playback(self):
        render = self.render_directory / ("a" * 32 + ".aiff")
        self.render_directory.mkdir()
        render.write_bytes(b"stub")
        process_holder = []

        class PlaybackProcess:
            def __init__(self):
                self.returncode = None
                self.terminated = False

            def poll(self):
                return self.returncode

            def terminate(self):
                self.terminated = True
                self.returncode = -15

            def wait(self, timeout=None):
                return self.returncode

            def kill(self):
                self.returncode = -9

        def start_process(*_args, **_kwargs):
            process = PlaybackProcess()
            process_holder.append(process)
            return process

        def sleep_and_request_stop(_seconds):
            self.stop_file_path.parent.mkdir(parents=True, exist_ok=True)
            self.stop_file_path.touch()

        player = SoxStreamPlayer(
            render_directory=self.render_directory,
            state_path=self.state_path,
            sox_path="/fake/sox",
            auto_discover=False,
            popen_factory=start_process,
            monotonic=FakeClock(),
            sleep_fn=sleep_and_request_stop,
            shutdown_requested=lambda: self.stop_file_path.exists(),
        )
        player._audio_file = lambda _path: (render.resolve(), 5.0, 1)

        status = player.play(render)

        self.assertEqual(status, "interrupted")
        self.assertTrue(process_holder[0].terminated)
        self.assertTrue(self.stop_file_path.exists())

    def test_end_coda_does_not_interrupt_active_playback(self):
        render = self.render_directory / ("b" * 32 + ".aiff")
        self.render_directory.mkdir()
        render.write_bytes(b"stub")
        process_holder = []
        clock = FakeClock()

        class PlaybackProcess:
            def __init__(self):
                self.polls = 0
                self.terminated = False
                self.returncode = None

            def poll(self):
                self.polls += 1
                return 0 if self.polls >= 3 else None

            def terminate(self):
                self.terminated = True
                self.returncode = -15

            def wait(self, timeout=None):
                return self.returncode

            def kill(self):
                self.returncode = -9

        def start_process(*_args, **_kwargs):
            process = PlaybackProcess()
            process_holder.append(process)
            return process

        def start_coda(_seconds):
            state = json.loads(self.state_path.read_text(encoding="utf-8"))
            state["flags"] = {"ending": True}
            self.state_path.write_text(json.dumps(state), encoding="utf-8")
            clock.value += 0.05

        player = SoxStreamPlayer(
            render_directory=self.render_directory,
            state_path=self.state_path,
            sox_path="/fake/sox",
            auto_discover=False,
            popen_factory=start_process,
            monotonic=clock,
            sleep_fn=start_coda,
        )
        player._audio_file = lambda _path: (render.resolve(), 5.0, 1)

        status = player.play(render)

        self.assertEqual(status, "played")
        self.assertFalse(process_holder[0].terminated)

    def test_new_playback_is_rejected_after_end(self):
        render = self.render_directory / ("d" * 32 + ".aiff")
        self.render_directory.mkdir()
        render.write_bytes(b"stub")
        self.state_path.write_text(
            json.dumps(
                {
                    "index": 0.5,
                    "region": "kleros",
                    "flags": {"ending": True},
                }
            ),
            encoding="utf-8",
        )
        starts = []
        player = SoxStreamPlayer(
            render_directory=self.render_directory,
            state_path=self.state_path,
            sox_path="/fake/sox",
            auto_discover=False,
            popen_factory=lambda *args, **kwargs: starts.append((args, kwargs)),
        )
        player._audio_file = lambda _path: (render.resolve(), 5.0, 1)

        self.assertEqual(player.play(render), "interrupted")
        self.assertEqual(starts, [])

    def test_silence_still_interrupts_active_playback_during_coda(self):
        render = self.render_directory / ("c" * 32 + ".aiff")
        self.render_directory.mkdir()
        render.write_bytes(b"stub")
        process_holder = []

        class PlaybackProcess:
            def __init__(self):
                self.returncode = None
                self.terminated = False

            def poll(self):
                return self.returncode

            def terminate(self):
                self.terminated = True
                self.returncode = -15

            def wait(self, timeout=None):
                return self.returncode

            def kill(self):
                self.returncode = -9

        def start_process(*_args, **_kwargs):
            process = PlaybackProcess()
            process_holder.append(process)
            return process

        def send_silence(_seconds):
            self.state_path.write_text(
                json.dumps(
                    {
                        "index": 0.5,
                        "region": "kleros",
                        "flags": {"ending": True, "silenced": True},
                    }
                ),
                encoding="utf-8",
            )

        player = SoxStreamPlayer(
            render_directory=self.render_directory,
            state_path=self.state_path,
            sox_path="/fake/sox",
            auto_discover=False,
            popen_factory=start_process,
            monotonic=FakeClock(),
            sleep_fn=send_silence,
        )
        player._audio_file = lambda _path: (render.resolve(), 5.0, 1)

        status = player.play(render)

        self.assertEqual(status, "interrupted")
        self.assertTrue(process_holder[0].terminated)


class SayRendererTests(unittest.TestCase):
    def test_render_requests_pcm_aiff_and_atomically_publishes_output(self):
        render_directory = Path("tmp") / f"say-render-test-{uuid.uuid4().hex}"
        render_directory.mkdir(parents=True)
        destination = render_directory / "render.aiff"
        process_holder = []

        class FakeProcess:
            returncode = 0

            def communicate(self, *, input, timeout):
                self.input = input
                self.timeout = timeout
                return (None, None)

            def poll(self):
                return self.returncode

        def fake_popen(argv, **kwargs):
            self.assertEqual(
                argv,
                [
                    "/usr/bin/say",
                    "-v",
                    "Fred",
                    "--file-format=AIFF",
                    "--data-format=BEI24@48000",
                    "-o",
                    (render_directory / ".render.partial.aiff").as_posix(),
                    "-f",
                    "-",
                ],
            )
            process = FakeProcess()
            process_holder.append(process)
            Path(argv[6]).write_bytes(b"mock-aiff")
            return process

        try:
            renderer = SayRenderer(render_directory)
            with patch("euterpe.voice_engine.subprocess.Popen", side_effect=fake_popen) as popen:
                result = renderer.render("One brief line.", "Fred", destination)
            self.assertEqual(result, destination)
            self.assertEqual(process_holder[0].input, b"One brief line.")
            popen.assert_called_once()
            self.assertEqual(destination.read_bytes(), b"mock-aiff")
            self.assertFalse((render_directory / ".render.partial.aiff").exists())
        finally:
            shutil.rmtree(render_directory, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
