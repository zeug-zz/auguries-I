import os
from pathlib import Path
import secrets
import signal
import stat
import subprocess
import threading
import time
import unittest

from euterpe.mac_say_bridge import PROJECT_ROOT
from euterpe.mac_say_context import TrustedPerformanceContextProvider
from euterpe.mac_say_contracts import (
    Articulation,
    InstalledVoice,
    InstrumentTextScore,
    OperatorConfig,
    RouteKind,
    SpeechRoute,
    VoiceClassification,
)
from euterpe.mac_say_queue import QueueStatus, RenderRequest, SharedSpeechQueue
from euterpe.mac_say_renderer import (
    MacSayRenderer,
    RendererError,
    SAY_EXECUTABLE,
)


class FakeStdin:
    def __init__(self, on_close=None):
        self.payload = bytearray()
        self.closed = False
        self.on_close = on_close

    def write(self, value):
        if self.closed:
            raise BrokenPipeError
        self.payload.extend(value)
        return len(value)

    def flush(self):
        if self.closed:
            raise BrokenPipeError

    def close(self):
        if self.closed:
            return
        self.closed = True
        if self.on_close is not None:
            self.on_close(bytes(self.payload))


class FakeProcess:
    def __init__(
        self,
        pid,
        *,
        ignore_term=False,
        on_stdin_close=None,
        group_survives_leader=False,
    ):
        self.pid = pid
        self.returncode = None
        self._ignore_term = ignore_term
        self._group_survives_leader = group_survives_leader
        self._finished = threading.Event()
        self._lock = threading.Lock()
        self.wait_calls = 0
        self.reaped = False
        self.signals = []
        self.stdin = FakeStdin(on_stdin_close)

    def finish(self, returncode=0):
        with self._lock:
            if self.returncode is not None:
                return
            self.returncode = returncode
            self._finished.set()

    def signal_group(self, selected_signal):
        with self._lock:
            if selected_signal == signal.SIGTERM:
                self.signals.append(selected_signal)
                if not self._ignore_term:
                    self.returncode = -signal.SIGTERM
                    self._finished.set()
            elif selected_signal == signal.SIGKILL:
                self.signals.append(selected_signal)
                if self.returncode is None:
                    self.returncode = -signal.SIGKILL
                    self._finished.set()
            elif selected_signal == 0:
                if self.returncode is None or self._group_survives_leader:
                    return
                raise ProcessLookupError
            else:
                raise AssertionError("unexpected process-group signal")

    def wait(self, timeout=None):
        with self._lock:
            self.wait_calls += 1
        if not self._finished.wait(timeout):
            raise subprocess.TimeoutExpired(SAY_EXECUTABLE, timeout)
        with self._lock:
            self.reaped = True
            return self.returncode


class RendererFixtures(unittest.TestCase):
    def setUp(self):
        self.voice = InstalledVoice(
            "Fixture Enhanced Voice",
            VoiceClassification.ENHANCED,
        )
        self.device = "Fixture Direct Device"
        self.direct_route = SpeechRoute(
            RouteKind.DIRECT,
            intended_device=self.device,
        )
        self.render_root = (
            f"tmp/mac-say/renderer-tests-{secrets.token_hex(6)}"
        )
        self.render_route = SpeechRoute(
            RouteKind.RENDER,
            render_directory=self.render_root,
        )
        self.config = self.make_config(self.direct_route)
        self.clock_now = time.monotonic()

    def tearDown(self):
        directory = PROJECT_ROOT / self.render_root
        if directory.is_symlink():
            directory.unlink()
        elif directory.exists():
            import shutil

            shutil.rmtree(directory)

    def make_config(self, route):
        return OperatorConfig(
            installed_voices=(self.voice,),
            installed_output_devices=(self.device,),
            host_voice_id=self.voice.voice_id,
            instrument_voice_id=self.voice.voice_id,
            host_route=route,
            instrument_route=route,
        )

    def make_request(
        self,
        *,
        request_id="a" * 32,
        route=None,
        text="Say this only through bounded stdin.",
        mode="instrument",
    ):
        return RenderRequest(
            request_id=request_id,
            mode=mode,
            text=text,
            voice=self.voice,
            route=route or self.direct_route,
            context=self.context(),
            expires_at=self.clock_now + 30.0,
            generation=0,
        )

    @staticmethod
    def context():
        return TrustedPerformanceContextProvider().publish(
            session_id="renderer-test",
            cue_id="cue-one",
            sequence=1,
            state_revision=1,
        )

    @staticmethod
    def permit_gate(factory, activate):
        handle = factory()
        activate(handle)
        return handle

    def process_factory(self, process, calls, *, output_on_close=None):
        def create(argv, **kwargs):
            calls.append((argv, kwargs))
            if output_on_close is not None:
                process.stdin.on_close = output_on_close
            return process

        return create

    def make_renderer(
        self,
        process,
        calls,
        *,
        route=None,
        config=None,
        direct_check=None,
        inventory=None,
        timeout=30.0,
        term_grace=0.03,
        kill_reap=0.03,
    ):
        return MacSayRenderer(
            inventory=inventory or (lambda: config or self.make_config(route or self.direct_route)),
            direct_route_verified=direct_check,
            popen=self.process_factory(process, calls),
            kill_process_group=lambda pid, sig: process.signal_group(sig)
            if sig != 0
            else process.signal_group(0),
            clock=lambda: self.clock_now,
            timeout_seconds=timeout,
            term_grace_seconds=term_grace,
            kill_reap_seconds=kill_reap,
        )

    def wait_for(self, event, message="renderer did not complete"):
        self.assertTrue(event.wait(timeout=2), message)


class MacSayRendererArgvTests(RendererFixtures):
    def test_fixed_direct_argv_uses_exact_inventory_and_bounded_stdin(self):
        text = "Speak --voice Other $(not-a-shell-command)."
        process = FakeProcess(501)
        process.stdin.on_close = lambda _payload: process.finish(0)
        calls = []
        verified = []
        renderer = self.make_renderer(
            process,
            calls,
            direct_check=lambda args: verified.append(args) or True,
        )
        outcomes = []
        completed = threading.Event()
        request = self.make_request(text=text)

        handle = renderer.start(
            request,
            lambda outcome: (outcomes.append(outcome), completed.set()),
            self.permit_gate,
        )
        self.wait_for(completed)

        argv, options = calls[0]
        self.assertEqual(
            argv,
            [
                SAY_EXECUTABLE,
                "-v",
                self.voice.voice_id,
                "-a",
                self.device,
                "-f",
                "-",
            ],
        )
        self.assertNotIn(text, argv)
        self.assertEqual(verified, [tuple(argv)])
        self.assertIs(options["stdin"], subprocess.PIPE)
        self.assertIs(options["stdout"], subprocess.DEVNULL)
        self.assertIs(options["stderr"], subprocess.DEVNULL)
        self.assertIs(options["shell"], False)
        self.assertIs(options["start_new_session"], True)
        self.assertIs(options["close_fds"], True)
        self.assertEqual(options["umask"], 0o077)
        self.assertEqual(bytes(process.stdin.payload), text.encode("utf-8"))
        self.assertEqual(outcomes, ["process_finished"])
        self.assertIsNone(handle.output_path)

    def test_direct_path_fails_closed_without_exact_route_evidence(self):
        process = FakeProcess(502)
        calls = []
        renderer = self.make_renderer(process, calls)

        with self.assertRaises(RendererError) as raised:
            renderer.start(self.make_request(), lambda _outcome: None, self.permit_gate)

        self.assertEqual(raised.exception.code, "direct_route_unverified")
        self.assertEqual(calls, [])

    def test_unbounded_request_text_is_rejected_before_spawn(self):
        process = FakeProcess(508)
        calls = []
        renderer = self.make_renderer(
            process,
            calls,
            direct_check=lambda _args: True,
        )

        with self.assertRaises(RendererError) as raised:
            renderer.start(
                self.make_request(text="x" * 513),
                lambda _outcome: None,
                self.permit_gate,
            )

        self.assertEqual(raised.exception.code, "invalid_render_request")
        self.assertEqual(calls, [])

    def test_unavailable_exact_voice_fails_without_fallback(self):
        process = FakeProcess(503)
        calls = []
        other_voice = InstalledVoice(
            "Different Installed Voice",
            VoiceClassification.ENHANCED,
        )
        changed = OperatorConfig(
            installed_voices=(other_voice,),
            installed_output_devices=(self.device,),
            host_voice_id=other_voice.voice_id,
            instrument_voice_id=other_voice.voice_id,
            host_route=self.direct_route,
            instrument_route=self.direct_route,
        )
        renderer = self.make_renderer(
            process,
            calls,
            config=changed,
            direct_check=lambda _args: True,
        )

        with self.assertRaises(RendererError) as raised:
            renderer.start(self.make_request(), lambda _outcome: None, self.permit_gate)

        self.assertEqual(raised.exception.code, "configured_target_unavailable")
        self.assertEqual(calls, [])

    def test_direct_device_is_rechecked_against_current_inventory(self):
        process = FakeProcess(504)
        calls = []
        other_device = "Other Current Device"
        other_route = SpeechRoute(
            RouteKind.DIRECT,
            intended_device=other_device,
        )
        config = OperatorConfig(
            installed_voices=(self.voice,),
            installed_output_devices=(other_device,),
            host_voice_id=self.voice.voice_id,
            instrument_voice_id=self.voice.voice_id,
            host_route=other_route,
            instrument_route=other_route,
        )
        renderer = self.make_renderer(
            process,
            calls,
            config=config,
            direct_check=lambda _args: True,
        )

        with self.assertRaises(RendererError) as raised:
            renderer.start(self.make_request(), lambda _outcome: None, self.permit_gate)

        self.assertEqual(raised.exception.code, "configured_target_unavailable")
        self.assertEqual(calls, [])

    def test_render_uses_private_request_specific_file_and_keeps_only_success(self):
        request_id = "b" * 32
        request = self.make_request(
            request_id=request_id,
            route=self.render_route,
            text="Render, do not route.",
        )
        process = FakeProcess(505)
        calls = []

        def create(argv, **kwargs):
            calls.append((argv, kwargs))

            def write_partial(_payload):
                output_arg = argv[argv.index("-o") + 1]
                Path(output_arg).write_bytes(b"fixture-render")
                os.chmod(output_arg, 0o600)
                process.finish(0)

            process.stdin.on_close = write_partial
            return process

        renderer = MacSayRenderer(
            lambda: self.make_config(self.render_route),
            popen=create,
            kill_process_group=lambda _pid, _sig: None,
            clock=lambda: self.clock_now,
        )
        outcomes = []
        completed = threading.Event()
        handle = renderer.start(
            request,
            lambda outcome: (outcomes.append(outcome), completed.set()),
            self.permit_gate,
        )
        self.wait_for(completed)

        final_path = PROJECT_ROOT / self.render_root / f"{request_id}.aiff"
        self.assertEqual(
            stat.S_IMODE((PROJECT_ROOT / self.render_root).stat().st_mode),
            0o700,
        )
        argv, options = calls[0]
        self.assertEqual(argv[:3], [SAY_EXECUTABLE, "-v", self.voice.voice_id])
        self.assertEqual(argv[3], "-o")
        self.assertEqual(argv[-2:], ["-f", "-"])
        self.assertNotIn("Render, do not route.", argv)
        self.assertNotIn("-a", argv)
        self.assertIs(options["shell"], False)
        self.assertEqual(Path(handle.output_path), final_path)
        self.assertEqual(final_path.read_bytes(), b"fixture-render")
        self.assertEqual(stat.S_IMODE(final_path.stat().st_mode) & 0o077, 0)
        self.assertFalse(
            (PROJECT_ROOT / self.render_root / f".{request_id}.partial.aiff").exists()
        )
        self.assertFalse(
            (PROJECT_ROOT / self.render_root / f".{request_id}.reserve").exists()
        )
        self.assertEqual(outcomes, ["process_finished"])

    def test_stale_and_existing_render_targets_are_never_overwritten(self):
        directory = PROJECT_ROOT / self.render_root
        directory.mkdir(parents=True, mode=0o700)
        os.chmod(directory, 0o700)
        request_id = "c" * 32
        stale_target = directory / f"{request_id}.aiff"
        stale_target.write_bytes(b"keep-existing")
        os.chmod(stale_target, 0o600)
        process = FakeProcess(506)
        calls = []
        renderer = self.make_renderer(
            process,
            calls,
            route=self.render_route,
        )
        request = self.make_request(request_id=request_id, route=self.render_route)

        with self.assertRaises(RendererError) as raised:
            renderer.start(request, lambda _outcome: None, self.permit_gate)

        self.assertEqual(raised.exception.code, "render_target_exists")
        self.assertEqual(stale_target.read_bytes(), b"keep-existing")
        self.assertEqual(calls, [])
        self.assertFalse((directory / f".{request_id}.reserve").exists())

    def test_stale_partial_or_reservation_artifact_blocks_render(self):
        directory = PROJECT_ROOT / self.render_root
        directory.mkdir(parents=True, mode=0o700)
        os.chmod(directory, 0o700)
        request_id = "e" * 32
        stale_partial = directory / f".{request_id}.partial.aiff"
        stale_partial.write_bytes(b"stale-partial")
        os.chmod(stale_partial, 0o600)
        process = FakeProcess(509)
        calls = []
        renderer = self.make_renderer(process, calls, route=self.render_route)

        with self.assertRaises(RendererError) as raised:
            renderer.start(
                self.make_request(request_id=request_id, route=self.render_route),
                lambda _outcome: None,
                self.permit_gate,
            )

        self.assertEqual(raised.exception.code, "render_target_exists")
        self.assertEqual(stale_partial.read_bytes(), b"stale-partial")
        self.assertFalse((directory / f".{request_id}.reserve").exists())
        self.assertEqual(calls, [])

        stale_partial.unlink()
        reservation = directory / f".{request_id}.reserve"
        reservation.write_bytes(b"stale-reservation")
        os.chmod(reservation, 0o600)
        with self.assertRaises(RendererError) as raised:
            renderer.start(
                self.make_request(request_id=request_id, route=self.render_route),
                lambda _outcome: None,
                self.permit_gate,
            )
        self.assertEqual(raised.exception.code, "render_target_exists")
        self.assertEqual(reservation.read_bytes(), b"stale-reservation")
        self.assertEqual(calls, [])

    def test_render_path_rejects_symlinked_directory(self):
        directory = PROJECT_ROOT / self.render_root
        directory.mkdir(parents=True, mode=0o700)
        os.chmod(directory, 0o700)
        safe_child = directory / "safe"
        safe_child.mkdir(mode=0o700)
        os.chmod(safe_child, 0o700)
        linked_child = directory / "linked"
        linked_child.symlink_to(safe_child, target_is_directory=True)
        route = SpeechRoute(
            RouteKind.RENDER,
            render_directory=f"{self.render_root}/linked",
        )
        process = FakeProcess(507)
        calls = []
        renderer = self.make_renderer(process, calls, route=route)

        with self.assertRaises(RendererError) as raised:
            renderer.start(
                self.make_request(route=route),
                lambda _outcome: None,
                self.permit_gate,
            )

        self.assertEqual(raised.exception.code, "unsafe_render_directory")
        self.assertEqual(calls, [])


class MacSayRendererLifecycleTests(RendererFixtures):
    def make_direct_renderer(self, process, calls, **kwargs):
        return self.make_renderer(
            process,
            calls,
            direct_check=lambda _args: True,
            **kwargs,
        )

    def test_stop_escalates_process_group_and_reaps_child(self):
        process = FakeProcess(601, ignore_term=True)
        calls = []
        renderer = self.make_direct_renderer(process, calls)
        outcomes = []
        completed = threading.Event()
        handle = renderer.start(
            self.make_request(),
            lambda outcome: (outcomes.append(outcome), completed.set()),
            self.permit_gate,
        )

        started_at = time.monotonic()
        handle.cancel()
        elapsed = time.monotonic() - started_at
        self.wait_for(completed)

        self.assertLess(elapsed, 1.0)
        self.assertEqual(process.signals, [signal.SIGTERM, signal.SIGKILL])
        self.assertTrue(process.reaped)
        self.assertEqual(outcomes, ["canceled"])

    def test_stop_kills_remaining_group_after_leader_exits(self):
        process = FakeProcess(
            607,
            group_survives_leader=True,
        )
        calls = []
        renderer = self.make_direct_renderer(process, calls)
        completed = threading.Event()
        outcomes = []
        handle = renderer.start(
            self.make_request(),
            lambda outcome: (outcomes.append(outcome), completed.set()),
            self.permit_gate,
        )

        handle.cancel()
        self.wait_for(completed)

        self.assertTrue(process.reaped)
        self.assertEqual(process.signals, [signal.SIGTERM, signal.SIGKILL])
        self.assertEqual(outcomes, ["canceled"])

    def test_timeout_escalates_then_reaps_and_reports_failure(self):
        process = FakeProcess(602, ignore_term=True)
        calls = []
        renderer = self.make_direct_renderer(
            process,
            calls,
            timeout=0.03,
        )
        outcomes = []
        completed = threading.Event()
        renderer.start(
            self.make_request(),
            lambda outcome: (outcomes.append(outcome), completed.set()),
            self.permit_gate,
        )
        self.wait_for(completed)

        self.assertEqual(process.signals, [signal.SIGTERM, signal.SIGKILL])
        self.assertTrue(process.reaped)
        self.assertEqual(outcomes, ["failed"])

    def test_stop_racing_successful_exit_completes_once_without_orphan(self):
        process = FakeProcess(603)
        calls = []
        renderer = self.make_direct_renderer(process, calls)
        outcomes = []
        completed = threading.Event()
        handle = renderer.start(
            self.make_request(),
            lambda outcome: (outcomes.append(outcome), completed.set()),
            self.permit_gate,
        )
        barrier = threading.Barrier(3)

        def finish():
            barrier.wait()
            process.finish(0)

        def stop():
            barrier.wait()
            handle.cancel()

        finish_thread = threading.Thread(target=finish)
        stop_thread = threading.Thread(target=stop)
        finish_thread.start()
        stop_thread.start()
        barrier.wait()
        finish_thread.join(timeout=2)
        stop_thread.join(timeout=2)
        self.wait_for(completed)

        self.assertFalse(finish_thread.is_alive())
        self.assertFalse(stop_thread.is_alive())
        self.assertEqual(len(outcomes), 1)
        self.assertIn(outcomes[0], {"process_finished", "canceled"})
        self.assertTrue(process.reaped)

    def test_canceled_render_removes_partial_and_never_publishes_final(self):
        request_id = "d" * 32
        request = self.make_request(request_id=request_id, route=self.render_route)
        process = FakeProcess(604, ignore_term=True)
        calls = []

        def create(argv, **kwargs):
            calls.append((argv, kwargs))

            def write_partial(_payload):
                Path(argv[argv.index("-o") + 1]).write_bytes(b"partial-render")

            process.stdin.on_close = write_partial
            return process

        renderer = MacSayRenderer(
            lambda: self.make_config(self.render_route),
            popen=create,
            kill_process_group=lambda pid, sig: process.signal_group(sig)
            if sig != 0
            else process.signal_group(0),
            clock=lambda: self.clock_now,
            term_grace_seconds=0.03,
            kill_reap_seconds=0.03,
        )
        outcomes = []
        completed = threading.Event()
        handle = renderer.start(
            request,
            lambda outcome: (outcomes.append(outcome), completed.set()),
            self.permit_gate,
        )
        handle.cancel()
        self.wait_for(completed)

        directory = PROJECT_ROOT / self.render_root
        self.assertEqual(outcomes, ["canceled"])
        self.assertTrue(process.reaped)
        self.assertFalse((directory / f"{request_id}.aiff").exists())
        self.assertFalse((directory / f".{request_id}.partial.aiff").exists())
        self.assertFalse((directory / f".{request_id}.reserve").exists())

    def test_queue_stop_does_not_replay_and_uses_fenced_renderer(self):
        process = FakeProcess(605, ignore_term=True)
        calls = []
        context_source = TrustedPerformanceContextProvider()
        context = context_source.publish(
            session_id="renderer-queue",
            cue_id="cue-one",
            sequence=1,
            state_revision=1,
        )
        renderer = self.make_direct_renderer(process, calls)
        queue = SharedSpeechQueue(
            self.make_config(self.direct_route),
            context_source=context_source,
            route_verified=lambda _mode, _route: True,
            worker=renderer,
        )
        try:
            self.assertTrue(
                queue.arm_mode("instrument", self.direct_route, context)
            )
            result = queue.submit(
                "instrument",
                InstrumentTextScore(
                    Articulation.PLAIN_RECITAL,
                    "One process only.",
                ),
                "one-render-key",
            )
            self.assertEqual(result["status"], "started")
            self.assertEqual(len(calls), 1)

            self.assertTrue(queue.stop())
            self.assertEqual(
                queue.get_status(result["requestId"]),
                QueueStatus.CANCELED.value,
            )
            replay = queue.submit(
                "instrument",
                InstrumentTextScore(
                    Articulation.PLAIN_RECITAL,
                    "This must not replay.",
                ),
                "one-render-key",
            )
            self.assertEqual(
                replay,
                {"status": "rejected", "code": "duplicate_request"},
            )
            self.assertEqual(len(calls), 1)
            self.assertTrue(process.reaped)
        finally:
            queue.close()

    def test_context_stop_between_reservation_and_launch_spawns_nothing(self):
        inventory_entered = threading.Event()
        release_inventory = threading.Event()
        process = FakeProcess(606)
        calls = []
        context_source = TrustedPerformanceContextProvider()
        context = context_source.publish(
            session_id="renderer-stale",
            cue_id="cue-one",
            sequence=1,
            state_revision=1,
        )

        def current_inventory():
            inventory_entered.set()
            if not release_inventory.wait(timeout=2):
                raise RuntimeError("test inventory gate timed out")
            return self.make_config(self.direct_route)

        renderer = MacSayRenderer(
            current_inventory,
            direct_route_verified=lambda _args: True,
            popen=self.process_factory(process, calls),
            kill_process_group=lambda _pid, _sig: None,
        )
        queue = SharedSpeechQueue(
            self.make_config(self.direct_route),
            context_source=context_source,
            route_verified=lambda _mode, _route: True,
            worker=renderer,
        )
        submission = []
        try:
            self.assertTrue(
                queue.arm_mode("instrument", self.direct_route, context)
            )
            thread = threading.Thread(
                target=lambda: submission.append(
                    queue.submit(
                        "instrument",
                        InstrumentTextScore(
                            Articulation.PLAIN_RECITAL,
                            "Must remain unspoken.",
                        ),
                        "stale-before-launch",
                    )
                )
            )
            thread.start()
            self.assertTrue(inventory_entered.wait(timeout=1))
            request = queue.active_request
            self.assertIsNotNone(request)
            self.assertNotIn(
                QueueStatus.STARTED.value,
                [
                    event.status.value
                    for event in queue.status_events
                    if event.request_id == request.request_id
                ],
            )

            self.assertTrue(queue.stop())
            release_inventory.set()
            thread.join(timeout=2)
            self.assertFalse(thread.is_alive())

            self.assertEqual(len(calls), 0)
            self.assertEqual(len(submission), 1)
            self.assertEqual(submission[0]["status"], QueueStatus.CANCELED.value)
            self.assertIsNone(queue.active_request)
        finally:
            release_inventory.set()
            queue.close()

    def test_context_invalidation_before_spawn_fences_stale_reservation(self):
        inventory_entered = threading.Event()
        release_inventory = threading.Event()
        process = FakeProcess(608)
        calls = []
        context_source = TrustedPerformanceContextProvider()
        context = context_source.publish(
            session_id="renderer-context-fence",
            cue_id="cue-one",
            sequence=1,
            state_revision=1,
        )

        def current_inventory():
            inventory_entered.set()
            if not release_inventory.wait(timeout=2):
                raise RuntimeError("test inventory gate timed out")
            return self.make_config(self.direct_route)

        renderer = MacSayRenderer(
            current_inventory,
            direct_route_verified=lambda _args: True,
            popen=self.process_factory(process, calls),
            kill_process_group=lambda _pid, _sig: None,
        )
        queue = SharedSpeechQueue(
            self.make_config(self.direct_route),
            context_source=context_source,
            route_verified=lambda _mode, _route: True,
            worker=renderer,
        )
        submission = []
        try:
            self.assertTrue(
                queue.arm_mode("instrument", self.direct_route, context)
            )
            thread = threading.Thread(
                target=lambda: submission.append(
                    queue.submit(
                        "instrument",
                        InstrumentTextScore(
                            Articulation.PLAIN_RECITAL,
                            "Stale context must not launch.",
                        ),
                        "stale-context-launch",
                    )
                )
            )
            thread.start()
            self.assertTrue(inventory_entered.wait(timeout=1))

            context_source.publish(
                session_id="renderer-context-fence",
                cue_id="cue-two",
                sequence=2,
                state_revision=2,
            )
            self.assertIsNone(queue.active_request)
            release_inventory.set()
            thread.join(timeout=2)

            self.assertFalse(thread.is_alive())
            self.assertEqual(calls, [])
            self.assertEqual(len(submission), 1)
            self.assertEqual(submission[0]["status"], QueueStatus.CANCELED.value)
        finally:
            release_inventory.set()
            queue.close()


if __name__ == "__main__":
    unittest.main()
