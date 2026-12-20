import http.client
import json
import math
import threading
import unittest

from euterpe.voice_bridge import (
    DEFAULT_DEADLINE_SECONDS,
    POST_COMPLETION_GAP_SECONDS,
    SESSION_LEASE_SECONDS,
    START_TIMEOUT_SECONDS,
    create_server,
)


class FakeClock:
    def __init__(self):
        self.monotonic_value = 100.0
        self.wall_value = 1_800_000_000.0

    def monotonic(self):
        return self.monotonic_value

    def wall(self):
        return self.wall_value

    def advance(self, seconds):
        self.monotonic_value += seconds
        self.wall_value += seconds


class VoiceBridgeHTTPTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.server = create_server(
            port=0,
            monotonic_clock=self.clock.monotonic,
            wall_clock=self.clock.wall,
        )
        self.port = self.server.server_address[1]
        self.origin = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def request(
        self,
        method,
        path,
        payload=None,
        *,
        origin=None,
        host=None,
        raw_body=None,
        content_type="application/json",
        extra_headers=None,
    ):
        headers = {
            "Host": host or f"127.0.0.1:{self.port}",
        }
        if payload is not None or raw_body is not None:
            headers["Content-Type"] = content_type
        if origin is not None:
            headers["Origin"] = origin
        if extra_headers:
            headers.update(extra_headers)
        if raw_body is not None:
            body = raw_body
        elif payload is not None:
            body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        else:
            body = None
        connection = http.client.HTTPConnection(
            "127.0.0.1", self.port, timeout=2
        )
        try:
            connection.request(method, path, body=body, headers=headers)
            response = connection.getresponse()
            response_body = response.read()
            if response_body:
                value = json.loads(response_body.decode("utf-8"))
            else:
                value = None
            return response.status, value, response.getheaders()
        finally:
            connection.close()

    def browser_post(self, path, payload):
        return self.request("POST", path, payload, origin=self.origin)

    def connect(self):
        status, body, _headers = self.browser_post("/browser/connect", {})
        self.assertEqual(status, 201)
        return body["sessionId"]

    def ready(self, session_id, voice_id="voice-selected-by-operator"):
        status, body, _headers = self.browser_post(
            "/browser/ready",
            {"sessionId": session_id, "ready": True, "voiceId": voice_id},
        )
        self.assertEqual(status, 200)
        self.assertTrue(body["ready"])

    def poll(self, session_id, after=0):
        return self.browser_post(
            "/browser/poll", {"sessionId": session_id, "after": after}
        )

    def report(self, session_id, request_id, event):
        return self.browser_post(
            "/browser/event",
            {"sessionId": session_id, "requestId": request_id, "event": event},
        )

    def speak(self, session_id, text="A complete line.", expires_at=None, **extra):
        payload = {"sessionId": session_id, "text": text}
        if expires_at is not None:
            payload["expiresAt"] = expires_at
        payload.update(extra)
        return self.request("POST", "/speak", payload)

    def future_expiry(self, seconds=120):
        return (self.clock.wall() + seconds) * 1000

    def test_idle_speech_is_accepted_and_dispatched_once_with_selected_voice(self):
        session_id = self.connect()
        self.ready(session_id, voice_id="exact-selected-voice")

        status, accepted, _headers = self.speak(session_id, "Speak this once.")

        self.assertEqual(status, 202)
        self.assertEqual(accepted["status"], "accepted")
        self.assertTrue(accepted["requestId"])
        poll_status, delivery, _headers = self.poll(session_id)
        self.assertEqual(poll_status, 200)
        command = delivery["command"]
        self.assertEqual(command["type"], "speak")
        self.assertEqual(command["requestId"], accepted["requestId"])
        self.assertEqual(command["text"], "Speak this once.")
        self.assertEqual(
            command["expiresAt"],
            (self.clock.wall() + DEFAULT_DEADLINE_SECONDS) * 1000,
        )
        self.assertTrue(math.isfinite(command["expiresAt"]))
        # The bridge forwards the explicitly selected ID; it never substitutes
        # a default voice when the browser reports an unrecognized selection.
        self.assertEqual(command["voiceId"], "exact-selected-voice")
        self.assertIsNone(self.poll(session_id, delivery["eventSequence"])[1]["command"])

    def test_queue_is_one_active_plus_one_waiting_and_acknowledges_immediately(self):
        session_id = self.connect()
        self.ready(session_id)
        expires_at = self.future_expiry()

        first_status, first, _headers = self.speak(
            session_id, "active", expires_at=expires_at
        )
        self.assertEqual(first_status, 202)
        self.assertEqual(first["status"], "accepted")
        poll_status, first_delivery, _headers = self.poll(session_id)
        self.assertEqual(poll_status, 200)
        self.assertEqual(first_delivery["command"]["requestId"], first["requestId"])
        self.assertEqual(
            self.report(session_id, first["requestId"], "started")[0], 200
        )

        queued_status, queued, _headers = self.speak(
            session_id, "waiting", expires_at=expires_at
        )
        self.assertEqual(queued_status, 202)
        self.assertEqual(queued["status"], "queued")
        busy_status, busy, _headers = self.speak(
            session_id, "must not be spoken", expires_at=expires_at
        )
        self.assertEqual(busy_status, 429)
        self.assertEqual(busy["status"], "busy")

        _poll_status, snapshot, _headers = self.poll(session_id)
        self.assertIsNone(snapshot["command"])
        self.assertEqual(snapshot["active"]["requestId"], first["requestId"])
        self.assertEqual(snapshot["waiting"]["requestId"], queued["requestId"])
        self.assertEqual(
            [event["state"] for event in snapshot["events"]], ["started", "queued"]
        )

    def test_gap_clock_starts_at_the_matched_completion_event(self):
        session_id = self.connect()
        self.ready(session_id)
        expires_at = self.future_expiry()
        _status, first, _headers = self.speak(
            session_id, "first", expires_at=expires_at
        )
        self.poll(session_id)
        self.report(session_id, first["requestId"], "started")
        _status, second, _headers = self.speak(
            session_id, "second", expires_at=expires_at
        )

        # The first line may be long-running. The gap must not start when the
        # waiting line is admitted or when the active line was dispatched.
        self.clock.advance(4.0)
        self.assertEqual(
            self.report(session_id, first["requestId"], "finished")[0], 200
        )
        self.clock.advance(POST_COMPLETION_GAP_SECONDS - 0.001)
        _status, before_gap, _headers = self.poll(session_id)
        self.assertIsNone(before_gap["command"])
        self.assertTrue(before_gap["gapPending"])

        self.clock.advance(0.001)
        _status, at_gap, _headers = self.poll(session_id)
        self.assertEqual(at_gap["command"]["type"], "speak")
        self.assertEqual(at_gap["command"]["requestId"], second["requestId"])
        self.assertEqual(at_gap["command"]["text"], "second")
        self.assertEqual(at_gap["command"]["expiresAt"], expires_at)
        self.assertTrue(math.isfinite(at_gap["command"]["expiresAt"]))

    def test_expired_admission_queue_and_gap_work_never_dispatch(self):
        session_id = self.connect()
        self.ready(session_id)
        expired_at = self.clock.wall() * 1000 - 1
        expired_status, expired, _headers = self.speak(
            session_id, "already too late", expires_at=expired_at
        )
        self.assertEqual(expired_status, 410)
        self.assertEqual(expired["status"], "expired")

        _status, active, _headers = self.speak(
            session_id, "active", expires_at=self.future_expiry()
        )
        self.poll(session_id)
        self.report(session_id, active["requestId"], "started")
        _status, waiting, _headers = self.speak(
            session_id, "expires while queued", expires_at=self.future_expiry(0.5)
        )
        self.clock.advance(0.6)
        _status, expired_queue, _headers = self.poll(session_id)
        self.assertIsNone(expired_queue["waiting"])
        self.assertIn(
            ("expired", waiting["requestId"]),
            [
                (event["state"], event["requestId"])
                for event in expired_queue["events"]
            ],
        )
        self.report(session_id, active["requestId"], "finished")
        _status, no_waiter, _headers = self.poll(session_id)
        self.assertIsNone(no_waiter["command"])
        self.assertFalse(no_waiter["gapPending"])

        # A separate queued line that is fresh at completion but expires in the
        # authoritative one-second gap is dropped before a later poll dispatches.
        _status, next_active, _headers = self.speak(
            session_id, "next active", expires_at=self.future_expiry()
        )
        self.poll(session_id)
        self.report(session_id, next_active["requestId"], "started")
        _status, gap_waiter, _headers = self.speak(
            session_id, "expires in gap", expires_at=self.future_expiry(0.5)
        )
        self.report(session_id, next_active["requestId"], "finished")
        self.clock.advance(0.6)
        _status, expired_gap, _headers = self.poll(session_id)
        self.assertIsNone(expired_gap["command"])
        self.assertIsNone(expired_gap["waiting"])
        self.assertFalse(expired_gap["gapPending"])
        self.assertIn(
            ("expired", gap_waiter["requestId"]),
            [
                (event["state"], event["requestId"])
                for event in expired_gap["events"]
            ],
        )
        self.clock.advance(POST_COMPLETION_GAP_SECONDS)
        self.assertIsNone(self.poll(session_id)[1]["command"])

        # An accepted idle line also has to be fresh at actual browser
        # dispatch. If it expires before polling, it must not be sent.
        _status, not_dispatched, _headers = self.speak(
            session_id, "expires before first dispatch", expires_at=self.future_expiry(0.5)
        )
        _status, promoted, _headers = self.speak(
            session_id, "fresh request after expired idle line", expires_at=self.future_expiry()
        )
        self.clock.advance(0.6)
        _status, fresh_delivery, _headers = self.poll(session_id)
        self.assertEqual(fresh_delivery["command"]["requestId"], promoted["requestId"])
        self.assertNotEqual(
            fresh_delivery["command"]["requestId"], not_dispatched["requestId"]
        )
        self.assertIn(
            ("expired", not_dispatched["requestId"]),
            [
                (event["state"], event["requestId"])
                for event in fresh_delivery["events"]
            ],
        )

    def test_default_dispatch_deadline_expires_waiting_work(self):
        session_id = self.connect()
        self.ready(session_id)
        _status, active, _headers = self.speak(
            session_id, "long active line", expires_at=self.future_expiry(120)
        )
        self.poll(session_id)
        self.report(session_id, active["requestId"], "started")
        _status, waiting, _headers = self.speak(session_id, "short-lived waiting line")

        for _step in range(int(DEFAULT_DEADLINE_SECONDS / 10)):
            self.clock.advance(10)
            _status, latest, _headers = self.poll(session_id)
        self.assertIsNone(latest["waiting"])
        self.assertIsNone(latest["command"])
        self.assertIn(
            ("expired", waiting["requestId"]),
            [
                (event["state"], event["requestId"])
                for event in latest["events"]
            ],
        )

    def test_stop_during_active_speech_clears_work_and_fences_next_speak(self):
        session_id = self.connect()
        self.ready(session_id)
        _status, active, _headers = self.speak(
            session_id, "active", expires_at=self.future_expiry()
        )
        self.poll(session_id)  # The browser has received the active command.
        self.report(session_id, active["requestId"], "started")
        _status, waiting, _headers = self.speak(
            session_id, "waiting", expires_at=self.future_expiry()
        )

        stop_status, stopped, _headers = self.request("POST", "/stop", {})
        self.assertEqual(stop_status, 200)
        self.assertTrue(stopped["cancelPending"])
        self.assertEqual(stopped["cancel"]["requestId"], active["requestId"])
        _status, cleared, _headers = self.poll(session_id)
        self.assertIsNone(cleared["active"])
        self.assertIsNone(cleared["waiting"])
        self.assertTrue(cleared["command"])
        self.assertEqual(cleared["command"]["type"], "cancel")
        self.assertEqual(cleared["command"]["requestId"], active["requestId"])

        # A new request can be admitted, but the browser cannot receive it until
        # it acknowledges cancellation of the exact old request.
        _status, later, _headers = self.speak(
            session_id, "subsequent", expires_at=self.future_expiry()
        )
        stale_status, stale, _headers = self.report(
            session_id, active["requestId"], "started"
        )
        self.assertEqual(stale_status, 409)
        self.assertEqual(stale["status"], "stale")
        _status, still_canceling, _headers = self.poll(session_id)
        self.assertEqual(still_canceling["command"]["type"], "cancel")
        self.assertNotEqual(later["requestId"], active["requestId"])
        self.assertEqual(
            self.report(session_id, active["requestId"], "canceled")[1]["status"],
            "cancellation_acknowledged",
        )
        _status, next_delivery, _headers = self.poll(session_id)
        self.assertEqual(next_delivery["command"]["type"], "speak")
        self.assertEqual(next_delivery["command"]["requestId"], later["requestId"])
        self.assertNotEqual(next_delivery["command"]["requestId"], waiting["requestId"])

    def test_stop_during_gap_clears_waiter_and_prevents_timer_dispatch(self):
        session_id = self.connect()
        self.ready(session_id)
        _status, active, _headers = self.speak(
            session_id, "finished line", expires_at=self.future_expiry()
        )
        self.poll(session_id)
        self.report(session_id, active["requestId"], "started")
        _status, waiting, _headers = self.speak(
            session_id, "must be stopped", expires_at=self.future_expiry()
        )
        self.report(session_id, active["requestId"], "finished")

        stop_status, stopped, _headers = self.request("POST", "/stop", {})
        self.assertEqual(stop_status, 200)
        self.assertFalse(stopped["cancelPending"])
        self.assertIsNone(stopped["cancel"])
        _status, after_stop, _headers = self.poll(session_id)
        self.assertIsNone(after_stop["waiting"])
        self.assertFalse(after_stop["gapPending"])
        self.assertIsNone(after_stop["command"])
        self.assertIn(
            ("canceled", waiting["requestId"]),
            [
                (event["state"], event["requestId"])
                for event in after_stop["events"]
            ],
        )

        self.clock.advance(POST_COMPLETION_GAP_SECONDS + 1)
        _status, after_original_due, _headers = self.poll(session_id)
        self.assertIsNone(after_original_due["command"])

    def test_reconnect_discards_outstanding_work_and_rejects_old_fenced_calls(self):
        old_session = self.connect()
        self.ready(old_session)
        _status, active, _headers = self.speak(
            old_session, "old active", expires_at=self.future_expiry()
        )
        self.poll(old_session)
        self.report(old_session, active["requestId"], "started")
        _status, waiting, _headers = self.speak(
            old_session, "old waiting", expires_at=self.future_expiry()
        )
        self.report(old_session, active["requestId"], "finished")

        new_session = self.connect()
        self.assertNotEqual(new_session, old_session)
        status, snapshot, _headers = self.request("GET", "/status")
        self.assertEqual(status, 200)
        self.assertEqual(snapshot["sessionId"], new_session)
        self.assertFalse(snapshot["ready"])
        self.assertIsNone(snapshot["active"])
        self.assertIsNone(snapshot["waiting"])
        self.assertFalse(snapshot["gapPending"])

        old_speak_status, old_speak, _headers = self.speak(
            old_session, "stale request"
        )
        self.assertEqual(old_speak_status, 409)
        self.assertEqual(old_speak["status"], "stale")
        old_poll_status, old_poll, _headers = self.poll(old_session)
        self.assertEqual(old_poll_status, 409)
        self.assertEqual(old_poll["status"], "stale")
        old_event_status, old_event, _headers = self.report(
            old_session, waiting["requestId"], "started"
        )
        self.assertEqual(old_event_status, 409)
        self.assertEqual(old_event["status"], "stale")

        self.ready(new_session)
        _status, new_delivery, _headers = self.poll(new_session)
        self.assertIsNone(new_delivery["command"])

    def test_disconnected_unready_and_stale_speech_requests_are_rejected(self):
        session_id = self.connect()
        unready_status, unready, _headers = self.speak(session_id, "unready")
        self.assertEqual(unready_status, 409)
        self.assertEqual(unready["status"], "unready")

        self.ready(session_id)
        other_session = self.connect()
        stale_status, stale, _headers = self.speak(session_id, "old session")
        self.assertEqual(stale_status, 409)
        self.assertEqual(stale["status"], "stale")

        self.assertEqual(
            self.browser_post("/browser/disconnect", {"sessionId": other_session})[0],
            200,
        )
        disconnected_status, disconnected, _headers = self.speak(
            other_session, "disconnected"
        )
        self.assertEqual(disconnected_status, 409)
        self.assertEqual(disconnected["status"], "disconnected")

    def test_bad_origin_host_and_missing_browser_origin_are_rejected(self):
        status, _body, _headers = self.request("POST", "/browser/connect", {})
        self.assertEqual(status, 403)
        status, wrong_origin, _headers = self.request(
            "POST",
            "/browser/connect",
            {},
            origin="http://attacker.invalid",
        )
        self.assertEqual(status, 403)
        self.assertEqual(wrong_origin["reason"], "origin")
        invalid_origin_status, invalid_origin, _headers = self.request(
            "POST",
            "/browser/connect",
            {},
            origin="null",
        )
        self.assertEqual(invalid_origin_status, 403)
        self.assertEqual(invalid_origin["reason"], "origin")
        status, wrong_host, _headers = self.request(
            "POST",
            "/browser/connect",
            {},
            origin=self.origin,
            host=f"localhost:{self.port}",
        )
        self.assertEqual(status, 403)
        self.assertEqual(wrong_host["reason"], "host")

        session_id = self.connect()
        self.ready(session_id)
        status, rejected, _headers = self.request(
            "POST",
            "/speak",
            {"sessionId": session_id, "text": "cross-site"},
            origin="http://attacker.invalid",
        )
        self.assertEqual(status, 403)
        self.assertEqual(rejected["reason"], "origin")
        self.assertIsNone(self.poll(session_id)[1]["command"])

    def test_invalid_json_unknown_values_and_bounds_are_rejected_without_dispatch(self):
        session_id = self.connect()
        self.ready(session_id)
        good = {"sessionId": session_id, "text": "valid"}
        cases = (
            (json.dumps({**good, "unexpected": True}).encode(), "application/json"),
            (b'{"sessionId":', "application/json"),
            (
                (
                    '{"sessionId":"%s","sessionId":"%s","text":"duplicate"}'
                    % (session_id, session_id)
                ).encode(),
                "application/json",
            ),
            (json.dumps({**good, "text": "two\nlines"}).encode(), "application/json"),
            (json.dumps({**good, "text": "x" * 2001}).encode(), "application/json"),
            (json.dumps({**good, "expiresAt": True}).encode(), "application/json"),
            (
                json.dumps(
                    {**good, "expiresAt": (self.clock.wall() + 86_401) * 1000}
                ).encode(),
                "application/json",
            ),
            (json.dumps(good).encode(), "text/plain"),
        )
        for body, content_type in cases:
            with self.subTest(body=body[:50], content_type=content_type):
                status, _response, _headers = self.request(
                    "POST",
                    "/speak",
                    raw_body=body,
                    content_type=content_type,
                )
                self.assertIn(status, (400, 415))

        too_large_status, too_large, _headers = self.request(
            "POST",
            "/speak",
            raw_body=b"x" * 8_193,
        )
        self.assertEqual(too_large_status, 413)
        self.assertEqual(too_large["reason"], "too_large")
        _status, poll, _headers = self.poll(session_id)
        self.assertIsNone(poll["command"])
        self.assertIsNone(poll["active"])

    def test_browser_event_request_fencing_and_lifecycle_order(self):
        session_id = self.connect()
        self.ready(session_id)
        _status, first, _headers = self.speak(
            session_id, "first", expires_at=self.future_expiry()
        )
        _status, delivery, _headers = self.poll(session_id)
        self.assertEqual(delivery["command"]["requestId"], first["requestId"])
        _status, queued, _headers = self.speak(
            session_id, "second", expires_at=self.future_expiry()
        )
        event_states = [event["state"] for event in delivery["events"]]
        self.assertEqual(event_states, [])
        _status, snapshot, _headers = self.poll(session_id)
        self.assertEqual(snapshot["events"][0]["state"], "queued")
        self.assertEqual(snapshot["events"][0]["requestId"], queued["requestId"])

        bad_status, bad_event, _headers = self.report(
            session_id, queued["requestId"], "started"
        )
        self.assertEqual(bad_status, 409)
        self.assertEqual(bad_event["status"], "stale")
        self.assertEqual(self.report(session_id, first["requestId"], "started")[0], 200)
        self.assertEqual(self.report(session_id, first["requestId"], "finished")[0], 200)
        self.clock.advance(POST_COMPLETION_GAP_SECONDS)
        _status, second_delivery, _headers = self.poll(session_id)
        self.assertEqual(second_delivery["command"]["requestId"], queued["requestId"])
        self.assertEqual(self.report(session_id, queued["requestId"], "started")[0], 200)
        self.assertEqual(self.report(session_id, queued["requestId"], "finished")[0], 200)
        duplicate_status, duplicate, _headers = self.report(
            session_id, queued["requestId"], "finished"
        )
        self.assertEqual(duplicate_status, 409)
        self.assertEqual(duplicate["status"], "stale")

    def test_start_and_session_timeouts_fail_closed_without_replay(self):
        session_id = self.connect()
        self.ready(session_id)
        _status, accepted, _headers = self.speak(
            session_id, "never starts", expires_at=self.future_expiry()
        )
        self.poll(session_id)
        self.clock.advance(START_TIMEOUT_SECONDS)
        status, snapshot, _headers = self.request("GET", "/status")
        self.assertEqual(status, 200)
        self.assertFalse(snapshot["ready"])
        self.assertIsNone(snapshot["active"])
        self.assertTrue(snapshot["cancelPending"])
        stale_status, _stale, _headers = self.report(
            session_id, accepted["requestId"], "started"
        )
        self.assertEqual(stale_status, 409)
        _status, cancellation, _headers = self.poll(session_id)
        self.assertEqual(cancellation["command"]["type"], "cancel")
        self.assertEqual(cancellation["command"]["requestId"], accepted["requestId"])

        self.clock.advance(SESSION_LEASE_SECONDS)
        status, disconnected, _headers = self.request("GET", "/status")
        self.assertEqual(status, 200)
        self.assertEqual(disconnected["status"], "disconnected")
        self.assertIsNone(disconnected["sessionId"])
        self.assertEqual(DEFAULT_DEADLINE_SECONDS, 30.0)

    def test_shell_originless_status_and_stop_and_fixed_static_paths(self):
        status, initial, _headers = self.request("GET", "/status")
        self.assertEqual(status, 200)
        self.assertEqual(initial["status"], "disconnected")
        stop_status, stopped, _headers = self.request("POST", "/stop", {})
        self.assertEqual(stop_status, 200)
        self.assertEqual(stopped["status"], "stopped")

        traversal_status, _traversal, _headers = self.request("GET", "/../AGENTS.md")
        self.assertEqual(traversal_status, 404)
        query_status, _query, _headers = self.request(
            "GET", "/voice-bridge.js?file=../AGENTS.md"
        )
        self.assertEqual(query_status, 400)

    def test_server_only_binds_to_the_exact_loopback_address(self):
        with self.assertRaises(ValueError):
            create_server(host="0.0.0.0", port=0)
        self.assertEqual(self.server.server_address[0], "127.0.0.1")


if __name__ == "__main__":
    unittest.main()
