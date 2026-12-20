import json
import os
import secrets
import shutil
import socket
import stat
import struct
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from euterpe.mac_say_bridge import (
    BridgeAlreadyRunning,
    BridgeClient,
    BridgeError,
    BridgeProtocolError,
    BridgeRole,
    BridgeSecurityError,
    CALLER_OPERATIONS,
    DEFAULT_RUNTIME_DIR,
    LOCK_FILE_NAME,
    MAX_FRAME_BYTES,
    OPERATOR_OPERATIONS,
    PROJECT_ROOT,
    MacSayBridge,
    encode_frame,
    receive_frame,
)
from euterpe.mac_say_contracts import Articulation, HostDraft, InstrumentTextScore


class MacSayBridgeTests(unittest.TestCase):
    def setUp(self):
        self.runtime_dir = DEFAULT_RUNTIME_DIR / f"t{secrets.token_hex(3)}"
        self.bridge = None

    def tearDown(self):
        if self.bridge is not None:
            self.bridge.close()
        runtime_path = PROJECT_ROOT / self.runtime_dir
        if runtime_path.is_symlink():
            runtime_path.unlink()
        elif runtime_path.exists():
            shutil.rmtree(runtime_path)

    def start_bridge(self, **kwargs):
        self.bridge = MacSayBridge(runtime_dir=self.runtime_dir, **kwargs)
        self.bridge.start()
        return self.bridge

    def raw_request(self, role, payload):
        path = (
            self.bridge.caller_socket_path
            if role is BridgeRole.CALLER
            else self.bridge.operator_socket_path
        )
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.settimeout(1.0)
            connection.connect(os.fspath(path))
            connection.sendall(struct.pack("!I", len(payload)) + payload)
            return receive_frame(connection)

    def raw_oversized_frame(self, role, declared_size):
        path = (
            self.bridge.caller_socket_path
            if role is BridgeRole.CALLER
            else self.bridge.operator_socket_path
        )
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.settimeout(1.0)
            connection.connect(os.fspath(path))
            connection.sendall(struct.pack("!I", declared_size))
            return receive_frame(connection)

    def assert_status(self, response, status, code=None):
        self.assertEqual(response["status"], status)
        if code is not None:
            self.assertEqual(response["code"], code)
        self.assertRegex(response["sessionId"], r"^[0-9a-f]{32}$")

    def test_frame_header_and_body_share_one_absolute_deadline(self):
        class FakeClock:
            current = 0.0

            def monotonic(self):
                return self.current

        class DripSocket:
            def __init__(self, payload, clock):
                self.payload = payload
                self.clock = clock
                self.offset = 0
                self.timeout = 0.25
                self.timeout_values = []

            def gettimeout(self):
                return self.timeout

            def settimeout(self, timeout):
                self.timeout = timeout
                self.timeout_values.append(timeout)

            def recv(self, _size):
                delay = 0.04
                if delay > self.timeout:
                    raise socket.timeout("simulated drip")
                self.clock.current += delay
                byte = self.payload[self.offset : self.offset + 1]
                self.offset += len(byte)
                return byte

        clock = FakeClock()
        connection = DripSocket(encode_frame({"op": "stop"}), clock)
        with patch("euterpe.mac_say_bridge.time.monotonic", clock.monotonic):
            with self.assertRaises(socket.timeout):
                receive_frame(connection, max_bytes=MAX_FRAME_BYTES, timeout=0.25)

        # Four header bytes and two body bytes arrive; each drip is faster than
        # the configured timeout, but the total frame duration exceeds it.
        self.assertEqual(connection.offset, 6)
        self.assertGreaterEqual(clock.current, 0.24)
        self.assertLess(connection.timeout_values[-1], 0.02)

    def test_startup_is_disabled_and_creates_private_role_sockets(self):
        calls = []
        bridge = self.start_bridge(
            caller_handlers={
                "host_draft": lambda request: calls.append(request)
                or {"status": "accepted"}
            }
        )

        directory_mode = stat.S_IMODE(bridge.runtime_path.stat().st_mode)
        caller_mode = stat.S_IMODE(bridge.caller_socket_path.stat().st_mode)
        operator_mode = stat.S_IMODE(bridge.operator_socket_path.stat().st_mode)
        self.assertEqual(directory_mode, 0o700)
        self.assertEqual(caller_mode, 0o600)
        self.assertEqual(operator_mode, 0o600)
        self.assertEqual(
            {path.name for path in bridge.runtime_path.iterdir()},
            {"bridge.lock", "caller.sock", "operator.sock"},
        )

        response = BridgeClient(
            runtime_dir=self.runtime_dir, timeout=1.0
        ).request(
            {
                "op": "host_draft",
                "idempotencyKey": "invocation-1",
                "content": {"text": "A short announcement."},
            }
        )
        self.assert_status(response, "unready", "not_ready")
        self.assertEqual(calls, [])
        self.assertNotIn("content", response)

        bridge.close()
        self.assertFalse(bridge.caller_socket_path.exists())
        self.assertFalse(bridge.operator_socket_path.exists())
        self.assertFalse((bridge.runtime_path / "bridge.lock").exists())
        self.assertEqual(stat.S_IMODE(bridge.runtime_path.stat().st_mode), 0o700)

    def test_validated_speech_envelopes_reach_only_their_injected_handlers(self):
        seen = []

        def host_handler(request):
            seen.append(request)
            return {"status": "accepted", "requestId": "host-1"}

        def gesture_handler(request):
            seen.append(request)
            return {"status": "accepted", "requestId": "gesture-1"}

        self.start_bridge(
            readiness=lambda: True,
            caller_handlers={
                "host_draft": host_handler,
                "instrument_gesture": gesture_handler,
            },
        )
        client = BridgeClient(runtime_dir=self.runtime_dir)
        host_response = client.request(
            {
                "op": "host_draft",
                "idempotencyKey": "host-call.1",
                "content": {"text": "Exact host text."},
            }
        )
        gesture_response = client.request(
            {
                "op": "instrument_gesture",
                "idempotencyKey": "gesture-call:1",
                "content": {
                    "articulation": "plain_recital",
                    "text": "A scored line.",
                },
            }
        )

        self.assert_status(host_response, "accepted")
        self.assert_status(gesture_response, "accepted")
        self.assertEqual(seen[0].role, BridgeRole.CALLER)
        self.assertEqual(seen[0].op, "host_draft")
        self.assertEqual(seen[0].content, HostDraft("Exact host text."))
        self.assertEqual(seen[0].idempotency_key, "host-call.1")
        self.assertEqual(seen[1].op, "instrument_gesture")
        self.assertIsInstance(seen[1].content, InstrumentTextScore)
        self.assertEqual(
            seen[1].content.articulation, Articulation.PLAIN_RECITAL
        )
        self.assertEqual(seen[1].content.text, "A scored line.")

        extra_field = self.raw_request(
            BridgeRole.CALLER,
            b'{"op":"host_draft","idempotencyKey":"extra-1",'
            b'"content":{"text":"No extra options."},"arm":true}',
        )
        self.assert_status(extra_field, "rejected", "invalid_fields")
        self.assertEqual(len(seen), 2)

    def test_caller_socket_cannot_invoke_operator_authority_operations(self):
        invoked = []
        operator_handlers = {
            operation: (
                lambda request, operation=operation: invoked.append(
                    (request.role, request.op, operation)
                )
                or {"status": "unavailable", "code": "test_stub"}
            )
            for operation in OPERATOR_OPERATIONS
        }
        self.start_bridge(operator_handlers=operator_handlers)

        for operation in (
            "approve",
            "deny",
            "arm",
            "disarm",
            "set_route",
            "route",
            "configure_route",
        ):
            with self.subTest(operation=operation):
                response = self.raw_request(
                    BridgeRole.CALLER,
                    json.dumps({"op": operation}).encode("utf-8"),
                )
                self.assert_status(response, "rejected", "unsupported_operation")
        self.assertEqual(invoked, [])

        # The same reserved operation names are reachable only on the operator
        # socket, whose injected test handler performs no approval or arming.
        operator_response = BridgeClient(
            BridgeRole.OPERATOR, runtime_dir=self.runtime_dir
        ).request({"op": "console_open"})
        self.assert_status(operator_response, "unavailable", "test_stub")
        self.assertEqual(
            invoked, [(BridgeRole.OPERATOR, "console_open", "console_open")]
        )

    def test_stop_is_op_only_and_extra_fields_are_rejected(self):
        stop_requests = []
        self.start_bridge(
            caller_handlers={
                "stop": lambda request: stop_requests.append(request)
                or {"status": "stopped"}
            }
        )
        response = BridgeClient(runtime_dir=self.runtime_dir).request({"op": "stop"})
        self.assert_status(response, "stopped")
        self.assertEqual(stop_requests[0].op, "stop")
        self.assertIsNone(stop_requests[0].idempotency_key)
        self.assertIsNone(stop_requests[0].content)

        extra = self.raw_request(
            BridgeRole.CALLER, b'{"op":"stop","idempotencyKey":"not-allowed"}'
        )
        self.assert_status(extra, "rejected", "invalid_fields")
        self.assertEqual(len(stop_requests), 1)

    def test_duplicate_keys_non_finite_numbers_extra_keys_and_large_frames_fail_closed(self):
        self.start_bridge()
        for payload, expected in (
            (b'{"op":"stop","op":"arm"}', "duplicate_key"),
            (b'{"op":"stop","extra":NaN}', "non_finite_number"),
            (b'{"op":"stop","extra":1e9999}', "non_finite_number"),
            (b'{"op":"stop","extra":null}', "invalid_fields"),
        ):
            with self.subTest(payload=payload):
                response = self.raw_request(BridgeRole.CALLER, payload)
                self.assert_status(response, "rejected", expected)

        response = self.raw_oversized_frame(
            BridgeRole.CALLER, MAX_FRAME_BYTES + 1
        )
        self.assert_status(response, "rejected", "frame_too_large")

        with self.assertRaises(BridgeProtocolError) as raised:
            encode_frame({"op": "stop", "number": float("inf")})
        self.assertEqual(raised.exception.code, "non_finite_number")

    def test_stalled_caller_does_not_block_operator_listener(self):
        bridge = self.start_bridge(timeout=0.8)
        stalled = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        stalled.settimeout(1.0)
        stalled.connect(os.fspath(bridge.caller_socket_path))
        stalled.sendall(b"\x00\x00")
        try:
            started = time.monotonic()
            response = BridgeClient(
                BridgeRole.OPERATOR,
                runtime_dir=self.runtime_dir,
                timeout=1.0,
            ).request({"op": "console_open"})
            elapsed = time.monotonic() - started
            self.assert_status(response, "unavailable", "not_implemented")
            self.assertLess(elapsed, 0.5)
        finally:
            stalled.close()

    def test_second_bridge_is_rejected_without_removing_first_bridges_resources(self):
        first = self.start_bridge()
        second = MacSayBridge(runtime_dir=self.runtime_dir)
        with self.assertRaises(BridgeAlreadyRunning):
            second.start()
        second.close()

        self.assertTrue(first.caller_socket_path.exists())
        self.assertTrue(first.operator_socket_path.exists())
        response = BridgeClient(runtime_dir=self.runtime_dir).request({"op": "stop"})
        self.assert_status(response, "unavailable", "not_implemented")

    def test_restart_has_a_new_session_and_no_prior_request_state(self):
        first = self.start_bridge(
            readiness=lambda: True,
            caller_handlers={
                "host_draft": lambda request: {
                    "status": "accepted",
                    "requestId": "first-request",
                }
            },
        )
        first_response = BridgeClient(runtime_dir=self.runtime_dir).request(
            {
                "op": "host_draft",
                "idempotencyKey": "same-key",
                "content": {"text": "First process only."},
            }
        )
        first_session = first_response["sessionId"]
        first.close()
        self.assertFalse(first.caller_socket_path.exists())

        restarted_requests = []
        second = MacSayBridge(
            runtime_dir=self.runtime_dir,
            readiness=lambda: True,
            caller_handlers={
                "host_draft": lambda request: restarted_requests.append(request)
                or {"status": "accepted", "requestId": "restart-request"}
            },
        )
        self.bridge = second
        second.start()
        second_response = BridgeClient(runtime_dir=self.runtime_dir).request(
            {
                "op": "host_draft",
                "idempotencyKey": "same-key",
                "content": {"text": "No previous request survives."},
            }
        )
        self.assertNotEqual(second_response["sessionId"], first_session)
        self.assert_status(second_response, "accepted")
        self.assertEqual(second.session_id, second_response["sessionId"])
        self.assertEqual(len(restarted_requests), 1)
        self.assertEqual(restarted_requests[0].idempotency_key, "same-key")

    def test_preexisting_socket_entry_is_never_taken_over_or_removed(self):
        runtime_path = PROJECT_ROOT / self.runtime_dir
        runtime_path.mkdir(parents=True, mode=0o700)
        runtime_path.chmod(0o700)
        stale_entry = runtime_path / "caller.sock"
        stale_entry.write_text("not a socket", encoding="utf-8")

        bridge = MacSayBridge(runtime_dir=self.runtime_dir)
        self.bridge = bridge
        with self.assertRaises(BridgeAlreadyRunning):
            bridge.start()
        self.assertEqual(stale_entry.read_text(encoding="utf-8"), "not a socket")
        self.assertFalse((runtime_path / "bridge.lock").exists())

    def test_cleanup_removes_owned_sockets_before_releasing_process_lock(self):
        bridge = self.start_bridge()
        removed = []
        original_unlink = os.unlink

        def record_unlink(path, *args, **kwargs):
            removed.append(path)
            return original_unlink(path, *args, **kwargs)

        with patch("euterpe.mac_say_bridge.os.unlink", new=record_unlink):
            bridge.close()

        self.assertEqual(
            removed,
            ["caller.sock", "operator.sock", LOCK_FILE_NAME],
        )

    def test_runtime_directory_symlink_is_rejected_without_following_it(self):
        parent = DEFAULT_RUNTIME_DIR / f"p{secrets.token_hex(2)}"
        target = DEFAULT_RUNTIME_DIR / f"t{secrets.token_hex(2)}"
        parent_path = PROJECT_ROOT / parent
        target_path = PROJECT_ROOT / target
        parent_path.mkdir(parents=True, mode=0o700)
        parent_path.chmod(0o700)
        target_path.mkdir(parents=True, mode=0o700)
        target_path.chmod(0o700)
        linked_path = parent_path / "link"
        linked_path.symlink_to(target_path, target_is_directory=True)
        self.runtime_dir = parent / "link"

        bridge = MacSayBridge(runtime_dir=self.runtime_dir)
        self.bridge = bridge
        with self.assertRaises(BridgeSecurityError):
            bridge.start()
        self.assertEqual(list(target_path.iterdir()), [])
        shutil.rmtree(parent_path)
        shutil.rmtree(target_path)

    def test_allowlists_and_runtime_paths_are_closed(self):
        self.assertEqual(CALLER_OPERATIONS, {"host_draft", "instrument_gesture", "stop"})
        self.assertEqual(
            OPERATOR_OPERATIONS,
            {
                "console_open",
                "console_close",
                "review",
                "approve",
                "deny",
                "arm",
                "disarm",
                "set_route",
                "stop",
            },
        )
        with self.assertRaises(BridgeProtocolError):
            BridgeClient("model")
        with self.assertRaises(BridgeSecurityError):
            MacSayBridge(runtime_dir="../elsewhere")
        with self.assertRaises(BridgeSecurityError):
            MacSayBridge(runtime_dir="tmp/mac-say/../../elsewhere")
        with self.assertRaises(BridgeProtocolError):
            BridgeClient(runtime_dir=self.runtime_dir).request({"op": "approve"})
        with self.assertRaises(BridgeError):
            MacSayBridge(caller_handlers={"approve": lambda request: {}})


if __name__ == "__main__":
    unittest.main()
