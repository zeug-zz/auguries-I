import struct
import unittest

from euterpe.analysis_features import _read_osc_string
from euterpe.score_osc import (
    CAPTURE_ACK_PORT,
    CUE_PORT,
    CONTROL_CCS,
    MAX_CUE_PACKET_BYTES,
    MAX_CAPTURE_ACK_PACKET_BYTES,
    MAX_SAMPLER_PACKET_BYTES,
    MAX_SAMPLER_ACK_PACKET_BYTES,
    SAMPLER_SLOT_IDS,
    NOTE_CHANNELS,
    SCORE_PORT,
    ScoreOscError,
    ScoreSender,
    decode_capture_ack,
    decode_sampler_loaded,
    encode_alloff,
    encode_capture,
    encode_capture_ack,
    encode_capture_busy,
    encode_cue,
    encode_learn,
    encode_learn_note,
    encode_note,
    encode_slew,
    encode_status,
    encode_sampler_load,
    encode_sampler_slice,
    encode_sampler_loaded,
    decode_cue,
)


def _osc_string(value: bytes) -> bytes:
    encoded = value + b"\0"
    return encoded + b"\0" * (-len(encoded) % 4)


def _capture_ack_packet(filename: str, typetags: str, payload: bytes) -> bytes:
    return (
        _osc_string(b"/eu/captured")
        + _osc_string(typetags.encode("ascii"))
        + _osc_string(filename.encode("ascii"))
        + payload
    )


class FakeSocket:
    def __init__(self, *args):
        self.sent = []
        self.error = False

    def sendto(self, packet, target):
        if self.error:
            raise OSError("fake failure")
        self.sent.append((packet, target))

    def close(self):
        pass


class ScoreOscTests(unittest.TestCase):
    def test_exact_fixtures(self):
        self.assertEqual(
            encode_note(1, 67, 90),
            b"/eu/note\0\0\0\0,iii\0\0\0\0" + struct.pack(">iii", 1, 67, 90),
        )
        self.assertEqual(encode_alloff(), b"/eu/alloff\0\0,\0\0\0")
        self.assertEqual(
            encode_capture(9.0),
            b"/eu/capture\0,f\0\0" + struct.pack(">f", 9.0),
        )
        self.assertEqual(
            encode_learn(102, 10),
            b"/eu/learn\0\0\0,ii\0" + struct.pack(">ii", 102, 10),
        )
        self.assertEqual(
            encode_learn_note(6, 55),
            b"/eu/learn_note\0\0,ii\0" + struct.pack(">ii", 6, 55),
        )
        self.assertEqual(
            encode_slew(107, 3.0),
            b"/eu/slew\0\0\0\0,if\0" + struct.pack(">if", 107, 3.0),
        )
        self.assertEqual(
            encode_cue("next", 7),
            b"/euterpe/cue\0\0\0\0,si\0next\0\0\0\0"
            + struct.pack(">i", 7),
        )
        self.assertEqual(decode_cue(encode_cue("next", 7)), ("next", 7))
        self.assertEqual(CUE_PORT, 9003)
        self.assertEqual(CAPTURE_ACK_PORT, 9004)
        self.assertLessEqual(len(encode_cue("capture", 1)), MAX_CUE_PACKET_BYTES)
        self.assertEqual(
            encode_capture_ack("frag-1730000000000-12.wav", 6.0),
            b"/eu/captured\0\0\0\0,sf\0frag-1730000000000-12.wav\0\0\0"
            + struct.pack(">f", 6.0),
        )
        cleaned_filename = "frag-1730000000000-cleaned-12.wav"
        self.assertEqual(
            decode_capture_ack(
                encode_capture_ack(cleaned_filename, 6.0)
            ).filename,
            cleaned_filename,
        )
        self.assertEqual(
            decode_capture_ack(
                encode_capture_ack("frag-1730000000000-12.wav", 6.0)
            ).status,
            "complete",
        )
        self.assertEqual(
            encode_capture_busy(),
            b"/eu/captured\0\0\0\0,s\0\0busy\0\0\0\0",
        )
        self.assertEqual(
            decode_capture_ack(encode_capture_busy()).status,
            "busy",
        )
        load_packet = encode_sampler_load(
            "blake-a",
            "tmp/dissolution/renders/line.aiff",
        )
        self.assertEqual(
            load_packet,
            _osc_string(b"/eu/sampler/load")
            + _osc_string(b",ss")
            + _osc_string(b"blake-a")
            + _osc_string(b"tmp/dissolution/renders/line.aiff"),
        )
        self.assertLessEqual(len(load_packet), MAX_SAMPLER_PACKET_BYTES)
        slice_packet = encode_sampler_slice(
            4,
            "fragment-0",
            0.125,
            0.25,
            -12.0,
            1,
            0.5,
        )
        self.assertEqual(
            slice_packet,
            _osc_string(b"/eu/sampler/slice")
            + _osc_string(b",isfffif")
            + struct.pack(">i", 4)
            + _osc_string(b"fragment-0")
            + struct.pack(">fffif", 0.125, 0.25, -12.0, 1, 0.5),
        )
        self.assertLessEqual(len(slice_packet), MAX_SAMPLER_PACKET_BYTES)
        self.assertEqual(
            encode_sampler_loaded("fragment-0", 1),
            _osc_string(b"/eu/sampler/loaded")
            + _osc_string(b",si")
            + _osc_string(b"fragment-0")
            + struct.pack(">i", 1),
        )
        loaded = decode_sampler_loaded(encode_sampler_loaded("fragment-0", 1))
        self.assertEqual((loaded.slot, loaded.ready), ("fragment-0", True))
        failed = decode_sampler_loaded(encode_sampler_loaded("not-inventory", 0))
        self.assertEqual((failed.slot, failed.ready), ("not-inventory", False))

    def test_sampler_load_encoder_rejects_unapproved_slots_and_paths(self):
        self.assertEqual(len(SAMPLER_SLOT_IDS), 11)
        self.assertEqual(
            encode_sampler_load("fragment-2", "tmp/dissolution/fragments/frag-1.wav")
            [:16],
            b"/eu/sampler/load",
        )
        invalid_loads = (
            (True, "tmp/dissolution/renders/line.aiff"),
            ("unknown", "tmp/dissolution/renders/line.aiff"),
            ("blake-a", "/tmp/dissolution/renders/line.aiff"),
            ("blake-a", "tmp/dissolution/fragments/frag-1.wav"),
            ("blake-a", "tmp/dissolution/renders/../secret.wav"),
            ("blake-a", "tmp/dissolution/renders/sub/line.aiff"),
            ("blake-a", "tmp/dissolution/renders/line.wav/"),
            ("fragment-0", "tmp/dissolution/fragments/frag-1.aiff"),
            ("fragment-0", "tmp/dissolution/fragments/frag 1.wav"),
            ("choir-ah", "assets/choir/ee.wav"),
            ("choir-ah", "assets/choir/../secret.wav"),
            ("blake-a", "tmp/dissolution/renders/line-😀.aiff"),
            ("blake-a", "tmp/dissolution/renders/" + "x" * 130 + ".aiff"),
        )
        for slot, path in invalid_loads:
            with self.subTest(slot=slot, path=path), self.assertRaises(
                ScoreOscError
            ) as caught:
                encode_sampler_load(slot, path)
            self.assertIn(
                caught.exception.code,
                {"invalid_sampler_slot", "invalid_sampler_path"},
            )

    def test_sampler_slice_encoder_rejects_invalid_fields_and_float32_collapse(self):
        valid = (4, "blake-a", 0.2, 0.3, 0.0, 0, 0.75)
        invalid_slices = (
            ((7, *valid[1:]), "invalid_channel"),
            ((True, *valid[1:]), "invalid_channel"),
            ((4, "unknown", *valid[2:]), "invalid_sampler_slot"),
            ((4, "blake-a", -0.1, *valid[3:]), "invalid_sampler_slice"),
            ((4, "blake-a", 1.0, *valid[3:]), "invalid_sampler_slice"),
            ((4, "blake-a", float("nan"), *valid[3:]), "invalid_sampler_slice"),
            ((4, "blake-a", 10**1000, *valid[3:]), "invalid_sampler_slice"),
            ((4, "blake-a", 0.2, 0.0, *valid[4:]), "invalid_sampler_slice"),
            ((4, "blake-a", 0.8, 0.3, *valid[4:]), "invalid_sampler_slice"),
            ((4, "blake-a", 0.2, float("inf"), *valid[4:]), "invalid_sampler_slice"),
            ((4, "blake-a", 0.2, 10**1000, *valid[4:]), "invalid_sampler_slice"),
            ((4, "blake-a", 0.2, 0.3, -24.1, *valid[5:]), "invalid_sampler_transpose"),
            ((4, "blake-a", 0.2, 0.3, 24.1, *valid[5:]), "invalid_sampler_transpose"),
            ((4, "blake-a", 0.2, 0.3, float("nan"), *valid[5:]), "invalid_sampler_transpose"),
            ((4, "blake-a", 0.2, 0.3, 10**1000, *valid[5:]), "invalid_sampler_transpose"),
            ((4, "blake-a", 0.2, 0.3, 0.0, 2, 0.5), "invalid_sampler_reverse"),
            ((4, "blake-a", 0.2, 0.3, 0.0, True, 0.5), "invalid_sampler_reverse"),
            ((4, "blake-a", 0.2, 0.3, 0.0, 0.0, 0.5), "invalid_sampler_reverse"),
            ((4, "blake-a", 0.2, 0.3, 0.0, 0, -0.1), "invalid_sampler_gain"),
            ((4, "blake-a", 0.2, 0.3, 0.0, 0, 1.1), "invalid_sampler_gain"),
            ((4, "blake-a", 0.2, 0.3, 0.0, 0, float("nan")), "invalid_sampler_gain"),
            ((4, "blake-a", 0.2, 0.3, 0.0, 0, 10**1000), "invalid_sampler_gain"),
            ((4, "blake-a", 0.2, 0.3, 0.0, 0, True), "invalid_sampler_gain"),
        )
        for arguments, code in invalid_slices:
            with self.subTest(arguments=arguments), self.assertRaises(
                ScoreOscError
            ) as caught:
                encode_sampler_slice(*arguments)
            self.assertEqual(caught.exception.code, code)

        for start, length in ((0.999999999, 1e-10), (0.0, 1e-100)):
            with self.subTest(start=start, length=length), self.assertRaises(
                ScoreOscError
            ) as caught:
                encode_sampler_slice(4, "blake-a", start, length, 0.0, 0, 0.5)
            self.assertEqual(caught.exception.code, "invalid_sampler_slice")

        for channel in (2, 4, 6):
            packet = encode_sampler_slice(
                channel, "choir-ah", 0.0, 1.0, 24.0, 0, 1.0
            )
            self.assertLessEqual(len(packet), MAX_SAMPLER_PACKET_BYTES)

    def test_sampler_loaded_ack_decoder_rejects_malformed_packets(self):
        valid = encode_sampler_loaded("fragment-0", 1)
        invalid = (
            (b"/x" + valid[2:], "unknown_address"),
            (
                _osc_string(b"/eu/sampler/loaded")
                + _osc_string(b",sf")
                + _osc_string(b"fragment-0")
                + struct.pack(">f", 1.0),
                "invalid_typetags",
            ),
            (
                _osc_string(b"/eu/sampler/loaded")
                + _osc_string(b",si")
                + _osc_string(b"unknown-slot")
                + struct.pack(">i", 1),
                "invalid_sampler_status",
            ),
            (
                _osc_string(b"/eu/sampler/loaded")
                + _osc_string(b",si")
                + _osc_string(b"fragment-0")
                + struct.pack(">i", 2),
                "invalid_sampler_status",
            ),
            (valid + b"\0\0\0\0", "invalid_argument_length"),
            (valid + b"\0" * MAX_SAMPLER_ACK_PACKET_BYTES, "oversized_packet"),
            (valid + b"\0", "invalid_alignment"),
        )
        for packet, code in invalid:
            with self.subTest(code=code), self.assertRaises(
                ScoreOscError
            ) as caught:
                decode_sampler_loaded(packet)
            self.assertEqual(caught.exception.code, code)

        for slot, status in (("", 0), ("bad slot", 0), ("unknown-slot", 1), ("fragment-0", 2)):
            with self.subTest(slot=slot, status=status), self.assertRaises(
                ScoreOscError
            ):
                encode_sampler_loaded(slot, status)

    def test_rejects_ranges_and_types(self):
        cases = (
            (lambda: encode_note(7, 60, 90), "invalid_channel"),
            (lambda: encode_note(1, True, 90), "invalid_pitch"),
            (lambda: encode_note(1, 128, 90), "invalid_pitch"),
            (lambda: encode_note(1, 60, 128), "invalid_velocity"),
            (lambda: encode_note(1, 60, 1.0), "invalid_velocity"),
        )
        for call, code in cases:
            with self.subTest(code=code), self.assertRaises(ScoreOscError) as caught:
                call()
            self.assertEqual(caught.exception.code, code)
        for cc, code in ((102, "feature_cc_reserved"), (12, "invalid_cc")):
            with self.assertRaises(ScoreOscError) as caught:
                from euterpe.score_osc import encode_cc
                encode_cc(cc, 1)
            self.assertEqual(caught.exception.code, code)
        for cc, seconds, code in (
            (12, 10, "invalid_cc"),
            (True, 10, "invalid_cc"),
            (102, 0, "invalid_learn_seconds"),
            (102, 21, "invalid_learn_seconds"),
            (102, True, "invalid_learn_seconds"),
            (102, 10.0, "invalid_learn_seconds"),
        ):
            with self.subTest(cc=cc, seconds=seconds), self.assertRaises(
                ScoreOscError
            ) as caught:
                encode_learn(cc, seconds)
            self.assertEqual(caught.exception.code, code)
        for channel, pitch, code in (
            (7, 55, "invalid_channel"),
            (1, -1, "invalid_pitch"),
            (1, 128, "invalid_pitch"),
            (1, True, "invalid_pitch"),
        ):
            with self.subTest(channel=channel, pitch=pitch), self.assertRaises(
                ScoreOscError
            ) as caught:
                encode_learn_note(channel, pitch)
            self.assertEqual(caught.exception.code, code)
        from euterpe.score_osc import encode_slew
        with self.assertRaises(ScoreOscError):
            encode_slew(107, 4.0)
        from euterpe.score_osc import encode_capture
        for value in (9.5, 0, float("inf")):
            with self.assertRaises(ScoreOscError):
                encode_capture(value)
        for filename in (
            "../frag-1730000000000-1.wav",
            "/tmp/frag-1730000000000-1.wav",
            "frag-a.wav",
            "frag-1730000000000-1-extra.wav",
            "frag-1730000000000-cleaned.wav",
            "frag-1730000000000-raw-1.wav",
        ):
            with self.subTest(filename=filename), self.assertRaises(ScoreOscError):
                encode_capture_ack(filename, 6.0)
        for seconds in (0, 9.5, float("nan")):
            with self.subTest(seconds=seconds), self.assertRaises(ScoreOscError):
                encode_capture_ack("frag-1730000000000-1.wav", seconds)
        for cue, sequence in (
            ("", 1),
            ("n\u00e9xt", 1),
            ("next\n", 1),
            ("next", 0),
            ("next", True),
            ("next", 1 << 31),
        ):
            with self.subTest(cue=cue, sequence=sequence), self.assertRaises(
                ScoreOscError
            ):
                encode_cue(cue, sequence)

    def test_learn_encoders_accept_all_documented_control_and_note_mappings(self):
        self.assertEqual(CONTROL_CCS[112], "drone_shade")
        for cc in CONTROL_CCS:
            with self.subTest(cc=cc):
                packet = encode_learn(cc, 1)
                address, offset = _read_osc_string(packet, 0)
                tags, offset = _read_osc_string(packet, offset)
                self.assertEqual((address, tags), (b"/eu/learn", b",ii"))
                self.assertEqual(struct.unpack_from(">ii", packet, offset), (cc, 1))

        for channel in NOTE_CHANNELS:
            with self.subTest(channel=channel):
                packet = encode_learn_note(channel, 55)
                address, offset = _read_osc_string(packet, 0)
                tags, offset = _read_osc_string(packet, offset)
                self.assertEqual(
                    (address, tags),
                    (b"/eu/learn_note", b",ii"),
                )
                self.assertEqual(
                    struct.unpack_from(">ii", packet, offset),
                    (channel, 55),
                )

    def test_cue_decoder_rejects_wrong_shape_and_oversized_packets(self):
        packet = encode_cue("speak", 12)
        self.assertEqual(decode_cue(packet), ("speak", 12))
        cases = (
            (b"/x" + packet[2:], "unknown_address"),
            (packet[:-4] + struct.pack(">i", -1), "invalid_sequence"),
            (packet + b"\0\0\0\0", "invalid_argument_length"),
            (packet + b"\0" * MAX_CUE_PACKET_BYTES, "oversized_packet"),
        )
        for malformed, code in cases:
            with self.subTest(code=code), self.assertRaises(ScoreOscError) as caught:
                decode_cue(malformed)
            self.assertEqual(caught.exception.code, code)

    def test_capture_ack_decoder_rejects_bad_shapes_and_paths(self):
        valid = encode_capture_ack("frag-1730000000000-19.wav", 4.5)
        cases = (
            (b"/x" + valid[2:], "unknown_address"),
            (valid + b"\0\0\0\0", "invalid_argument_length"),
            (valid + b"\0" * MAX_CAPTURE_ACK_PACKET_BYTES, "oversized_packet"),
            (
                b"/eu/captured\0\0\0\0,sf\0../evil.wav\0"
                + struct.pack(">f", 1.0),
                "invalid_capture_filename",
            ),
            (
                encode_capture_ack("frag-1730000000000-1.wav", 1.0)[:-4]
                + struct.pack(">f", float("nan")),
                "invalid_capture_seconds",
            ),
        )
        for packet, code in cases:
            with self.subTest(code=code), self.assertRaises(ScoreOscError) as caught:
                decode_capture_ack(packet)
            self.assertEqual(caught.exception.code, code)

    def test_capture_ack_decoder_accepts_int_and_float_seconds(self):
        filename = "frag-1730000000000-19.wav"
        for typetags, payload, expected_seconds in (
            (",si", struct.pack(">i", 6), 6.0),
            (",sf", struct.pack(">f", 6.25), 6.25),
        ):
            with self.subTest(typetags=typetags):
                packet = _capture_ack_packet(filename, typetags, payload)
                acknowledgement = decode_capture_ack(packet)
                self.assertEqual(acknowledgement.status, "complete")
                self.assertEqual(acknowledgement.filename, filename)
                self.assertEqual(acknowledgement.seconds, expected_seconds)

    def test_capture_ack_decoder_reports_unexpected_typetag(self):
        filename = "frag-1730000000000-19.wav"
        packet = _capture_ack_packet(
            filename,
            ",sii",
            struct.pack(">ii", 6, 1),
        )
        with self.assertRaises(ScoreOscError) as caught:
            decode_capture_ack(packet)
        self.assertEqual(caught.exception.code, "invalid_typetags")
        self.assertEqual(caught.exception.received_typetag, ",sii")

    def test_capture_ack_rejections_keep_the_parsed_typetag(self):
        packet = _capture_ack_packet(
            "../outside.wav",
            ",sf",
            struct.pack(">f", 6.0),
        )
        with self.assertRaises(ScoreOscError) as caught:
            decode_capture_ack(packet)
        self.assertEqual(caught.exception.code, "invalid_capture_filename")
        self.assertEqual(caught.exception.received_typetag, ",sf")

    def test_status_osc_packet_has_fixed_typed_fields(self):
        packet = encode_status(
            {
                "region_index": 2,
                "dissolution_index": 0.375,
                "frozen": True,
                "silenced": False,
                "ending": True,
                "macro_stale": False,
                "runaway_alert": True,
                "self_echo_active": False,
                "pitch_class": 7,
            }
        )
        address, offset = _read_osc_string(packet, 0)
        tags, offset = _read_osc_string(packet, offset)
        self.assertEqual(address, b"/eu/status")
        self.assertEqual(tags, b",ifiiiiiii")
        values = struct.unpack_from(">ifiiiiiii", packet, offset)
        self.assertEqual(values, (2, 0.375, 1, 0, 1, 0, 1, 0, 7))
        self.assertEqual(
            packet,
            b"/eu/status\0\0,ifiiiiiii\0\0"
            + struct.pack(">ifiiiiiii", 2, 0.375, 1, 0, 1, 0, 1, 0, 7),
        )
        offset += struct.calcsize(">ifiiiiiii")
        self.assertEqual(offset, len(packet))
        valid = {
            "region_index": 2,
            "dissolution_index": 0.375,
            "frozen": True,
            "silenced": False,
            "ending": True,
            "macro_stale": False,
            "runaway_alert": True,
            "self_echo_active": False,
            "pitch_class": 7,
        }
        invalid_statuses = (
            ["not", "a", "mapping"],
            {**valid, "region_index": 5},
            {**valid, "dissolution_index": float("nan")},
            {**valid, "dissolution_index": True},
            {**valid, "dissolution_index": 10**1000},
            {key: value for key, value in valid.items() if key != "ending"},
            {**valid, "unknown_flag": False},
            {**valid, "macro_stale": 1},
            {**valid, "pitch_class": -2},
            {**valid, "pitch_class": 12},
            {**valid, "pitch_class": True},
            {key: value for key, value in valid.items() if key != "pitch_class"},
        )
        for invalid in invalid_statuses:
            with self.subTest(invalid=type(invalid).__name__), self.assertRaises(
                ScoreOscError
            ):
                encode_status(invalid)

    def test_targets_and_send(self):
        for host in ("192.168.1.2", "localhost"):
            with self.assertRaises(ScoreOscError):
                ScoreSender(host)
        for host in ("127.0.0.1", "::1"):
            sender = ScoreSender(host, sock_factory=FakeSocket)
            packet = encode_alloff()
            sender.send(packet)
            self.assertEqual(sender._socket.sent, [(packet, (host, 9002))])
            sender._socket.error = True
            sender.send(packet)
            self.assertEqual(sender.send_errors, 1)
            sender.close()

    def test_sender_sends_learn_datagrams_through_the_score_port(self):
        sender = ScoreSender(sock_factory=FakeSocket)
        sender.learn(107, 10)
        sender.learn_note(6, 55)
        self.assertEqual(
            sender._socket.sent,
            [
                (encode_learn(107, 10), ("127.0.0.1", SCORE_PORT)),
                (encode_learn_note(6, 55), ("127.0.0.1", SCORE_PORT)),
            ],
        )
        sender.close()

    def test_strings_round_trip_with_reference_reader(self):
        packet = encode_note(1, 67, 90)
        address, offset = _read_osc_string(packet, 0)
        tags, _ = _read_osc_string(packet, offset)
        self.assertEqual(address, b"/eu/note")
        self.assertEqual(tags, b",iii")


if __name__ == "__main__":
    unittest.main()
