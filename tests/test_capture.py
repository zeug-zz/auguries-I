import unittest
from dataclasses import FrozenInstanceError

from euterpe.capture import (
    DEFAULT_FRAME_BYTES,
    DEFAULT_FRAME_DURATION_MS,
    DEFAULT_MAX_BYTES,
    DEFAULT_MAX_FRAMES,
    MAX_CAPTURE_BYTES,
    MAX_CAPTURE_DURATION_MS,
    MAX_FRAME_BYTES,
    CaptureConfig,
    CaptureMode,
    CaptureSession,
    CaptureStateError,
    FixtureCaptureBuffer,
)


class FixtureCaptureBufferTests(unittest.TestCase):
    def make_buffer(
        self,
        *,
        mode=CaptureMode.CUED,
        frame_duration_ms=10,
        frame_bytes=4,
        max_frames=3,
        max_bytes=12,
    ):
        return FixtureCaptureBuffer(
            CaptureConfig(
                mode=mode,
                frame_duration_ms=frame_duration_ms,
                frame_bytes=frame_bytes,
                max_frames=max_frames,
                max_bytes=max_bytes,
            )
        )

    def test_defaults_are_cued_and_bounded(self):
        capture = FixtureCaptureBuffer()

        self.assertEqual(capture.mode, CaptureMode.CUED)
        self.assertEqual(capture.config.frame_duration_ms, DEFAULT_FRAME_DURATION_MS)
        self.assertEqual(capture.config.frame_bytes, DEFAULT_FRAME_BYTES)
        self.assertEqual(capture.config.max_frames, DEFAULT_MAX_FRAMES)
        self.assertEqual(capture.config.max_bytes, DEFAULT_MAX_BYTES)
        self.assertEqual(capture.capacity_frames, DEFAULT_MAX_FRAMES)
        self.assertEqual(capture.config.max_duration_ms, 3_000)
        self.assertFalse(capture.is_armed)
        with self.assertRaises(FrozenInstanceError):
            capture.config.max_frames = 1

    def test_cued_capture_arms_stops_at_configured_duration_bound(self):
        capture = self.make_buffer(frame_duration_ms=20, max_frames=3)
        session = capture.arm()
        frames = (b"0001", b"0002", b"0003")

        for frame in frames:
            capture.append(frame, session=session)

        self.assertEqual(capture.frames, frames)
        self.assertEqual(capture.retained_duration_ms, 60)
        self.assertEqual(capture.buffered_bytes, 12)
        self.assertFalse(capture.is_armed)
        with self.assertRaises(CaptureStateError):
            capture.append(b"late!", session=session)

    def test_cued_capture_closes_at_configured_byte_bound(self):
        capture = self.make_buffer(max_frames=9, max_bytes=8)
        session = capture.arm()

        capture.append(b"0001", session=session)
        capture.append(b"0002", session=session)

        self.assertEqual(capture.capacity_frames, 2)
        self.assertEqual(capture.frames, (b"0001", b"0002"))
        self.assertEqual(capture.buffered_bytes, 8)
        self.assertLessEqual(capture.buffered_bytes, capture.config.max_bytes)
        self.assertLessEqual(
            capture.retained_duration_ms, capture.config.max_duration_ms
        )
        self.assertFalse(capture.is_armed)

    def test_rolling_capture_evicts_oldest_at_duration_capacity(self):
        capture = self.make_buffer(
            mode="rolling",
            frame_duration_ms=25,
            frame_bytes=4,
            max_frames=3,
            max_bytes=100,
        )
        session = capture.arm()

        for number in range(1, 6):
            capture.append(f"{number:04}".encode("ascii"), session=session)

        self.assertTrue(capture.is_armed)
        self.assertEqual(capture.frames, (b"0003", b"0004", b"0005"))
        self.assertEqual(capture.retained_duration_ms, 75)
        self.assertLessEqual(capture.retained_duration_ms, 3 * 25)
        capture.stop(session=session)
        self.assertFalse(capture.is_armed)

    def test_rolling_capture_byte_capacity_is_also_bounded(self):
        capture = self.make_buffer(
            mode=CaptureMode.ROLLING,
            frame_bytes=4,
            max_frames=9,
            max_bytes=8,
        )
        session = capture.arm()

        for frame in (b"0001", b"0002", b"0003"):
            capture.append(frame, session=session)

        self.assertEqual(capture.capacity_frames, 2)
        self.assertEqual(capture.frames, (b"0002", b"0003"))
        self.assertEqual(capture.buffered_bytes, 8)
        self.assertLessEqual(capture.buffered_bytes, capture.config.max_bytes)
        self.assertLessEqual(
            capture.retained_duration_ms, capture.config.max_duration_ms
        )
        self.assertTrue(capture.is_armed)

    def test_capture_is_rejected_before_arm_and_after_stop(self):
        capture = self.make_buffer()
        with self.assertRaises(CaptureStateError):
            capture.append(b"0001", session=CaptureSession())
        self.assertEqual(capture.frames, ())

        session = capture.arm()
        capture.append(b"0001", session=session)
        capture.stop(session=session)
        retained = capture.frames

        with self.assertRaises(CaptureStateError):
            capture.append(b"0002", session=session)
        self.assertEqual(capture.frames, retained)
        self.assertFalse(capture.is_armed)

    def test_rearming_clears_old_data_and_rejects_stale_session_frames(self):
        capture = self.make_buffer(max_frames=3)
        first_session = capture.arm()
        capture.append(b"0001", session=first_session)
        capture.stop(session=first_session)

        second_session = capture.arm()
        self.assertEqual(capture.frames, ())
        with self.assertRaises(CaptureStateError):
            capture.append(b"late", session=first_session)

        capture.append(b"new!", session=second_session)
        self.assertEqual(capture.frames, (b"new!",))
        self.assertTrue(capture.is_armed)

    def test_double_arm_and_wrong_session_stop_fail_closed(self):
        capture = self.make_buffer()
        session = capture.arm()

        with self.assertRaises(CaptureStateError):
            capture.arm()
        with self.assertRaises(CaptureStateError):
            capture.stop(session=CaptureSession())
        self.assertTrue(capture.is_armed)

        capture.stop(session=session)
        with self.assertRaises(CaptureStateError):
            capture.stop(session=session)

    def test_only_exact_immutable_bounded_frames_are_retained_without_copy(self):
        capture = self.make_buffer(frame_bytes=4, max_bytes=12)
        session = capture.arm()
        frame = b"data"
        capture.append(frame, session=session)

        self.assertIs(capture.frames[0], frame)
        invalid_frames = (
            None,
            bytearray(b"data"),
            memoryview(b"data"),
            b"bad",
            b"oversized",
        )
        for frame in invalid_frames:
            with self.subTest(frame_type=type(frame).__name__):
                with self.assertRaises(ValueError):
                    capture.append(frame, session=session)
        self.assertEqual(capture.frames, (b"data",))
        self.assertEqual(capture.buffered_bytes, 4)

    def test_invalid_modes_bounds_and_frame_representations_are_rejected(self):
        invalid_configs = (
            {"mode": "continuous"},
            {"mode": None},
            {"frame_duration_ms": 0},
            {"frame_duration_ms": True},
            {"frame_duration_ms": 1_001},
            {"frame_bytes": 0},
            {"frame_bytes": True},
            {"frame_bytes": MAX_FRAME_BYTES + 1},
            {"max_frames": 0},
            {"max_frames": True},
            {
                "frame_duration_ms": 10,
                "max_frames": MAX_CAPTURE_DURATION_MS // 10 + 1,
            },
            {"max_bytes": 3},
            {"max_bytes": MAX_CAPTURE_BYTES + 1},
            {"max_bytes": True},
        )
        for overrides in invalid_configs:
            options = {
                "mode": CaptureMode.CUED,
                "frame_duration_ms": 10,
                "frame_bytes": 4,
                "max_frames": 3,
                "max_bytes": 12,
            }
            options.update(overrides)
            with self.subTest(overrides=overrides):
                with self.assertRaises(ValueError):
                    CaptureConfig(**options)

        with self.assertRaises(ValueError):
            FixtureCaptureBuffer(object())

    def test_hard_ceiling_values_are_allowed_at_the_boundary(self):
        config = CaptureConfig(
            mode=CaptureMode.ROLLING,
            frame_duration_ms=10,
            frame_bytes=MAX_FRAME_BYTES,
            max_frames=MAX_CAPTURE_DURATION_MS // 10,
            max_bytes=MAX_CAPTURE_BYTES,
        )

        self.assertEqual(config.max_duration_ms, MAX_CAPTURE_DURATION_MS)
        self.assertEqual(
            config.capacity_frames,
            min(
                MAX_CAPTURE_DURATION_MS // 10,
                MAX_CAPTURE_BYTES // MAX_FRAME_BYTES,
            ),
        )


if __name__ == "__main__":
    unittest.main()
