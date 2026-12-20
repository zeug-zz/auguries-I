import json
from collections import deque
from contextlib import redirect_stderr
from dataclasses import replace
from io import StringIO
from pathlib import Path
import shutil
import struct
import unittest
import uuid
import wave
from types import MappingProxyType
from unittest.mock import patch

from euterpe.analysis_features import _read_osc_string
from euterpe.dissolution_score import initial_state as initial_score_state
from euterpe.meso import (
    CUE_DEBOUNCE_SECONDS,
    MesoRunner,
    MesoRunnerError,
    main,
    resolve_cleaned_evidence_path,
    state_payload,
)
from euterpe.meso_core import (
    CC_CEILINGS,
    DRONE_SHADE_BY_REGION,
    DRONE_SHADE_CC,
    MACRO_INBOX_SCHEMA,
    LAYER_FLAGS,
    MesoCore,
    MesoConfig,
    MesoError,
    MacroCue,
    MacroInbox,
    default_config,
    parse_macro_inbox,
    voicing_bucket,
    voicing_for,
)
from euterpe.meso_protocol import _summary_is_fresh
from euterpe.ortf_features import (
    CLEANED_EVIDENCE_SCHEMA,
    CLEANED_EVIDENCE_SOURCE,
    EMPTY_CLEANED_STATE,
)
from euterpe.regions import RegionState
from euterpe.rotations import (
    ErosionState,
    current_rotation,
    levels,
    resolve_rotation,
)
from euterpe.score_osc import (
    encode_alloff,
    encode_capture_ack,
    encode_capture_busy,
    encode_cue,
)


def decode_packet(packet):
    address, offset = _read_osc_string(packet, 0)
    tags, offset = _read_osc_string(packet, offset)
    values = []
    for tag in tags[1:].decode("ascii"):
        if tag == "i":
            values.append(struct.unpack_from(">i", packet, offset)[0])
            offset += 4
        elif tag == "f":
            values.append(struct.unpack_from(">f", packet, offset)[0])
            offset += 4
        elif tag == "s":
            value, offset = _read_osc_string(packet, offset)
            values.append(value.decode("ascii"))
        else:
            raise AssertionError(f"unexpected OSC tag {tag}")
    return address.decode("ascii"), tuple(values)


def _osc_string(value):
    encoded = value + b"\0"
    return encoded + b"\0" * (-len(encoded) % 4)


def _capture_ack_packet(filename, typetags, payload):
    return (
        _osc_string(b"/eu/captured")
        + _osc_string(typetags.encode("ascii"))
        + _osc_string(filename.encode("ascii"))
        + payload
    )


def isolated_scratch(prefix):
    path = Path("tmp") / f"{prefix}{uuid.uuid4().hex}"
    path.mkdir(parents=True)
    return path


def isolated_tascam_scratch(prefix):
    root = Path("tmp/tascam-wet-stem-mix")
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"{prefix}{uuid.uuid4().hex}"
    path.mkdir()
    return path


def fresh_summary(pitch_class=4, *, confidence=0.9, density=20, expiry=200.0):
    return {
        "schema": "euterpe.feature-summary/3",
        "fresh": True,
        "expires_at_unix": expiry,
        "accepted": {
            "tempo": {"value": 72, "confidence": 0.9},
            "pitch_class": {"value": pitch_class, "confidence": confidence},
            "loudness": {"value": -24.0, "confidence": 0.9},
            "brightness": {"value": 1200.0, "confidence": 0.9},
            "density": {"value": density, "confidence": 0.9},
        },
    }


def room_summary(
    pitch_class=4,
    *,
    loudness_ratio_db=-6.0,
    damping=0.5,
    confidence=0.9,
    expiry=500.0,
):
    payload = fresh_summary(pitch_class, expiry=expiry)
    payload.update(
        {
            "schema": "euterpe.feature-summary/4",
            "observed_at_unix": 100.0,
            "output": {
                "fresh": True,
                "loudness_db": -20.0,
                "brightness_hz": 3_200.0,
                "observed_at_unix": 100.0,
            },
            "room": {
                "fresh": True,
                "loudness_ratio_db": loudness_ratio_db,
                "damping": damping,
                "confidence": confidence,
            },
        }
    )
    return payload


def cleaned_evidence(
    observed_at,
    *,
    activity=True,
    collaborator_activity=True,
    activity_confidence=0.9,
    pitch_class=4,
    pitch_confidence=0.9,
    loudness_db=-28.0,
    brightness_hz=1_200.0,
    density_per_second=14.0,
    **changes,
):
    payload = {
        "schema": CLEANED_EVIDENCE_SCHEMA,
        "source": CLEANED_EVIDENCE_SOURCE,
        "observed_at_unix": observed_at,
        "expires_at_unix": observed_at + 2.0,
        "valid": True,
        "activity": activity,
        "collaborator_activity": collaborator_activity,
        "activity_confidence": activity_confidence,
        "bed_dominated": False,
        "bed_pitch_class": None,
        "pitch_class": pitch_class,
        "pitch_confidence": pitch_confidence,
        "loudness_db": loudness_db,
        "brightness_hz": brightness_hz,
        "density_per_second": density_per_second,
    }
    payload.update(changes)
    return payload


def inbox(seq, *, bpm=72.0, cue=None, rotations=None):
    return MacroInbox(
        seq=seq,
        t_unix=100.0 + seq,
        live_bpm=bpm,
        palettes={},
        cue=cue,
        rotations={} if rotations is None else rotations,
    )


class FakeSender:
    def __init__(self):
        self.packets = []
        self.closed = False

    def send(self, packet):
        self.packets.append(packet)

    def close(self):
        self.closed = True


class FakeClock:
    def __init__(self, monotonic=0.0, unix=100.0):
        self.monotonic = monotonic
        self.unix = unix

    def now(self):
        return self.monotonic

    def wall(self):
        return self.unix + self.monotonic

    def sleep(self, seconds):
        self.monotonic += seconds


class FakeStopEvent:
    def __init__(self):
        self.stopped = False

    def is_set(self):
        return self.stopped

    def set(self):
        self.stopped = True


class FakeDatagramSocket:
    def __init__(self, packets=(), *, port=0):
        self.packets = deque(packets)
        self.port = port
        self.closed = False

    def enqueue(self, packet, address=("127.0.0.1", 9000)):
        self.packets.append((packet, address))

    def recvfrom(self, _limit):
        if not self.packets:
            raise BlockingIOError
        return self.packets.popleft()

    def getsockname(self):
        return ("127.0.0.1", self.port)

    def close(self):
        self.closed = True


class MesoTests(unittest.TestCase):
    def setUp(self):
        self.config = default_config("deterministic-test-seed")
        self.core = MesoCore(self.config)

    def test_stalled_mic_summary_is_not_fresh_for_meso_consumers(self):
        summary = room_summary()
        summary["sources"] = {"lottery_in": {"stalled": False}}
        self.assertTrue(_summary_is_fresh(summary, 100.0)[0])

        summary["sources"]["lottery_in"]["stalled"] = True
        self.assertFalse(_summary_is_fresh(summary, 100.0)[0])

        summary["sources"]["lottery_in"]["stalled"] = "yes"
        self.assertFalse(_summary_is_fresh(summary, 100.0)[0])

    def state_with_index(self, index):
        region = RegionState(2 if index <= 0.6 else 0)
        state = self.core.initial_state(0.0)
        score = initial_score_state(now=0.0, region_state=region, index=index)
        return replace(state, score=score, next_score_at=0.0)

    def persisted_state_payload(self, *, updated_at_unix=1000.0, cue_id="same-cue"):
        state = self.core.initial_state(100.0)
        score = replace(
            state.score,
            index=0.63,
            target=0.66,
            region_state=RegionState(1),
            region_started_at=20.0,
            updated_at=100.0,
            last_macro_tick_at=75.0,
            active_palettes={"drone": "warm", "voice": "blake"},
            frozen=True,
            silenced=True,
            ending=True,
            macro_stale=False,
            density_bias=0.2,
        )
        rotations = dict(state.rotations)
        rotations["slices"] = ErosionState(
            "slices", resolve_rotation(0.623), 1, 50.0
        )
        state = replace(
            state,
            score=score,
            last_macro_seq=4,
            seen_cue_ids=frozenset({cue_id}),
            live_bpm=120.0,
            held_notes=frozenset({(1, 52), (3, 52)}),
            rotations=MappingProxyType(rotations),
            drone_pitch_class=7,
            drone_allowed_pitch_classes=(3, 7),
        )
        payload = state_payload(
            state,
            (),
            cue={"name": "speak", "seq": 64},
            updated_at_unix=updated_at_unix,
        )
        payload.update(
            {
                "speak_seq": 7,
                "capture_seq": 9,
                "last_speak": {"seq": 7, "t_unix": updated_at_unix - 10.0},
                "last_capture": {"seq": 9, "t_unix": updated_at_unix - 20.0},
            }
        )
        return payload

    def make_runner(
        self,
        scratch,
        clock,
        sender,
        *,
        config=None,
        cleaned_evidence_path=None,
    ):
        paths = {
            name: scratch / f"{name}.json"
            for name in ("summary", "macro", "config", "state")
        }
        paths["ledger"] = scratch / "ledger.jsonl"
        paths["fragments"] = scratch / "fragments"
        paths["renders"] = scratch / "renders"
        paths["cutups"] = scratch / "cutups"
        paths["voice_state"] = scratch / "voice-state.json"
        paths["stop"] = scratch / "control" / "meso.stop"
        for name in ("fragments", "renders", "cutups"):
            paths[name].mkdir(exist_ok=True)
        runner = MesoRunner(
            config=self.config if config is None else config,
            sender=sender,
            monotonic_clock=clock.now,
            unix_clock=clock.wall,
            sleep_fn=clock.sleep,
            summary_path=paths["summary"],
            macro_path=paths["macro"],
            config_path=paths["config"],
            state_path=paths["state"],
            ledger_path=paths["ledger"],
            stop_file_path=paths["stop"],
            cue_port=0,
            capture_ack_port=0,
            fragment_dir=paths["fragments"],
            render_dir=paths["renders"],
            cutup_dir=paths["cutups"],
            voice_state_path=paths["voice_state"],
            cleaned_evidence_path=cleaned_evidence_path,
        )
        self.use_fake_listener_sockets(runner)
        return runner, paths

    @staticmethod
    def write_macro_inbox(
        path,
        *,
        seq,
        cue_name=None,
        cue_id=None,
        rotations=None,
    ):
        payload = {
            "schema": MACRO_INBOX_SCHEMA,
            "seq": seq,
            "t_unix": 100.0 + seq,
            "live_bpm": 72.0,
            "palettes": {},
            "rotations": {} if rotations is None else rotations,
        }
        if cue_name is not None:
            payload["cue"] = {
                "id": cue_id or f"macro-{seq}",
                "name": cue_name,
            }
        path.write_text(json.dumps(payload), encoding="utf-8")

    @staticmethod
    def use_fake_listener_sockets(runner):
        for attribute, port_attribute in (
            ("cue_socket", "cue_port"),
            ("capture_ack_socket", "capture_ack_port"),
        ):
            listener = getattr(runner, attribute)
            if listener is not None:
                listener.close()
            setattr(
                runner,
                attribute,
                FakeDatagramSocket(port=getattr(runner, port_attribute)),
            )

    @staticmethod
    def write_stereo_fragment(
        path, *, seconds=1.0, sample_rate=8_000, channels=2, sample_width=2
    ):
        frames = int(seconds * sample_rate)
        with wave.open(str(path), "wb") as output:
            output.setnchannels(channels)
            output.setsampwidth(sample_width)
            output.setframerate(sample_rate)
            output.writeframes(b"\0" * frames * channels * sample_width)

    @staticmethod
    def capture_filename(runner, counter):
        timestamp_ms = int(float(runner.unix_clock()) * 1000)
        return f"frag-{timestamp_ms:013d}-{counter}.wav"

    @staticmethod
    def send_capture_ack(runner, packet):
        listener = runner.capture_ack_socket
        if not isinstance(listener, FakeDatagramSocket):
            raise AssertionError("capture ack listener is not isolated")
        listener.enqueue(packet, ("127.0.0.1", runner.capture_ack_port))
        return runner._read_capture_ack(1.0)

    @staticmethod
    def close_runner_listeners(runner):
        for name in ("cue_socket", "capture_ack_socket"):
            listener = getattr(runner, name, None)
            if listener is not None:
                listener.close()

    def test_every_note_on_has_note_off_by_shutdown(self):
        state = self.core.initial_state(0.0)
        observed = []
        for tick in range(101):
            now = tick * 0.05
            result = self.core.tick(
                state, now, fresh_summary(), None, now_unix=100.0
            )
            state = result.state
            observed.extend((now, decode_packet(packet)) for packet in result.packets)
        shutdown = self.core.shutdown(state)
        observed.extend((state.last_now, decode_packet(packet)) for packet in shutdown.packets)

        active = {}
        for _, (address, values) in observed:
            if address == "/eu/note":
                channel, pitch, velocity = values
                key = (channel, pitch)
                if velocity > 0:
                    active[key] = active.get(key, 0) + 1
                else:
                    self.assertGreater(active.get(key, 0), 0, f"orphan note-off: {key}")
                    active[key] -= 1
        self.assertEqual({key: count for key, count in active.items() if count}, {})
        self.assertEqual(shutdown.packets[-1], encode_alloff())
        self.assertFalse(shutdown.state.held_notes)

    def test_voicing_widens_from_low_to_middle_to_high_index(self):
        note_counts = []
        spreads = []
        for index in (0.1, 0.5, 0.9):
            state = self.state_with_index(index)
            result = self.core.tick(
                state, 0.0, fresh_summary(), None, now_unix=100.0
            )
            notes = [
                values[1]
                for packet in result.packets
                for address, values in (decode_packet(packet),)
                if address == "/eu/note" and values[0] == 1 and values[2] > 0
            ]
            note_counts.append(len(notes))
            spreads.append(max(notes) - min(notes))
        self.assertEqual(note_counts, [1, 3, 6])
        self.assertLess(spreads[0], spreads[1])
        self.assertLess(spreads[1], spreads[2])

    def test_pitch_recast_seeds_drone_when_mic_has_no_pitch(self):
        macro = parse_macro_inbox(
            json.dumps(
                {
                    "schema": MACRO_INBOX_SCHEMA,
                    "seq": 1,
                    "t_unix": 101.0,
                    "live_bpm": 72.0,
                    "palettes": {},
                    "pitch_recast": {"pitch_classes": [7, 2]},
                }
            )
        )
        result = self.core.tick(
            self.core.initial_state(0.0),
            0.0,
            fresh_summary(confidence=0.0),
            macro,
            now_unix=100.0,
        )

        drone_notes = [
            values[1]
            for packet in result.packets
            for address, values in (decode_packet(packet),)
            if address == "/eu/note"
            and values[0] == 1
            and values[2] > 0
        ]
        self.assertEqual(
            drone_notes,
            list(voicing_for(7, voicing_bucket(result.state.score.index))),
        )
        self.assertEqual(result.state.pitch_class, 7)

    def test_no_pitch_recast_does_not_seed_drone_without_mic_pitch(self):
        result = self.core.tick(
            self.core.initial_state(0.0),
            0.0,
            fresh_summary(confidence=0.0),
            None,
            now_unix=100.0,
        )

        self.assertFalse(
            any(
                address == "/eu/note" and values[0] == 1 and values[2] > 0
                for packet in result.packets
                for address, values in (decode_packet(packet),)
            )
        )
        self.assertIsNone(result.state.pitch_class)

    def test_choir_emits_with_pitch_recast_when_mic_confidence_is_zero(self):
        payload = json.dumps(
            {
                "schema": MACRO_INBOX_SCHEMA,
                "seq": 1,
                "t_unix": 101.0,
                "live_bpm": 72.0,
                "palettes": {},
                "pitch_recast": {"pitch_classes": [1, 5]},
            }
        )
        macro = parse_macro_inbox(payload)
        state = replace(self.core.initial_state(0.0), pitch_class=4)
        with patch("euterpe.meso_core.gate", return_value=(True, 0.5)):
            recast = self.core.tick(
                state,
                0.0,
                fresh_summary(confidence=0.0),
                macro,
                now_unix=100.0,
            )
            self.assertIsNotNone(recast.state.drone_pitch_class)
            self.assertTrue(recast.state.choir_pending)
            self.assertFalse(
                any(
                    address == "/eu/note"
                    and values[0] == 2
                    and values[2] > 0
                    for packet in recast.packets
                    for address, values in (decode_packet(packet),)
                )
            )
            result = self.core.tick(
                recast.state,
                0.5,
                fresh_summary(confidence=0.0),
                None,
                now_unix=100.5,
            )
        choir_notes = [
            values
            for packet in result.packets
            for address, values in (decode_packet(packet),)
            if address == "/eu/note" and values[0] == 2 and values[2] > 0
        ]
        self.assertTrue(choir_notes)

    def test_choir_does_not_emit_without_drone_pitch_or_mic_confidence(self):
        with patch("euterpe.meso_core.gate", return_value=(True, 0.5)):
            result = self.core.tick(
                self.core.initial_state(0.0),
                0.5,
                fresh_summary(confidence=0.0),
                None,
                now_unix=100.5,
            )
        self.assertIsNone(result.state.drone_pitch_class)
        self.assertFalse(
            any(
                address == "/eu/note" and values[0] == 2 and values[2] > 0
                for packet in result.packets
                for address, values in (decode_packet(packet),)
            )
        )

    def test_advisory_pacing_landmarks_do_not_transition_cut_off_or_enable_choir(self):
        layers = dict(self.config.layers)
        layers["choir"] = False
        config = MesoConfig(self.config.seed, layers)
        core = MesoCore(config)
        summary = fresh_summary(expiry=10_000.0)
        state = core.initial_state(0.0)
        initial = core.tick(
            state,
            0.0,
            summary,
            None,
            now_unix=100.0,
            config=config,
        )
        state = initial.state
        initial_bpm = state.live_bpm

        for second in (1199.99, 1200.0, 1799.99, 1800.0):
            with self.subTest(second=second):
                result = core.tick(
                    state,
                    second,
                    summary,
                    None,
                    now_unix=100.0,
                    config=config,
                )
                state = result.state
                decoded = [decode_packet(packet) for packet in result.packets]

                self.assertEqual(state.score.region, "kleros")
                self.assertFalse(state.score.ending)
                self.assertFalse(state.score.silenced)
                self.assertFalse(state.score.frozen)
                self.assertEqual(state.live_bpm, initial_bpm)
                self.assertFalse(state.layer_flags["choir"])
                self.assertNotIn(("/eu/alloff", ()), decoded)
                self.assertFalse(
                    any(
                        address == "/eu/note"
                        and values[0] == 2
                        and values[2] > 0
                        for address, values in decoded
                    )
                )
                self.assertFalse(
                    any(trigger.channel == 2 for trigger in result.sampler_triggers)
                )
                self.assertFalse(
                    any(event.kind == "region" for event in result.events)
                )

    def test_revoice_releases_old_notes_before_new_notes(self):
        first = self.core.tick(
            self.core.initial_state(0.0), 0.0, fresh_summary(4), None, now_unix=100.0
        )
        changed = self.core.tick(
            first.state, 0.1, fresh_summary(5), None, now_unix=100.0
        )
        notes = [
            (values[2], values[1])
            for packet in changed.packets
            for address, values in (decode_packet(packet),)
            if address == "/eu/note" and values[0] == 1
        ]
        off_positions = [i for i, (velocity, _) in enumerate(notes) if velocity == 0]
        on_positions = [i for i, (velocity, _) in enumerate(notes) if velocity > 0]
        self.assertTrue(off_positions)
        self.assertTrue(on_positions)
        self.assertLess(max(off_positions), min(on_positions))

    def test_stale_summary_never_starts_pitch_notes(self):
        first = self.core.tick(
            self.core.initial_state(0.0), 0.0, fresh_summary(), None, now_unix=100.0
        )
        stale = dict(fresh_summary())
        stale["fresh"] = False
        result = self.core.tick(first.state, 0.1, stale, None, now_unix=100.0)
        pitch_ons = [
            values
            for packet in result.packets
            for address, values in (decode_packet(packet),)
            if address == "/eu/note" and values[0] in (1, 2, 3) and values[2] > 0
        ]
        self.assertEqual(pitch_ons, [])
        self.assertIn("summary-stale", result.status)

    def test_freeze_releases_and_suppresses_until_a_new_cue(self):
        first = self.core.tick(
            self.core.initial_state(0.0), 0.0, fresh_summary(), None, now_unix=100.0
        )
        freeze = self.core.tick(
            first.state,
            0.1,
            fresh_summary(),
            inbox(1, cue=MacroCue("cue-1", "freeze")),
            now_unix=100.0,
        )
        decoded = [decode_packet(packet) for packet in freeze.packets]
        self.assertIn(("/eu/alloff", ()), decoded)
        self.assertTrue(any(address == "/eu/note" and values[2] == 0 for address, values in decoded))
        self.assertFalse(any(address == "/eu/note" and values[2] > 0 for address, values in decoded))

        held = freeze.state
        for tick in range(1, 8):
            result = self.core.tick(
                held, 0.1 + tick * 0.05, fresh_summary(), None, now_unix=100.0
            )
            held = result.state
            self.assertFalse(
                any(
                    address == "/eu/note" and values[2] > 0
                    for packet in result.packets
                    for address, values in (decode_packet(packet),)
                )
            )
        resumed = self.core.tick(
            held,
            0.6,
            fresh_summary(),
            inbox(2, cue=MacroCue("cue-2", "denser")),
            now_unix=100.0,
        )
        self.assertTrue(
            any(
                address == "/eu/note" and values[2] > 0
                for packet in resumed.packets
                for address, values in (decode_packet(packet),)
            )
        )

    def test_end_coda_blocks_new_attacks_and_returns_but_preserves_silence(self):
        slots = {
            "blake-a": {
                "path": "tmp/dissolution/renders/abcdef0123456789.wav",
                "ready": True,
                "generation": 1,
            },
            "fragment-0": {
                "path": "tmp/dissolution/fragments/frag-1796764246374-24.wav",
                "ready": True,
                "generation": 2,
            },
            "choir-ah": {
                "path": "assets/choir/ah.wav",
                "ready": True,
                "generation": 1,
            },
        }
        first = self.core.tick(
            self.core.initial_state(0.0),
            0.0,
            fresh_summary(),
            None,
            now_unix=100.0,
            sampler_slots=slots,
        )
        active_notes = set(first.state.held_notes)
        gate_note = (5, 36)
        active_notes.add(gate_note)
        due_offs = MappingProxyType({gate_note: 0.125})
        ending_input = replace(
            first.state,
            held_notes=frozenset(active_notes),
            due_offs=due_offs,
        )
        original_theta = ending_input.rotations["slices"].theta_target

        ended = self.core.tick(
            ending_input,
            0.125,
            fresh_summary(),
            inbox(
                1,
                bpm=120.0,
                cue=MacroCue("macro-silence", "silence"),
                rotations={"slices": "silver"},
            ),
            now_unix=100.0,
            cue="end",
            sampler_slots=slots,
        )
        decoded = [decode_packet(packet) for packet in ended.packets]
        self.assertTrue(ended.state.score.ending)
        self.assertFalse(ended.state.score.silenced)
        self.assertEqual(ended.state.live_bpm, first.state.live_bpm)
        self.assertEqual(ended.state.rotations["slices"].theta_target, original_theta)
        self.assertFalse(ended.sampler_triggers)
        self.assertNotIn(("/eu/alloff", ()), decoded)
        self.assertIn(("/eu/note", (5, 36, 0)), decoded)
        self.assertFalse(
            any(
                address == "/eu/note" and values[2] > 0
                for address, values in decoded
            )
        )
        self.assertTrue(active_notes.intersection(ended.state.held_notes))
        self.assertTrue(
            any(
                event.kind == "rejected"
                and event.record.get("reason") == "state_ending"
                for event in ended.events
            )
        )

        after_end = self.core.tick(
            ended.state,
            0.25,
            fresh_summary(),
            inbox(
                2,
                bpm=130.0,
                cue=MacroCue("macro-silence-2", "silence"),
                rotations={"slices": "silver"},
            ),
            now_unix=100.0,
            sampler_slots=slots,
        )
        after_packets = [decode_packet(packet) for packet in after_end.packets]
        self.assertTrue(after_end.state.score.ending)
        self.assertFalse(after_end.state.score.silenced)
        self.assertEqual(after_end.state.live_bpm, first.state.live_bpm)
        self.assertEqual(
            after_end.state.rotations["slices"].theta_target, original_theta
        )
        self.assertFalse(after_end.sampler_triggers)
        self.assertNotIn(("/eu/alloff", ()), after_packets)
        self.assertFalse(
            any(
                address == "/eu/note" and values[2] > 0
                for address, values in after_packets
            )
        )

        silence = self.core.tick(
            after_end.state,
            0.3,
            fresh_summary(),
            None,
            now_unix=100.0,
            cue="silence",
            sampler_slots=slots,
        )
        self.assertTrue(silence.state.score.silenced)
        self.assertIn(
            ("/eu/alloff", ()),
            [decode_packet(packet) for packet in silence.packets],
        )

    def test_heartbeat_cadence_and_increasing_sequence(self):
        state = self.core.initial_state(0.0)
        heartbeats = []
        for tick in range(43):
            now = tick * 0.05
            result = self.core.tick(state, now, None, None, now_unix=100.0)
            state = result.state
            heartbeats.extend(
                (now, values[0])
                for packet in result.packets
                for address, values in (decode_packet(packet),)
                if address == "/eu/heartbeat"
            )
        self.assertEqual([seq for _, seq in heartbeats], [1, 2, 3])
        self.assertEqual([now for now, _ in heartbeats], [0.0, 1.0, 2.0])

    def test_cc_107_tracks_index_and_reserved_feature_ccs_never_emit(self):
        state = self.state_with_index(0.1)
        first = self.core.tick(state, 0.0, fresh_summary(), None, now_unix=100.0)
        state = replace(
            first.state,
            score=initial_score_state(
                now=0.1, region_state=RegionState(2), index=0.5
            ),
            next_score_at=0.1,
        )
        second = self.core.tick(state, 0.1, fresh_summary(), None, now_unix=100.0)
        cc_107 = [
            values[1]
            for packet in second.packets
            for address, values in (decode_packet(packet),)
            if address == "/eu/cc" and values[0] == 107
        ]
        self.assertEqual(cc_107, [64])

    def test_live_mapped_cc_ceilings_leave_other_send_ccs_unchanged(self):
        self.assertEqual(CC_CEILINGS, {9: 90, 107: 95, 111: 70})
        state = self.core.initial_state(0.0)
        score = initial_score_state(
            now=0.0, region_state=RegionState(2), index=0.5
        )
        state = replace(state, score=score, next_score_at=1.0)
        result = self.core.tick(
            state, 0.0, fresh_summary(), None, now_unix=100.0
        )
        sent = {
            values[0]: values[1]
            for packet in result.packets
            for address, values in (decode_packet(packet),)
            if address == "/eu/cc"
        }
        self.assertEqual(sent[8], 64)
        self.assertEqual(sent[9], 90)
        self.assertEqual(sent[10], 64)
        self.assertEqual(sent[11], 32)
        self.assertEqual(sent[111], 70)

        high_score = initial_score_state(
            now=0.0, region_state=RegionState(0), index=0.9
        )
        high_state = replace(
            self.core.initial_state(0.0),
            score=high_score,
            next_score_at=1.0,
        )
        high_result = self.core.tick(
            high_state, 0.0, fresh_summary(), None, now_unix=100.0
        )
        cc_107 = [
            values[1]
            for packet in high_result.packets
            for address, values in (decode_packet(packet),)
            if address == "/eu/cc" and values[0] == 107
        ]
        self.assertEqual(cc_107, [95])

        state = self.core.initial_state(0.0)
        cc_times = {}
        for tick in range(301):
            now = tick * 0.01
            result = self.core.tick(state, now, fresh_summary(), None, now_unix=100.0)
            state = result.state
            for packet in result.packets:
                address, values = decode_packet(packet)
                if address == "/eu/cc":
                    cc, value = values
                    self.assertNotIn(cc, {102, 103, 104, 105, 106})
                    if cc == 111:
                        self.assertLessEqual(value, 70)
                    cc_times.setdefault(cc, []).append(now)
        for cc, times in cc_times.items():
            for start in times:
                self.assertLessEqual(sum(start <= item < start + 1.0 for item in times), 10, cc)

    def test_drone_shade_emits_at_start_and_region_entry_only(self):
        self.assertEqual(
            DRONE_SHADE_BY_REGION,
            {
                "kleros": 30,
                "mnemosyne": 50,
                "auguries": 80,
                "fearful_symmetry": 127,
                "a_grain_of_sand": 15,
            },
        )
        self.assertEqual(DRONE_SHADE_CC, 112)

        def shade_values(result):
            return [
                values[1]
                for packet in result.packets
                for address, values in (decode_packet(packet),)
                if address == "/eu/cc" and values[0] == DRONE_SHADE_CC
            ]

        first = self.core.tick(
            self.core.initial_state(0.0),
            0.0,
            fresh_summary(),
            None,
            now_unix=100.0,
        )
        self.assertEqual(first.state.score.region, "kleros")
        self.assertEqual(shade_values(first), [30])

        same_region = self.core.tick(
            first.state, 0.05, fresh_summary(), None, now_unix=100.0
        )
        self.assertEqual(shade_values(same_region), [])

        changed_region = self.core.tick(
            same_region.state,
            0.1,
            fresh_summary(),
            None,
            now_unix=100.0,
            cue="next",
        )
        self.assertEqual(changed_region.state.score.region, "mnemosyne")
        self.assertEqual(shade_values(changed_region), [50])

        same_new_region = self.core.tick(
            changed_region.state,
            0.15,
            fresh_summary(),
            None,
            now_unix=100.0,
        )
        self.assertEqual(shade_values(same_new_region), [])

    def test_drone_shade_respects_cc_enablement_and_runaway_at_region_entry(self):
        def shade_values(result):
            return [
                values[1]
                for packet in result.packets
                for address, values in (decode_packet(packet),)
                if address == "/eu/cc" and values[0] == DRONE_SHADE_CC
            ]

        disabled_layers = dict(self.config.layers)
        disabled_layers["ccs"] = False
        disabled_config = MesoConfig(self.config.seed, disabled_layers)
        disabled_core = MesoCore(disabled_config)
        disabled = disabled_core.tick(
            disabled_core.initial_state(0.0),
            0.0,
            fresh_summary(),
            None,
            now_unix=100.0,
        )
        self.assertEqual(shade_values(disabled), [])
        enabled = disabled_core.tick(
            disabled.state,
            0.1,
            fresh_summary(),
            None,
            now_unix=100.0,
            config=self.config,
        )
        self.assertEqual(shade_values(enabled), [30])

        state = self.core.initial_state(0.0)
        state = replace(
            state,
            runaway=replace(state.runaway, factor=0.5, alert=True),
        )
        guarded = self.core.tick(
            state, 0.0, fresh_summary(), None, now_unix=100.0
        )
        self.assertEqual(shade_values(guarded), [15])

    def test_cleaned_tick_uses_residual_for_scoring_and_pitch_but_raw_for_guard(self):
        state = replace(
            self.core.initial_state(0.0),
            held_notes=frozenset({(1, 53)}),
            pitch_signature=None,
            drone_pitch_class=5,
        )
        raw = room_summary(
            5,
            loudness_ratio_db=-3.0,
            damping=0.4,
            expiry=500.0,
        )
        clean = cleaned_evidence(
            220.9,
            pitch_class=4,
            pitch_confidence=0.95,
            density_per_second=14.0,
            loudness_db=-31.0,
            brightness_hz=2_100.0,
        )

        result = self.core.tick(
            state,
            121.0,
            raw,
            None,
            now_unix=221.0,
            cleaned_evidence=clean,
        )

        decoded = [decode_packet(packet) for packet in result.packets]
        drone_note_ons = [
            values
            for address, values in decoded
            if address == "/eu/note" and values[0] == 1 and values[2] > 0
        ]
        self.assertTrue(drone_note_ons)
        self.assertIn(4, {values[1] % 12 for values in drone_note_ons})
        self.assertEqual(result.state.pitch_class, 4)
        self.assertEqual(result.state.drone_pitch_class, 4)
        self.assertTrue(result.state.self_echo_active)
        self.assertEqual(result.state.runaway.history[-1].mic_loudness_db, -24.0)
        self.assertEqual(result.state.runaway.history[-1].out_loudness_db, -20.0)
        self.assertAlmostEqual(result.state.last_density, 0.7)
        self.assertEqual(result.composition_features.room_response.loudness_db, -31.0)
        self.assertEqual(result.composition_features.room_response.brightness_hz, 2_100.0)
        self.assertEqual(
            result.composition_features.room_response.source,
            CLEANED_EVIDENCE_SOURCE,
        )
        lot_frames = [
            event.record["frame"]
            for event in result.events
            if event.kind == "lot"
        ]
        self.assertEqual(len(lot_frames), 1)
        self.assertEqual(lot_frames[0]["pitch_class"], 4.0)
        self.assertEqual(lot_frames[0]["density"], 14.0)
        self.assertEqual(lot_frames[0]["loudness"], -31.0)
        self.assertEqual(lot_frames[0]["brightness"], 2_100.0)
        self.assertNotIn("verified_tempo_bpm", lot_frames[0])
        self.assertFalse(
            any(address == "/eu/cc" and values[0] == 108 for address, values in decoded)
        )

    def test_cleaned_fault_blocks_raw_pitch_fallback_but_keeps_raw_guard(self):
        raw = room_summary(4, damping=0.4, expiry=500.0)
        invalid = cleaned_evidence(100.0, valid=False)
        stale = cleaned_evidence(
            99.0,
            expires_at_unix=99.5,
        )

        for name, evidence in (("invalid", invalid), ("stale", stale)):
            with self.subTest(name=name):
                state = replace(
                    self.core.initial_state(0.0),
                    pitch_class=5,
                    pitch_signature=None,
                    drone_pitch_class=5,
                )
                result = self.core.tick(
                    state,
                    0.0,
                    raw,
                    None,
                    now_unix=100.0,
                    cleaned_evidence=evidence,
                )
                decoded = [decode_packet(packet) for packet in result.packets]
                note_ons = [
                    values
                    for address, values in decoded
                    if address == "/eu/note"
                    and values[0] in {1, 2, 3}
                    and values[2] > 0
                ]

                self.assertEqual(note_ons, [])
                self.assertIsNone(result.composition_features)
                self.assertEqual(
                    result.composition_error,
                    (
                        "cleaned_evidence_invalid"
                        if name == "invalid"
                        else "cleaned_evidence_stale"
                    ),
                )
                self.assertIsNone(result.state.pitch_class)
                self.assertEqual(result.state.last_density, 0.0)
                self.assertEqual(result.state.runaway.history[-1].mic_loudness_db, -24.0)
                self.assertEqual(result.state.runaway.history[-1].out_loudness_db, -20.0)
                self.assertFalse(
                    any(
                        address == "/eu/cc" and values[0] == 108
                        for address, values in decoded
                    )
                )

    def test_bed_only_cleaned_pitch_does_not_emit_raw_pitch_note_on(self):
        clean = cleaned_evidence(
            100.0,
            activity=True,
            collaborator_activity=False,
            activity_confidence=0.0,
            bed_dominated=True,
            bed_pitch_class=4,
            pitch_class=4,
            pitch_confidence=0.99,
            density_per_second=20.0,
        )
        result = self.core.tick(
            self.core.initial_state(0.0),
            0.0,
            room_summary(4, damping=0.4),
            None,
            now_unix=100.0,
            cleaned_evidence=clean,
        )
        decoded = [decode_packet(packet) for packet in result.packets]

        self.assertTrue(result.composition_features.fresh)
        self.assertFalse(result.composition_features.activity)
        self.assertFalse(result.composition_features.pitch_updated)
        self.assertIsNone(result.composition_features.pitch_class)
        self.assertEqual(result.composition_features.density_per_second, 0.0)
        self.assertFalse(
            any(
                address == "/eu/note"
                and values[0] in {1, 2, 3}
                and values[2] > 0
                for address, values in decoded
            )
        )
        self.assertFalse(
            any(address == "/eu/cc" and values[0] == 108 for address, values in decoded)
        )

    def test_ambiguous_cleaned_activity_is_retained_without_raw_pitch_fallback(self):
        clean = cleaned_evidence(
            100.0,
            activity=True,
            collaborator_activity=True,
            activity_confidence=0.85,
            pitch_class=None,
            pitch_confidence=0.22,
            density_per_second=8.0,
        )
        result = self.core.tick(
            self.core.initial_state(0.0),
            0.0,
            room_summary(7, damping=0.4),
            None,
            now_unix=100.0,
            cleaned_evidence=clean,
        )
        decoded = [decode_packet(packet) for packet in result.packets]

        self.assertTrue(result.composition_features.activity)
        self.assertTrue(result.composition_features.activity_observed)
        self.assertEqual(result.composition_features.activity_confidence, 0.85)
        self.assertEqual(result.composition_features.pitch_confidence, 0.22)
        self.assertIsNone(result.state.pitch_class)
        self.assertEqual(result.state.last_density, 0.4)
        self.assertFalse(
            any(
                address == "/eu/note"
                and values[0] in {1, 2, 3}
                and values[2] > 0
                for address, values in decoded
            )
        )

    def test_unconfigured_meso_tick_retains_legacy_pitch_density_and_cc108(self):
        result = self.core.tick(
            self.core.initial_state(0.0),
            0.0,
            room_summary(4, damping=0.4),
            None,
            now_unix=100.0,
        )

        decoded = [decode_packet(packet) for packet in result.packets]
        note_ons = [
            values
            for address, values in decoded
            if address == "/eu/note"
            and values[0] in {1, 2, 3}
            and values[2] > 0
        ]
        self.assertTrue(note_ons)
        self.assertIn(4, {values[1] % 12 for values in note_ons})
        self.assertEqual(result.state.drone_pitch_class, 4)
        self.assertIn(
            ("/eu/cc", (108, round(0.4 * 127))),
            decoded,
        )
        self.assertEqual(result.state.last_density, 1.0)
        self.assertIsNone(result.composition_features)
        self.assertEqual(result.state.cleaned_evidence_state, EMPTY_CLEANED_STATE)

    def test_self_echo_requires_matching_pitch_and_output_dominance(self):
        first = self.core.tick(
            self.core.initial_state(0.0), 0.0, fresh_summary(4), None, now_unix=100.0
        )
        dominant = self.core.tick(
            first.state,
            0.1,
            room_summary(4, loudness_ratio_db=-3.0, damping=0.4),
            None,
            now_unix=100.1,
        )
        self.assertTrue(dominant.state.self_echo_active)
        self.assertEqual(dominant.state.self_echo_seconds, 0.0)
        self.assertEqual(dominant.state.self_echo_confidence, 0.9)
        self.assertEqual(dominant.state.drone_pitch_class, 4)
        cc_values = [
            values
            for packet in dominant.packets
            for address, values in (decode_packet(packet),)
            if address == "/eu/cc"
        ]
        self.assertIn((108, round(0.4 * 127)), cc_values)
        self.assertIn((109, 127), cc_values)

        pitch_mismatch = self.core.tick(
            dominant.state,
            0.15,
            room_summary(5, loudness_ratio_db=-6.0),
            None,
            now_unix=100.15,
        )
        self.assertFalse(pitch_mismatch.state.self_echo_active)

        mic_dominates = self.core.tick(
            dominant.state,
            0.2,
            room_summary(4, loudness_ratio_db=3.0),
            None,
            now_unix=100.2,
        )
        self.assertFalse(mic_dominates.state.self_echo_active)
        self.assertEqual(mic_dominates.state.self_echo_seconds, 0.0)
        self.assertIn(
            ("/eu/cc", (109, 0)),
            [decode_packet(packet) for packet in mic_dominates.packets],
        )
        for result in (dominant, pitch_mismatch, mic_dominates):
            for packet in result.packets:
                address, values = decode_packet(packet)
                if address == "/eu/cc":
                    self.assertNotIn(values[0], {102, 103, 104, 105, 106})

    def test_self_echo_lock_escapes_once_and_rearms_after_clear(self):
        clock = FakeClock()
        state = self.core.initial_state(0.0)
        first = self.core.tick(
            state, clock.now(), fresh_summary(4), None, now_unix=clock.wall()
        )
        clock.sleep(0.1)
        started = self.core.tick(
            first.state,
            clock.now(),
            room_summary(4),
            None,
            now_unix=clock.wall(),
        )
        clock.sleep(20.01)
        escaped = self.core.tick(
            started.state,
            clock.now(),
            room_summary(4),
            None,
            now_unix=clock.wall(),
        )
        self.assertTrue(escaped.state.self_echo_active)
        self.assertAlmostEqual(escaped.state.self_echo_seconds, 20.01)
        self.assertEqual(escaped.state.drone_pitch_class, 5)
        self.assertFalse(escaped.state.self_echo_escape_armed)
        lock_events = [
            event.record
            for event in escaped.events
            if event.kind == "status"
            and event.record.get("event") == "lock-escape"
        ]
        self.assertEqual(len(lock_events), 1)
        self.assertEqual(lock_events[0]["event"], "lock-escape")
        self.assertEqual(lock_events[0]["pitch_class"], 4)
        self.assertAlmostEqual(lock_events[0]["t"], 20.11)
        self.assertAlmostEqual(lock_events[0]["seconds"], 20.01)
        self.assertNotEqual(
            {pitch for channel, pitch in started.state.held_notes if channel == 1},
            {pitch for channel, pitch in escaped.state.held_notes if channel == 1},
        )
        clock.sleep(0.05)
        next_tick = self.core.tick(
            escaped.state,
            clock.now(),
            room_summary(4),
            None,
            now_unix=clock.wall(),
        )
        self.assertFalse(next_tick.state.self_echo_active)
        self.assertTrue(next_tick.state.self_echo_escape_armed)
        self.assertFalse(
            any(
                event.kind == "status"
                and event.record.get("event") == "lock-escape"
                for event in next_tick.events
            )
        )
        clock.sleep(0.05)
        rearmed = self.core.tick(
            next_tick.state,
            clock.now(),
            room_summary(5),
            None,
            now_unix=clock.wall(),
        )
        self.assertTrue(rearmed.state.self_echo_active)
        self.assertEqual(rearmed.state.self_echo_since, clock.now())
        payload = state_payload(rearmed.state, rearmed.status)
        self.assertEqual(payload["drone_pitch_class"], 5)
        self.assertEqual(
            payload["self_echo"],
            {"active": True, "seconds": 0.0, "confidence": 0.9},
        )
        for result in (first, started, escaped, next_tick, rearmed):
            for packet in result.packets:
                address, values = decode_packet(packet)
                if address == "/eu/cc":
                    self.assertNotIn(values[0], {102, 103, 104, 105, 106})

    def test_runaway_guard_attenuates_send_ccs_and_publishes_alert(self):
        def summary(mic_loudness, output_loudness, observed_at):
            payload = fresh_summary(expiry=200.0)
            payload["schema"] = "euterpe.feature-summary/4"
            payload["observed_at_unix"] = observed_at
            payload["output"] = {
                "fresh": True,
                "loudness_db": output_loudness,
            }
            payload["accepted"]["loudness"]["value"] = mic_loudness
            return payload

        state = replace(self.state_with_index(0.5), next_score_at=10.0)
        windows = (
            (0.0, -40.0, -42.0),
            (0.2, -37.0, -39.0),
            (0.4, -34.0, -36.0),
        )
        latest_summary = summary(windows[0][1], windows[0][2], 100.0)
        base_values = {}
        emitted_values = {}
        emitted_factors = {}
        status_events = []
        result = None

        for tick in range(29):
            now = tick * 0.05
            for observed, mic, output in windows:
                if abs(now - observed) < 1e-9:
                    latest_summary = summary(mic, output, 100.0 + observed)
                    break
            result = self.core.tick(
                state,
                now,
                latest_summary,
                None,
                now_unix=100.0 + now,
            )
            state = result.state
            status_events.extend(event for event in result.events if event.kind == "status")
            for packet in result.packets:
                address, values = decode_packet(packet)
                if address == "/eu/cc" and values[0] in {8, 9, 10, 11}:
                    emitted_values[values[0]] = values[1]
                    emitted_factors[values[0]] = state.runaway.factor
                    if now == 0.0:
                        base_values[values[0]] = values[1]

        self.assertEqual(set(base_values), {8, 9, 10, 11})
        self.assertTrue(state.runaway.alert)
        self.assertAlmostEqual(state.runaway.factor, 0.5, delta=0.01)
        raw_send_values = {8: 64, 9: 127, 10: 64, 11: 32}
        for cc, raw_value in raw_send_values.items():
            expected = round(raw_value * emitted_factors[cc])
            expected = min(CC_CEILINGS.get(cc, 127), expected)
            self.assertEqual(emitted_values[cc], expected)
        payload = state_payload(state, result.status)
        self.assertTrue(payload["runaway"]["alert"])
        self.assertAlmostEqual(payload["runaway"]["factor"], 0.5, delta=0.01)
        self.assertIn("runaway-alert", payload["status"])
        self.assertTrue(
            any(event.record["active"] is True for event in status_events)
        )

        # A non-correlated window starts the quiet interval. The alert ends
        # only after five seconds quiet and the subsequent slow recovery.
        latest_summary = summary(-30.0, -50.0, 101.45)
        for tick in range(29, 231):
            now = tick * 0.05
            result = self.core.tick(
                state,
                now,
                latest_summary,
                None,
                now_unix=100.0 + now,
            )
            state = result.state
            status_events.extend(event for event in result.events if event.kind == "status")
        self.assertFalse(state.runaway.alert)
        self.assertEqual(state.runaway.factor, 1.0)
        self.assertTrue(
            any(event.record["active"] is False for event in status_events)
        )

    def test_macro_inbox_schema_sequence_and_cue_id_once(self):
        payload = json.dumps(
            {
                "schema": MACRO_INBOX_SCHEMA,
                "seq": 4,
                "t_unix": 104.0,
                "live_bpm": 120.0,
                "palettes": {},
                "cue": {"id": "same-cue", "name": "denser"},
            }
        )
        parsed = parse_macro_inbox(payload)
        self.assertEqual(parsed.live_bpm, 120.0)
        self.assertIsNone(parsed.pitch_recast)
        state = self.core.initial_state(0.0)
        first = self.core.tick(state, 0.0, fresh_summary(), parsed, now_unix=100.0)
        self.assertEqual(first.state.score.density_bias, 0.1)
        repeated = self.core.tick(
            first.state, 1.0, fresh_summary(), parsed, now_unix=100.0
        )
        self.assertEqual(repeated.state.score.density_bias, 0.1)
        self.assertEqual(repeated.state.live_bpm, 120.0)
        invalid = self.core.tick(
            repeated.state,
            2.0,
            fresh_summary(),
            None,
            now_unix=100.0,
            macro_invalid=True,
        )
        self.assertEqual(invalid.state.last_macro_seq, 4)
        self.assertEqual(invalid.state.live_bpm, 120.0)
        self.assertIn("macro-invalid", invalid.status)

        with self.assertRaises(MesoError):
            parse_macro_inbox(payload[:-1] + ',"unexpected":true}')
        with self.assertRaises(MesoError):
            parse_macro_inbox(payload.replace("120.0", "NaN"))

        recast_payload = json.loads(payload)
        recast_payload["pitch_recast"] = {"pitch_classes": [1, 5]}
        recast = parse_macro_inbox(json.dumps(recast_payload))
        self.assertEqual(recast.pitch_recast, (1, 5))
        recast_result = self.core.tick(
            self.core.initial_state(0.0),
            0.0,
            fresh_summary(4),
            recast,
            now_unix=100.0,
        )
        self.assertEqual(recast_result.state.drone_allowed_pitch_classes, (1, 5))
        self.assertEqual(recast_result.state.drone_pitch_class, 5)
        for invalid_classes in ([], [12], [True], [1, 1], [0, 1, 2, 3, 4, 5, 6]):
            broken = json.loads(payload)
            broken["pitch_recast"] = {"pitch_classes": invalid_classes}
            with self.subTest(invalid_classes=invalid_classes):
                with self.assertRaises(MesoError):
                    parse_macro_inbox(json.dumps(broken))

    def test_macro_inbox_transition_cue_is_rejected_without_operator_confirmation(self):
        initial = self.core.initial_state(0.0)
        mid_region = replace(
            initial,
            score=initial_score_state(now=0.0, region_state=RegionState(2)),
            next_score_at=0.0,
        )

        result = self.core.tick(
            mid_region,
            0.0,
            fresh_summary(),
            inbox(1, cue=MacroCue("legacy-macro-prev", "prev")),
            now_unix=100.0,
        )

        self.assertEqual(result.state.score.region, "auguries")
        self.assertEqual(result.state.last_macro_seq, 1)
        rejected = [
            event.record
            for event in result.events
            if event.kind == "rejected" and event.record.get("event") == "cue"
        ]
        self.assertEqual(
            rejected,
            [
                {
                    "t": 0.0,
                    "event": "cue",
                    "cue": "prev",
                    "id": "legacy-macro-prev",
                    "reason": "operator_cue_required",
                }
            ],
        )

    def test_operator_transition_cue_wins_macro_suggestion_in_both_directions(self):
        for macro_name, operator_name, expected_region in (
            ("prev", "next", "fearful_symmetry"),
            ("next", "prev", "mnemosyne"),
        ):
            with self.subTest(macro=macro_name, operator=operator_name):
                initial = self.core.initial_state(0.0)
                mid_region = replace(
                    initial,
                    score=initial_score_state(
                        now=0.0,
                        region_state=RegionState(2),
                    ),
                    next_score_at=0.0,
                )
                result = self.core.tick(
                    mid_region,
                    0.0,
                    fresh_summary(),
                    inbox(
                        1,
                        cue=MacroCue(f"macro-{macro_name}", macro_name),
                    ),
                    now_unix=100.0,
                    cue=operator_name,
                )

                self.assertEqual(result.state.score.region, expected_region)
                self.assertEqual(
                    [
                        event.record["reason"]
                        for event in result.events
                        if event.kind == "rejected"
                        and event.record.get("event") == "cue"
                    ],
                    ["operator_cue_required"],
                )

    def test_live_tempo_drives_sampler_gate_and_keeps_channel_five_note_off(self):
        state = self.core.initial_state(0.0)
        result = self.core.tick(
            state,
            0.0,
            fresh_summary(),
            inbox(1, bpm=120.0),
            now_unix=100.0,
        )
        self.assertEqual(result.state.live_bpm, 120.0)
        self.assertAlmostEqual(result.state.step_due["slices"], 0.125)
        hit = self.core.tick(
            result.state, 0.125, fresh_summary(), None, now_unix=100.0
        )
        self.assertIn(4, hit.sampler_suppressed)
        self.assertFalse(
            any(
                address == "/eu/note" and values[0] == 4
                for packet in hit.packets
                for address, values in (decode_packet(packet),)
            )
        )
        gate_on = self.core.tick(
            hit.state, 0.5, fresh_summary(), None, now_unix=100.0
        )
        self.assertIn(
            ("/eu/note", (5, 36, 60)),
            [decode_packet(packet) for packet in gate_on.packets],
        )
        gate_off = self.core.tick(
            gate_on.state, 0.625, fresh_summary(), None, now_unix=100.0
        )
        self.assertIn(
            ("/eu/note", (5, 36, 0)),
            [decode_packet(packet) for packet in gate_off.packets],
        )

    def test_sampler_gates_are_deterministic_bounded_and_readiness_gated(self):
        slots = {
            "blake-a": {
                "path": "tmp/dissolution/renders/abcdef0123456789.wav",
                "ready": True,
                "generation": 3,
            },
            "fragment-0": {
                "path": "tmp/dissolution/fragments/frag-1796764246374-24.wav",
                "ready": True,
                "generation": 5,
                "fragment_generation": 2,
            },
            "choir-ah": {
                "path": "assets/choir/ah.wav",
                "ready": True,
                "generation": 1,
                "reference_midi_pitch": 60,
            },
        }

        def collect():
            state = self.core.initial_state(0.0)
            phases = dict(state.phases)
            phases["grain"] = 0.0
            state = replace(state, phases=MappingProxyType(phases))
            first = self.core.tick(
                state,
                0.0,
                fresh_summary(),
                inbox(1, bpm=120.0),
                now_unix=100.0,
                sampler_slots=slots,
            )
            results = []
            state = first.state
            for now in (0.0625, 0.125, 0.25):
                result = self.core.tick(
                    state,
                    now,
                    fresh_summary(),
                    None,
                    now_unix=100.0,
                    sampler_slots=slots,
                )
                results.extend(result.sampler_triggers)
                decoded = [
                    decode_packet(packet) for packet in result.packets
                ]
                if now == 0.25:
                    self.assertTrue(
                        any(
                            address == "/eu/note"
                            and values[0] == 2
                            and values[2] > 0
                            for address, values in decoded
                        ),
                        "channel-2 sampler routing must preserve its MIDI note stream",
                    )
                self.assertFalse(
                    any(
                        address == "/eu/note"
                        and values[0] in (4, 6)
                        and values[2] > 0
                        for address, values in decoded
                    )
                )
                state = result.state
            return tuple(results)

        triggers = collect()
        self.assertEqual(triggers, collect())
        self.assertEqual({trigger.channel for trigger in triggers}, {2, 4, 6})
        for trigger in triggers:
            self.assertGreaterEqual(trigger.start, 0.0)
            self.assertGreater(trigger.length, 0.0)
            self.assertLessEqual(trigger.start + trigger.length, 1.0)
            self.assertGreaterEqual(trigger.transpose, -24.0)
            self.assertLessEqual(trigger.transpose, 24.0)
            self.assertIn(trigger.reverse, (0, 1))
            self.assertGreaterEqual(trigger.gain, 0.0)
            self.assertLessEqual(trigger.gain, 1.0)
            self.assertTrue(slots[trigger.slot]["ready"])

        frozen = self.core.tick(
            self.core.initial_state(0.0),
            0.0,
            fresh_summary(),
            None,
            now_unix=100.0,
            cue="freeze",
            sampler_slots=slots,
        )
        self.assertFalse(frozen.sampler_triggers)
        self.assertIn(("/eu/alloff", ()), [decode_packet(packet) for packet in frozen.packets])

        silenced = self.core.tick(
            self.core.initial_state(0.0),
            0.0,
            fresh_summary(),
            None,
            now_unix=100.0,
            cue="silence",
            sampler_slots=slots,
        )
        self.assertFalse(silenced.sampler_triggers)
        self.assertIn(
            ("/eu/alloff", ()),
            [decode_packet(packet) for packet in silenced.packets],
        )

        disabled_layers = dict(self.core.config.layers)
        disabled_layers["slices"] = False
        disabled_config = replace(
            self.core.config, layers=MappingProxyType(disabled_layers)
        )
        disabled_first = self.core.tick(
            self.core.initial_state(0.0),
            0.0,
            fresh_summary(),
            None,
            now_unix=100.0,
            config=disabled_config,
            sampler_slots=slots,
        )
        disabled = self.core.tick(
            disabled_first.state,
            0.125,
            fresh_summary(),
            None,
            now_unix=100.0,
            config=disabled_config,
            sampler_slots=slots,
        )
        self.assertNotIn(4, {trigger.channel for trigger in disabled.sampler_triggers})

        invalid_slots = {
            **slots,
            "blake-a": {**slots["blake-a"], "ready": False},
            "fragment-0": {
                **slots["fragment-0"],
                "path": "../outside.wav",
            },
        }
        state = self.core.initial_state(0.0)
        first = self.core.tick(
            state,
            0.0,
            fresh_summary(),
            inbox(1, bpm=120.0),
            now_unix=100.0,
            sampler_slots=invalid_slots,
        )
        suppressed = self.core.tick(
            first.state,
            0.125,
            fresh_summary(),
            None,
            now_unix=100.0,
            sampler_slots=invalid_slots,
        )
        self.assertFalse(suppressed.sampler_triggers)
        self.assertIn(4, suppressed.sampler_suppressed)

    def test_rotation_erosion_waits_thirty_seconds_and_stale_lot_is_logged(self):
        state = self.core.initial_state(0.0)
        first = self.core.tick(state, 0.0, fresh_summary(), None, now_unix=100.0)
        before = self.core.tick(
            first.state, 29.99, fresh_summary(), None, now_unix=129.99
        )
        self.assertEqual(before.state.rotations["slices"].level, 0)
        eroded = self.core.tick(
            before.state, 30.0, fresh_summary(), None, now_unix=130.0
        )
        self.assertEqual(eroded.state.rotations["slices"].level, 1)
        pairs = {
            (
                float(current_rotation(item)),
                eroded.state.phases[layer],
            )
            for layer, item in eroded.state.rotations.items()
        }
        self.assertEqual(len(pairs), len(eroded.state.rotations))

        stale = self.core.tick(
            eroded.state, 121.0, None, None, now_unix=221.0
        )
        # The supplied monotonic timestamp cannot go backwards; the 121 s
        # stale check starts from the initial score's macro tick at 0.
        lots = [event for event in stale.events if event.kind == "lot"]
        self.assertEqual(len(lots), 1)
        self.assertTrue(lots[0].record["lot"].seed_only)
        self.assertIn("macro-stale", stale.status)
        cc_pulse = [
            values[1]
            for packet in stale.packets
            for address, values in (decode_packet(packet),)
            if address == "/eu/cc" and values[0] == 110
        ]
        self.assertEqual(cc_pulse, [127, 0])

    def test_macro_rotations_apply_reset_and_invalid_rotation_is_ignored(self):
        state = self.core.initial_state(0.0)
        parsed = inbox(1, rotations={"slices": "golden", "gate": 0.612})
        result = self.core.tick(state, 0.0, fresh_summary(), parsed, now_unix=100.0)
        self.assertAlmostEqual(result.state.rotations["slices"].theta_target, (5**0.5 - 1) / 2)
        self.assertAlmostEqual(result.state.rotations["gate"].theta_target, 0.612)
        self.assertEqual(result.state.rotations["slices"].level, 0)
        broken = replace(inbox(2), rotations={"slices": "not-a-rotation"})
        ignored = self.core.tick(result.state, 0.05, fresh_summary(), broken, now_unix=100.0)
        self.assertEqual(ignored.state.rotations["slices"], result.state.rotations["slices"])
        self.assertIn("rotation-invalid", ignored.status)

    def test_macro_rotation_preserves_erosion_depth_clamps_and_keeps_gate_hits(self):
        state = self.core.initial_state(0.0)
        rotations = dict(state.rotations)
        old_slices = rotations["slices"]
        rotations["slices"] = ErosionState(
            "slices", old_slices.theta_target, 1, -10.0
        )
        state = replace(state, rotations=MappingProxyType(rotations))

        changed = self.core.tick(
            state,
            0.0,
            fresh_summary(),
            inbox(1, rotations={"slices": "golden"}),
            now_unix=100.0,
        )
        slices = changed.state.rotations["slices"]
        self.assertEqual(slices.level, 1)
        self.assertEqual(slices.changed_at, -10.0)
        self.assertEqual(slices.theta_target, resolve_rotation("golden"))
        pairs = {
            (
                float(current_rotation(item)),
                changed.state.phases[layer],
            )
            for layer, item in changed.state.rotations.items()
        }
        self.assertEqual(len(pairs), len(changed.state.rotations))

        state = changed.state
        slices_hits = 0
        slices_step = 60.0 / 72.0 / 4.0
        for step in range(1, 25):
            result = self.core.tick(
                state,
                step * slices_step,
                fresh_summary(),
                None,
                now_unix=100.0,
            )
            slices_hits += 4 in result.sampler_suppressed
            state = result.state
        self.assertGreater(slices_hits, 0)

        state = self.core.initial_state(0.0)
        rotations = dict(state.rotations)
        old_slices = rotations["slices"]
        rotations["slices"] = ErosionState(
            "slices", old_slices.theta_target, 5, -40.0
        )
        state = replace(state, rotations=MappingProxyType(rotations))
        clamped = self.core.tick(
            state,
            0.0,
            fresh_summary(),
            inbox(1, rotations={"slices": 0.600}),
            now_unix=100.0,
        )
        clamped_slices = clamped.state.rotations["slices"]
        self.assertEqual(clamped_slices.level, len(levels(0.600)) - 1)
        self.assertEqual(clamped_slices.changed_at, 0.0)
        clamped_pairs = {
            (
                float(current_rotation(item)),
                clamped.state.phases[layer],
            )
            for layer, item in clamped.state.rotations.items()
        }
        self.assertEqual(len(clamped_pairs), len(clamped.state.rotations))

        before_interval = self.core.tick(
            clamped.state,
            29.99,
            fresh_summary(),
            None,
            now_unix=100.0,
        )
        self.assertEqual(before_interval.state.rotations["slices"].level, clamped_slices.level)
        at_interval = self.core.tick(
            before_interval.state,
            30.0,
            fresh_summary(),
            None,
            now_unix=100.0,
        )
        self.assertLessEqual(
            abs(at_interval.state.rotations["slices"].level - clamped_slices.level),
            1,
        )

    def test_layer_disable_releases_all_held_notes_and_alloffs(self):
        first = self.core.tick(
            self.core.initial_state(0.0), 0.0, fresh_summary(), None, now_unix=100.0
        )
        flags = {layer: True for layer in LAYER_FLAGS}
        flags["drone"] = False
        disabled_config = MesoConfig(self.config.seed, flags)
        disabled_core = MesoCore(disabled_config)
        disabled = disabled_core.tick(
            first.state,
            0.05,
            fresh_summary(),
            None,
            now_unix=100.0,
        )
        decoded = [decode_packet(packet) for packet in disabled.packets]
        self.assertIn(("/eu/alloff", ()), decoded)
        self.assertFalse(disabled.state.held_notes)
        self.assertFalse(
            any(address == "/eu/note" and values[2] > 0 for address, values in decoded)
        )

    def test_config_parser_defaults_all_layers_enabled(self):
        from euterpe.meso_core import parse_dissolution_config

        config = parse_dissolution_config(
            '{"schema":"euterpe.dissolution-config/1"}',
            default_seed="runner-seed",
        )
        self.assertEqual(config.seed, "runner-seed")
        self.assertTrue(all(config.enabled(layer) for layer in LAYER_FLAGS))
        self.assertEqual(config.max_state_age_seconds, 1800.0)
        configured = parse_dissolution_config(
            '{"schema":"euterpe.dissolution-config/1","max_state_age_seconds":60}',
            default_seed="runner-seed",
        )
        self.assertEqual(configured.max_state_age_seconds, 60.0)
        with self.assertRaises(MesoError):
            parse_dissolution_config(
                '{"schema":"euterpe.dissolution-config/1","max_state_age_seconds":0}',
                default_seed="runner-seed",
            )

    def test_runner_restores_score_state_and_rebases_process_clocks(self):
        scratch = isolated_scratch("test-meso-restore-")
        try:
            clock = FakeClock(monotonic=5.0, unix=1025.0)
            sender = FakeSender()
            runner, paths = self.make_runner(scratch, clock, sender)
            paths["state"].write_text(
                json.dumps(self.persisted_state_payload()), encoding="utf-8"
            )
            before_shutdown = []
            shutdown = runner.core.shutdown

            def capture_shutdown_state(state):
                before_shutdown.append(state)
                return shutdown(state)

            runner.core.shutdown = capture_shutdown_state
            final_state = runner.run(
                stop_event=FakeStopEvent(), max_iterations=0
            )
            restored = before_shutdown[0]

            self.assertEqual(restored.score.region, "mnemosyne")
            self.assertAlmostEqual(restored.score.index, 0.63)
            self.assertAlmostEqual(restored.score.target, 0.66)
            self.assertAlmostEqual(restored.score.density_bias, 0.2)
            self.assertAlmostEqual(restored.score.updated_at, 130.0)
            self.assertTrue(restored.score.frozen)
            self.assertTrue(restored.score.silenced)
            self.assertTrue(restored.score.ending)
            self.assertEqual(
                dict(restored.score.active_palettes),
                {"drone": "warm", "voice": "blake"},
            )
            self.assertAlmostEqual(
                restored.score.updated_at - restored.score.region_started_at,
                110.0,
            )
            self.assertAlmostEqual(
                restored.score.updated_at - restored.score.last_macro_tick_at,
                55.0,
            )
            self.assertEqual(restored.last_macro_seq, 4)
            self.assertEqual(restored.seen_cue_ids, frozenset({"same-cue"}))
            self.assertEqual(restored.rotations["slices"].level, 1)
            self.assertAlmostEqual(
                float(current_rotation(restored.rotations["slices"])), 2.0 / 3.0
            )
            self.assertAlmostEqual(restored.phases["slices"], 0.59)
            self.assertEqual(restored.drone_pitch_class, 7)
            self.assertEqual(restored.drone_allowed_pitch_classes, (3, 7))
            self.assertFalse(restored.held_notes)
            self.assertEqual(runner.speak_seq, 7)
            self.assertEqual(runner.capture_seq, 9)
            self.assertEqual(runner.restore_status, "state-restored")
            self.assertEqual(sender.packets[0], encode_alloff())
            self.assertFalse(
                any(
                    address == "/eu/note" and values[2] > 0
                    for address, values in map(decode_packet, sender.packets)
                )
            )
            self.assertFalse(final_state.held_notes)
            self.assertEqual(final_state.drone_pitch_class, 7)

            ledger = [
                json.loads(line)
                for line in paths["ledger"].read_text(encoding="utf-8").splitlines()
            ]
            restored_rows = [
                row for row in ledger if row.get("status") == "state-restored"
            ]
            self.assertEqual(len(restored_rows), 1)
            self.assertEqual(restored_rows[0]["region"], "mnemosyne")
            self.assertAlmostEqual(restored_rows[0]["index"], 0.63)
            published = json.loads(paths["state"].read_text(encoding="utf-8"))
            self.assertIn("updated_at_unix", published)
            self.assertEqual(published["drone_pitch_class"], 7)
        finally:
            shutil.rmtree(scratch)

    def test_runner_discards_stale_state_and_logs_reason(self):
        scratch = isolated_scratch("test-meso-stale-state-")
        try:
            clock = FakeClock(monotonic=3.0, unix=1060.0)
            sender = FakeSender()
            config = MesoConfig(
                self.config.seed,
                self.config.layers,
                max_state_age_seconds=60.0,
            )
            runner, paths = self.make_runner(
                scratch, clock, sender, config=config
            )
            paths["state"].write_text(
                json.dumps(self.persisted_state_payload()), encoding="utf-8"
            )
            state = runner.run(stop_event=FakeStopEvent(), max_iterations=0)

            self.assertEqual(state.score.region, "kleros")
            self.assertAlmostEqual(state.score.index, 0.9)
            self.assertEqual(runner.restore_status, "state-restore-failed")
            ledger = [
                json.loads(line)
                for line in paths["ledger"].read_text(encoding="utf-8").splitlines()
            ]
            failure = next(
                row for row in ledger if row.get("status") == "state-restore-failed"
            )
            self.assertEqual(failure["reason"], "state_stale")
        finally:
            shutil.rmtree(scratch)

    def test_runner_discards_corrupt_state_and_logs_reason(self):
        scratch = isolated_scratch("test-meso-corrupt-state-")
        try:
            clock = FakeClock()
            sender = FakeSender()
            runner, paths = self.make_runner(scratch, clock, sender)
            paths["state"].write_text("{not valid JSON", encoding="utf-8")
            state = runner.run(stop_event=FakeStopEvent(), max_iterations=0)

            self.assertEqual(state.score.region, "kleros")
            self.assertAlmostEqual(state.score.index, 0.9)
            ledger = [
                json.loads(line)
                for line in paths["ledger"].read_text(encoding="utf-8").splitlines()
            ]
            failure = next(
                row for row in ledger if row.get("status") == "state-restore-failed"
            )
            self.assertEqual(failure["reason"], "invalid_state_json")
        finally:
            shutil.rmtree(scratch)

    def test_runner_fails_closed_on_wall_clock_mismatch(self):
        scratch = isolated_scratch("test-meso-clock-mismatch-")
        try:
            clock = FakeClock(monotonic=5.0, unix=900.0)
            sender = FakeSender()
            runner, paths = self.make_runner(scratch, clock, sender)
            paths["state"].write_text(
                json.dumps(self.persisted_state_payload()), encoding="utf-8"
            )
            state = runner.run(stop_event=FakeStopEvent(), max_iterations=0)

            self.assertEqual(state.score.region, "kleros")
            self.assertEqual(runner.restore_status, "state-restore-failed")
            ledger = [
                json.loads(line)
                for line in paths["ledger"].read_text(encoding="utf-8").splitlines()
            ]
            failure = next(
                row for row in ledger if row.get("status") == "state-restore-failed"
            )
            self.assertEqual(failure["reason"], "state_clock_mismatch")
        finally:
            shutil.rmtree(scratch)

    def test_runner_rejects_restored_rotations_that_violate_layer_registry(self):
        scratch = isolated_scratch("test-meso-rotation-state-")
        try:
            clock = FakeClock(monotonic=5.0, unix=1025.0)
            sender = FakeSender()
            runner, paths = self.make_runner(scratch, clock, sender)
            payload = self.persisted_state_payload()
            payload["rotations"]["slices"] = {
                "theta": 0.5,
                "theta_target": "golden",
                "level": 0,
                "phase": payload["rotations"]["drone"]["phase"],
            }
            paths["state"].write_text(json.dumps(payload), encoding="utf-8")
            state = runner.run(stop_event=FakeStopEvent(), max_iterations=0)

            self.assertEqual(state.score.region, "kleros")
            ledger = [
                json.loads(line)
                for line in paths["ledger"].read_text(encoding="utf-8").splitlines()
            ]
            failure = next(
                row for row in ledger if row.get("status") == "state-restore-failed"
            )
            self.assertEqual(failure["reason"], "invalid_state_rotations")
        finally:
            shutil.rmtree(scratch)

    def test_restored_macro_sequence_and_cue_ids_are_not_reapplied(self):
        scratch = isolated_scratch("test-meso-restore-macro-")
        try:
            clock = FakeClock(monotonic=10.0, unix=1000.0)
            sender = FakeSender()
            runner, paths = self.make_runner(scratch, clock, sender)
            payload = self.persisted_state_payload()
            payload["flags"] = {
                "frozen": False,
                "silenced": False,
                "ending": False,
                "macro_stale": False,
            }
            paths["state"].write_text(json.dumps(payload), encoding="utf-8")
            paths["macro"].write_text(
                json.dumps(
                    {
                        "schema": MACRO_INBOX_SCHEMA,
                        "seq": 4,
                        "t_unix": 1004.0,
                        "live_bpm": 120.0,
                        "palettes": {},
                        "cue": {"id": "same-cue", "name": "denser"},
                    }
                ),
                encoding="utf-8",
            )
            state = runner.run(stop_event=FakeStopEvent(), max_iterations=1)

            self.assertEqual(state.last_macro_seq, 4)
            self.assertAlmostEqual(state.live_bpm, 120.0)
            self.assertAlmostEqual(state.score.density_bias, 0.2)
        finally:
            shutil.rmtree(scratch)

    def test_restoring_valid_state_does_not_restore_max_cue_sequence(self):
        scratch = isolated_scratch("test-meso-restore-cue-epoch-")
        try:
            clock = FakeClock(monotonic=5.0, unix=1010.0)
            sender = FakeSender()
            runner, paths = self.make_runner(scratch, clock, sender)
            paths["state"].write_text(
                json.dumps(self.persisted_state_payload()), encoding="utf-8"
            )
            runner.cue_socket.enqueue(
                encode_cue("speak", 1), ("127.0.0.1", runner.cue_port)
            )
            runner.run(stop_event=FakeStopEvent(), max_iterations=1)

            ledger = [
                json.loads(line)
                for line in paths["ledger"].read_text(encoding="utf-8").splitlines()
            ]
            cue = next(
                row
                for row in ledger
                if row.get("event") == "cue" and row.get("seq") == 1
            )
            self.assertTrue(cue["accepted"])
        finally:
            shutil.rmtree(scratch)

    def test_runner_cleaned_bridge_uses_residual_pitch_and_keeps_raw_guard(self):
        scratch = isolated_tascam_scratch("test-meso-cleaned-valid-")
        runner = None
        try:
            clock = FakeClock()
            sender = FakeSender()
            cleaned_path = scratch / "cleaned-evidence.json"
            cleaned_path.write_text(
                json.dumps(
                    cleaned_evidence(
                        100.0,
                        pitch_class=4,
                        pitch_confidence=0.95,
                    )
                ),
                encoding="utf-8",
            )
            runner, paths = self.make_runner(
                scratch,
                clock,
                sender,
                cleaned_evidence_path=cleaned_path,
            )
            paths["summary"].write_text(
                json.dumps(room_summary(7, damping=0.4)),
                encoding="utf-8",
            )

            state = runner.run(stop_event=FakeStopEvent(), max_iterations=1)

            decoded = [decode_packet(packet) for packet in sender.packets]
            note_ons = [
                values
                for address, values in decoded
                if address == "/eu/note"
                and values[0] == 1
                and values[2] > 0
            ]
            self.assertTrue(note_ons)
            self.assertEqual(state.pitch_class, 4)
            self.assertEqual(state.drone_pitch_class, 4)
            self.assertFalse(
                any(
                    address == "/eu/cc" and values[0] == 108
                    for address, values in decoded
                )
            )
            self.assertEqual(
                state.runaway.history[-1].mic_loudness_db,
                -24.0,
            )
            self.assertEqual(
                state.runaway.history[-1].out_loudness_db,
                -20.0,
            )
            published = json.loads(paths["state"].read_text(encoding="utf-8"))
            self.assertEqual(
                published["composition"],
                {
                    "mode": "cleaned",
                    "source": CLEANED_EVIDENCE_SOURCE,
                    "available": True,
                    "error": None,
                },
            )
            self.assertIn("composition-cleaned", published["status"])
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_runner_cleaned_bridge_fails_closed_for_missing_malformed_invalid_and_stale(self):
        scenarios = (
            ("missing", None, "cleaned_evidence_missing"),
            ("malformed", "{", "cleaned_evidence_malformed"),
            (
                "invalid",
                cleaned_evidence(100.0, valid=False),
                "cleaned_evidence_invalid",
            ),
            (
                "stale",
                cleaned_evidence(
                    98.0,
                    expires_at_unix=99.5,
                    pitch_class=7,
                ),
                "cleaned_evidence_stale",
            ),
        )
        for name, evidence, expected_error in scenarios:
            with self.subTest(name=name):
                scratch = isolated_tascam_scratch(f"test-meso-cleaned-{name}-")
                runner = None
                try:
                    clock = FakeClock()
                    sender = FakeSender()
                    cleaned_path = scratch / "cleaned-evidence.json"
                    if evidence is not None:
                        encoded = (
                            evidence
                            if isinstance(evidence, str)
                            else json.dumps(evidence)
                        )
                        cleaned_path.write_text(encoded, encoding="utf-8")
                    runner, paths = self.make_runner(
                        scratch,
                        clock,
                        sender,
                        cleaned_evidence_path=cleaned_path,
                    )
                    paths["summary"].write_text(
                        json.dumps(room_summary(7, damping=0.4)),
                        encoding="utf-8",
                    )

                    state = runner.run(
                        stop_event=FakeStopEvent(),
                        max_iterations=1,
                    )

                    decoded = [decode_packet(packet) for packet in sender.packets]
                    self.assertFalse(
                        any(
                            address == "/eu/note"
                            and values[0] in {1, 2, 3}
                            and values[2] > 0
                            for address, values in decoded
                        )
                    )
                    self.assertFalse(
                        any(
                            address == "/eu/cc" and values[0] == 108
                            for address, values in decoded
                        )
                    )
                    self.assertIsNone(state.pitch_class)
                    self.assertEqual(
                        state.runaway.history[-1].mic_loudness_db,
                        -24.0,
                    )
                    self.assertEqual(
                        state.runaway.history[-1].out_loudness_db,
                        -20.0,
                    )
                    published = json.loads(
                        paths["state"].read_text(encoding="utf-8")
                    )
                    self.assertEqual(
                        published["composition"],
                        {
                            "mode": "cleaned",
                            "source": CLEANED_EVIDENCE_SOURCE,
                            "available": False,
                            "error": expected_error,
                        },
                    )
                    self.assertIn(
                        "composition-cleaned-unavailable",
                        published["status"],
                    )
                finally:
                    if runner is not None:
                        self.close_runner_listeners(runner)
                    shutil.rmtree(scratch)

    def test_runner_reads_latest_cleaned_file_each_tick_without_caching_failures(self):
        scratch = isolated_tascam_scratch("test-meso-cleaned-refresh-")
        runner = None
        try:
            clock = FakeClock()
            sender = FakeSender()
            cleaned_path = scratch / "cleaned-evidence.json"
            cleaned_path.write_text(
                json.dumps(cleaned_evidence(100.0, pitch_class=4)),
                encoding="utf-8",
            )
            runner, paths = self.make_runner(
                scratch,
                clock,
                sender,
                cleaned_evidence_path=cleaned_path,
            )
            paths["summary"].write_text(
                json.dumps(room_summary(7, damping=0.4)),
                encoding="utf-8",
            )
            tick_results = []
            original_tick = runner.core.tick

            def record_tick(*args, **kwargs):
                result = original_tick(*args, **kwargs)
                tick_results.append(result)
                return result

            runner.core.tick = record_tick
            sleep_count = 0

            def publish_next_evidence(seconds):
                nonlocal sleep_count
                clock.sleep(seconds)
                sleep_count += 1
                if sleep_count == 1:
                    cleaned_path.write_text(
                        json.dumps(cleaned_evidence(100.05, pitch_class=6)),
                        encoding="utf-8",
                    )
                elif sleep_count == 2:
                    cleaned_path.write_text(
                        json.dumps(
                            cleaned_evidence(
                                98.0,
                                expires_at_unix=99.5,
                                pitch_class=9,
                            )
                        ),
                        encoding="utf-8",
                    )

            runner.sleep_fn = publish_next_evidence
            state = runner.run(stop_event=FakeStopEvent(), max_iterations=3)

            decoded = [decode_packet(packet) for packet in sender.packets]
            note_ons = [
                values
                for address, values in decoded
                if address == "/eu/note"
                and values[0] == 1
                and values[2] > 0
            ]
            self.assertTrue(note_ons)
            self.assertEqual(
                [result.state.pitch_class for result in tick_results],
                [4, 6, None],
            )
            self.assertIsNone(state.pitch_class)
            self.assertFalse(
                any(
                    address == "/eu/cc" and values[0] == 108
                    for address, values in decoded
                )
            )
            published = json.loads(paths["state"].read_text(encoding="utf-8"))
            self.assertEqual(
                published["composition"]["error"],
                "cleaned_evidence_stale",
            )
            self.assertIn(
                "composition-cleaned-unavailable",
                published["status"],
            )
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_runner_legacy_mode_is_unchanged_and_still_uses_raw_guard(self):
        scratch = isolated_tascam_scratch("test-meso-cleaned-default-")
        runner = None
        try:
            clock = FakeClock()
            sender = FakeSender()
            runner, paths = self.make_runner(scratch, clock, sender)
            paths["summary"].write_text(
                json.dumps(room_summary(7, damping=0.4)),
                encoding="utf-8",
            )

            state = runner.run(stop_event=FakeStopEvent(), max_iterations=1)

            decoded = [decode_packet(packet) for packet in sender.packets]
            note_ons = [
                values
                for address, values in decoded
                if address == "/eu/note"
                and values[0] == 1
                and values[2] > 0
            ]
            self.assertTrue(note_ons)
            self.assertEqual(state.pitch_class, 7)
            self.assertEqual(state.drone_pitch_class, 7)
            self.assertIn(("/eu/cc", (108, round(0.4 * 127))), decoded)
            self.assertEqual(
                state.runaway.history[-1].mic_loudness_db,
                -24.0,
            )
            self.assertEqual(
                state.runaway.history[-1].out_loudness_db,
                -20.0,
            )
            published = json.loads(paths["state"].read_text(encoding="utf-8"))
            self.assertNotIn("composition", published)
            self.assertNotIn("composition-cleaned", published["status"])
            self.assertNotIn("composition-cleaned-unavailable", published["status"])
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_cleaned_handoff_path_is_confined_to_dedicated_project_tmp(self):
        for path in (
            "tmp/live-analysis/feature-summary.json",
            Path.cwd() / "tmp/tascam-wet-stem-mix/cleaned-evidence.json",
        ):
            with self.subTest(path=path):
                with self.assertRaises(MesoRunnerError):
                    resolve_cleaned_evidence_path(path)

    def test_runner_main_exposes_explicit_cleaned_evidence_opt_in(self):
        scratch = isolated_tascam_scratch("test-meso-cleaned-cli-")
        try:
            cleaned_path = scratch / "cleaned-evidence.json"
            runner = None
            with patch("euterpe.meso.MesoRunner") as runner_factory:
                runner = runner_factory.return_value
                runner.exit_reason = "normal"
                result = main(
                    ["--cleaned-evidence", cleaned_path.as_posix()],
                    max_iterations=0,
                    sender=FakeSender(),
                    runtime_paths={"config": scratch / "config.json"},
                    runtime_ports={"cue": 0, "capture_ack": 0},
                )

            self.assertEqual(result, 0)
            self.assertIsNotNone(runner)
            self.assertEqual(
                runner_factory.call_args.kwargs["cleaned_evidence_path"],
                cleaned_path.as_posix(),
            )
        finally:
            shutil.rmtree(scratch)

    def test_runner_main_stops_cleanly_with_injected_event(self):
        scratch = isolated_scratch("test-meso-")
        try:
            clock = FakeClock()
            sender = FakeSender()
            stop = FakeStopEvent()

            def sleep_and_stop(seconds):
                clock.sleep(seconds)
                stop.set()

            paths = {
                "summary": scratch / "missing-summary.json",
                "macro": scratch / "missing-macro.json",
                "config": scratch / "missing-config.json",
                "state": scratch / "state.json",
                "ledger": scratch / "ledger.jsonl",
                "fragments": scratch / "fragments",
            }
            paths["stop"] = scratch / "control" / "meso.stop"
            result = main(
                [],
                stop_event=stop,
                max_iterations=5,
                sender=sender,
                monotonic_clock=clock.now,
                unix_clock=clock.wall,
                sleep_fn=sleep_and_stop,
                runtime_paths={
                    key: value for key, value in paths.items() if key != "stop"
                },
                runtime_ports={"cue": 0, "capture_ack": 0},
                stop_file_path=paths["stop"],
            )
            self.assertEqual(result, 0)
            self.assertTrue(sender.closed)
            self.assertIn(encode_alloff(), sender.packets)
            state = json.loads(paths["state"].read_text())
            self.assertEqual(state["status"], ["stopped"])
            self.assertEqual(state["live_bpm"], 72.0)
        finally:
            shutil.rmtree(scratch)

    def test_runner_stop_file_runs_clean_shutdown_and_removes_marker(self):
        scratch = isolated_scratch("test-meso-stop-file-")
        try:
            clock = FakeClock()
            sender = FakeSender()
            paths = {
                "summary": scratch / "summary.json",
                "macro": scratch / "macro.json",
                "config": scratch / "config.json",
                "state": scratch / "state.json",
                "ledger": scratch / "ledger.jsonl",
                "fragments": scratch / "fragments",
            }
            paths["fragments"].mkdir()
            stop_path = scratch / "control" / "meso.stop"

            def request_stop(seconds):
                clock.sleep(seconds)
                stop_path.touch()

            stderr = StringIO()
            with redirect_stderr(stderr):
                result = main(
                    [],
                    max_iterations=10,
                    sender=sender,
                    monotonic_clock=clock.now,
                    unix_clock=clock.wall,
                    sleep_fn=request_stop,
                    runtime_paths=paths,
                    runtime_ports={"cue": 0, "capture_ack": 0},
                    stop_file_path=stop_path,
                )

            self.assertEqual(result, 0)
            self.assertFalse(stop_path.exists())
            self.assertTrue(sender.closed)
            self.assertIn(encode_alloff(), sender.packets)
            published = json.loads(paths["state"].read_text(encoding="utf-8"))
            self.assertIn("stopped", published["status"])
            self.assertFalse(any(published["held_notes"].values()))
            ledger = [
                json.loads(line)
                for line in paths["ledger"].read_text(encoding="utf-8").splitlines()
            ]
            self.assertTrue(
                any(
                    row.get("kind") == "status"
                    and row.get("event") == "exit"
                    and row.get("reason") == "stop-file"
                    for row in ledger
                )
            )
            self.assertEqual(
                json.loads(stderr.getvalue().splitlines()[-1]),
                {"event": "exit", "reason": "stop-file"},
            )
        finally:
            shutil.rmtree(scratch)

    def test_stale_stop_file_is_cleared_at_startup_without_stopping_runner(self):
        scratch = isolated_scratch("test-meso-stale-stop-")
        try:
            clock = FakeClock()
            sender = FakeSender()
            runner, paths = self.make_runner(scratch, clock, sender)
            paths["stop"].parent.mkdir(parents=True, exist_ok=True)
            paths["stop"].touch()

            runner.run(stop_event=FakeStopEvent(), max_iterations=1)

            self.assertFalse(paths["stop"].exists())
            self.assertEqual(runner.exit_reason, "normal")
        finally:
            shutil.rmtree(scratch)

    def test_symlink_stop_file_is_rejected(self):
        scratch = isolated_scratch("test-meso-symlink-stop-")
        try:
            control = scratch / "control"
            control.mkdir()
            target = scratch / "external-stop-target"
            target.write_text("untouched", encoding="utf-8")
            marker = control / "meso.stop"
            marker.symlink_to(target)

            runner, _paths = self.make_runner(
                scratch, FakeClock(), FakeSender()
            )
            stderr = StringIO()
            with redirect_stderr(stderr):
                runner.run(stop_event=FakeStopEvent(), max_iterations=1)

            self.assertIn("symlinked_stop_file", stderr.getvalue())
            self.assertTrue(marker.is_symlink())
            self.assertEqual(target.read_text(encoding="utf-8"), "untouched")
        finally:
            shutil.rmtree(scratch)

    def test_runner_recovers_from_tick_exception(self):
        scratch = isolated_scratch("test-meso-tick-error-")
        clock = FakeClock()
        sender = FakeSender()
        runner, paths = self.make_runner(
            scratch,
            clock,
            sender,
            config=default_config("tick-error-seed"),
        )
        original_tick = runner.core.tick
        calls = 0

        def fail_once(*args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 1:
                raise RuntimeError("forced tick failure")
            return original_tick(*args, **kwargs)

        runner.core.tick = fail_once
        try:
            runner.cue_socket.enqueue(
                encode_cue("capture", 1),
                ("127.0.0.1", runner.cue_port),
            )
            stderr = StringIO()
            with redirect_stderr(stderr):
                runner.run(stop_event=FakeStopEvent(), max_iterations=2)
            self.assertEqual(calls, 2)
            self.assertIn("RuntimeError: forced tick failure", stderr.getvalue())
            self.assertIn(("/eu/alloff", ()), [decode_packet(packet) for packet in sender.packets])
            ledger_text = paths["ledger"].read_text()
            self.assertIn('"status": "tick-error"', ledger_text)
            ledger = [json.loads(line) for line in ledger_text.splitlines()]
            self.assertIn(
                ("capture", "requested"),
                [
                    (row.get("kind"), row.get("outcome"))
                    for row in ledger
                ],
            )
        finally:
            if runner.cue_socket is not None:
                runner.cue_socket.close()
            shutil.rmtree(scratch)

    def test_loopback_mira_cues_apply_in_one_loop_and_publish_status(self):
        scratch = isolated_scratch("test-meso-cue-")
        try:
            clock = FakeClock()
            sender = FakeSender()
            paths = {
                "summary": scratch / "summary.json",
                "macro": scratch / "macro.json",
                "config": scratch / "config.json",
                "state": scratch / "state.json",
                "ledger": scratch / "ledger.jsonl",
                "fragments": scratch / "fragments",
                "renders": scratch / "renders",
                "cutups": scratch / "cutups",
                "voice_state": scratch / "voice-state.json",
            }
            for name in ("fragments", "renders", "cutups"):
                paths[name].mkdir()
            runner = MesoRunner(
                config=default_config("cue-session-seed"),
                sender=sender,
                monotonic_clock=clock.now,
                unix_clock=clock.wall,
                sleep_fn=clock.sleep,
                summary_path=paths["summary"],
                macro_path=paths["macro"],
                config_path=paths["config"],
                state_path=paths["state"],
                ledger_path=paths["ledger"],
                stop_file_path=scratch / "control" / "meso.stop",
                cue_port=0,
                capture_ack_port=0,
                fragment_dir=paths["fragments"],
                render_dir=paths["renders"],
                cutup_dir=paths["cutups"],
                voice_state_path=paths["voice_state"],
            )
            self.assertEqual(runner.cue_socket.getsockname()[0], "127.0.0.1")
            self.use_fake_listener_sockets(runner)
            for cue, sequence in (("next", 1), ("kill", 2), ("speak", 3)):
                runner.cue_socket.enqueue(
                    encode_cue(cue, sequence), ("127.0.0.1", runner.cue_port)
                )

            state = runner.run(stop_event=FakeStopEvent(), max_iterations=3)
            self.assertEqual(state.score.region, "mnemosyne")
            self.assertTrue(sender.closed)

            ledger = [
                json.loads(line)
                for line in paths["ledger"].read_text(encoding="utf-8").splitlines()
            ]
            cue_rows = [record for record in ledger if record.get("event") == "cue"]
            self.assertEqual(
                [(row["cue"], row["accepted"], row.get("reason")) for row in cue_rows],
                [
                    ("next", True, "accepted"),
                    ("kill", False, "live_owned_kill"),
                    ("speak", True, "accepted"),
                ],
            )

            status_packets = [
                packet for packet in sender.packets
                if decode_packet(packet)[0] == "/eu/status"
            ]
            self.assertTrue(status_packets)
            status_address, status = decode_packet(status_packets[-1])
            self.assertEqual(status_address, "/eu/status")
            first_status_address, first_status = decode_packet(status_packets[0])
            self.assertEqual(first_status_address, "/eu/status")
            self.assertEqual(first_status[0], 1)
            self.assertEqual(len(status), 9)
            self.assertEqual(status[0], 1)
            self.assertTrue(all(value in (0, 1) for value in status[2:8]))
            self.assertEqual(status[8], -1)
            published = json.loads(paths["state"].read_text(encoding="utf-8"))
            self.assertAlmostEqual(status[1], published["index"], places=6)
            self.assertEqual(
                status[2:8],
                (
                    int(published["flags"]["frozen"]),
                    int(published["flags"]["silenced"]),
                    int(published["flags"]["ending"]),
                    int(published["flags"]["macro_stale"]),
                    int(published["runaway"]["alert"]),
                    int(published["self_echo"]["active"]),
                ),
            )
            self.assertEqual(status[8], -1)
            self.assertIn("cue:speak:3:accepted:accepted", published["status"])
            self.assertTrue(any(
                row.get("cue") == "kill" and row.get("reason") == "live_owned_kill"
                for row in cue_rows
            ))
            self.assertEqual(published["cue"]["seq"], 3)
            self.assertEqual(published["speak_seq"], 1)
            self.assertEqual(published["last_speak"]["seq"], 1)
        finally:
            shutil.rmtree(scratch)

    def test_macro_capture_starts_once_through_cue_path_and_records_origin(self):
        scratch = isolated_scratch("test-meso-macro-capture-")
        runner = None
        try:
            runner, paths = self.make_runner(
                scratch, FakeClock(), FakeSender()
            )
            self.write_macro_inbox(
                paths["macro"], seq=1, cue_name="capture"
            )

            runner.run(stop_event=FakeStopEvent(), max_iterations=1)

            capture_packets = [
                packet
                for packet in runner.sender.packets
                if packet.startswith(b"/eu/capture\0")
            ]
            self.assertEqual(len(capture_packets), 1)
            ledger = [
                json.loads(line)
                for line in paths["ledger"].read_text(encoding="utf-8").splitlines()
            ]
            requested = [
                row
                for row in ledger
                if row.get("kind") == "capture"
                and row.get("outcome") == "requested"
            ]
            self.assertEqual(len(requested), 1)
            self.assertEqual(requested[0]["trigger"], "cue")
            self.assertEqual(requested[0]["origin"], "macro")
            self.assertEqual(runner.capture_seq, 1)
            self.assertEqual(
                json.loads(paths["state"].read_text(encoding="utf-8"))[
                    "capture_seq"
                ],
                1,
            )
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_macro_capture_is_suppressed_during_restored_coda(self):
        scratch = isolated_scratch("test-meso-macro-coda-capture-")
        runner = None
        try:
            runner, paths = self.make_runner(
                scratch, FakeClock(), FakeSender()
            )
            paths["state"].write_text(
                json.dumps(
                    self.persisted_state_payload(updated_at_unix=100.0)
                ),
                encoding="utf-8",
            )
            self.write_macro_inbox(
                paths["macro"], seq=5, cue_name="capture"
            )

            state = runner.run(stop_event=FakeStopEvent(), max_iterations=1)

            self.assertTrue(state.score.ending)
            self.assertFalse(
                any(
                    packet.startswith(b"/eu/capture\0")
                    for packet in runner.sender.packets
                )
            )
            ledger = [
                json.loads(line)
                for line in paths["ledger"].read_text(encoding="utf-8").splitlines()
            ]
            suppressed = [
                row
                for row in ledger
                if row.get("kind") == "capture"
                and row.get("outcome") == "suppressed"
            ]
            self.assertEqual(len(suppressed), 1)
            self.assertEqual(suppressed[0]["trigger"], "cue")
            self.assertEqual(suppressed[0]["origin"], "macro")
            self.assertEqual(suppressed[0]["reason"], "ending")
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_mira_capture_wins_same_loop_macro_capture(self):
        scratch = isolated_scratch("test-meso-mira-macro-capture-")
        runner = None
        try:
            runner, paths = self.make_runner(
                scratch, FakeClock(), FakeSender()
            )
            self.write_macro_inbox(
                paths["macro"], seq=1, cue_name="capture"
            )
            runner.cue_socket.enqueue(
                encode_cue("capture", 1),
                ("127.0.0.1", runner.cue_port),
            )

            runner.run(stop_event=FakeStopEvent(), max_iterations=1)

            capture_packets = [
                packet
                for packet in runner.sender.packets
                if packet.startswith(b"/eu/capture\0")
            ]
            self.assertEqual(len(capture_packets), 1)
            self.assertEqual(runner.capture_seq, 1)
            ledger = [
                json.loads(line)
                for line in paths["ledger"].read_text(encoding="utf-8").splitlines()
            ]
            requested = [
                row
                for row in ledger
                if row.get("kind") == "capture"
                and row.get("outcome") == "requested"
            ]
            self.assertEqual(len(requested), 1)
            self.assertNotIn("origin", requested[0])
            self.assertTrue(
                any(
                    row.get("event") == "cue"
                    and row.get("reason") == "superseded_by_mira_cue"
                    for row in ledger
                )
            )
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_macro_speak_advances_and_publishes_speak_sequence(self):
        scratch = isolated_scratch("test-meso-macro-speak-")
        runner = None
        try:
            runner, paths = self.make_runner(
                scratch, FakeClock(), FakeSender()
            )
            self.write_macro_inbox(
                paths["macro"], seq=1, cue_name="speak"
            )

            runner.run(stop_event=FakeStopEvent(), max_iterations=1)

            published = json.loads(
                paths["state"].read_text(encoding="utf-8")
            )
            self.assertEqual(runner.speak_seq, 1)
            self.assertEqual(published["speak_seq"], 1)
            self.assertEqual(published["last_speak"]["seq"], 1)
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_mira_transition_overrides_macro_and_stale_inbox_never_steps_twice(self):
        scratch = isolated_scratch("test-meso-operator-transition-")
        runner = None
        try:
            clock = FakeClock()
            runner, paths = self.make_runner(scratch, clock, FakeSender())
            original_initial_state = runner.core.initial_state

            def initial_state_in_auguries(now):
                return replace(
                    original_initial_state(now),
                    score=initial_score_state(
                        now=now,
                        region_state=RegionState(2),
                    ),
                    next_score_at=now,
                )

            runner.core.initial_state = initial_state_in_auguries
            paths["summary"].write_text(
                json.dumps(fresh_summary(expiry=10_000.0)),
                encoding="utf-8",
            )
            paths["macro"].write_text(
                json.dumps(
                    {
                        "schema": MACRO_INBOX_SCHEMA,
                        "seq": 1,
                        "t_unix": 100.0,
                        "live_bpm": 72.0,
                        "palettes": {},
                        "cue": {"id": "macro-prev", "name": "prev"},
                    }
                ),
                encoding="utf-8",
            )
            runner.cue_socket.enqueue(
                encode_cue("next", 1),
                ("127.0.0.1", runner.cue_port),
            )

            state = runner.run(
                stop_event=FakeStopEvent(),
                max_iterations=2,
            )

            self.assertEqual(state.score.region, "fearful_symmetry")
            self.assertEqual(state.last_macro_seq, 1)
            ledger = [
                json.loads(line)
                for line in paths["ledger"].read_text(encoding="utf-8").splitlines()
            ]
            region_rows = [row for row in ledger if row.get("kind") == "region"]
            self.assertEqual(
                [(row["from"], row["to"]) for row in region_rows],
                [("auguries", "fearful_symmetry")],
            )
            self.assertTrue(
                any(
                    row.get("kind") == "rejected"
                    and row.get("event") == "cue"
                    and row.get("cue") == "prev"
                    and row.get("reason") == "operator_cue_required"
                    for row in ledger
                )
            )
            self.assertTrue(
                any(
                    row.get("kind") == "action"
                    and row.get("event") == "cue"
                    and row.get("cue") == "next"
                    and row.get("accepted") is True
                    and row.get("reason") == "accepted"
                    for row in ledger
                )
            )
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_end_cue_publishes_coda_state_without_waiting_for_periodic_publish(self):
        scratch = isolated_scratch("test-meso-end-publish-")
        try:
            clock = FakeClock()
            runner, paths = self.make_runner(scratch, clock, FakeSender())
            publications = []
            publish = runner._publish

            def record_publish(state, status):
                publications.append((state.score.ending, status))
                publish(state, status)

            runner._publish = record_publish
            sleep_count = 0

            def enqueue_end_after_first_tick(seconds):
                nonlocal sleep_count
                clock.sleep(seconds)
                sleep_count += 1
                if sleep_count == 1:
                    runner.cue_socket.enqueue(
                        encode_cue("end", 1),
                        ("127.0.0.1", runner.cue_port),
                    )

            runner.sleep_fn = enqueue_end_after_first_tick
            state = runner.run(stop_event=FakeStopEvent(), max_iterations=2)

            self.assertTrue(state.score.ending)
            self.assertTrue(
                any(
                    ending and "stopped" not in status
                    for ending, status in publications
                ),
                "END must publish the latched state in its cue loop",
            )
            published = json.loads(paths["state"].read_text(encoding="utf-8"))
            self.assertTrue(published["flags"]["ending"])
        finally:
            shutil.rmtree(scratch)

    def test_coda_gates_sampler_and_capture_starts_but_accepts_inflight_ack(self):
        scratch = isolated_scratch("test-meso-coda-gates-")
        runner = None
        try:
            clock = FakeClock()
            sender = FakeSender()
            runner, paths = self.make_runner(scratch, clock, sender)
            initial = runner.core.initial_state(0.0)
            initial = replace(
                initial,
                score=initial_score_state(
                    now=0.0,
                    region_state=RegionState(1),
                ),
                next_score_at=0.0,
            )
            paths["state"].write_text(
                json.dumps(
                    state_payload(initial, (), updated_at_unix=100.0)
                ),
                encoding="utf-8",
            )
            summary = fresh_summary()
            paths["summary"].write_text(json.dumps(summary), encoding="utf-8")
            runner.previous_summary = summary

            sampler_start_calls = []
            sampler_sync_calls = []
            start_marker = b"startup-sampler-load"
            sync_marker = b"tick-sampler-load"

            def sampler_start(now, fragments, saved_sampler):
                sampler_start_calls.append(now)
                return (start_marker,), ()

            def sampler_sync(now, fragments):
                sampler_sync_calls.append(now)
                return (sync_marker,), ()

            runner.sampler.start = sampler_start
            runner.sampler.sync = sampler_sync
            runner.cue_socket.enqueue(
                encode_cue("capture", 1),
                ("127.0.0.1", runner.cue_port),
            )
            sleep_count = 0

            def enqueue_coda_and_ack(seconds):
                nonlocal sleep_count
                clock.sleep(seconds)
                sleep_count += 1
                if sleep_count == 1:
                    runner.cue_socket.enqueue(
                        encode_cue("end", 2),
                        ("127.0.0.1", runner.cue_port),
                    )
                elif sleep_count == 2:
                    filename = self.capture_filename(runner, 1)
                    self.write_stereo_fragment(paths["fragments"] / filename)
                    runner.capture_ack_socket.enqueue(
                        encode_capture_ack(filename, 1.0),
                        ("127.0.0.1", runner.capture_ack_port),
                    )
                elif sleep_count == 3:
                    # Keep this coda assertion independent of capture-cue debounce.
                    clock.sleep(CUE_DEBOUNCE_SECONDS)
                    runner.cue_socket.enqueue(
                        encode_cue("capture", 3),
                        ("127.0.0.1", runner.cue_port),
                    )

            runner.sleep_fn = enqueue_coda_and_ack
            with patch(
                "euterpe.meso.detect_trigger",
                side_effect=("onset_burst", "onset_burst"),
            ) as detect_trigger:
                state = runner.run(
                    stop_event=FakeStopEvent(),
                    max_iterations=4,
                )

            self.assertTrue(state.score.ending)
            self.assertEqual(sampler_start_calls, [0.0])
            self.assertEqual(sampler_sync_calls, [0.0])
            self.assertEqual(sender.packets.count(start_marker), 1)
            self.assertEqual(sender.packets.count(sync_marker), 1)
            capture_packets = [
                packet for packet in sender.packets
                if packet.startswith(b"/eu/capture\0")
            ]
            self.assertEqual(len(capture_packets), 1)
            self.assertEqual(detect_trigger.call_count, 2)
            self.assertFalse(runner.fragments_state.capture_active)
            self.assertEqual(len(runner.fragments_state.records), 1)

            ledger = [
                json.loads(line)
                for line in paths["ledger"].read_text(encoding="utf-8").splitlines()
            ]
            capture_rows = [row for row in ledger if row.get("kind") == "capture"]
            self.assertEqual(
                [row["outcome"] for row in capture_rows],
                ["requested", "suppressed", "accepted", "suppressed", "suppressed"],
            )
            self.assertTrue(
                all(
                    row.get("reason") == "ending"
                    for row in capture_rows
                    if row["outcome"] == "suppressed"
                )
            )
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_restored_coda_skips_sampler_start_sync_and_capture(self):
        scratch = isolated_scratch("test-meso-restored-coda-")
        runner = None
        try:
            clock = FakeClock()
            sender = FakeSender()
            runner, paths = self.make_runner(scratch, clock, sender)
            paths["state"].write_text(
                json.dumps(self.persisted_state_payload(updated_at_unix=100.0)),
                encoding="utf-8",
            )
            sampler_start_calls = []
            sampler_sync_calls = []
            runner.sampler.start = (
                lambda *args: sampler_start_calls.append(args) or ((), ())
            )
            runner.sampler.sync = (
                lambda *args: sampler_sync_calls.append(args) or ((), ())
            )
            runner.cue_socket.enqueue(
                encode_cue("capture", 1),
                ("127.0.0.1", runner.cue_port),
            )

            state = runner.run(
                stop_event=FakeStopEvent(),
                max_iterations=2,
            )

            self.assertTrue(state.score.ending)
            self.assertEqual(sampler_start_calls, [])
            self.assertEqual(sampler_sync_calls, [])
            self.assertFalse(
                any(packet.startswith(b"/eu/capture\0") for packet in sender.packets)
            )
            self.assertFalse(runner.fragments_state.capture_active)
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_inflight_capture_timeout_still_expires_during_coda(self):
        scratch = isolated_scratch("test-meso-coda-capture-timeout-")
        runner = None
        try:
            clock = FakeClock()
            sender = FakeSender()
            runner, paths = self.make_runner(scratch, clock, sender)
            runner.sampler.start = lambda *args: ((), ())
            runner.sampler.sync = lambda *args: ((), ())
            runner.cue_socket.enqueue(
                encode_cue("capture", 1),
                ("127.0.0.1", runner.cue_port),
            )
            sleep_count = 0

            def end_then_expire(seconds):
                nonlocal sleep_count
                clock.sleep(seconds)
                sleep_count += 1
                if sleep_count == 1:
                    runner.cue_socket.enqueue(
                        encode_cue("end", 2),
                        ("127.0.0.1", runner.cue_port),
                    )
                elif sleep_count == 2:
                    runner.capture_deadline = clock.now()

            runner.sleep_fn = end_then_expire
            state = runner.run(
                stop_event=FakeStopEvent(),
                max_iterations=3,
            )

            self.assertTrue(state.score.ending)
            self.assertFalse(runner.fragments_state.capture_active)
            capture_packets = [
                packet for packet in sender.packets
                if packet.startswith(b"/eu/capture\0")
            ]
            self.assertEqual(len(capture_packets), 1)
            ledger = [
                json.loads(line)
                for line in paths["ledger"].read_text(encoding="utf-8").splitlines()
            ]
            self.assertEqual(
                [row["outcome"] for row in ledger if row.get("kind") == "capture"],
                ["requested", "timeout"],
            )
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_capture_ack_registers_checked_fragment_and_publishes_state(self):
        scratch = isolated_tascam_scratch("test-meso-capture-ok-")
        runner = None
        try:
            clock = FakeClock()
            sender = FakeSender()
            runner, paths = self.make_runner(scratch, clock, sender)
            request_events = runner._begin_capture("cue", "kleros", 0.0)
            self.assertEqual(request_events[0].record["outcome"], "requested")
            self.assertTrue(runner.fragments_state.capture_active)
            self.assertEqual(
                decode_packet(sender.packets[-1]),
                ("/eu/capture", (6.0,)),
            )
            runner._publish(runner.core.initial_state(0.0), ())
            active_payload = json.loads(
                paths["state"].read_text(encoding="utf-8")
            )
            self.assertTrue(active_payload["capture_active"])
            self.assertEqual(active_payload["fragments_ready"], [])

            filename = self.capture_filename(runner, 1)
            audio_path = paths["fragments"] / filename
            self.write_stereo_fragment(audio_path)
            events = self.send_capture_ack(
                runner, encode_capture_ack(filename, 1.0)
            )
            self.assertEqual(events[0].record["outcome"], "accepted")
            self.assertEqual(events[0].record["generation"], 0)
            self.assertEqual(events[0].record["lineage"], [])
            self.assertFalse(runner.fragments_state.capture_active)
            self.assertEqual(len(runner.fragments_state.records), 1)
            self.assertEqual(runner.fragments_state.records[0].path,
                             audio_path.resolve().relative_to(Path.cwd()).as_posix())
            self.assertIsNone(runner.fragments_state.records[0].source)
            self.assertIsNone(runner.fragments_state.records[0].label)

            runner._publish(runner.core.initial_state(0.0), ())
            published = json.loads(paths["state"].read_text(encoding="utf-8"))
            self.assertFalse(published["capture_active"])
            self.assertEqual(len(published["fragments_ready"]), 1)
            self.assertEqual(
                published["fragments_ready"][0]["path"],
                runner.fragments_state.records[0].path,
            )
            self.assertNotIn("source", published["fragments_ready"][0])
            self.assertNotIn("label", published["fragments_ready"][0])
            restored = runner._restore_fragment_inventory(published)
            self.assertEqual(len(restored.records), 1)
            self.assertEqual(restored.records[0].path,
                             runner.fragments_state.records[0].path)
            self.assertIsNone(restored.records[0].source)

            runner._record_events((*request_events, *events))
            ledger = [
                json.loads(line)
                for line in paths["ledger"].read_text(encoding="utf-8").splitlines()
            ]
            self.assertEqual(
                [row["outcome"] for row in ledger if row.get("kind") == "capture"],
                ["requested", "accepted"],
            )
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_cleaned_capture_ack_persists_source_and_label_additively(self):
        scratch = isolated_tascam_scratch("test-meso-cleaned-capture-")
        runner = None
        try:
            clock = FakeClock()
            runner, paths = self.make_runner(
                scratch,
                clock,
                FakeSender(),
                cleaned_evidence_path=scratch / "cleaned-evidence.json",
            )
            runner._begin_capture("cue", "kleros", 0.0)
            legacy_name = self.capture_filename(runner, 7)
            timestamp = legacy_name[5:].split("-", 1)[0]
            filename = f"frag-{timestamp}-cleaned-7.wav"
            audio_path = paths["fragments"] / filename
            self.write_stereo_fragment(
                audio_path,
                seconds=1.0,
                sample_rate=8_000,
                channels=2,
                sample_width=3,
            )

            events = self.send_capture_ack(
                runner, encode_capture_ack(filename, 1.0)
            )

            self.assertEqual(events[0].record["outcome"], "accepted")
            self.assertEqual(
                events[0].record["source"], "cleaned_ortf_residual"
            )
            self.assertEqual(events[0].record["label"], "cleaned")
            record = runner.fragments_state.records[0]
            self.assertEqual(record.source, "cleaned_ortf_residual")
            self.assertEqual(record.label, "cleaned")

            runner._publish(runner.core.initial_state(0.0), ())
            published = json.loads(
                paths["state"].read_text(encoding="utf-8")
            )
            fragment = published["fragments_ready"][0]
            self.assertEqual(fragment["source"], "cleaned_ortf_residual")
            self.assertEqual(fragment["label"], "cleaned")
            restored = runner._restore_fragment_inventory(published)
            self.assertEqual(
                restored.records[0].source, "cleaned_ortf_residual"
            )
            self.assertEqual(restored.records[0].label, "cleaned")
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_cleaned_profile_rejects_legacy_ack_before_file_validation(self):
        scratch = isolated_tascam_scratch("test-meso-cleaned-legacy-ack-")
        runner = None
        try:
            clock = FakeClock()
            runner, paths = self.make_runner(
                scratch,
                clock,
                FakeSender(),
                cleaned_evidence_path=scratch / "cleaned-evidence.json",
            )
            runner._begin_capture("cue", "kleros", 0.0)
            filename = self.capture_filename(runner, 9)
            audio_path = paths["fragments"] / filename
            self.write_stereo_fragment(audio_path, sample_width=2)

            with patch(
                "euterpe.meso.check_fragment_file",
                side_effect=AssertionError(
                    "legacy capture must be rejected before file validation"
                ),
            ):
                events = self.send_capture_ack(
                    runner, encode_capture_ack(filename, 1.0)
                )

            self.assertEqual(events[0].record["outcome"], "rejected")
            self.assertEqual(
                events[0].record["reason"], "cleaned_capture_required"
            )
            self.assertFalse(runner.fragments_state.capture_active)
            self.assertEqual(runner.fragments_state.records, ())
            self.assertFalse(audio_path.exists())
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_cleaned_profile_filters_legacy_restore_and_sampler_mapping(self):
        scratch = isolated_tascam_scratch("test-meso-cleaned-restore-")
        runner = None
        try:
            runner, paths = self.make_runner(
                scratch,
                FakeClock(),
                FakeSender(),
                cleaned_evidence_path=scratch / "cleaned-evidence.json",
            )
            legacy_name = self.capture_filename(runner, 10)
            timestamp = legacy_name[5:].split("-", 1)[0]
            cleaned_name = f"frag-{timestamp}-cleaned-11.wav"
            legacy_path = paths["fragments"] / legacy_name
            cleaned_path = paths["fragments"] / cleaned_name
            self.write_stereo_fragment(legacy_path, sample_width=2)
            self.write_stereo_fragment(cleaned_path, sample_width=3)

            def inventory_item(path):
                return {
                    "id": path.stem,
                    "path": path.resolve().relative_to(Path.cwd()).as_posix(),
                    "created_at": 100.0,
                    "seconds": 1.0,
                    "bytes": path.stat().st_size,
                    "generation": 0,
                    "lineage": [],
                }

            legacy_relative = legacy_path.resolve().relative_to(
                Path.cwd()
            ).as_posix()
            cleaned_relative = cleaned_path.resolve().relative_to(
                Path.cwd()
            ).as_posix()
            payload = {
                "fragments_ready": [
                    inventory_item(legacy_path),
                    inventory_item(cleaned_path),
                ]
            }
            restored = runner._restore_fragment_inventory(payload)

            self.assertEqual(
                [record.path for record in restored.records],
                [cleaned_relative],
            )
            self.assertEqual(
                restored.records[0].source, "cleaned_ortf_residual"
            )

            # The production OSC path is fixed to tmp/dissolution/fragments;
            # stub only that encoder so the sampler restore/eligibility logic
            # can be exercised with this test's required task-local fixture.
            with patch(
                "euterpe.meso_sampler.encode_sampler_load",
                return_value=b"test-sampler-load",
            ):
                runner.sampler.start(
                    0.0,
                    restored,
                    {
                        "fragment-0": {
                            "path": legacy_relative,
                            "generation": 8,
                        }
                    },
                )
                self.assertEqual(
                    runner.sampler.slots["fragment-0"].path,
                    cleaned_relative,
                )
                runner.sampler.acknowledge("fragment-0", True, 0.1)
                eligible = runner.sampler.eligible_slots(0.1, restored)
            self.assertEqual(
                eligible["fragment-0"]["path"], cleaned_relative
            )
            self.assertNotIn(
                legacy_relative,
                [item["path"] for item in eligible.values()],
            )
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_capture_ack_accepts_integer_seconds_for_24_bit_48khz_fragment(self):
        scratch = isolated_scratch("test-meso-capture-int24-")
        runner = None
        try:
            runner, paths = self.make_runner(scratch, FakeClock(), FakeSender())
            runner._begin_capture("cue", "kleros", 0.0)
            filename = self.capture_filename(runner, 1)
            audio_path = paths["fragments"] / filename
            self.write_stereo_fragment(
                audio_path,
                seconds=6.0,
                sample_rate=48_000,
                channels=2,
                sample_width=3,
            )
            packet = _capture_ack_packet(
                filename,
                ",si",
                struct.pack(">i", 6),
            )

            events = self.send_capture_ack(runner, packet)

            self.assertEqual(events[0].record["outcome"], "accepted")
            self.assertEqual(events[0].record["seconds"], 6.0)
            self.assertEqual(events[0].record["bytes"], audio_path.stat().st_size)
            self.assertLessEqual(audio_path.stat().st_size, 4 * 1024 * 1024)
            with wave.open(str(audio_path), "rb") as audio:
                self.assertEqual(audio.getnchannels(), 2)
                self.assertEqual(audio.getsampwidth(), 3)
                self.assertEqual(audio.getframerate(), 48_000)
                self.assertEqual(audio.getnframes() / audio.getframerate(), 6.0)
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_capture_ack_rejection_logs_received_typetag(self):
        scratch = isolated_scratch("test-meso-capture-typetag-")
        runner = None
        try:
            runner, paths = self.make_runner(scratch, FakeClock(), FakeSender())
            runner._begin_capture("cue", "kleros", 0.0)
            packet = _capture_ack_packet(
                "frag-1700000000000-1.wav",
                ",sii",
                struct.pack(">ii", 6, 1),
            )

            events = self.send_capture_ack(runner, packet)
            self.assertEqual(events[0].record["outcome"], "rejected")
            self.assertEqual(events[0].record["reason"], "invalid_typetags")
            self.assertEqual(events[0].record["received_typetag"], ",sii")
            runner._record_events(events)
            ledger = [
                json.loads(line)
                for line in paths["ledger"].read_text(encoding="utf-8").splitlines()
            ]
            self.assertEqual(
                next(row for row in ledger if row.get("kind") == "capture")[
                    "received_typetag"
                ],
                ",sii",
            )
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_capture_triggers_obey_region_policy_and_analysis_cooldown(self):
        scratch = isolated_scratch("test-meso-capture-policy-")
        runner = None
        try:
            runner, _ = self.make_runner(
                scratch, FakeClock(), FakeSender()
            )
            rejected = runner._begin_capture("onset_burst", "kleros", 0.0)
            self.assertEqual(rejected[0].record["outcome"], "not-allowed-in-region")
            self.assertFalse(runner.fragments_state.capture_active)
            self.assertEqual(runner.sender.packets, [])

            allowed = runner._begin_capture("onset_burst", "mnemosyne", 1.0)
            self.assertEqual(allowed[0].record["outcome"], "requested")
            runner._clear_capture()
            cooled_down = runner._begin_capture(
                "loudness_rise", "mnemosyne", 20.99
            )
            self.assertEqual(cooled_down[0].kind, "capture-cooldown")
            self.assertEqual(cooled_down[0].record["reason"], "cooldown")
            self.assertFalse(runner.fragments_state.capture_active)
            self.assertEqual(len(runner.sender.packets), 1)

            cue = runner._begin_capture("cue", "kleros", 21.0)
            self.assertEqual(cue[0].record["outcome"], "requested")
            self.assertTrue(runner.fragments_state.capture_active)
            self.assertEqual(len(runner.sender.packets), 2)
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_capture_rejects_mono_and_duration_overrun(self):
        for channels, seconds, expected_reason in (
            (1, 1.0, "fragment_not_stereo"),
            (2, 7.0, "capture_exceeds_requested_duration"),
        ):
            with self.subTest(channels=channels, seconds=seconds):
                scratch = isolated_scratch("test-meso-capture-reject-")
                runner = None
                try:
                    runner, paths = self.make_runner(
                        scratch, FakeClock(), FakeSender()
                    )
                    runner._begin_capture("cue", "kleros", 0.0)
                    filename = self.capture_filename(runner, 2)
                    audio_path = paths["fragments"] / filename
                    self.write_stereo_fragment(
                        audio_path, seconds=seconds, channels=channels
                    )
                    events = self.send_capture_ack(
                        runner, encode_capture_ack(filename, seconds)
                    )
                    self.assertEqual(events[0].record["outcome"], "rejected")
                    self.assertEqual(events[0].record["reason"], expected_reason)
                    self.assertFalse(runner.fragments_state.capture_active)
                    self.assertFalse(audio_path.exists())
                    self.assertEqual(runner.fragments_state.records, ())
                finally:
                    if runner is not None:
                        self.close_runner_listeners(runner)
                    shutil.rmtree(scratch)

    def test_capture_busy_timeout_and_stale_ack_clear_or_reject_state(self):
        scratch = isolated_scratch("test-meso-capture-state-")
        runner = None
        try:
            runner, paths = self.make_runner(
                scratch, FakeClock(), FakeSender()
            )
            runner._begin_capture("cue", "kleros", 0.0)
            busy = self.send_capture_ack(runner, encode_capture_busy())
            self.assertEqual(busy[0].record["outcome"], "busy")
            self.assertEqual(busy[0].record["reason"], "max_busy")
            self.assertFalse(runner.fragments_state.capture_active)

            runner._begin_capture("cue", "kleros", 10.0)
            self.assertEqual(runner._expire_capture(14.99), ())
            timeout = runner._expire_capture(15.0)
            self.assertEqual(timeout[0].record["outcome"], "timeout")
            self.assertFalse(runner.fragments_state.capture_active)

            filename = self.capture_filename(runner, 3)
            audio_path = paths["fragments"] / filename
            self.write_stereo_fragment(audio_path)
            stale = self.send_capture_ack(
                runner, encode_capture_ack(filename, 1.0)
            )
            self.assertEqual(stale[0].record["reason"], "stale_ack")
            self.assertFalse(audio_path.exists())
            self.assertFalse(runner.fragments_state.records)
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_capture_ack_rejects_non_loopback_source_without_aborting(self):
        scratch = isolated_scratch("test-meso-capture-source-")
        runner = None
        try:
            runner, _ = self.make_runner(scratch, FakeClock(), FakeSender())
            runner._begin_capture("cue", "kleros", 0.0)
            filename = self.capture_filename(runner, 4)

            class RemoteSource:
                def recvfrom(self, _limit):
                    return (
                        encode_capture_ack(filename, 1.0),
                        ("192.0.2.10", 9004),
                    )

                def close(self):
                    pass

            runner.capture_ack_socket.close()
            runner.capture_ack_socket = RemoteSource()
            event = runner._read_capture_ack(1.0)[0]
            self.assertEqual(event.record["reason"], "non_loopback")
            self.assertTrue(runner.fragments_state.capture_active)
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_cue_listener_rejects_non_loopback_source(self):
        scratch = isolated_scratch("test-meso-cue-source-")
        try:
            runner, _paths = self.make_runner(
                scratch,
                FakeClock(),
                FakeSender(),
                config=default_config("cue-source-seed"),
            )

            class RemoteSource:
                def recvfrom(self, _limit):
                    return encode_cue("next", 1), ("192.0.2.10", 9000)

            runner.cue_socket.close()
            runner.cue_socket = RemoteSource()
            cue, event, arrived = runner._read_cue(0.0)
            self.assertTrue(arrived)
            self.assertIsNone(cue)
            self.assertEqual(event.kind, "rejected")
            self.assertEqual(event.record["reason"], "non_loopback")
            runner.capture_ack_socket.close()
        finally:
            shutil.rmtree(scratch)

    def test_cue_gate_rejects_replay_and_out_of_order_sequences(self):
        scratch = isolated_scratch("test-meso-cue-order-")
        try:
            runner, _paths = self.make_runner(
                scratch,
                FakeClock(),
                FakeSender(),
                config=default_config("cue-order-seed"),
            )

            class CueQueue:
                def __init__(self):
                    self.packets = [
                        encode_cue("next", 2),
                        encode_cue("prev", 1),
                        encode_cue("next", 2),
                    ]

                def recvfrom(self, _limit):
                    return self.packets.pop(0), ("127.0.0.1", 9003)

                def close(self):
                    pass

            runner.cue_socket.close()
            runner.cue_socket = CueQueue()
            first = runner._read_cue(0.0)
            old = runner._read_cue(0.1)
            replay = runner._read_cue(0.2)
            self.assertEqual(first[0], "next")
            self.assertEqual(first[1].record["reason"], "accepted")
            self.assertIsNone(old[0])
            self.assertEqual(old[1].record["reason"], "out_of_order")
            self.assertIsNone(replay[0])
            self.assertEqual(replay[1].record["reason"], "identity_conflict")
            runner.capture_ack_socket.close()
        finally:
            shutil.rmtree(scratch)

    def test_cue_debounce_collapses_continuous_same_name_burst(self):
        scratch = isolated_scratch("test-meso-cue-debounce-")
        runner = None
        try:
            clock = FakeClock()
            runner, _paths = self.make_runner(
                scratch,
                clock,
                FakeSender(),
                config=default_config("cue-debounce-seed"),
            )

            outcomes = []
            for sequence, moment in enumerate(
                (0.0, 0.18, 0.36, 0.54, 0.72, 0.90, 1.08),
                1,
            ):
                clock.monotonic = moment
                runner.cue_socket.enqueue(
                    encode_cue("sparser", sequence),
                    ("127.0.0.1", runner.cue_port),
                )
                cue, event, arrived = runner._read_cue(runner.monotonic_clock())
                outcomes.append((cue, event, arrived))

            self.assertTrue(all(arrived for _, _, arrived in outcomes))
            self.assertEqual(
                [cue for cue, _, _ in outcomes],
                ["sparser", None, None, None, None, None, None],
            )
            self.assertEqual(
                [event.record["reason"] for _, event, _ in outcomes],
                ["accepted", "debounced", "debounced", "debounced", "debounced",
                 "debounced", "debounced"],
            )
            self.assertEqual(
                [event.kind for _, event, _ in outcomes],
                ["action", "rejected", "rejected", "rejected", "rejected",
                 "rejected", "rejected"],
            )
            self.assertEqual(
                [event.record["accepted"] for _, event, _ in outcomes],
                [True, False, False, False, False, False, False],
            )
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_cue_debounce_allows_later_and_different_cues(self):
        scratch = isolated_scratch("test-meso-cue-debounce-per-name-")
        runner = None
        try:
            clock = FakeClock()
            runner, _paths = self.make_runner(
                scratch,
                clock,
                FakeSender(),
                config=default_config("cue-debounce-per-name-seed"),
            )

            cases = (
                (1, "sparser", 0.0),
                (2, "sparser", 0.5),
                (3, "denser", 0.55),
                (4, "end", 0.60),
                (5, "silence", 0.65),
            )
            for sequence, name, moment in cases:
                clock.monotonic = moment
                runner.cue_socket.enqueue(
                    encode_cue(name, sequence),
                    ("127.0.0.1", runner.cue_port),
                )
                cue, event, arrived = runner._read_cue(runner.monotonic_clock())
                self.assertTrue(arrived)
                self.assertEqual(cue, name)
                self.assertEqual(event.kind, "action")
                self.assertTrue(event.record["accepted"])
                self.assertEqual(event.record["reason"], "accepted")
        finally:
            if runner is not None:
                self.close_runner_listeners(runner)
            shutil.rmtree(scratch)

    def test_cue_sequence_reset_after_silence_and_restart(self):
        scratch = isolated_scratch("test-meso-cue-reset-")
        try:
            clock = FakeClock()
            paths = {name: scratch / f"{name}.json" for name in
                     ("summary", "macro", "config", "state", "ledger")}
            # A prior process persisted its last cue, but sequence high-water
            # marks are intentionally process-local and are not restored.
            paths["state"].write_text(json.dumps({"cue": {"seq": 6}}))

            def runner():
                current, current_paths = self.make_runner(
                    scratch,
                    clock,
                    FakeSender(),
                    config=default_config("cue-reset-seed"),
                )
                paths.update(current_paths)
                return current

            first_runner = runner()
            first_runner.cue_socket.enqueue(
                encode_cue("speak", 6), ("127.0.0.1", first_runner.cue_port)
            )
            first = first_runner._read_cue(0.0)
            self.assertEqual(first[1].record["reason"], "accepted")
            first_runner.cue_socket.close()
            first_runner.capture_ack_socket.close()

            current = runner()
            current.cue_socket.enqueue(
                encode_cue("speak", 1), ("127.0.0.1", current.cue_port)
            )
            received = current._read_cue(0.0)
            self.assertEqual(received[1].record["reason"], "accepted")
            current.cue_socket.close()
            current.capture_ack_socket.close()
        finally:
            shutil.rmtree(scratch)

    def test_cue_sequence_reset_and_rejections_use_silence_gap(self):
        scratch = isolated_scratch("test-meso-cue-gap-")
        try:
            runner, _paths = self.make_runner(
                scratch,
                FakeClock(),
                FakeSender(),
                config=default_config("cue-gap-seed"),
            )

            class CueQueue:
                def __init__(self, *sequences):
                    self.packets = [encode_cue("speak", seq) for seq in sequences]

                def recvfrom(self, _limit):
                    return self.packets.pop(0), ("127.0.0.1", 9003)

            runner.cue_socket.close()
            runner.cue_socket = CueQueue(6, 6, 1, 1)
            self.assertEqual(runner._read_cue(0.0)[1].record["reason"], "accepted")
            self.assertEqual(runner._read_cue(0.2)[1].record["reason"], "duplicate")
            self.assertEqual(runner._read_cue(0.5)[1].record["reason"], "out_of_order")
            accepted = runner._read_cue(1.5)
            self.assertEqual(accepted[1].record["reason"], "accepted")
            self.assertEqual(
                {key: value for key, value in runner.pending_cue_reset.record.items()
                 if key != "t"},
                {"event": "cue-seq-reset", "previous_seq": 6, "seq": 1},
            )
            (scratch / "ledger.jsonl").parent.mkdir(parents=True, exist_ok=True)
            runner._record_events((runner.pending_cue_reset,))
            ledger = [json.loads(line) for line in (scratch / "ledger.jsonl").read_text().splitlines()]
            self.assertTrue(any(row.get("kind") == "status" and
                                row.get("event") == "cue-seq-reset" and
                                row.get("previous_seq") == 6 and row.get("seq") == 1
                                for row in ledger))
            runner.capture_ack_socket.close()
        finally:
            shutil.rmtree(scratch)


if __name__ == "__main__":
    unittest.main()
