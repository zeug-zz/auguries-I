import tempfile
import shutil
import unittest
import wave
from pathlib import Path
import uuid

from euterpe.fragments import (
    CLEANED_CAPTURE_LABEL, CLEANED_CAPTURE_SOURCE,
    DEFAULT_COOLDOWN_SECONDS, MAX_FRAGMENT_BYTES,
    FragmentRecord, FragmentState,
    abort_capture, capture_filename_metadata, check_fragment_file,
    complete_capture, detect_trigger, is_capture_filename, processing_depth,
    request_capture, set_playing, FragmentError,
)

ROOT = Path(__file__).resolve().parents[1]


def frame(density=1, loudness=-30, fresh=True, confidence=0.8):
    return {"fresh": fresh, "accepted": {
        "density": {"value": density, "confidence": confidence, "fresh": fresh},
        "loudness": {"value": loudness, "confidence": confidence, "fresh": fresh},
    }}


class FragmentTests(unittest.TestCase):
    def test_cleaned_filename_is_strict_and_maps_to_persisted_provenance(self):
        cleaned = "frag-1730000000000-cleaned-12.wav"
        legacy = "frag-1730000000000-12.wav"

        self.assertTrue(is_capture_filename(cleaned))
        self.assertTrue(is_capture_filename(legacy))
        self.assertFalse(is_capture_filename("frag-1730000000000-raw-12.wav"))
        self.assertEqual(
            capture_filename_metadata(cleaned),
            (CLEANED_CAPTURE_SOURCE, CLEANED_CAPTURE_LABEL),
        )
        self.assertEqual(capture_filename_metadata(legacy), (None, None))
        with self.assertRaisesRegex(FragmentError, "invalid_capture_filename"):
            capture_filename_metadata("../" + cleaned)

    def test_complete_capture_derives_cleaned_provenance_from_strict_filename(self):
        path = "tmp/dissolution/fragments/frag-1730000000000-cleaned-12.wav"
        state, record, _ = complete_capture(
            FragmentState(capture_active=True),
            path,
            1.0,
            10,
            2.0,
            [],
        )

        self.assertFalse(state.capture_active)
        self.assertEqual(record.source, CLEANED_CAPTURE_SOURCE)
        self.assertEqual(record.label, CLEANED_CAPTURE_LABEL)
        with self.assertRaisesRegex(FragmentError, "invalid_capture_metadata"):
            complete_capture(
                FragmentState(capture_active=True),
                path,
                1.0,
                10,
                2.0,
                [],
                source="raw_ortf",
                label="raw",
            )

    def test_triggers_require_fresh_confident_rises(self):
        self.assertEqual(detect_trigger(frame(), frame(density=3)), "onset_burst")
        self.assertEqual(detect_trigger(frame(), frame(loudness=-24)), "loudness_rise")
        self.assertIsNone(detect_trigger(frame(fresh=False), frame(density=3)))

    def test_cooldown_cue_region_and_busy(self):
        state, outcome = request_capture(FragmentState(), "onset_burst", "mnemosyne", 0)
        self.assertEqual(outcome, "start")
        self.assertEqual(state.last_capture_at, 0)
        state, outcome = request_capture(abort_capture(state), "onset_burst", "mnemosyne", DEFAULT_COOLDOWN_SECONDS - 1)
        self.assertEqual(outcome, "cooldown")
        state, outcome = request_capture(state, "cue", "mnemosyne", 1)
        self.assertEqual(outcome, "start")
        self.assertEqual(request_capture(FragmentState(), "onset_burst", "auguries", 0)[1], "not-allowed-in-region")
        self.assertEqual(request_capture(state, "cue", "mnemosyne", 2)[1], "busy")

    def test_generations_and_ring_eviction(self):
        state = FragmentState(ring_size=2, records=(
            FragmentRecord("a", "a.wav", 0, 1, 10, 0, (), True),
            FragmentRecord("b", "b.wav", 1, 1, 10, 2, (), False),
        ))
        state, record, evicted = complete_capture(state, "c.wav", 1, 10, 2, [2])
        self.assertEqual(record.generation, 3)
        self.assertEqual(evicted, ("b.wav",))
        self.assertEqual([r.id for r in state.records], ["a", "c"])
        state = FragmentState(ring_size=1, records=(
            FragmentRecord("playing", "p.wav", 0, 1, 10, 0, (), True),
        ))
        state, record, reason = complete_capture(state, "new.wav", 1, 10, 1, [])
        self.assertEqual(record.generation, 0)
        self.assertEqual(reason, "ring-overflow")
        self.assertTrue(state.records[0].playing)

    def test_reject_bounds_and_clear_active(self):
        for seconds, size in ((9.01, 10), (1, 4 * 1024 * 1024 + 1), (0, 10)):
            state, _, reason = complete_capture(FragmentState(capture_active=True), "x.wav", seconds, size, 0, [])
            self.assertIsNone(_)
            self.assertFalse(state.capture_active)
            self.assertIsInstance(reason, str)

    def test_playing_depth_and_abort(self):
        state = FragmentState(records=(FragmentRecord("x", "x", 0, 1, 1, 0, ()),))
        self.assertTrue(set_playing(state, "x", True).records[0].playing)
        self.assertAlmostEqual(processing_depth(0.3, 3), 0.6)
        self.assertEqual(processing_depth(0.9, 3), 1.0)
        self.assertFalse(abort_capture(FragmentState(capture_active=True)).capture_active)

    def test_check_fragment_file(self):
        directory = (
            ROOT / "tmp" / "tascam-wet-stem-mix" / "fragment-check-default"
        )
        directory.mkdir(parents=True, exist_ok=True)
        try:
            with tempfile.TemporaryDirectory(
                prefix="fragments-test-", dir=directory
            ) as temp:
                audio_path = Path(temp) / "short.wav"
                with wave.open(str(audio_path), "wb") as output:
                    output.setnchannels(2)
                    output.setsampwidth(2)
                    output.setframerate(8000)
                    output.writeframes(b"\0" * 8000 * 2 * 2)
                seconds, size = check_fragment_file(
                    audio_path, directory=directory
                )
                self.assertEqual(seconds, 1)
                self.assertEqual(size, audio_path.stat().st_size)
        finally:
            try:
                directory.rmdir()
            except OSError:
                pass
        with self.assertRaises(FragmentError):
            check_fragment_file(ROOT / "euterpe" / "fragments.py")

    def test_cleaned_capture_file_requires_24_bit_under_task_scratch(self):
        directory = ROOT / "tmp" / "tascam-wet-stem-mix" / "fragment-check"
        directory.mkdir(parents=True, exist_ok=True)
        audio_path = directory / "frag-1730000000000-cleaned-1.wav"
        try:
            with wave.open(str(audio_path), "wb") as output:
                output.setnchannels(2)
                output.setsampwidth(2)
                output.setframerate(8_000)
                output.writeframes(b"\0" * 8_000 * 2 * 2)
            with self.assertRaisesRegex(FragmentError, "fragment_not_24_bit"):
                check_fragment_file(
                    audio_path,
                    directory=directory,
                    require_24_bit=True,
                )
        finally:
            audio_path.unlink(missing_ok=True)
            try:
                directory.rmdir()
            except OSError:
                pass

    def test_check_fragment_file_accepts_an_isolated_tmp_directory_and_requires_stereo(self):
        isolated = (
            ROOT / "tmp" / "tascam-wet-stem-mix"
            / f"fragments-isolated-{uuid.uuid4().hex}"
        )
        isolated.mkdir(parents=True)
        try:
            stereo_path = isolated / "frag-1.wav"
            with wave.open(str(stereo_path), "wb") as output:
                output.setnchannels(2)
                output.setsampwidth(3)
                output.setframerate(48_000)
                output.writeframes(b"\0" * 9 * 48_000 * 2 * 3)
            seconds, size = check_fragment_file(stereo_path, directory=isolated)
            self.assertEqual(seconds, 9.0)
            self.assertEqual(size, stereo_path.stat().st_size)
            self.assertLessEqual(size, MAX_FRAGMENT_BYTES)
            mono_path = isolated / "frag-2.wav"
            with wave.open(str(mono_path), "wb") as output:
                output.setnchannels(1)
                output.setsampwidth(2)
                output.setframerate(8_000)
                output.writeframes(b"\0" * 8_000 * 2)
            with self.assertRaisesRegex(FragmentError, "fragment_not_stereo"):
                check_fragment_file(mono_path, directory=isolated)
        finally:
            shutil.rmtree(isolated)


if __name__ == "__main__":
    unittest.main()
