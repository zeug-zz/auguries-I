import ast
from collections import deque
from contextlib import contextmanager, redirect_stderr
import json
from io import StringIO
from pathlib import Path
import socket
import struct
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import euterpe.analysis_service as analysis_service
from euterpe.analysis_features import (
    OSC_ADDRESS,
    OSC_TYPE_TAGS,
    AnalysisFeatureReceiver,
    FeatureDecision,
    FeatureFrame,
    LOOPBACK_HOST,
    SOURCE_LOTTERY_IN,
    SOURCE_VOICE,
)
from euterpe.analysis_mapper import AnalysisMapper
from euterpe.analysis_mapper import MapperConfig
from euterpe.analysis_service import (
    LEGACY_SCHEMA_VERSION,
    MAX_SUMMARY_BYTES,
    SCHEMA_VERSION,
    AnalysisService,
    AnalysisServiceError,
    atomic_write_summary,
    main,
    read_summary,
    resolve_summary_path,
)
from euterpe.macro_candidates import MacroAllowlist, MacroTarget
from euterpe.pitch_sets import EONTA_ARCHIVED_NOTE_LIST


REPO_ROOT = Path(__file__).resolve().parents[1]
TEST_SCRATCH_DIR = REPO_ROOT / "tmp" / "test-analysis-service"


def osc_string(value):
    encoded = value.encode("ascii") + b"\0"
    return encoded + b"\0" * (-len(encoded) % 4)


def encode_feature(sequence, *, source=0):
    return (
        osc_string(OSC_ADDRESS)
        + osc_string(OSC_TYPE_TAGS)
        + struct.pack(
            "!iiffiff",
            sequence,
            source,
            -21.5,
            1200.0,
            1,
            60.0,
            0.9,
        )
    )


def feature_frame(
    sequence,
    at,
    *,
    onset=0,
    source=SOURCE_LOTTERY_IN,
    pitch_midi=69.0,
    pitch_salience=0.9,
    loudness_db=-24.0,
    brightness_hz=1200.0,
):
    return FeatureFrame(
        sequence=sequence,
        source=source,
        loudness_db=float(loudness_db),
        brightness_hz=float(brightness_hz),
        onset=onset,
        pitch_midi=pitch_midi,
        pitch_salience=pitch_salience,
        received_at=float(at),
    )


class FakeClock:
    def __init__(self, initial=0.0):
        self.value = float(initial)

    def __call__(self):
        return self.value

    def set(self, value):
        self.value = float(value)

    def advance(self, amount):
        self.value += float(amount)


class ScheduledReceiver:
    """Direct accepted-frame source with no application-side frame queue."""

    def __init__(self, clock, frames=()):
        self.clock = clock
        self.frames = deque(frames)
        self.closed = False

    def poll(self, timeout):
        now = self.clock()
        if (
            self.frames
            and self.frames[0].received_at <= now + timeout + 1e-12
        ):
            frame = self.frames.popleft()
            self.clock.set(max(now, frame.received_at))
            return FeatureDecision(True, "accepted", frame)
        self.clock.advance(timeout)
        return None

    def close(self):
        self.closed = True


class CountingMapper(AnalysisMapper):
    def __init__(self):
        super().__init__()
        self.evaluations = []

    def evaluate(self, now):
        self.evaluations.append(now)
        return super().evaluate(now)


class AnalysisServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        TEST_SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def temporary_directory(self):
        with tempfile.TemporaryDirectory(
            prefix="test_analysis_service_",
            dir=TEST_SCRATCH_DIR,
        ) as temporary:
            sandbox_root = Path(temporary)
            live_analysis_dir = sandbox_root / "tmp" / "live-analysis"
            live_analysis_dir.mkdir(parents=True)
            with patch("euterpe.analysis_service._REPO_ROOT", sandbox_root):
                yield live_analysis_dir

    @staticmethod
    def sandbox_repo_root(live_analysis_dir):
        return Path(live_analysis_dir).parents[1]

    def test_frames_publish_accepted_tempo_after_mapper_gating_and_stale_hold(self):
        with self.temporary_directory() as temporary:
            directory = Path(temporary)
            clock = FakeClock()
            frames = [
                feature_frame(
                    tick,
                    tick / 10.0,
                    onset=int(tick % 5 == 0),
                )
                for tick in range(46)
            ]
            receiver = ScheduledReceiver(clock, frames)
            publications = []
            service = AnalysisService(
                receiver,
                AnalysisMapper(),
                summary_path=directory / "summary.json",
                operator_config_path=directory / "operator.json",
                monotonic_clock=clock,
                unix_clock=lambda: 1_700_000_000.0 + clock(),
                evaluation_interval_seconds=0.5,
                publish_interval_seconds=1.0,
                poll_interval_seconds=0.05,
                stop_file_path=directory / "control" / "analysis_service.stop",
                writer=lambda path, summary: publications.append(
                    (path, json.loads(json.dumps(summary)))
                ),
            )

            service.run(max_runtime_seconds=5.8, bind_receiver=False)

            tempo_change = [
                summary
                for _path, summary in publications
                if summary["accepted"]["tempo"]["value"] == 120.0
                and "tempo" in summary["changed"]
            ]
            self.assertTrue(tempo_change)
            self.assertEqual(tempo_change[-1]["candidates"], {})
            self.assertEqual(
                tempo_change[-1]["schema"], SCHEMA_VERSION
            )
            self.assertEqual(tempo_change[-1]["pitch_mode"], "measured")
            self.assertIsNone(tempo_change[-1]["pitch_set"])
            self.assertEqual(
                tempo_change[-1]["tempo_source"]["mode"],
                "measured",
            )
            self.assertEqual(
                tempo_change[-1]["tempo_source"]["verified_bpm"],
                120.0,
            )
            self.assertGreaterEqual(
                tempo_change[-1]["raw"]["tempo"]["confidence"], 0.70
            )

            stale = publications[-1][1]
            self.assertFalse(stale["fresh"])
            self.assertEqual(stale["accepted"]["tempo"]["value"], 120.0)
            self.assertGreater(stale["accepted"]["tempo"]["confidence"], 0.0)
            self.assertIn("tempo", stale["held"])
            self.assertEqual(stale["changed"], [])
            self.assertTrue(receiver.closed)

    def test_held_pitch_and_density_expire_after_eight_seconds_without_raw_evidence(self):
        with self.temporary_directory() as temporary:
            directory = Path(temporary)
            mapper = AnalysisMapper()
            clock = FakeClock()
            publications = []
            service = AnalysisService(
                ScheduledReceiver(clock),
                mapper,
                summary_path=directory / "summary.json",
                repo_root=self.sandbox_repo_root(directory),
                operator_config_path=directory / "operator.json",
                monotonic_clock=clock,
                unix_clock=lambda: 1_000.0 + clock(),
                writer=lambda _path, summary: publications.append(
                    json.loads(json.dumps(summary))
                ),
            )

            state = None
            for sequence in range(1, 16):
                at = sequence / 10.0
                mapper.observe(
                    feature_frame(
                        sequence,
                        at,
                        onset=int(sequence in {1, 6, 11}),
                        pitch_midi=69.0,
                        pitch_salience=0.9,
                    )
                )
                if sequence in {5, 10, 15}:
                    state = mapper.evaluate(at)
            self.assertIsNotNone(state)
            service._publish(state, 1.5)
            fresh = publications[-1]
            self.assertEqual(fresh["accepted"]["pitch_class"]["value"], 9)
            self.assertEqual(fresh["accepted"]["density"]["value"], 2.0)
            self.assertGreater(fresh["accepted"]["pitch_class"]["confidence"], 0.0)
            self.assertGreater(fresh["accepted"]["density"]["confidence"], 0.0)

            service._publish(mapper.evaluate(9.49), 9.49)
            before_expiry = publications[-1]
            self.assertEqual(before_expiry["accepted"]["pitch_class"]["value"], 9)
            self.assertEqual(before_expiry["accepted"]["density"]["value"], 2.0)

            service._publish(mapper.evaluate(9.5), 9.5)
            expired = publications[-1]
            for measure in ("pitch_class", "density"):
                with self.subTest(measure=measure):
                    self.assertIsNone(expired["accepted"][measure]["value"])
                    self.assertEqual(expired["accepted"][measure]["confidence"], 0.0)
                    self.assertNotIn(measure, expired["held"])

    def test_active_repeating_mic_frames_publish_stall_and_are_not_fresh_evidence(self):
        with self.temporary_directory() as temporary:
            directory = Path(temporary)
            clock = FakeClock()
            summary_path = directory / "summary.json"
            service = AnalysisService(
                ScheduledReceiver(clock),
                AnalysisMapper(),
                summary_path=summary_path,
                repo_root=self.sandbox_repo_root(directory),
                operator_config_path=directory / "operator.json",
                monotonic_clock=clock,
                unix_clock=lambda: 1_000.0 + clock(),
                writer=None,
            )
            for sequence in range(41):
                at = sequence * 0.125
                service._observe_decision(
                    feature_frame(
                        sequence,
                        at,
                        pitch_midi=-1.0,
                        pitch_salience=0.0,
                        loudness_db=-33.897243,
                        brightness_hz=12.0,
                    )
                )

            clock.set(5.0)
            service._publish(service.mapper.evaluate(5.0), 5.0)
            summary = read_summary(
                summary_path,
                now_unix=1_005.0,
                repo_root=self.sandbox_repo_root(directory),
            )
            self.assertIsNotNone(summary)
            self.assertTrue(summary["sources"]["lottery_in"]["stalled"])
            self.assertFalse(summary["sources"]["lottery_in"]["fresh"])
            self.assertFalse(summary["fresh"])
            self.assertIsNone(summary["raw"]["pitch_class"]["value"])

            recovered = feature_frame(
                41,
                5.125,
                pitch_midi=69.0,
                pitch_salience=0.9,
                loudness_db=-33.0,
            )
            service._observe_decision(recovered)
            self.assertFalse(service._mic_stall_detector.stalled)

    def test_mic_stall_requires_active_exact_repetition_with_contiguous_frames(self):
        detector = analysis_service._MicStallDetector()
        for sequence in range(49):
            detector.observe(
                feature_frame(
                    sequence,
                    sequence * 0.125,
                    pitch_midi=-1.0,
                    pitch_salience=0.0,
                    loudness_db=-120.0,
                )
            )
        self.assertFalse(detector.stalled)

        changed_level = analysis_service._MicStallDetector()
        for sequence in range(49):
            changed_level.observe(
                feature_frame(
                    sequence,
                    sequence * 0.125,
                    pitch_midi=-1.0,
                    pitch_salience=0.0,
                    loudness_db=-30.0 + sequence * 0.001,
                )
            )
        self.assertFalse(changed_level.stalled)

    def test_burst_is_observed_without_evaluating_per_frame(self):
        with self.temporary_directory() as temporary:
            clock = FakeClock()
            frames = [feature_frame(sequence, 0.0) for sequence in range(12)]
            receiver = ScheduledReceiver(clock, frames)
            mapper = CountingMapper()
            service = AnalysisService(
                receiver,
                mapper,
                summary_path=Path(temporary) / "summary.json",
                operator_config_path=Path(temporary) / "operator.json",
                monotonic_clock=clock,
                unix_clock=lambda: 1_700_000_000.0 + clock(),
                evaluation_interval_seconds=0.5,
                publish_interval_seconds=1.0,
                poll_interval_seconds=0.05,
                stop_file_path=Path(temporary)
                / "control"
                / "analysis_service.stop",
                writer=lambda _path, _summary: None,
            )

            service.run(max_runtime_seconds=1.1, bind_receiver=False)

            self.assertEqual(len(mapper.evaluations), 3)
            self.assertEqual(mapper.evaluations, [0.0, 0.5, 1.0])
            self.assertEqual(mapper.buffered_frame_counts[0], 12)
            self.assertTrue(receiver.closed)

    def test_stop_file_stops_service_and_removes_marker(self):
        with self.temporary_directory() as temporary:
            directory = Path(temporary)
            clock = FakeClock()
            marker = directory / "control" / "analysis_service.stop"

            class StopOnPollReceiver(ScheduledReceiver):
                def poll(self, timeout):
                    result = super().poll(timeout)
                    if not marker.exists():
                        marker.touch()
                    return result

            receiver = StopOnPollReceiver(clock)
            service = AnalysisService(
                receiver,
                AnalysisMapper(),
                summary_path=directory / "summary.json",
                operator_config_path=directory / "operator.json",
                stop_file_path=marker,
                monotonic_clock=clock,
                unix_clock=lambda: 1_700_000_000.0 + clock(),
                poll_interval_seconds=0.05,
                writer=lambda _path, _summary: None,
            )

            service.run(max_runtime_seconds=10.0, bind_receiver=False)

            self.assertEqual(service.exit_reason, "stop-file")
            self.assertFalse(marker.exists())
            self.assertTrue(receiver.closed)

    def test_stale_stop_file_is_cleared_without_stopping_service(self):
        with self.temporary_directory() as temporary:
            directory = Path(temporary)
            clock = FakeClock()
            marker = directory / "control" / "analysis_service.stop"
            marker.parent.mkdir(parents=True)
            marker.touch()
            receiver = ScheduledReceiver(clock)
            service = AnalysisService(
                receiver,
                AnalysisMapper(),
                summary_path=directory / "summary.json",
                operator_config_path=directory / "operator.json",
                stop_file_path=marker,
                monotonic_clock=clock,
                unix_clock=lambda: 1_700_000_000.0 + clock(),
                poll_interval_seconds=0.05,
                writer=lambda _path, _summary: None,
            )

            service.run(max_runtime_seconds=0.15, bind_receiver=False)

            self.assertEqual(service.exit_reason, "normal")
            self.assertFalse(marker.exists())
            self.assertTrue(receiver.closed)

    def test_symlink_stop_file_is_rejected_without_following_target(self):
        with self.temporary_directory() as temporary:
            directory = Path(temporary)
            clock = FakeClock()
            marker = directory / "control" / "analysis_service.stop"
            marker.parent.mkdir(parents=True)
            target = directory / "external-target"
            target.write_text("untouched", encoding="utf-8")
            marker.symlink_to(target)
            receiver = ScheduledReceiver(clock)
            service = AnalysisService(
                receiver,
                AnalysisMapper(),
                summary_path=directory / "summary.json",
                operator_config_path=directory / "operator.json",
                stop_file_path=marker,
                monotonic_clock=clock,
                unix_clock=lambda: 1_700_000_000.0 + clock(),
                poll_interval_seconds=0.05,
                writer=lambda _path, _summary: None,
            )
            stderr = StringIO()

            with redirect_stderr(stderr):
                service.run(max_runtime_seconds=0.15, bind_receiver=False)

            self.assertEqual(service.exit_reason, "normal")
            self.assertTrue(marker.is_symlink())
            self.assertEqual(target.read_text(encoding="utf-8"), "untouched")
            self.assertIn("symlinked_stop_file", stderr.getvalue())
            self.assertTrue(receiver.closed)

    def test_read_summary_rejects_expired_malformed_oversized_and_wrong_schema(self):
        with self.temporary_directory() as temporary:
            path = Path(temporary) / "summary.json"
            valid = {
                "schema": SCHEMA_VERSION,
                "observed_at_monotonic": 1.0,
                "observed_at_unix": 100.0,
                "expires_at_unix": 105.0,
                "fresh": False,
                "pitch_mode": "measured",
                "pitch_set": None,
                "pitch_set_provenance": None,
                "tempo_source": {
                    "mode": "measured",
                    "manual_bpm": None,
                    "band_percent": None,
                    "verified_bpm": None,
                    "raw_bpm": None,
                    "raw_confidence": 0.0,
                    "config_error": None,
                },
                "raw": {},
                "accepted": {},
                "held": [],
                "changed": [],
                "sources": {},
                "output": {
                    "fresh": False,
                    "loudness_db": None,
                    "brightness_hz": None,
                    "observed_at_unix": None,
                },
                "candidates": {},
            }
            for measure in ("tempo", "pitch_class", "loudness", "brightness", "density"):
                raw_item = {
                    "value": None,
                    "confidence": 0.0,
                    "observed_at_monotonic": None,
                }
                accepted_item = {"value": None, "confidence": 0.0}
                valid["raw"][measure] = raw_item
                valid["accepted"][measure] = accepted_item
            valid["sources"] = {
                source_name: {
                    "fresh": False,
                    "raw": json.loads(json.dumps(valid["raw"])),
                }
                for source_name in ("lottery_in", "voice")
            }

            path.write_text(json.dumps(valid), encoding="utf-8")
            self.assertIsNotNone(read_summary(path, now_unix=101.0))
            self.assertIsNone(read_summary(path, now_unix=105.0))

            stalled_v4 = json.loads(json.dumps(valid))
            stalled_v4["sources"]["lottery_in"]["stalled"] = True
            path.write_text(json.dumps(stalled_v4), encoding="utf-8")
            self.assertIsNotNone(read_summary(path, now_unix=101.0))

            invalid_stall = json.loads(json.dumps(stalled_v4))
            invalid_stall["sources"]["lottery_in"]["stalled"] = "yes"
            path.write_text(json.dumps(invalid_stall), encoding="utf-8")
            self.assertIsNone(read_summary(path, now_unix=101.0))

            inconsistent_stall = json.loads(json.dumps(stalled_v4))
            inconsistent_stall["fresh"] = True
            path.write_text(json.dumps(inconsistent_stall), encoding="utf-8")
            self.assertIsNone(read_summary(path, now_unix=101.0))

            legacy_v3 = json.loads(json.dumps(valid))
            legacy_v3["schema"] = LEGACY_SCHEMA_VERSION
            legacy_v3.pop("output")
            path.write_text(json.dumps(legacy_v3), encoding="utf-8")
            self.assertIsNotNone(read_summary(path, now_unix=101.0))

            invalid_outputs = (
                {
                    "fresh": True,
                    "loudness_db": -60.0,
                    "brightness_hz": 1200.0,
                    "observed_at_unix": 100.0,
                },
                {
                    "fresh": False,
                    "loudness_db": -20.0,
                    "brightness_hz": None,
                    "observed_at_unix": 100.0,
                },
                {
                    "fresh": True,
                    "loudness_db": -20.0,
                    "brightness_hz": 1200.0,
                    "observed_at_unix": None,
                },
            )
            for output in invalid_outputs:
                with self.subTest(output=output):
                    invalid_output = json.loads(json.dumps(valid))
                    invalid_output["output"] = output
                    path.write_text(
                        json.dumps(invalid_output), encoding="utf-8"
                    )
                    self.assertIsNone(read_summary(path, now_unix=101.0))

            path.write_text("{not json", encoding="utf-8")
            self.assertIsNone(read_summary(path, now_unix=101.0))

            path.write_bytes(b" " * (MAX_SUMMARY_BYTES + 1))
            self.assertIsNone(read_summary(path, now_unix=101.0))

            wrong_schema = dict(valid)
            wrong_schema["schema"] = "euterpe.feature-summary/1"
            path.write_text(json.dumps(wrong_schema), encoding="utf-8")
            self.assertIsNone(read_summary(path, now_unix=101.0))

            legacy_pitch_shape = json.loads(json.dumps(valid))
            legacy_pitch_shape["raw"]["pitch_class"]["snapped_value"] = None
            path.write_text(json.dumps(legacy_pitch_shape), encoding="utf-8")
            self.assertIsNone(read_summary(path, now_unix=101.0))

            invalid_pitch_mode = json.loads(json.dumps(valid))
            invalid_pitch_mode["pitch_set"] = "eonta-archived-note-list"
            path.write_text(json.dumps(invalid_pitch_mode), encoding="utf-8")
            self.assertIsNone(read_summary(path, now_unix=101.0))

    def test_v4_output_summary_has_freshness_silence_and_raw_source_semantics(self):
        def publish(
            *,
            tap_stale,
            tap_loudness,
            mic_loudness=-30.0,
            tap_brightness_values=None,
        ):
            with self.temporary_directory() as temporary:
                directory = Path(temporary)
                mapper = AnalysisMapper()
                for sequence, at in enumerate(
                    (0.55, 0.65, 0.75, 0.85, 0.95), start=1
                ):
                    tap_brightness = (
                        3200.0
                        if tap_brightness_values is None
                        else tap_brightness_values[sequence - 1]
                    )
                    mapper.observe(
                        feature_frame(
                            sequence,
                            at,
                            source=SOURCE_LOTTERY_IN,
                            loudness_db=mic_loudness,
                            brightness_hz=1400.0,
                        )
                    )
                    if not tap_stale:
                        mapper.observe(
                            feature_frame(
                                sequence,
                                at,
                                source=SOURCE_VOICE,
                                loudness_db=tap_loudness,
                                brightness_hz=tap_brightness,
                                pitch_midi=72.0,
                                pitch_salience=1.0,
                            )
                        )
                if tap_stale:
                    mapper.observe(
                        feature_frame(
                            1,
                            0.0,
                            source=SOURCE_VOICE,
                            loudness_db=tap_loudness,
                            brightness_hz=3200.0,
                            pitch_midi=72.0,
                            pitch_salience=1.0,
                        )
                    )
                summary_path = directory / "summary.json"
                service = AnalysisService(
                    ScheduledReceiver(FakeClock()),
                    mapper,
                    summary_path=summary_path,
                    repo_root=self.sandbox_repo_root(directory),
                    operator_config_path=directory / "operator.json",
                    monotonic_clock=lambda: 1.0,
                    unix_clock=lambda: 1_000.0,
                )
                service._publish(mapper.evaluate(1.0), 1.0)
                summary = read_summary(
                    summary_path,
                    now_unix=1_001.0,
                    repo_root=self.sandbox_repo_root(directory),
                )
                self.assertIsNotNone(summary)
                self.assertEqual(summary["schema"], SCHEMA_VERSION)
                return summary

        audible = publish(tap_stale=False, tap_loudness=-20.0)
        self.assertEqual(
            audible["output"],
            {
                "fresh": True,
                "loudness_db": -20.0,
                "brightness_hz": 3200.0,
                "observed_at_unix": 999.95,
            },
        )
        self.assertEqual(audible["accepted"]["loudness"]["value"], -30.0)
        self.assertEqual(audible["raw"]["brightness"]["value"], 1400.0)
        self.assertEqual(audible["sources"]["voice"]["raw"]["loudness"]["value"], -20.0)

        silent = publish(tap_stale=False, tap_loudness=-60.0)
        self.assertFalse(silent["output"]["fresh"])
        self.assertIsNone(silent["output"]["loudness_db"])
        self.assertIsNone(silent["output"]["brightness_hz"])
        self.assertEqual(silent["output"]["observed_at_unix"], 999.95)
        self.assertTrue(silent["sources"]["voice"]["fresh"])
        self.assertFalse(silent["room"]["fresh"])
        self.assertIsNone(silent["room"]["damping"])
        self.assertIsNone(silent["room"]["loudness_ratio_db"])

        stale = publish(tap_stale=True, tap_loudness=-20.0)
        self.assertFalse(stale["output"]["fresh"])
        self.assertIsNone(stale["output"]["loudness_db"])
        self.assertIsNone(stale["output"]["brightness_hz"])
        self.assertFalse(stale["sources"]["voice"]["fresh"])
        self.assertEqual(stale["output"]["observed_at_unix"], 999.0)
        self.assertFalse(stale["room"]["fresh"])
        self.assertIsNone(stale["room"]["damping"])
        self.assertIsNone(stale["room"]["loudness_ratio_db"])

        quiet_mic = publish(
            tap_stale=False, tap_loudness=-20.0, mic_loudness=-60.0
        )
        self.assertFalse(quiet_mic["room"]["fresh"])
        self.assertIsNone(quiet_mic["room"]["damping"])
        self.assertIsNone(quiet_mic["room"]["loudness_ratio_db"])

        uncertain_tap = publish(
            tap_stale=False,
            tap_loudness=-20.0,
            tap_brightness_values=(0.0, 0.0, 12_000.0, 24_000.0, 24_000.0),
        )
        self.assertFalse(uncertain_tap["room"]["fresh"])
        self.assertIsNone(uncertain_tap["room"]["damping"])

    def test_room_damping_rises_as_mic_brightness_falls_and_smooths_windows(self):
        with self.temporary_directory() as temporary:
            directory = Path(temporary)
            mapper = AnalysisMapper()
            publications = []
            clock = FakeClock()
            service = AnalysisService(
                ScheduledReceiver(clock),
                mapper,
                summary_path=directory / "summary.json",
                repo_root=self.sandbox_repo_root(directory),
                operator_config_path=directory / "operator.json",
                monotonic_clock=clock,
                unix_clock=lambda: 1_000.0 + clock(),
                writer=lambda _path, summary: publications.append(
                    json.loads(json.dumps(summary))
                ),
            )
            sequence = 0
            room_values = []
            for start, mic_brightness in (
                (0.1, 1_600.0),
                (0.6, 800.0),
                (1.1, 400.0),
            ):
                for offset in range(5):
                    sequence += 1
                    at = start + offset * 0.1
                    mapper.observe(
                        feature_frame(
                            sequence,
                            at,
                            source=SOURCE_LOTTERY_IN,
                            loudness_db=-30.0,
                            brightness_hz=mic_brightness,
                        )
                    )
                    mapper.observe(
                        feature_frame(
                            sequence,
                            at,
                            source=SOURCE_VOICE,
                            loudness_db=-20.0,
                            brightness_hz=3_200.0,
                            pitch_midi=72.0,
                            pitch_salience=1.0,
                        )
                    )
                clock.set(at)
                service._publish(mapper.evaluate(at), at)
                room_values.append(publications[-1]["room"])

            self.assertTrue(all(room["fresh"] for room in room_values))
            self.assertEqual(
                [room["loudness_ratio_db"] for room in room_values],
                [-10.0, -10.0, -10.0],
            )
            damping = [room["damping"] for room in room_values]
            self.assertLess(damping[0], damping[1])
            self.assertLess(damping[1], damping[2])
            self.assertGreaterEqual(damping[0], 0.0)
            self.assertLessEqual(damping[-1], 1.0)

            service._accepted_confidences["brightness"] = 0.49
            clock.advance(0.1)
            service._publish(mapper.evaluate(clock()), clock())
            unconfident = publications[-1]["room"]
            self.assertFalse(unconfident["fresh"])
            self.assertIsNone(unconfident["damping"])
            self.assertIsNone(unconfident["loudness_ratio_db"])

    def test_summary_keeps_raw_and_accepted_pitch_with_operator_selection(self):
        with self.temporary_directory() as temporary:
            directory = Path(temporary)
            mapper = AnalysisMapper(
                MapperConfig(
                    pitch_mode="constructed",
                    pitch_set_id=EONTA_ARCHIVED_NOTE_LIST.set_id,
                )
            )
            state = None
            for sequence in range(16):
                at = sequence / 10.0
                mapper.observe(
                    feature_frame(
                        sequence + 1,
                        at,
                        pitch_midi=67.0,
                    )
                )
                if sequence in {5, 10, 15}:
                    state = mapper.evaluate(at)

            service = AnalysisService(
                ScheduledReceiver(FakeClock()),
                mapper,
                summary_path=directory / "summary.json",
                operator_config_path=directory / "operator.json",
                repo_root=self.sandbox_repo_root(directory),
                monotonic_clock=lambda: 1.5,
                unix_clock=lambda: 100.0,
            )
            service._publish(state, 1.5)
            summary = read_summary(
                directory / "summary.json",
                now_unix=101.0,
                repo_root=self.sandbox_repo_root(directory),
            )

            self.assertIsNotNone(summary)
            self.assertEqual(summary["schema"], SCHEMA_VERSION)
            self.assertEqual(summary["pitch_mode"], "constructed")
            self.assertEqual(
                summary["pitch_set"],
                EONTA_ARCHIVED_NOTE_LIST.set_id,
            )
            self.assertEqual(
                summary["pitch_set_provenance"],
                EONTA_ARCHIVED_NOTE_LIST.provenance,
            )
            self.assertEqual(summary["raw"]["pitch_class"]["value"], 7)
            self.assertEqual(summary["accepted"]["pitch_class"]["value"], 8)
            self.assertNotIn(
                "snapped_value",
                summary["raw"]["pitch_class"],
            )

    def test_cli_selects_registered_pitch_sets_only_from_operator_flags(self):
        with self.temporary_directory() as temporary:
            directory = Path(temporary)
            pitch_sets_path = directory / "pitch-sets.json"
            pitch_sets_path.write_text(
                json.dumps(
                    {
                        "schema": "euterpe.pitch-sets/1",
                        "sets": [
                            {
                                "id": "custom-example",
                                "name": "Custom example",
                                "pitch_classes": [0, 2, 5, 7, 9],
                                "provenance": "Owner-authored test set.",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            selected = []

            def capture_mapper_config(service, **_kwargs):
                selected.append(service.mapper.config)

            with patch.object(
                analysis_service.AnalysisService,
                "run",
                capture_mapper_config,
            ):
                result = main(
                    [
                        "--summary",
                        str(directory / "summary.json"),
                        "--operator-config",
                        str(directory / "operator.json"),
                        "--pitch-mode",
                        "constructed",
                        "--pitch-set",
                        "custom-example",
                        "--pitch-set-file",
                        str(pitch_sets_path),
                    ]
                )

        self.assertEqual(result, 0)
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0].pitch_mode, "constructed")
        self.assertEqual(selected[0].pitch_set_id, "custom-example")
        self.assertIsNotNone(
            selected[0].pitch_set_registry.get("custom-example")
        )

    def test_cli_rejects_unknown_constructed_pitch_set(self):
        with self.temporary_directory() as temporary:
            with redirect_stderr(StringIO()):
                with patch.object(
                    analysis_service,
                    "AnalysisFeatureReceiver",
                ) as receiver_factory:
                    result = main(
                        [
                            "--summary",
                            str(Path(temporary) / "summary.json"),
                            "--operator-config",
                            str(Path(temporary) / "operator.json"),
                            "--pitch-mode",
                            "constructed",
                            "--pitch-set",
                            "unknown-set",
                        ]
                    )
        self.assertEqual(result, 2)
        receiver_factory.assert_not_called()

    def test_atomic_write_failure_preserves_previous_summary_and_cleans_temp(self):
        with self.temporary_directory() as temporary:
            path = Path(temporary) / "summary.json"
            old_payload = b"previous complete summary"
            path.write_bytes(old_payload)
            summary = {
                "schema": SCHEMA_VERSION,
                "value": 1.0,
            }

            with patch(
                "euterpe.analysis_service.os.fsync",
                side_effect=OSError("simulated fsync failure"),
            ):
                with self.assertRaises(AnalysisServiceError) as raised:
                    atomic_write_summary(path, summary)

            self.assertEqual(raised.exception.code, "atomic_summary_write_failed")
            self.assertEqual(path.read_bytes(), old_payload)
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_summary_paths_are_confined_and_symlink_targets_are_rejected(self):
        with self.temporary_directory() as temporary:
            directory = Path(temporary)
            summary = directory / "summary.json"
            self.assertEqual(
                resolve_summary_path(summary),
                summary,
            )

            with self.assertRaises(AnalysisServiceError) as raised:
                resolve_summary_path(REPO_ROOT / "tmp" / "outside" / "summary.json")
            self.assertEqual(
                raised.exception.code, "summary_path_outside_live_analysis"
            )

            target = directory / "real.json"
            target.write_text("safe", encoding="utf-8")
            symlink = directory / "linked.json"
            symlink.symlink_to(target)
            with self.assertRaises(AnalysisServiceError) as raised:
                resolve_summary_path(symlink)
            self.assertEqual(raised.exception.code, "symlinked_summary_path")

    def test_service_imports_no_live_audio_or_http_modules(self):
        source = Path(analysis_service.__file__).read_text(encoding="utf-8")
        module = ast.parse(source)
        imported_names = []
        called_names = []
        for node in ast.walk(module):
            if isinstance(node, ast.Import):
                imported_names.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imported_names.append(node.module or "")
            elif isinstance(node, ast.Call):
                function = node.func
                called_names.append(
                    function.id
                    if isinstance(function, ast.Name)
                    else function.attr
                    if isinstance(function, ast.Attribute)
                    else ""
                )
        forbidden = ("mac_say", "ableton", "mcp", "http", "requests", "urllib")
        self.assertFalse(
            [
                name
                for name in imported_names
                if any(token in name.lower() for token in forbidden)
            ]
        )
        self.assertFalse(
            {
                "set_tempo",
                "record_arrangement",
                "send_midi",
                "create_audio_clip",
                "dispatch_live_action",
            }.intersection(called_names)
        )

    def test_service_publishes_candidates_only_with_allowlist_and_fresh_values(self):
        with self.temporary_directory() as temporary:
            directory = Path(temporary)
            allowlist = MacroAllowlist(
                {
                    "mnemosyne.resonator.freq_hz": MacroTarget(
                        "mnemosyne.resonator.freq_hz",
                        73.4,
                        294.0,
                        100.0,
                        "Hz",
                    ),
                    "mnemosyne.grain.pitch_st": MacroTarget(
                        "mnemosyne.grain.pitch_st", -12, 12, 2, "st"
                    ),
                    "voice.vocoder.dry_wet": MacroTarget(
                        "voice.vocoder.dry_wet", 0.0, 1.0, 0.05, "ratio"
                    ),
                    "send.mnemosyne.A": MacroTarget(
                        "send.mnemosyne.A", 0.0, 0.6, 0.03, "ratio"
                    ),
                }
            )
            values_path = directory / "current-values.json"
            values_path.write_text(
                json.dumps(
                    {
                        "schema": "euterpe.macro-current-values/1",
                        "observed_at_unix": 99.0,
                        "expires_at_unix": 110.0,
                        "values": {
                            "mnemosyne.resonator.freq_hz": 100.0,
                            "mnemosyne.grain.pitch_st": 7,
                            "voice.vocoder.dry_wet": 0.2,
                            "send.mnemosyne.A": 0.2,
                        },
                        "verified_tempo_bpm": None,
                    }
                ),
                encoding="utf-8",
            )

            mapper = AnalysisMapper()
            for sequence in range(4):
                mapper.observe(
                    feature_frame(
                        sequence + 1,
                        0.1 * (sequence + 1),
                    )
                )
            clock = FakeClock()
            service = AnalysisService(
                ScheduledReceiver(clock),
                mapper,
                summary_path=directory / "summary.json",
                repo_root=self.sandbox_repo_root(directory),
                operator_config_path=directory / "operator.json",
                macro_allowlist=allowlist,
                current_values_path=values_path,
                monotonic_clock=clock,
                unix_clock=lambda: 100.0 + clock(),
            )

            for timestamp in (0.5, 0.55, 0.6):
                clock.set(timestamp)
                service._publish(mapper.evaluate(timestamp), timestamp)

            summary = read_summary(
                directory / "summary.json",
                now_unix=100.6,
                allowlist=allowlist,
            )
            self.assertIsNotNone(summary)
            self.assertTrue(summary["candidates"])
            self.assertIn(
                "mnemosyne.resonator.freq_hz", summary["candidates"]
            )
            self.assertIn("mnemosyne.grain.pitch_st", summary["candidates"])
            for target_id, candidate in summary["candidates"].items():
                configured = allowlist.targets[target_id]
                self.assertGreaterEqual(candidate["value"], configured.minimum)
                self.assertLessEqual(candidate["value"], configured.maximum)
                self.assertLessEqual(
                    abs(candidate["value"] - candidate["from"]),
                    configured.max_step + 1e-9,
                )

    def test_service_candidates_stay_empty_without_configured_allowlist_or_values(self):
        with self.temporary_directory() as temporary:
            directory = Path(temporary)
            mapper = AnalysisMapper()
            mapper.observe(feature_frame(1, 0.1))
            clock = FakeClock(0.5)
            state = mapper.evaluate(0.5)

            publications = []
            disabled = AnalysisService(
                ScheduledReceiver(clock),
                mapper,
                summary_path=directory / "disabled.json",
                operator_config_path=directory / "operator.json",
                monotonic_clock=clock,
                unix_clock=lambda: 100.0,
                writer=lambda _path, summary: publications.append(summary),
            )
            disabled._publish(state, 0.5)
            self.assertEqual(publications[-1]["candidates"], {})

            allowlist = MacroAllowlist(
                {
                    "voice.vocoder.dry_wet": MacroTarget(
                        "voice.vocoder.dry_wet", 0.0, 1.0, 0.05, "ratio"
                    )
                }
            )
            configured_without_values = AnalysisService(
                ScheduledReceiver(clock),
                mapper,
                summary_path=directory / "no-values.json",
                repo_root=self.sandbox_repo_root(directory),
                operator_config_path=directory / "operator.json",
                macro_allowlist=allowlist,
                current_values_path=directory / "missing-current-values.json",
                monotonic_clock=clock,
                unix_clock=lambda: 100.0,
                writer=lambda _path, summary: publications.append(summary),
            )
            configured_without_values._publish(state, 0.5)
            self.assertEqual(publications[-1]["candidates"], {})

    def test_cli_port_zero_receives_loopback_udp_and_creates_no_tcp_socket(self):
        with self.temporary_directory() as temporary:
            directory = Path(temporary)
            summary_path = directory / "summary.json"
            bound = threading.Event()
            sent = threading.Event()
            runner_stop = threading.Event()
            receiver_holder = []
            sender_holder = []
            sender_threads = []
            results = []

            def receiver_factory(host, port):
                receiver = AnalysisFeatureReceiver(
                    host=host,
                    port=port,
                    clock=time.monotonic,
                )
                original_bind = receiver.bind

                def bind_and_signal():
                    result = original_bind()
                    bound.set()
                    return result

                receiver.bind = bind_and_signal
                receiver_holder.append(receiver)

                def send_one_frame():
                    if not bound.wait(2.0):
                        return
                    sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                    sender_holder.append(sender)
                    try:
                        sequence = 0
                        while not runner_stop.is_set():
                            sender.sendto(
                                encode_feature(sequence),
                                (LOOPBACK_HOST, receiver.port),
                            )
                            sent.set()
                            sequence += 1
                            if runner_stop.wait(0.075):
                                break
                    finally:
                        sender.close()

                sender_thread = threading.Thread(
                    target=send_one_frame,
                    daemon=True,
                )
                sender_thread.start()
                sender_threads.append(sender_thread)
                return receiver

            original_socket = socket.socket
            socket_calls = []

            def tracked_socket(family, socktype, *args, **kwargs):
                socket_calls.append((family, socktype))
                return original_socket(family, socktype, *args, **kwargs)

            def run_cli():
                with patch(
                    "euterpe.analysis_service.AnalysisFeatureReceiver",
                    side_effect=receiver_factory,
                ), patch(
                    "euterpe.analysis_service.threading",
                    SimpleNamespace(Event=lambda: runner_stop),
                ), patch("socket.socket", side_effect=tracked_socket):
                    results.append(
                        main(
                            [
                                "--port",
                                "0",
                                "--summary",
                                str(summary_path),
                                "--operator-config",
                                str(directory / "operator.json"),
                                "--run-seconds",
                                "30",
                            ],
                            stop_file_path=(
                                directory
                                / "control"
                                / "analysis_service.stop"
                            ),
                            ledger_path=directory / "ledger.jsonl",
                        )
                    )

            runner = threading.Thread(target=run_cli, daemon=True)
            runner.start()
            deadline = time.monotonic() + 2.0
            received_summary = None
            while time.monotonic() < deadline:
                if bound.is_set() and sent.is_set():
                    received_summary = read_summary(
                        summary_path, now_unix=time.time()
                    )
                    if (
                        received_summary is not None
                        and received_summary["fresh"]
                        and received_summary["raw"]["loudness"]["value"]
                        == -21.5
                    ):
                        break
                runner_stop.wait(0.01)
            runner_stop.set()
            runner.join(timeout=2.0)
            for sender_thread in sender_threads:
                sender_thread.join(timeout=1.0)

            self.assertFalse(runner.is_alive())
            self.assertEqual(results, [0])
            self.assertTrue(bound.is_set())
            self.assertTrue(sent.is_set())
            self.assertTrue(sender_holder)
            self.assertTrue(socket_calls)
            self.assertTrue(
                all(
                    family == socket.AF_INET and socktype == socket.SOCK_DGRAM
                    for family, socktype in socket_calls
                ),
                socket_calls,
            )

            summary = read_summary(summary_path, now_unix=time.time())
            self.assertIsNotNone(summary)
            self.assertTrue(summary["fresh"])
            self.assertEqual(summary["raw"]["loudness"]["value"], -21.5)

    def test_cli_stop_file_logs_exit_records_status_and_removes_marker(self):
        with self.temporary_directory() as temporary:
            directory = Path(temporary)
            marker = directory / "control" / "analysis_service.stop"
            ledger_path = directory / "ledger.jsonl"
            receiver_holder = []
            receiver_factory = analysis_service.AnalysisFeatureReceiver

            def create_receiver(host, port):
                receiver = receiver_factory(host=host, port=port)
                receiver_holder.append(receiver)
                original_bind = receiver.bind
                original_close = receiver.close
                receiver.closed = False

                def bind_then_request_stop():
                    result = original_bind()
                    marker.touch()
                    return result

                def close_and_mark():
                    receiver.closed = True
                    return original_close()

                receiver.bind = bind_then_request_stop
                receiver.close = close_and_mark
                return receiver

            stderr = StringIO()
            with patch(
                "euterpe.analysis_service.AnalysisFeatureReceiver",
                side_effect=create_receiver,
            ), redirect_stderr(stderr):
                result = main(
                    [
                        "--port",
                        "0",
                        "--summary",
                        str(directory / "summary.json"),
                        "--operator-config",
                        str(directory / "operator.json"),
                        "--run-seconds",
                        "10",
                    ],
                    stop_file_path=marker,
                    ledger_path=ledger_path,
                )

            self.assertEqual(result, 0)
            self.assertFalse(marker.exists())
            self.assertTrue(receiver_holder[0].closed)
            self.assertEqual(
                json.loads(stderr.getvalue().splitlines()[-1]),
                {"event": "exit", "reason": "stop-file"},
            )
            rows = [
                json.loads(line)
                for line in ledger_path.read_text(encoding="utf-8").splitlines()
            ]
            self.assertTrue(
                any(
                    row.get("kind") == "status"
                    and row.get("phase") == "analysis_service"
                    and row.get("event") == "exit"
                    and row.get("reason") == "stop-file"
                    for row in rows
                )
            )


if __name__ == "__main__":
    unittest.main()
