import secrets
import shutil
import threading
import unittest
from dataclasses import replace

from euterpe.mac_say_bridge import (
    BridgeClient,
    BridgeRole,
    DEFAULT_RUNTIME_DIR,
    MacSayBridge,
    PROJECT_ROOT,
)
from euterpe.mac_say_context import TrustedPerformanceContextProvider
from euterpe.mac_say_contracts import (
    Articulation,
    HostDraft,
    InstalledVoice,
    InstrumentPhonemeScore,
    InstrumentTextScore,
    OperatorConfig,
    RouteKind,
    SpeechRoute,
    VoiceClassification,
)
from euterpe.mac_say_presets import PRESET_VERSION
from euterpe.mac_say_queue import (
    QueueStatus,
    REQUEST_TIMEOUT_SECONDS,
    RenderRequest,
    SharedSpeechQueue,
)


class FakeClock:
    def __init__(self, now=100.0):
        self.now = now

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class _ScheduledCall:
    def __init__(self, deadline, callback):
        self.deadline = deadline
        self.callback = callback
        self.cancelled = False

    def cancel(self):
        self.cancelled = True


class ManualDeadlineScheduler:
    def __init__(self, clock):
        self.clock = clock
        self.calls = []

    def __call__(self, deadline, callback, _now):
        call = _ScheduledCall(deadline, callback)
        self.calls.append(call)
        return call.cancel

    def fire_due(self):
        for call in tuple(self.calls):
            if not call.cancelled and self.clock.now >= call.deadline:
                call.cancelled = True
                call.callback()


class FakeRenderHandle:
    def __init__(self):
        self.cancel_count = 0

    def cancel(self):
        self.cancel_count += 1


class FakeWorker:
    def __init__(self):
        self.jobs = []

    def start(self, request, completion, start_gate):
        handle = FakeRenderHandle()
        self.jobs.append((request, completion, handle))
        launched = start_gate(lambda: handle, lambda _handle: None)
        if launched is None:
            handle.cancel()
            raise RuntimeError("test start was fenced")
        return launched

    def complete(self, index, outcome="process_finished"):
        _request, completion, _handle = self.jobs[index]
        return completion(outcome)


class BlockingFirstWorker(FakeWorker):
    """Hold the first start call to exercise reservation/cancellation races."""

    def __init__(self):
        super().__init__()
        self.first_started = threading.Event()
        self.release_first = threading.Event()
        self._start_lock = threading.Lock()
        self.start_count = 0

    def start(self, request, completion, start_gate):
        with self._start_lock:
            self.start_count += 1
            call_number = self.start_count
            handle = FakeRenderHandle()
            self.jobs.append((request, completion, handle))
        if call_number == 1:
            self.first_started.set()
            if not self.release_first.wait(timeout=2):
                raise RuntimeError("test worker start was not released")
        launched = start_gate(lambda: handle, lambda _handle: None)
        if launched is None:
            handle.cancel()
            raise RuntimeError("test start was fenced")
        return launched


class NonNotifyingContextSource:
    def __init__(self, snapshot):
        self.snapshot = snapshot

    def current_snapshot(self):
        return self.snapshot


class MacSayQueueTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.scheduler = ManualDeadlineScheduler(self.clock)
        self.context_source = TrustedPerformanceContextProvider()
        self.context = self.context_source.publish(
            session_id="queue-session",
            cue_id="cue-one",
            sequence=1,
            state_revision=1,
        )
        self.host_route = SpeechRoute(
            RouteKind.DIRECT,
            intended_device="BlackHole 2ch",
        )
        self.instrument_route = SpeechRoute(
            RouteKind.RENDER,
            render_directory="tmp/mac-say/instrument",
        )
        self.changed_instrument_route = SpeechRoute(
            RouteKind.RENDER,
            render_directory="tmp/mac-say/instrument-next",
        )
        self.voice = InstalledVoice(
            "Samantha",
            VoiceClassification.ENHANCED,
        )
        self.config = OperatorConfig(
            installed_voices=(self.voice,),
            installed_output_devices=("BlackHole 2ch",),
            host_voice_id="Samantha",
            instrument_voice_id="Samantha",
            host_route=self.host_route,
            instrument_route=self.instrument_route,
        )
        self.verified_routes = {
            ("host", self.host_route),
            ("instrument", self.instrument_route),
            ("instrument", self.changed_instrument_route),
        }
        self.worker = FakeWorker()
        self.queue = self.make_queue()

    def tearDown(self):
        self.queue.close()

    def make_queue(
        self,
        *,
        config=None,
        context_source=None,
        worker=None,
        preset_voice_verified=None,
        deduplication_capacity=256,
    ):
        return SharedSpeechQueue(
            self.config if config is None else config,
            context_source=(
                self.context_source if context_source is None else context_source
            ),
            route_verified=lambda mode, route: (
                mode,
                route,
            )
            in self.verified_routes,
            # This is explicit test-only route-separation evidence. Production
            # code supplies no such verifier and remains mutually exclusive.
            routes_separated=lambda _first, _second: True,
            worker=self.worker if worker is None else worker,
            preset_voice_verified=preset_voice_verified,
            clock=self.clock,
            deadline_scheduler=self.scheduler,
            deduplication_capacity=deduplication_capacity,
        )

    def arm(self, mode):
        route = (
            self.host_route if mode == "host" else self.instrument_route
        )
        self.assertTrue(self.queue.arm_mode(mode, route, self.context))

    @staticmethod
    def recital(text):
        return InstrumentTextScore(Articulation.PLAIN_RECITAL, text)

    def submit_instrument(self, key, text="A short scored line."):
        return self.queue.submit("instrument", self.recital(text), key)

    def event_statuses(self, request_id):
        return [
            event.status.value
            for event in self.queue.status_events
            if event.request_id == request_id
        ]

    def test_default_queue_has_no_config_context_or_route_proof(self):
        default_queue = SharedSpeechQueue()
        try:
            self.assertFalse(default_queue.bridge_readiness())
            result = default_queue.submit(
                "host", HostDraft("Not ready."), "unconfigured-request"
            )
            self.assertEqual(result["status"], "unready")
            self.assertEqual(default_queue.status_events, ())
        finally:
            default_queue.close()

    def test_shared_slots_are_bounded_and_busy_never_overwrites(self):
        self.arm("instrument")

        active = self.submit_instrument("request-active")
        waiting = self.submit_instrument("request-waiting")
        active_id = active["requestId"]
        waiting_id = waiting["requestId"]
        active_request = self.queue.active_request
        waiting_request = self.queue.waiting_request
        third = self.submit_instrument("request-third")
        retry = self.submit_instrument("request-third")

        self.assertEqual(active["status"], "started")
        self.assertEqual(waiting["status"], "queued")
        self.assertEqual(third, {"status": "busy", "code": "queue_full"})
        self.assertEqual(
            retry, {"status": "busy", "code": "queue_full"}
        )
        self.assertEqual(self.queue.active_request, active_request)
        self.assertEqual(self.queue.waiting_request, waiting_request)
        self.assertEqual(active_request.request_id, active_id)
        self.assertEqual(waiting_request.request_id, waiting_id)
        self.assertEqual(len(self.worker.jobs), 1)
        self.assertEqual(
            self.event_statuses(waiting_id),
            ["submitted", "accepted", "queued"],
        )

    def test_host_waits_for_full_one_use_approval_then_promotes(self):
        self.arm("instrument")
        self.arm("host")
        active = self.submit_instrument("active-before-host")
        host_result = self.queue.submit(
            "host",
            HostDraft("Exact text shown to the operator."),
            "host-review-key",
        )
        review = self.queue.current_host_review()
        self.assertIsNotNone(review)
        self.assertEqual(host_result["status"], "awaiting_approval")
        self.assertEqual(
            self.event_statuses(host_result["requestId"]),
            ["submitted", "accepted", "awaiting_approval"],
        )

        changed_text = replace(review, text="Changed after review.")
        self.assertFalse(self.queue.consume_host_approval(changed_text))
        self.assertTrue(self.queue.consume_host_approval(replace(review)))
        self.assertEqual(
            self.queue.get_status(host_result["requestId"]), "approved"
        )
        self.assertIsNone(self.queue.current_host_review())
        self.assertEqual(len(self.worker.jobs), 1)

        self.worker.complete(0)
        self.assertEqual(len(self.worker.jobs), 2)
        host_job = self.worker.jobs[1][0]
        self.assertIsInstance(host_job, RenderRequest)
        self.assertEqual(host_job.host_review, review)
        self.assertEqual(host_job.text, review.text)
        self.assertEqual(
            self.queue.get_status(host_result["requestId"]), "started"
        )
        self.worker.complete(1)
        self.assertIn(
            "process_finished",
            self.event_statuses(host_result["requestId"]),
        )
        self.assertNotIn(
            "completed", self.event_statuses(host_result["requestId"])
        )
        self.assertEqual(self.queue.get_status(active["requestId"]), "process_finished")

    def test_expiry_is_rechecked_before_waiting_work_can_start(self):
        self.arm("instrument")
        first = self.submit_instrument("deadline-active")
        second = self.submit_instrument("deadline-waiting")
        self.assertEqual(
            self.queue.active_request.expires_at,
            self.clock.now + REQUEST_TIMEOUT_SECONDS,
        )

        # Simulate a delayed timer: completion itself must recheck the same
        # absolute deadline before promoting the waiting item.
        self.clock.advance(REQUEST_TIMEOUT_SECONDS)
        self.worker.complete(0)

        self.assertEqual(len(self.worker.jobs), 1)
        self.assertIsNone(self.queue.active_request)
        self.assertIsNone(self.queue.waiting_request)
        self.assertEqual(
            self.event_statuses(first["requestId"])[-1], "expired"
        )
        self.assertEqual(
            self.event_statuses(second["requestId"])[-1], "expired"
        )

    def test_fake_clock_deadline_cancels_active_work_and_host_review(self):
        self.arm("instrument")
        active = self.submit_instrument("active-expires")
        handle = self.worker.jobs[0][2]
        self.clock.advance(REQUEST_TIMEOUT_SECONDS)
        self.scheduler.fire_due()

        self.assertEqual(handle.cancel_count, 1)
        self.assertEqual(self.queue.get_status(active["requestId"]), "expired")
        self.assertFalse(self.worker.complete(0))

        host_only = self.make_queue(worker=FakeWorker())
        try:
            self.assertTrue(host_only.arm_mode("host", self.host_route, self.context))
            pending = host_only.submit(
                "host", HostDraft("Approval expires."), "pending-host-key"
            )
            self.assertEqual(pending["status"], "awaiting_approval")
            self.clock.advance(REQUEST_TIMEOUT_SECONDS)
            self.scheduler.fire_due()
            self.assertIsNone(host_only.current_host_review())
            self.assertEqual(
                host_only.get_status(pending["requestId"]), "expired"
            )
        finally:
            host_only.close()

    def test_context_change_cancels_slots_and_fences_late_completion(self):
        self.arm("instrument")
        active = self.submit_instrument("stale-active")
        waiting = self.submit_instrument("stale-waiting")
        active_handle = self.worker.jobs[0][2]

        self.context_source.publish(
            session_id="queue-session",
            cue_id="cue-two",
            sequence=2,
            state_revision=2,
        )

        self.assertEqual(active_handle.cancel_count, 1)
        self.assertIsNone(self.queue.active_request)
        self.assertIsNone(self.queue.waiting_request)
        self.assertFalse(self.worker.complete(0, "process_finished"))
        self.assertEqual(
            self.event_statuses(active["requestId"])[-1], "canceled"
        )
        self.assertEqual(
            self.event_statuses(waiting["requestId"])[-1], "canceled"
        )
        self.assertNotIn(
            "process_finished", self.event_statuses(active["requestId"])
        )

    def test_freshness_is_rechecked_without_notification_before_dispatch(self):
        source = NonNotifyingContextSource(self.context)
        worker = FakeWorker()
        queue = self.make_queue(context_source=source, worker=worker)
        try:
            self.assertTrue(
                queue.arm_mode("instrument", self.instrument_route, self.context)
            )
            active = queue.submit(
                "instrument", self.recital("Active."), "quiet-active"
            )
            waiting = queue.submit(
                "instrument", self.recital("Waiting."), "quiet-waiting"
            )
            source.snapshot = replace(
                self.context,
                cue_id="cue-stale",
                sequence=2,
                state_revision=2,
            )

            self.assertFalse(worker.complete(0, "process_finished"))
            self.assertEqual(len(worker.jobs), 1)
            statuses = [
                event.status.value
                for event in queue.status_events
                if event.request_id in {active["requestId"], waiting["requestId"]}
            ]
            self.assertEqual(statuses.count("canceled"), 2)
            self.assertNotIn("process_finished", statuses)
        finally:
            queue.close()

    def test_late_context_notification_cannot_cancel_new_context_work(self):
        delayed_notifications = []
        self.context_source.subscribe(delayed_notifications.append)
        self.context_source.publish(
            session_id="queue-session",
            cue_id="cue-two",
            sequence=2,
            state_revision=2,
        )
        cue_two = self.context_source.current_snapshot()
        self.assertTrue(
            self.queue.arm_mode("instrument", self.instrument_route, cue_two)
        )
        self.queue.submit(
            "instrument", self.recital("Cue two."), "cue-two-work"
        )

        self.context_source.publish(
            session_id="queue-session",
            cue_id="cue-three",
            sequence=3,
            state_revision=3,
        )
        cue_three = self.context_source.current_snapshot()
        self.assertTrue(
            self.queue.arm_mode("instrument", self.instrument_route, cue_three)
        )
        current = self.queue.submit(
            "instrument", self.recital("Current cue."), "cue-three-work"
        )
        handle = self.worker.jobs[-1][2]
        self.assertEqual(current["status"], "started")

        # Re-deliver the earlier C1 -> C2 notification after C3 is already
        # current. The queue must consult the trusted source, not the old event.
        self.queue._context_invalidated(delayed_notifications[0])
        self.assertEqual(
            self.queue.active_request.request_id, current["requestId"]
        )
        self.assertEqual(handle.cancel_count, 0)

    def test_admitted_keys_survive_expiry_stop_reset_and_rearm(self):
        self.arm("instrument")
        expired = self.submit_instrument("expired-replay-key")
        self.clock.advance(REQUEST_TIMEOUT_SECONDS)
        self.scheduler.fire_due()
        self.assertEqual(
            self.queue.get_status(expired["requestId"]), "expired"
        )

        self.queue.reset()
        self.assertTrue(
            self.queue.arm_mode(
                "instrument", self.instrument_route, self.context
            )
        )
        replay_after_expiry_and_reset = self.submit_instrument(
            "expired-replay-key"
        )
        self.assertEqual(
            replay_after_expiry_and_reset,
            {"status": "rejected", "code": "duplicate_request"},
        )

        stopped = self.submit_instrument("stopped-replay-key")
        stopped_handle = self.worker.jobs[-1][2]
        self.assertEqual(stopped["status"], "started")
        self.assertTrue(self.queue.stop())
        self.assertEqual(stopped_handle.cancel_count, 1)

        self.assertTrue(
            self.queue.arm_mode(
                "instrument", self.instrument_route, self.context
            )
        )
        replay_after_stop = self.submit_instrument("stopped-replay-key")
        self.assertEqual(
            replay_after_stop,
            {"status": "rejected", "code": "duplicate_request"},
        )
        self.assertEqual(len(self.worker.jobs), 2)

    def test_duplicate_concurrent_dispatch_and_cancelled_start_cannot_touch_new_work(self):
        worker = BlockingFirstWorker()
        queue = self.make_queue(worker=worker)
        try:
            self.assertTrue(
                queue.arm_mode(
                    "instrument", self.instrument_route, self.context
                )
            )
            first_results = []
            submit_thread = threading.Thread(
                target=lambda: first_results.append(
                    queue.submit(
                        "instrument",
                        self.recital("Reserved first start."),
                        "reserved-first",
                    )
                )
            )
            submit_thread.start()
            self.assertTrue(worker.first_started.wait(timeout=1))

            # STARTED is the reservation: a second dispatcher cannot call the
            # worker for this same active entry.
            queue._dispatch_active()
            self.assertEqual(worker.start_count, 1)
            first_handle = worker.jobs[0][2]

            self.assertTrue(queue.stop())
            second = queue.submit(
                "instrument",
                self.recital("New work after Stop."),
                "new-after-stop",
            )
            self.assertEqual(second["status"], "started")
            self.assertEqual(worker.start_count, 2)
            second_id = second["requestId"]

            worker.release_first.set()
            submit_thread.join(timeout=2)
            self.assertFalse(submit_thread.is_alive())
            self.assertEqual(len(first_results), 1)
            self.assertEqual(first_handle.cancel_count, 1)
            self.assertEqual(queue.active_request.request_id, second_id)

            # A completion from the canceled reservation is stale and cannot
            # finish or replace the newer request.
            self.assertFalse(worker.complete(0, "process_finished"))
            self.assertEqual(queue.get_status(second_id), "started")
            self.assertNotIn(
                "process_finished",
                self.event_statuses(second_id),
            )
            self.assertTrue(worker.complete(1, "process_finished"))
            self.assertEqual(queue.get_status(second_id), "process_finished")
        finally:
            worker.release_first.set()
            queue.close()

    def test_full_queue_does_not_consume_deduplication_capacity(self):
        worker = FakeWorker()
        queue = self.make_queue(
            worker=worker,
            deduplication_capacity=3,
        )
        try:
            self.assertTrue(
                queue.arm_mode(
                    "instrument", self.instrument_route, self.context
                )
            )
            first = queue.submit(
                "instrument", self.recital("First."), "busy-first"
            )
            second = queue.submit(
                "instrument", self.recital("Second."), "busy-second"
            )
            busy = queue.submit(
                "instrument", self.recital("Not admitted."), "busy-third"
            )
            self.assertEqual(first["status"], "started")
            self.assertEqual(second["status"], "queued")
            self.assertEqual(busy, {"status": "busy", "code": "queue_full"})

            self.assertTrue(worker.complete(0))
            self.assertTrue(worker.complete(1))
            third = queue.submit(
                "instrument", self.recital("Third."), "busy-third"
            )
            self.assertEqual(third["status"], "started")
            capacity_full = queue.submit(
                "instrument", self.recital("Fourth."), "busy-fourth"
            )
            self.assertEqual(
                capacity_full,
                {"status": "busy", "code": "deduplication_capacity"},
            )
        finally:
            queue.close()

    def test_route_change_disarms_and_cancels_route_bound_work(self):
        self.arm("instrument")
        active = self.submit_instrument("route-active")
        waiting = self.submit_instrument("route-waiting")
        handle = self.worker.jobs[0][2]

        self.assertTrue(
            self.queue.configure_route(
                "instrument", self.changed_instrument_route
            )
        )

        self.assertEqual(self.queue.current_route("instrument"), self.changed_instrument_route)
        self.assertFalse(self.queue.is_mode_ready("instrument"))
        self.assertEqual(handle.cancel_count, 1)
        self.assertIsNone(self.queue.active_request)
        self.assertIsNone(self.queue.waiting_request)
        self.assertEqual(self.event_statuses(active["requestId"])[-1], "canceled")
        self.assertEqual(self.event_statuses(waiting["requestId"])[-1], "canceled")

    def test_deduplication_capacity_fails_closed_without_evicting_live_keys(self):
        worker = FakeWorker()
        queue = self.make_queue(
            worker=worker,
            deduplication_capacity=1,
        )
        try:
            self.assertTrue(
                queue.arm_mode(
                    "instrument", self.instrument_route, self.context
                )
            )
            accepted = queue.submit(
                "instrument", self.recital("First."), "first-key"
            )
            self.assertEqual(accepted["status"], "started")
            self.assertTrue(worker.complete(0))
            full = queue.submit(
                "instrument", self.recital("Second."), "second-key"
            )
            duplicate = queue.submit(
                "instrument", self.recital("Changed payload."), "first-key"
            )

            self.assertEqual(
                full, {"status": "busy", "code": "deduplication_capacity"}
            )
            self.assertEqual(
                duplicate,
                {"status": "rejected", "code": "duplicate_request"},
            )
            self.assertIsNone(queue.waiting_request)
            self.assertEqual(len(worker.jobs), 1)
        finally:
            queue.close()

    def test_expressive_preset_verification_is_bound_to_articulation(self):
        expressive = InstrumentTextScore(
            Articulation.LEAP_FALL, "A candidate."
        )
        self.arm("instrument")
        rejected = self.queue.submit(
            "instrument", expressive, "unverified-preset"
        )
        self.assertEqual(
            rejected, {"status": "rejected", "code": "preset_unverified"}
        )

        checks = []
        verified_worker = FakeWorker()

        def verify_only_leap_fall(voice, articulation, version):
            checks.append((voice.voice_id, articulation, version))
            return (
                voice.voice_id == "Samantha"
                and articulation is Articulation.LEAP_FALL
                and version == PRESET_VERSION
            )

        verified_queue = self.make_queue(
            worker=verified_worker,
            preset_voice_verified=verify_only_leap_fall,
        )
        try:
            self.assertTrue(
                verified_queue.arm_mode(
                    "instrument", self.instrument_route, self.context
                )
            )
            accepted = verified_queue.submit(
                "instrument", expressive, "verified-preset"
            )
            self.assertEqual(accepted["status"], "started")
            admitted_articulation_checks = tuple(checks)
            self.assertEqual(
                verified_queue.submit(
                    "instrument",
                    InstrumentPhonemeScore(
                        Articulation.SUSTAINED_VOWEL, "a"
                    ),
                    "unverified-vowel",
                ),
                {"status": "rejected", "code": "preset_unverified"},
            )
            self.assertEqual(
                verified_queue.submit(
                    "instrument",
                    InstrumentPhonemeScore(
                        Articulation.CONSONANT_NOISE, "s"
                    ),
                    "unverified-consonant",
                ),
                {"status": "rejected", "code": "preset_unverified"},
            )
            self.assertGreaterEqual(len(checks), 2)
            self.assertTrue(
                all(
                    voice_id == "Samantha"
                    and version == PRESET_VERSION
                    for voice_id, articulation, version in checks
                )
            )
            self.assertTrue(admitted_articulation_checks)
            self.assertTrue(
                all(
                    articulation is Articulation.LEAP_FALL
                    for _voice_id, articulation, _version
                    in admitted_articulation_checks
                )
            )
            self.assertEqual(
                {articulation for _voice_id, articulation, _version in checks},
                {
                    Articulation.LEAP_FALL,
                    Articulation.SUSTAINED_VOWEL,
                    Articulation.CONSONANT_NOISE,
                },
            )
        finally:
            verified_queue.close()

    def test_expressive_preset_verification_is_rechecked_before_start(self):
        checks = []

        def allow_only_initial_admission(_voice, articulation, version):
            checks.append((articulation, version))
            return len(checks) == 1

        worker = FakeWorker()
        queue = self.make_queue(
            worker=worker,
            preset_voice_verified=allow_only_initial_admission,
        )
        try:
            self.assertTrue(
                queue.arm_mode(
                    "instrument", self.instrument_route, self.context
                )
            )
            result = queue.submit(
                "instrument",
                InstrumentTextScore(
                    Articulation.LEAP_FALL, "Candidate line."
                ),
                "preset-recheck",
            )
            self.assertEqual(result["status"], "canceled")
            self.assertEqual(
                checks,
                [
                    (Articulation.LEAP_FALL, PRESET_VERSION),
                    (Articulation.LEAP_FALL, PRESET_VERSION),
                ],
            )
            self.assertEqual(worker.jobs, [])
        finally:
            queue.close()

    def test_queue_key_replay_protection_ends_at_bridge_session_boundary(self):
        self.queue.arm_mode(
            "instrument", self.instrument_route, self.context
        )
        runtime_dir = DEFAULT_RUNTIME_DIR / f"q{secrets.token_hex(3)}"
        runtime_path = PROJECT_ROOT / runtime_dir
        bridge = MacSayBridge(
            runtime_dir=runtime_dir,
            caller_handlers=self.queue.caller_handlers,
            readiness=self.queue.bridge_readiness,
            session_lifecycle=self.queue.bridge_session_changed,
        )
        try:
            bridge.start()
            self.assertFalse(self.queue.bridge_readiness())
            client = BridgeClient(
                BridgeRole.CALLER, runtime_dir=runtime_dir, timeout=1.0
            )
            not_ready = client.request(
                {
                    "op": "instrument_gesture",
                    "idempotencyKey": "session-replay-key",
                    "content": {
                        "articulation": "plain_recital",
                        "text": "No default readiness.",
                    },
                }
            )
            self.assertEqual(not_ready["status"], "unready")
            self.assertEqual(self.worker.jobs, [])

            self.assertTrue(
                self.queue.arm_mode(
                    "instrument", self.instrument_route, self.context
                )
            )
            started = client.request(
                {
                    "op": "instrument_gesture",
                    "idempotencyKey": "session-replay-key",
                    "content": {
                        "articulation": "plain_recital",
                        "text": "Bound to this bridge session.",
                    },
                }
            )
            self.assertEqual(started["status"], "started")
            handle = self.worker.jobs[0][2]
            bridge.close()
            self.assertEqual(handle.cancel_count, 1)
            self.assertIsNone(self.queue.active_request)

            bridge.start()
            self.assertFalse(self.queue.bridge_readiness())
            self.assertTrue(
                self.queue.arm_mode(
                    "instrument", self.instrument_route, self.context
                )
            )
            old_session_key_in_new_session = client.request(
                {
                    "op": "instrument_gesture",
                    "idempotencyKey": "session-replay-key",
                    "content": {
                        "articulation": "plain_recital",
                        "text": "The queue scopes keys to the new session.",
                    },
                }
            )
            self.assertEqual(old_session_key_in_new_session["status"], "started")
            self.assertEqual(len(self.worker.jobs), 2)
        finally:
            bridge.close()
            if runtime_path.is_symlink():
                runtime_path.unlink()
            elif runtime_path.exists():
                shutil.rmtree(runtime_path)


if __name__ == "__main__":
    unittest.main()
