import math
import socket
import struct
import unittest
from unittest.mock import patch

from euterpe.analysis_features import (
    MAX_PACKET_BYTES,
    OSC_ADDRESS,
    OSC_TYPE_TAGS,
    AnalysisFeatureError,
    AnalysisFeatureReceiver,
    decode_osc_message,
)


ADDRESS = ("127.0.0.1", 9000)
VALID_VALUES = [1, 0, -21.5, 1200.0, 1, 60.25, 0.8]


def osc_string(value):
    encoded = value.encode("ascii") + b"\0"
    return encoded + b"\0" * (-len(encoded) % 4)


def encode_osc(address=OSC_ADDRESS, tags=OSC_TYPE_TAGS, values=None):
    if values is None:
        values = VALID_VALUES
    argument_tags = tags[1:] if tags.startswith(",") else tags
    payload = osc_string(address) + osc_string(tags)
    for tag, value in zip(argument_tags, values):
        payload += struct.pack("!i" if tag == "i" else "!f", value)
    return payload


class AnalysisFeatureTests(unittest.TestCase):
    def setUp(self):
        self.receiver = AnalysisFeatureReceiver(clock=lambda: 0.0)

    def send(self, sequence=1, source=0, *, now=10.0, values=None, addr=ADDRESS):
        message_values = list(VALID_VALUES if values is None else values)
        message_values[0] = sequence
        message_values[1] = source
        return self.receiver.handle_datagram(
            encode_osc(values=message_values), addr, now
        )

    def test_valid_frames_for_both_sources_are_stamped_and_coalesced(self):
        lottery = self.send(1, 0, now=10.0)
        output_tap = self.send(
            7,
            1,
            now=10.1,
            values=[7, 1, -12.0, 4200.0, 0, 72.0, 0.95],
        )

        self.assertTrue(lottery.accepted)
        self.assertTrue(output_tap.accepted)
        self.assertEqual(lottery.frame.received_at, 10.0)
        self.assertEqual(output_tap.frame.source, 1)
        self.assertEqual(output_tap.frame.sequence, 7)
        self.assertEqual(output_tap.frame.loudness_db, -12.0)
        self.assertEqual(output_tap.frame.brightness_hz, 4200.0)
        self.assertEqual(output_tap.frame.pitch_midi, 72.0)

        current = self.receiver.current_state(now=10.2)
        self.assertEqual(set(current), {0, 1})
        self.assertEqual(current[0].sequence, 1)
        self.assertEqual(current[1].sequence, 7)

        latest_lottery = self.send(2, 0, now=10.3)
        self.assertTrue(latest_lottery.accepted)
        current = self.receiver.current_state(now=10.4)
        self.assertEqual(current[0].sequence, 2)
        self.assertEqual(current[1].sequence, 7)

    def test_decoder_rejects_malformed_alignment_tags_count_type_and_truncation(self):
        valid = encode_osc()
        malformed = (
            (valid + b"\0", "invalid_alignment"),
            (encode_osc(tags="iiffiff"), "invalid_typetags"),
            (encode_osc(tags=",iiffif"), "invalid_typetags"),
            (encode_osc(tags=",iifffff"), "invalid_typetags"),
            (valid[:-4], "truncated_arguments"),
        )
        for packet, expected_reason in malformed:
            with self.subTest(expected_reason=expected_reason, length=len(packet)):
                decision = self.receiver.handle_datagram(packet, ADDRESS, 10.0)
                self.assertFalse(decision.accepted)
                self.assertEqual(decision.reason, expected_reason)
                self.assertNotIn("euterpe/features", decision.reason)

    def test_decoder_requires_zero_string_padding_and_rejects_bundles(self):
        packet = bytearray(encode_osc())
        address_terminator = packet.index(0)
        packet[address_terminator + 1] = 1
        with self.assertRaises(AnalysisFeatureError) as raised:
            decode_osc_message(packet)
        self.assertEqual(raised.exception.code, "invalid_padding")

        decision = self.receiver.handle_datagram(b"#bundle\0", ADDRESS, 10.0)
        self.assertEqual(decision.reason, "unsupported_bundle")

    def test_integer_typetags_for_feature_values_are_normalized_to_float(self):
        packet = encode_osc(
            tags=",iiifiii",
            values=[3, 1, -22, 1200.5, 1, 60, 1],
        )
        decision = self.receiver.handle_datagram(packet, ADDRESS, 10.0)

        self.assertTrue(decision.accepted)
        self.assertEqual(decision.frame.loudness_db, -22.0)
        self.assertEqual(decision.frame.pitch_midi, 60.0)
        self.assertEqual(decision.frame.pitch_salience, 1.0)
        self.assertIs(type(decision.frame.loudness_db), float)
        self.assertIs(type(decision.frame.pitch_midi), float)
        self.assertIs(type(decision.frame.pitch_salience), float)

    def test_sequence_requires_an_integer_typetag(self):
        packet = encode_osc(
            tags=",fiffiff",
            values=[1.0, 0, -21.5, 1200.0, 1, 60.25, 0.8],
        )
        decision = self.receiver.handle_datagram(packet, ADDRESS, 10.0)
        self.assertEqual(decision.reason, "invalid_typetags")

    def test_unknown_address_and_oversized_datagrams_are_rejected(self):
        unknown = self.receiver.handle_datagram(
            encode_osc(address="/euterpe/other"), ADDRESS, 10.0
        )
        oversized_packet = encode_osc() + b"\0" * MAX_PACKET_BYTES
        oversized = self.receiver.handle_datagram(
            oversized_packet, ADDRESS, 10.1
        )

        self.assertEqual(unknown.reason, "unknown_address")
        self.assertEqual(oversized.reason, "oversized_packet")

    def test_non_finite_and_out_of_range_numeric_values_are_rejected(self):
        for index, value in (
            (2, math.nan),
            (3, math.inf),
            (5, -math.inf),
        ):
            values = list(VALID_VALUES)
            values[index] = value
            with self.subTest(value=value):
                decision = self.receiver.handle_datagram(
                    encode_osc(values=values), ADDRESS, 10.0
                )
                self.assertEqual(decision.reason, "non_finite_value")

        invalid_values = (
            (0, -1, "invalid_sequence"),
            (1, 2, "invalid_source"),
            (2, -120.1, "value_out_of_range"),
            (2, 6.1, "value_out_of_range"),
            (3, 24_001.0, "value_out_of_range"),
            (4, 2, "invalid_onset"),
            (5, -0.5, "value_out_of_range"),
            (5, 127.1, "value_out_of_range"),
            (6, -0.1, "value_out_of_range"),
            (6, 1.1, "value_out_of_range"),
        )
        for index, value, expected_reason in invalid_values:
            values = list(VALID_VALUES)
            values[index] = value
            with self.subTest(index=index, value=value):
                decision = self.receiver.handle_datagram(
                    encode_osc(values=values), ADDRESS, 10.0
                )
                self.assertEqual(decision.reason, expected_reason)

    def test_repeated_and_out_of_order_sequences_are_rejected_per_source(self):
        first = self.send(5, 0, now=10.0)
        duplicate = self.send(5, 0, now=10.1)
        older = self.send(4, 0, now=10.2)
        other_source = self.send(1, 1, now=10.3)
        next_frame = self.send(6, 0, now=10.4)

        self.assertTrue(first.accepted)
        self.assertEqual(duplicate.reason, "repeated_sequence")
        self.assertEqual(older.reason, "out_of_order_sequence")
        self.assertTrue(other_source.accepted)
        self.assertTrue(next_frame.accepted)

    def test_lower_sequence_resets_epoch_only_after_one_second_stale(self):
        self.assertTrue(self.send(100, 0, now=10.0).accepted)

        too_early = self.send(0, 0, now=10.5)
        self.assertFalse(too_early.accepted)
        self.assertEqual(too_early.reason, "out_of_order_sequence")

        self.assertEqual(self.receiver.current_state(now=11.0), {})
        reset = self.send(0, 0, now=11.0)
        self.assertTrue(reset.accepted)
        self.assertEqual(reset.frame.sequence, 0)
        self.assertTrue(self.send(1, 0, now=11.1).accepted)

    def test_over_rate_frames_are_not_queued_and_window_recovers(self):
        for index in range(20):
            source = index % 2
            sequence = index // 2 + 1
            with self.subTest(index=index):
                self.assertTrue(
                    self.send(sequence, source, now=5.0).accepted
                )

        limited = self.send(11, 0, now=5.999)
        self.assertFalse(limited.accepted)
        self.assertEqual(limited.reason, "rate_limit")

        # A newer sequence is accepted at the exact sliding-window boundary.
        self.assertEqual(
            self.send(11, 0, now=6.0).reason, "repeated_sequence"
        )
        recovered = self.send(12, 0, now=6.0)
        self.assertTrue(recovered.accepted)
        self.assertEqual(recovered.frame.sequence, 12)

    def test_state_expires_at_one_second_after_the_last_valid_frame(self):
        self.assertTrue(self.send(1, 0, now=20.0).accepted)
        self.assertIn(0, self.receiver.current_state(now=20.999))
        self.assertEqual(self.receiver.current_state(now=21.0), {})

    def test_non_loopback_sender_is_rejected_without_consuming_its_sequence(self):
        packet = encode_osc(values=VALID_VALUES)
        rejected = self.receiver.handle_datagram(
            packet, ("192.0.2.1", 9000), 10.0
        )
        accepted = self.receiver.handle_datagram(packet, ADDRESS, 10.1)

        self.assertEqual(rejected.reason, "non_loopback")
        self.assertTrue(accepted.accepted)

    def test_non_loopback_bind_host_is_refused_before_socket_creation(self):
        with patch("euterpe.analysis_features.socket.socket") as socket_factory:
            with self.assertRaises(AnalysisFeatureError) as raised:
                AnalysisFeatureReceiver(host="0.0.0.0")
        self.assertEqual(raised.exception.code, "loopback_only")
        socket_factory.assert_not_called()

    def test_bind_uses_only_ipv4_loopback_and_ephemeral_port_in_fixture(self):
        class FakeSocket:
            bound_address = None
            closed = False

            def bind(self, address):
                self.bound_address = address

            def getsockname(self):
                return (self.bound_address[0], 43210)

            def close(self):
                self.closed = True

        fake_socket = FakeSocket()
        receiver = AnalysisFeatureReceiver(port=0)
        with patch(
            "euterpe.analysis_features.socket.socket",
            return_value=fake_socket,
        ) as socket_factory:
            receiver.bind()
            receiver.close()

        socket_factory.assert_called_once_with(
            socket.AF_INET, socket.SOCK_DGRAM
        )
        self.assertEqual(fake_socket.bound_address, ("127.0.0.1", 0))
        self.assertTrue(fake_socket.closed)


if __name__ == "__main__":
    unittest.main()
