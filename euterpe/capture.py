"""Deterministic, fixture-only bounded audio-frame capture.

This module stores caller-supplied frames in memory. It does not access a
microphone, audio device, Ableton Live, network, or filesystem.
"""

from collections import deque
from dataclasses import dataclass
from enum import Enum


MAX_FRAME_BYTES = 4_096
MAX_FRAME_DURATION_MS = 1_000
MAX_CAPTURE_DURATION_MS = 10_000
MAX_CAPTURE_BYTES = 4 * 1024 * 1024

DEFAULT_FRAME_DURATION_MS = 10
DEFAULT_FRAME_BYTES = 960
DEFAULT_MAX_FRAMES = 300
DEFAULT_MAX_BYTES = DEFAULT_FRAME_BYTES * DEFAULT_MAX_FRAMES


class CaptureMode(str, Enum):
    """Supported fixture-buffer policies."""

    CUED = "cued"
    ROLLING = "rolling"


@dataclass(frozen=True, slots=True)
class CaptureConfig:
    """Immutable capture limits.

    Each frame represents ``frame_duration_ms`` at a fixed cadence and must
    contain exactly ``frame_bytes`` bytes. ``max_frames`` sets the duration
    limit, while ``max_bytes`` sets the storage limit. The effective frame
    capacity is the smaller of those limits; a byte limit with an incomplete
    final frame is rounded down.

    Defaults model 10 ms, 960-byte frames with a 3-second / 288,000-byte
    window. All configurations are additionally constrained to at most 10
    seconds, 4 MiB total, and 4 KiB per frame.
    """

    mode: CaptureMode | str = CaptureMode.CUED
    frame_duration_ms: int = DEFAULT_FRAME_DURATION_MS
    frame_bytes: int = DEFAULT_FRAME_BYTES
    max_frames: int = DEFAULT_MAX_FRAMES
    max_bytes: int = DEFAULT_MAX_BYTES

    def __post_init__(self):
        if type(self.mode) is str:
            try:
                normalized_mode = CaptureMode(self.mode)
            except ValueError:
                raise ValueError("mode must be 'cued' or 'rolling'") from None
            object.__setattr__(self, "mode", normalized_mode)
        elif type(self.mode) is not CaptureMode:
            raise ValueError("mode must be 'cued' or 'rolling'")

        if (
            type(self.frame_duration_ms) is not int
            or not 1 <= self.frame_duration_ms <= MAX_FRAME_DURATION_MS
        ):
            raise ValueError(
                f"frame_duration_ms must be an integer from 1 to "
                f"{MAX_FRAME_DURATION_MS}"
            )
        if type(self.frame_bytes) is not int or not 1 <= self.frame_bytes <= MAX_FRAME_BYTES:
            raise ValueError(f"frame_bytes must be an integer from 1 to {MAX_FRAME_BYTES}")
        if type(self.max_frames) is not int or self.max_frames < 1:
            raise ValueError("max_frames must be a positive integer")
        if self.max_frames * self.frame_duration_ms > MAX_CAPTURE_DURATION_MS:
            raise ValueError(
                f"configured duration must not exceed {MAX_CAPTURE_DURATION_MS} ms"
            )
        if type(self.max_bytes) is not int or self.max_bytes < self.frame_bytes:
            raise ValueError("max_bytes must fit at least one complete frame")
        if self.max_bytes > MAX_CAPTURE_BYTES:
            raise ValueError(
                f"max_bytes must not exceed the {MAX_CAPTURE_BYTES}-byte hard limit"
            )

    @property
    def capacity_frames(self):
        """Maximum retained frames under both configured limits."""
        return min(self.max_frames, self.max_bytes // self.frame_bytes)

    @property
    def max_duration_ms(self):
        """Configured duration limit before applying the byte limit."""
        return self.max_frames * self.frame_duration_ms


class CaptureStateError(RuntimeError):
    """Raised when capture is used outside its currently armed session."""


class CaptureSession:
    """Opaque per-arm token that prevents stale frames crossing sessions."""

    __slots__ = ()


class FixtureCaptureBuffer:
    """Store fixed-rate fixture frames only while explicitly armed.

    In ``cued`` mode the buffer accepts at most ``capacity_frames`` and closes
    itself as soon as the final allowed frame is appended. In ``rolling`` mode
    it remains armed until :meth:`stop` and evicts the oldest frame whenever
    the configured frame or byte capacity is full. Stopped data remains
    readable until the next arm, which clears it.

    Every append and stop requires the opaque token returned by ``arm``.
    Tokens from stopped, auto-closed, or earlier sessions cannot be reused.
    """

    def __init__(self, config=CaptureConfig()):
        if type(config) is not CaptureConfig:
            raise ValueError("config must be a CaptureConfig")
        self._config = config
        self._frames = deque()
        self._buffered_bytes = 0
        self._active_session = None

    @property
    def config(self):
        """Return this buffer's immutable configuration."""
        return self._config

    @property
    def mode(self):
        return self._config.mode

    @property
    def capacity_frames(self):
        return self._config.capacity_frames

    @property
    def is_armed(self):
        return self._active_session is not None

    @property
    def frames(self):
        """Return an immutable snapshot of retained fixture frames."""
        return tuple(self._frames)

    @property
    def buffered_bytes(self):
        return self._buffered_bytes

    @property
    def retained_duration_ms(self):
        """Duration represented by the currently retained frames."""
        return len(self._frames) * self._config.frame_duration_ms

    def arm(self):
        """Start a fresh session and return its required append/stop token."""
        if self.is_armed:
            raise CaptureStateError("capture is already armed")

        self._frames.clear()
        self._buffered_bytes = 0
        session = CaptureSession()
        self._active_session = session
        return session

    def append(self, frame, *, session):
        """Retain one exact-size immutable frame for the active session.

        Input is type- and size-checked without converting or copying it. The
        caller must supply one frame per fixed-rate interval.
        """
        self._require_active_session(session)
        if type(frame) is not bytes:
            raise ValueError("frame must be an immutable bytes object")
        if len(frame) != self._config.frame_bytes:
            raise ValueError(
                f"frame must contain exactly {self._config.frame_bytes} bytes"
            )

        if self.mode is CaptureMode.ROLLING and len(self._frames) == self.capacity_frames:
            evicted = self._frames.popleft()
            self._buffered_bytes -= len(evicted)

        self._frames.append(frame)
        self._buffered_bytes += len(frame)

        if (
            self.mode is CaptureMode.CUED
            and len(self._frames) == self.capacity_frames
        ):
            self._active_session = None

    def stop(self, *, session):
        """Close an active session, preserving its captured frames."""
        self._require_active_session(session)
        self._active_session = None

    def _require_active_session(self, session):
        if (
            not self.is_armed
            or type(session) is not CaptureSession
            or session is not self._active_session
        ):
            raise CaptureStateError("session is not the currently armed capture")
