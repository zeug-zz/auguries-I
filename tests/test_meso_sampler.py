from pathlib import Path
import struct
import shutil
import unittest
import uuid
import wave
from test_choir_assets import write_inventory
from dataclasses import replace
from types import MappingProxyType
from unittest.mock import patch

from euterpe.meso import MesoRunner
from euterpe.meso_core import MacroInbox, MesoCore, default_config
from euterpe.fragments import FragmentRecord, FragmentState
from euterpe.meso_protocol import SamplerTrigger
from euterpe.meso_sampler import (
    MesoSampler,
)
from euterpe.score_osc import (
    MAX_SAMPLER_ACK_PACKET_BYTES,
    encode_sampler_loaded,
)


ROOT = Path(__file__).resolve().parents[1]


def _osc_string(value):
    encoded = value.encode("ascii") + b"\0"
    return encoded + b"\0" * (-len(encoded) % 4)


def decode_message(packet):
    address_end = packet.index(b"\0")
    address = packet[:address_end].decode("ascii")
    offset = (address_end + 4) & ~3
    tags_end = packet.index(b"\0", offset)
    tags = packet[offset:tags_end].decode("ascii")
    offset = (tags_end + 4) & ~3
    values = []
    for tag in tags[1:]:
        if tag == "i":
            values.append(struct.unpack_from(">i", packet, offset)[0])
            offset += 4
        elif tag == "f":
            values.append(struct.unpack_from(">f", packet, offset)[0])
            offset += 4
        elif tag == "s":
            end = packet.index(b"\0", offset)
            values.append(packet[offset:end].decode("ascii"))
            offset = (end + 4) & ~3
        else:
            raise AssertionError(f"unsupported OSC type {tag!r}")
    return address, tuple(values)


def write_wav(path, *, channels=1, seconds=0.02, rate=8_000):
    frames = int(seconds * rate)
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(channels)
        audio.setsampwidth(2)
        audio.setframerate(rate)
        audio.writeframes(b"\0\0" * frames * channels)


class FakeSender:
    def __init__(self):
        self.packets = []
        self.send_errors = 0
        self.fail_next = False
        self.closed = False

    def send(self, packet):
        if self.fail_next:
            self.fail_next = False
            self.send_errors += 1
            return
        self.packets.append(packet)

    def close(self):
        self.closed = True


class FakeDatagramSocket:
    def __init__(self):
        self.packets = []
        self.closed = False

    def enqueue(self, packet, address=("127.0.0.1", 9004)):
        self.packets.append((packet, address))

    def recvfrom(self, _limit):
        if not self.packets:
            raise BlockingIOError
        return self.packets.pop(0)

    def close(self):
        self.closed = True


class MesoSamplerTests(unittest.TestCase):
    def setUp(self):
        self.scratch = ROOT / "tmp" / f"test-meso-sampler-{uuid.uuid4().hex}"
        self.sandbox_root = self.scratch / "repo"
        self.runtime_dir = self.sandbox_root / "tmp" / "dissolution"
        self.render_dir = self.runtime_dir / "renders"
        self.fragment_dir = self.runtime_dir / "fragments"
        self.cutup_dir = self.runtime_dir / "cutups"
        self.voice_state_path = self.runtime_dir / "voice-state.json"
        self.runner_scratch = self.sandbox_root / "tmp" / "test-runner"
        self.sandbox_root.mkdir(parents=True)
        for target, name, value in (
            ("euterpe.meso_sampler", "REPO_ROOT", self.sandbox_root),
            ("euterpe.meso", "_REPO_ROOT", self.sandbox_root),
            ("euterpe.meso", "_TMP_ROOT", self.sandbox_root / "tmp"),
        ):
            root_patch = patch(f"{target}.{name}", value)
            root_patch.start()
            self.addCleanup(root_patch.stop)
        for directory in (self.render_dir, self.fragment_dir, self.cutup_dir):
            directory.mkdir(parents=True)
        self.runner_scratch.mkdir(parents=True)
        self.render = self.render_dir / f"{uuid.uuid4().hex}.wav"
        self.fragment = self.fragment_dir / (
            f"frag-{uuid.uuid4().int % 1_000_000_000:010d}-1.wav"
        )
        write_wav(self.render)
        write_wav(self.fragment, channels=2)
        self.render_relative = self.render.relative_to(self.sandbox_root).as_posix()
        self.fragment_relative = self.fragment.relative_to(self.sandbox_root).as_posix()
        self.fragments = FragmentState(
            records=(
                FragmentRecord(
                    self.fragment.stem,
                    self.fragment_relative,
                    1.0,
                    0.02,
                    self.fragment.stat().st_size,
                    2,
                    (1,),
                ),
            )
        )

    def tearDown(self):
        shutil.rmtree(self.scratch)

    def make_sampler(self):
        return MesoSampler(
            render_dir=self.render_dir,
            cutup_dir=self.cutup_dir,
            fragment_dir=self.fragment_dir,
            voice_state_path=self.voice_state_path,
        )

    def install_choir_assets(self):
        destination = self.sandbox_root / "assets" / "choir"
        destination.mkdir(parents=True)
        write_inventory(destination)

    def make_runner(self, sender, *, config=None):
        return MesoRunner(
            config=config or default_config("sampler-choir-test"),
            sender=sender,
            summary_path=self.runner_scratch / "summary.json",
            macro_path=self.runner_scratch / "macro.json",
            config_path=self.runner_scratch / "config.json",
            state_path=self.runner_scratch / "state.json",
            ledger_path=self.runner_scratch / "ledger.jsonl",
            stop_file_path=self.runner_scratch / "control" / "meso.stop",
            cue_port=0,
            capture_ack_port=0,
            fragment_dir=self.fragment_dir,
            render_dir=self.render_dir,
            cutup_dir=self.cutup_dir,
            voice_state_path=self.voice_state_path,
        )

    @staticmethod
    def fresh_summary(pitch_class):
        return {
            "schema": "euterpe.feature-summary/4",
            "fresh": True,
            "expires_at_unix": 200.0,
            "observed_at_unix": 100.0,
            "accepted": {
                "tempo": {"value": 120.0, "confidence": 0.9},
                "pitch_class": {"value": pitch_class, "confidence": 0.9},
                "loudness": {"value": -24.0, "confidence": 0.9},
                "brightness": {"value": 1_200.0, "confidence": 0.9},
                "density": {"value": 20.0, "confidence": 0.9},
            },
        }

    @staticmethod
    def make_inbox():
        return MacroInbox(
            seq=1,
            t_unix=101.0,
            live_bpm=120.0,
            palettes={},
            cue=None,
            rotations={},
        )

    def ready_choir_runner(self, sender, *, config=None):
        self.install_choir_assets()
        runner = self.make_runner(sender, config=config)
        packets, _events = runner.sampler.start(0.0, FragmentState())
        runner._send(packets)
        for name in ("choir-ah", "choir-ee", "choir-oo"):
            event = runner.sampler.acknowledge(name, True, 0.1)
            self.assertEqual(event.record["event"], "sampler-loaded")
        ready = runner.sampler.eligible_slots(0.1, FragmentState())
        self.assertEqual(
            {name for name in ready if name.startswith("choir-")},
            {"choir-ah", "choir-ee", "choir-oo"},
        )
        return runner, ready

    def test_loads_are_pending_until_ack_and_fragment_depth_is_restored(self):
        sampler = self.make_sampler()
        packets, events = sampler.start(0.0, self.fragments)
        loads = [decode_message(packet) for packet in packets]
        self.assertTrue(any(
            address == "/eu/sampler/load"
            and values == ("fragment-0", self.fragment_relative)
            for address, values in loads
        ))
        self.assertTrue(any(
            event.record.get("event") == "sampler-load"
            and event.record.get("slot") == "fragment-0"
            for event in events
        ))
        self.assertNotIn("fragment-0", sampler.eligible_slots(0.1, self.fragments))

        acknowledged = sampler.acknowledge("fragment-0", True, 0.1)
        self.assertEqual(acknowledged.record["event"], "sampler-loaded")
        eligible = sampler.eligible_slots(0.1, self.fragments)
        self.assertEqual(eligible["fragment-0"]["fragment_generation"], 2)
        self.assertTrue(eligible["fragment-0"]["ready"])

    def test_invalid_paths_stale_acks_and_changed_files_fail_closed(self):
        sampler = self.make_sampler()
        packets, _events = sampler.start(0.0, self.fragments)
        self.assertTrue(packets)
        sampler.acknowledge("fragment-0", True, 0.01)
        stale = sampler.acknowledge("fragment-0", True, 0.02)
        self.assertEqual(stale.record["event"], "sampler-ack-stale")

        self.assertTrue(sampler.trigger_is_ready(
            "fragment-0",
            self.fragment_relative,
            sampler.slots["fragment-0"].generation,
        ))
        self.fragment.write_bytes(self.fragment.read_bytes()[:-2])
        self.assertNotIn("fragment-0", sampler.eligible_slots(0.2, self.fragments))
        trigger = sampler.acknowledge("fragment-0", True, 0.2)
        self.assertEqual(trigger.record["event"], "sampler-ack-stale")

        invalid = {
            "blake-a": {
                "path": "../outside.wav",
                "generation": 5,
                "ready": True,
            },
            "fragment-0": {
                "path": self.fragment_relative,
                "generation": 7,
                "ready": True,
            },
        }
        restored = self.make_sampler()
        restored.restore(invalid, self.fragments, 1.0)
        self.assertIsNone(restored.slots["blake-a"].path)
        self.assertIsNone(restored.slots["fragment-0"].path)
        self.assertFalse(restored.slots["fragment-0"].ready)

    def test_timed_out_load_is_quarantined_and_late_ack_is_stale(self):
        sampler = self.make_sampler()
        packets, _events = sampler.start(0.0, self.fragments)
        self.assertTrue(packets)
        _packets, timeout_events = sampler.sync(3.0, self.fragments)
        self.assertTrue(any(
            event.record.get("event") == "sampler-load-timeout"
            and event.record.get("slot") == "fragment-0"
            for event in timeout_events
        ))
        late = sampler.acknowledge("fragment-0", True, 3.1)
        self.assertEqual(late.record["event"], "sampler-ack-stale")
        self.assertEqual(late.record["reason"], "no_pending_load")
        self.assertNotIn("fragment-0", sampler.eligible_slots(3.1, self.fragments))

    def test_failed_load_ack_never_makes_a_slot_eligible(self):
        sampler = self.make_sampler()
        sampler.start(0.0, self.fragments)
        failed = sampler.acknowledge("fragment-0", False, 0.1)
        self.assertEqual(failed.record["event"], "sampler-load-failed")
        self.assertFalse(failed.record["ready"])
        self.assertNotIn("fragment-0", sampler.eligible_slots(0.2, self.fragments))

    def test_runner_multiplexes_load_ack_and_sends_only_after_readiness(self):
        scratch = self.runner_scratch
        sender = FakeSender()
        runner = MesoRunner(
            config=default_config("sampler-test"),
            sender=sender,
            summary_path=scratch / "summary.json",
            macro_path=scratch / "macro.json",
            config_path=scratch / "config.json",
            state_path=scratch / "state.json",
            ledger_path=scratch / "ledger.jsonl",
            stop_file_path=scratch / "control" / "meso.stop",
            cue_port=0,
            capture_ack_port=0,
            fragment_dir=self.fragment_dir,
            render_dir=self.render_dir,
            cutup_dir=self.cutup_dir,
            voice_state_path=self.voice_state_path,
        )
        try:
            restored_fragments = runner._restore_fragment_inventory(
                {
                    "fragments_ready": [
                        {
                            "id": self.fragment.stem,
                            "path": self.fragment_relative,
                            "created_at": 1.0,
                            "seconds": 0.02,
                            "bytes": self.fragment.stat().st_size,
                            "generation": 2,
                            "lineage": [1],
                            "playing": True,
                        }
                    ]
                }
            )
            self.assertEqual(len(restored_fragments.records), 1)
            self.assertFalse(restored_fragments.records[0].playing)
            packets, _events = runner.sampler.start(0.0, restored_fragments)
            runner._send(packets)
            blake_slot = runner.sampler.slots["blake-a"]
            self.assertEqual(blake_slot.path, self.render_relative)
            load_index = next(
                index
                for index, packet in enumerate(sender.packets)
                if decode_message(packet)
                == ("/eu/sampler/load", ("blake-a", self.render_relative))
            )
            ack_socket = FakeDatagramSocket()
            runner.capture_ack_socket.close()
            runner.capture_ack_socket = ack_socket
            ack_socket.enqueue(
                encode_sampler_loaded("blake-a", 1),
                ("127.0.0.1", runner.capture_ack_port),
            )
            ack_events = runner._read_capture_ack(0.1)
            self.assertEqual(ack_events[0].record["event"], "sampler-loaded")
            self.assertLessEqual(
                len(encode_sampler_loaded("blake-a", 1)),
                MAX_SAMPLER_ACK_PACKET_BYTES,
            )
            ack_socket.enqueue(
                encode_sampler_loaded("unknown-slot", 0),
                ("127.0.0.1", runner.capture_ack_port),
            )
            rejected_ack = runner._read_capture_ack(0.15)
            self.assertEqual(
                rejected_ack[0].record["event"], "sampler-ack-rejected"
            )

            trigger = SamplerTrigger(
                channel=4,
                slot="blake-a",
                path=self.render_relative,
                generation=blake_slot.generation,
                start=0.1,
                length=0.2,
                transpose=3.0,
                reverse=0,
                gain=0.4,
            )
            sent, suppressed = runner._send_sampler_triggers(
                (trigger,), 0.2
            )
            self.assertEqual(sent, (trigger,))
            self.assertFalse(suppressed)
            trigger_index = next(
                index
                for index, packet in enumerate(sender.packets)
                if decode_message(packet)[0] == "/eu/sampler/slice"
            )
            self.assertLess(load_index, trigger_index)

            sender.fail_next = True
            sent, suppressed = runner._send_sampler_triggers(
                (trigger,), 0.25
            )
            self.assertFalse(sent)
            self.assertEqual(suppressed, (4,))
            self.assertTrue(runner.send_error)

            self.render.write_bytes(self.render.read_bytes()[:-2])
            sent, suppressed = runner._send_sampler_triggers(
                (trigger,), 0.3
            )
            self.assertFalse(sent)
            self.assertEqual(suppressed, (4,))
            self.assertEqual(
                sum(
                    decode_message(packet)[0] == "/eu/sampler/slice"
                    for packet in sender.packets
                ),
                1,
            )
        finally:
            runner.cue_socket.close()
            runner.capture_ack_socket.close()
            import shutil

            shutil.rmtree(scratch)

    def test_channel_two_triggers_ready_choir_slots_at_nearest_drone_pitch(self):
        sender = FakeSender()
        runner, _ready = self.ready_choir_runner(sender)
        try:
            reference = 60
            for pitch_class in (0, 3, 7, 11):
                for name in ("choir-ah", "choir-ee", "choir-oo"):
                    runner.sampler.slots[name].busy_until = 0.0
                sender.packets.clear()
                now = 0.0
                state = runner.core.initial_state(now)
                result = runner.core.tick(
                    state,
                    now,
                    self.fresh_summary(pitch_class),
                    self.make_inbox(),
                    now_unix=100.0,
                    sampler_slots=runner.sampler.eligible_slots(
                        now, FragmentState()
                    ),
                )
                found = None
                for now in (0.0625, 0.125, 0.25):
                    result = runner.core.tick(
                        result.state,
                        now,
                        self.fresh_summary(pitch_class),
                        None,
                        now_unix=100.0,
                        sampler_slots=runner.sampler.eligible_slots(
                            now, FragmentState()
                        ),
                    )
                    for trigger in result.sampler_triggers:
                        if trigger.channel != 2:
                            continue
                        sent, suppressed = runner._send_sampler_triggers(
                            (trigger,), now
                        )
                        self.assertEqual(sent, (trigger,))
                        self.assertFalse(suppressed)
                        found = trigger
                        break
                    if found is not None:
                        break
                self.assertIsNotNone(found, f"no choir trigger for pitch class {pitch_class}")
                self.assertIn(found.slot, {"choir-ah", "choir-ee", "choir-oo"})
                self.assertEqual(
                    found.path,
                    f"assets/choir/{found.slot.removeprefix('choir-')}.wav",
                )
                expected = (pitch_class - reference % 12 + 6) % 12 - 6
                self.assertEqual(found.transpose, float(expected))
                self.assertLessEqual(abs(found.transpose), 12.0)
                slice_messages = [
                    decode_message(packet)
                    for packet in sender.packets
                    if decode_message(packet)[0] == "/eu/sampler/slice"
                ]
                self.assertEqual(len(slice_messages), 1)
                address, values = slice_messages[0]
                self.assertEqual(address, "/eu/sampler/slice")
                self.assertEqual(values[0], 2)
                self.assertEqual(values[1], found.slot)
                self.assertAlmostEqual(values[4], expected, places=4)
        finally:
            runner.cue_socket.close()
            runner.capture_ack_socket.close()

    def test_channel_two_choir_triggers_stay_suppressed_when_layer_is_disabled(self):
        sender = FakeSender()
        config = default_config("sampler-choir-disabled-test")
        layers = dict(config.layers)
        layers["choir"] = False
        disabled = replace(config, layers=MappingProxyType(layers))
        runner, ready = self.ready_choir_runner(sender, config=disabled)
        try:
            self.assertTrue(any(name.startswith("choir-") for name in ready))
            state = runner.core.initial_state(0.0)
            results = []
            result = runner.core.tick(
                state,
                0.0,
                self.fresh_summary(7),
                self.make_inbox(),
                now_unix=100.0,
                sampler_slots=ready,
            )
            results.append(result)
            for now in (0.0625, 0.125, 0.25, 0.375, 0.5):
                result = runner.core.tick(
                    result.state,
                    now,
                    self.fresh_summary(7),
                    None,
                    now_unix=100.0,
                    sampler_slots=ready,
                )
                results.append(result)
            self.assertFalse(
                any(
                    trigger.channel == 2
                    for item in results
                    for trigger in item.sampler_triggers
                )
            )
            self.assertFalse(
                any(
                    decode_message(packet)[0] == "/eu/sampler/slice"
                    and decode_message(packet)[1][0] == 2
                    for packet in sender.packets
                )
            )
        finally:
            runner.cue_socket.close()
            runner.capture_ack_socket.close()

    def test_sampler_state_records_slots_and_counters_without_trigger_ledger_rows(self):
        sampler = self.make_sampler()
        packets, events = sampler.start(0.0, FragmentState())
        self.assertTrue(packets)
        sampler.acknowledge("blake-a", True, 0.1)
        sampler.trigger_counts[4] = 3
        saved = sampler.state_payload()
        self.assertEqual(saved["blake-a"]["path"], self.render_relative)
        self.assertTrue(saved["blake-a"]["ready"])
        self.assertIn("triggered", saved["counters"])
        self.assertTrue(all(event.record.get("event") == "sampler-load" for event in events))

        restored = self.make_sampler()
        restored.restore(saved, FragmentState(), 2.0)
        self.assertFalse(restored.slots["blake-a"].ready)
        self.assertEqual(restored.slots["blake-a"].path, self.render_relative)
        self.assertEqual(restored.state_payload()["counters"], saved["counters"])


if __name__ == "__main__":
    unittest.main()
