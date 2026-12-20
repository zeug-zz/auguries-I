import os
import secrets
import shutil
import socket
import unittest
from dataclasses import replace

from euterpe.mac_say_bridge import (
    BridgeClient,
    BridgeRole,
    DEFAULT_RUNTIME_DIR,
    MacSayBridge,
    PROJECT_ROOT,
    receive_frame,
    send_frame,
)
from euterpe.mac_say_context import TrustedPerformanceContextProvider
from euterpe.mac_say_contracts import (
    InstalledVoice,
    RouteKind,
    SpeechRoute,
    VoiceClassification,
)
from euterpe.mac_say_operator import (
    HostReview,
    OperatorConsole,
    OperatorController,
)


class FakeClock:
    def __init__(self, now=100.0):
        self.now = now

    def __call__(self):
        return self.now


class FakeOperatorState:
    def __init__(self, review=None, *, ready=True):
        self.review = review
        self.ready = ready
        self.routes = {
            "host": review.route if review else None,
            "instrument": SpeechRoute(
                RouteKind.RENDER,
                render_directory="tmp/mac-say/instrument",
            ),
        }
        self.approved = []
        self.denied = []
        self.configured_routes = []
        self.armed = []
        self.disarmed = []
        self.stops = 0

    def current_host_review(self):
        return self.review

    def is_mode_ready(self, mode):
        return self.ready if mode == "host" else mode in {
            item[0] for item in self.armed
        }

    def current_route(self, mode):
        return self.routes.get(mode)

    def consume_host_approval(self, review):
        if self.review != review:
            return False
        self.approved.append(review)
        self.review = None
        return True

    def deny_host_review(self, review):
        if self.review != review:
            return False
        self.denied.append(review)
        self.review = None
        return True

    def configure_route(self, mode, route):
        self.routes[mode] = route
        self.configured_routes.append((mode, route))
        return True

    def arm_mode(self, mode, route, context):
        self.armed.append((mode, route, context))
        return True

    def disarm_mode(self, mode):
        self.disarmed.append(mode)
        self.armed = [item for item in self.armed if item[0] != mode]
        if mode == "host":
            self.ready = False
        return True

    def stop(self):
        self.stops += 1
        return True


class FakeTTY:
    def __init__(self, lines=(), *, foreground=True):
        self._lines = iter(lines)
        self.foreground = foreground
        self.output = []

    def __enter__(self):
        return self

    def __exit__(self, _exc_type, _exc, _traceback):
        pass

    def is_foreground(self):
        return self.foreground

    def readline(self, _limit):
        try:
            return next(self._lines) + "\n"
        except StopIteration:
            return ""

    def write(self, value):
        self.output.append(value)

    @property
    def text(self):
        return "".join(self.output)


class FakeClient:
    def __init__(self):
        self.requests = []

    def request(self, message):
        self.requests.append(message)
        return {"status": "active", "presenceId": "a" * 32}


class MacSayOperatorTests(unittest.TestCase):
    def setUp(self):
        self.runtime_dir = DEFAULT_RUNTIME_DIR / f"op{secrets.token_hex(3)}"
        self.clock = FakeClock()
        self.context_source = TrustedPerformanceContextProvider()
        self.context = self.context_source.publish(
            session_id="session-operator-1",
            cue_id="cue-quiet-host",
            sequence=7,
            state_revision=12,
        )
        self.route = SpeechRoute(
            RouteKind.DIRECT,
            intended_device="BlackHole 2ch",
        )
        self.review = HostReview(
            request_id="host-request-1",
            text="A precisely selected Host announcement.",
            voice=InstalledVoice(
                "Samantha",
                VoiceClassification.ENHANCED,
            ),
            route=self.route,
            context=self.context,
            expires_at=self.clock.now + 30.0,
        )
        self.state = FakeOperatorState(self.review)
        self.controller = OperatorController(
            self.state,
            context_source=self.context_source,
            route_verified=lambda mode, route: (
                mode == "host" and route == self.route
            ),
            clock=self.clock,
        )
        self.bridge = MacSayBridge(
            runtime_dir=self.runtime_dir,
            readiness=lambda: True,
            operator_handlers=self.controller.handlers,
        )
        self.bridge.start()

    def tearDown(self):
        self.bridge.close()
        runtime_path = PROJECT_ROOT / self.runtime_dir
        if runtime_path.is_symlink():
            runtime_path.unlink()
        elif runtime_path.exists():
            shutil.rmtree(runtime_path)

    def client(self, role=BridgeRole.OPERATOR):
        return BridgeClient(role, runtime_dir=self.runtime_dir, timeout=1.0)

    def open_presence(self):
        response = self.client().request({"op": "console_open"})
        self.assertEqual(response["status"], "active")
        return response["presenceId"]

    def review_challenge(self, presence_id):
        response = self.client().request(
            {"op": "review", "presenceId": presence_id}
        )
        self.assertEqual(response["status"], "awaiting_approval")
        self.assertEqual(response["review"]["requestId"], self.review.request_id)
        return response

    def raw_request(self, role, message):
        path = (
            self.bridge.caller_socket_path
            if role is BridgeRole.CALLER
            else self.bridge.operator_socket_path
        )
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.settimeout(1.0)
            connection.connect(os.fspath(path))
            send_frame(connection, message)
            return receive_frame(connection)

    def approval_message(self, presence_id, challenge):
        return {
            "op": "approve",
            "presenceId": presence_id,
            "challengeId": challenge["challengeId"],
            "requestId": challenge["review"]["requestId"],
        }

    def test_console_requires_foreground_controlling_tty_before_socket_access(self):
        fake_client = FakeClient()
        tty = FakeTTY(foreground=False)
        console = OperatorConsole(
            client=fake_client,
            tty_factory=lambda: tty,
        )

        self.assertEqual(console.run(), 1)
        self.assertEqual(console.error_code, "foreground_tty_required")
        self.assertEqual(fake_client.requests, [])

    def test_console_displays_full_text_and_every_bound_detail_before_approval(self):
        tty = FakeTTY(
            [
                "review",
                f"APPROVE {self.review.request_id}",
                "quit",
            ]
        )
        console = OperatorConsole(
            client=self.client(),
            tty_factory=lambda: tty,
        )

        self.assertEqual(console.run(), 0)
        output = tty.text
        self.assertIn(self.review.text, output)
        self.assertIn(repr(self.review.text), output)
        self.assertIn(self.review.request_id, output)
        self.assertIn("Samantha", output)
        self.assertIn("enhanced", output)
        self.assertIn("direct", output)
        self.assertIn("BlackHole 2ch", output)
        self.assertIn("session=session-operator-1", output)
        self.assertIn("cue=cue-quiet-host", output)
        self.assertIn("sequence=7", output)
        self.assertIn("revision=12", output)
        self.assertIn("epoch=0", output)
        self.assertEqual(self.state.approved, [self.review])

    def test_approval_requires_active_operator_presence_and_is_consumed_once(self):
        absent = self.raw_request(
            BridgeRole.OPERATOR,
            {
                "op": "approve",
                "presenceId": "a" * 32,
                "challengeId": "b" * 32,
                "requestId": self.review.request_id,
            },
        )
        self.assertEqual(absent["status"], "unavailable")
        self.assertEqual(absent["code"], "operator_presence_required")
        self.assertEqual(self.state.approved, [])

        presence_id = self.open_presence()
        challenge = self.review_challenge(presence_id)
        approval = self.approval_message(presence_id, challenge)
        first = self.client().request(approval)
        second = self.client().request(approval)

        self.assertEqual(first["status"], "approved")
        self.assertEqual(second["status"], "rejected")
        self.assertEqual(second["code"], "approval_challenge_invalid")
        self.assertEqual(self.state.approved, [self.review])

    def test_deny_requires_the_displayed_challenge_and_is_one_use(self):
        presence_id = self.open_presence()
        challenge = self.review_challenge(presence_id)
        denial = {
            "op": "deny",
            "presenceId": presence_id,
            "challengeId": challenge["challengeId"],
            "requestId": challenge["review"]["requestId"],
        }

        first = self.client().request(denial)
        second = self.client().request(denial)
        self.assertEqual(first["status"], "denied")
        self.assertEqual(second["status"], "rejected")
        self.assertEqual(self.state.denied, [self.review])
        self.assertEqual(self.state.approved, [])

    def test_expired_challenge_fails_closed(self):
        presence_id = self.open_presence()
        challenge = self.review_challenge(presence_id)
        self.clock.now += 16.0

        response = self.client().request(
            self.approval_message(presence_id, challenge)
        )
        self.assertEqual(response["status"], "rejected")
        self.assertEqual(response["code"], "approval_challenge_invalid")
        self.assertEqual(self.state.approved, [])

    def test_host_review_is_not_disclosed_when_readiness_is_off(self):
        self.state.ready = False
        presence_id = self.open_presence()

        response = self.client().request(
            {"op": "review", "presenceId": presence_id}
        )
        self.assertEqual(response["status"], "unavailable")
        self.assertEqual(response["code"], "no_current_host_review")
        self.assertNotIn("review", response)

    def test_changed_request_text_voice_or_route_invalidates_review_challenge(self):
        for field in ("text", "voice", "route"):
            with self.subTest(field=field):
                presence_id = self.open_presence()
                challenge = self.review_challenge(presence_id)
                if field == "text":
                    changed = replace(self.review, text="Changed announcement.")
                elif field == "voice":
                    changed = replace(
                        self.review,
                        voice=InstalledVoice(
                            "Daniel",
                            VoiceClassification.PREMIUM,
                        ),
                    )
                else:
                    changed_route = SpeechRoute(
                        RouteKind.DIRECT,
                        intended_device="Different verified device",
                    )
                    self.state.routes["host"] = changed_route
                    changed = replace(self.review, route=changed_route)
                self.state.review = changed

                response = self.client().request(
                    self.approval_message(presence_id, challenge)
                )
                self.assertEqual(response["status"], "rejected")
                self.assertEqual(response["code"], "review_changed")
                self.assertEqual(self.state.approved, [])
                self.client().request(
                    {"op": "console_close", "presenceId": presence_id}
                )
                self.state.review = self.review
                self.state.routes["host"] = self.route

    def test_changed_trusted_context_invalidates_review_challenge(self):
        presence_id = self.open_presence()
        challenge = self.review_challenge(presence_id)
        self.context_source.publish(
            session_id="session-operator-1",
            cue_id="cue-next",
            sequence=8,
            state_revision=13,
        )

        response = self.client().request(
            self.approval_message(presence_id, challenge)
        )
        self.assertEqual(response["status"], "rejected")
        self.assertEqual(response["code"], "review_changed")
        self.assertEqual(self.state.approved, [])

    def test_caller_socket_cannot_review_or_receive_operator_details(self):
        response = self.raw_request(
            BridgeRole.CALLER,
            {"op": "review", "presenceId": "a" * 32},
        )
        self.assertEqual(response["status"], "rejected")
        self.assertEqual(response["code"], "unsupported_operation")
        self.assertNotIn("review", response)
        self.assertNotIn("text", response)

        caller = self.client(BridgeRole.CALLER)
        with self.assertRaises(Exception):
            caller.request(
                {
                    "op": "host_draft",
                    "idempotencyKey": "draft-1",
                    "content": {"text": "No operator details here."},
                    "review": {"text": "private"},
                }
            )

    def test_operator_only_response_fields_are_rejected_from_caller_handlers(self):
        self.bridge.close()
        self.bridge = MacSayBridge(
            runtime_dir=self.runtime_dir,
            readiness=lambda: True,
            caller_handlers={
                "host_draft": lambda _request: {
                    "status": "accepted",
                    "review": {"requestId": "leak", "text": "private"},
                }
            },
            operator_handlers=self.controller.handlers,
        )
        self.bridge.start()

        response = self.client(BridgeRole.CALLER).request(
            {
                "op": "host_draft",
                "idempotencyKey": "caller-draft-1",
                "content": {"text": "Caller text."},
            }
        )
        self.assertEqual(response["status"], "unavailable")
        self.assertEqual(response["code"], "handler_failed")
        self.assertNotIn("review", response)
        self.assertNotIn("text", response)

    def test_arm_fails_closed_without_trusted_context_and_verified_route(self):
        presence_id = self.open_presence()
        response = self.client().request(
            {"op": "arm", "presenceId": presence_id, "mode": "host"}
        )
        self.assertEqual(response["status"], "armed")
        self.assertEqual(self.state.armed[0], ("host", self.route, self.context))
        self.client().request(
            {"op": "console_close", "presenceId": presence_id}
        )

        no_trusted_context = OperatorController(
            self.state,
            context_source=None,
            route_verified=lambda _mode, _route: True,
            clock=self.clock,
        )
        self.bridge.close()
        self.bridge = MacSayBridge(
            runtime_dir=self.runtime_dir,
            readiness=lambda: True,
            operator_handlers=no_trusted_context.handlers,
        )
        self.bridge.start()
        presence_id = self.open_presence()
        response = self.client().request(
            {"op": "arm", "presenceId": presence_id, "mode": "host"}
        )
        self.assertEqual(response["status"], "unavailable")
        self.assertEqual(response["code"], "route_or_context_unverified")
        self.client().request(
            {"op": "console_close", "presenceId": presence_id}
        )

        unverified_route = OperatorController(
            self.state,
            context_source=self.context_source,
            route_verified=lambda _mode, _route: False,
            clock=self.clock,
        )
        self.bridge.close()
        self.bridge = MacSayBridge(
            runtime_dir=self.runtime_dir,
            readiness=lambda: True,
            operator_handlers=unverified_route.handlers,
        )
        self.bridge.start()
        presence_id = self.open_presence()
        response = self.client().request(
            {"op": "arm", "presenceId": presence_id, "mode": "host"}
        )
        self.assertEqual(response["status"], "unavailable")
        self.assertEqual(response["code"], "route_or_context_unverified")

    def test_route_configuration_disarms_first_and_stop_stays_operator_only(self):
        presence_id = self.open_presence()
        route = {
            "kind": "render",
            "renderDirectory": "tmp/mac-say/operator-render",
        }
        response = self.client().request(
            {
                "op": "set_route",
                "presenceId": presence_id,
                "mode": "host",
                "route": route,
            }
        )
        self.assertEqual(response["status"], "route_configured")
        self.assertEqual(self.state.disarmed, ["host"])
        self.assertEqual(
            self.state.configured_routes,
            [
                (
                    "host",
                    SpeechRoute(
                        RouteKind.RENDER,
                        render_directory="tmp/mac-say/operator-render",
                    ),
                )
            ],
        )

        stopped = self.client().request(
            {"op": "stop", "presenceId": presence_id}
        )
        self.assertEqual(stopped["status"], "stopped")
        self.assertEqual(self.state.stops, 1)
        caller_stop = self.raw_request(BridgeRole.CALLER, {"op": "stop"})
        self.assertEqual(caller_stop["status"], "unavailable")
        self.assertEqual(self.state.stops, 1)

    def test_console_stop_requires_local_confirmation(self):
        tty = FakeTTY(["stop", "not stop", "stop", "STOP", "quit"])
        console = OperatorConsole(
            client=self.client(),
            tty_factory=lambda: tty,
        )

        self.assertEqual(console.run(), 0)
        self.assertIn("Stop canceled.", tty.text)
        self.assertIn("stopped", tty.text)
        self.assertEqual(self.state.stops, 1)

    def test_operator_route_schema_rejects_unbounded_or_unknown_route_fields(self):
        presence_id = self.open_presence()
        with self.assertRaises(Exception):
            self.client().request(
                {
                    "op": "set_route",
                    "presenceId": presence_id,
                    "mode": "host",
                    "route": {
                        "kind": "render",
                        "renderDirectory": "tmp/mac-say/../../elsewhere",
                    },
                }
            )
        with self.assertRaises(Exception):
            self.client().request(
                {
                    "op": "set_route",
                    "presenceId": presence_id,
                    "mode": "host",
                    "route": {
                        "kind": "render",
                        "renderDirectory": "tmp/mac-say/allowed",
                        "device": "model-controlled",
                    },
                }
            )
        self.assertEqual(self.state.configured_routes, [])


if __name__ == "__main__":
    unittest.main()
