"""Bounded Blake renderer, BlackHole stream player, and cut-up publisher."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import argparse
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import signal
import shutil
import subprocess
import sys
import time
import traceback
import uuid
import wave
from typing import Any, Callable

from euterpe.blake_corpus import load_corpus
from euterpe.blake_voice import (
    BlakeVoiceError,
    ErasureCycle,
    INSTRUMENT_VOICE_PALETTE,
    NATURAL_VOICES,
    NATURAL_RATE_SCALE,
    LADDER_LEVELS,
    MAX_QUEUE_ENTRIES,
    MAX_TEXT_ENTRY_BYTES,
    SPELLED_TEXTURE_PROBABILITY,
    TEXT_QUEUE_SCHEMA,
    discover_instrument_voices,
    instrument_voice_palette,
    realise_entry,
    validate_text_entry,
    validate_spelled_texture_probability,
)
from euterpe.chance_ledger import ChanceLedger, cast_lot
from euterpe.runctl import (
    RunControlError,
    clear_stop_file,
    remove_stop_file,
    stop_requested,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
TMP_ROOT = Path("tmp")
DEFAULT_QUEUE = Path("tmp/dissolution/text-queue.json")
DEFAULT_STATE = Path("tmp/dissolution/state.json")
DEFAULT_SUMMARY = Path("tmp/live-analysis/feature-summary.json")
DEFAULT_LEDGER = Path("tmp/dissolution/ledger.jsonl")
DEFAULT_ENGINE_STATE = Path("tmp/dissolution/voice-engine-state.json")
DEFAULT_RENDER_DIR = Path("tmp/dissolution/renders")
DEFAULT_CUTUP_DIR = Path("tmp/dissolution/cutups")
DEFAULT_VOICE_STATE = Path("tmp/dissolution/voice-state.json")
DEFAULT_CONFIG = Path("tmp/dissolution/config.json")
DEFAULT_STOP_FILE_PATH = Path("tmp/dissolution/control/voice_engine.stop")

ENGINE_STATE_SCHEMA = "euterpe.voice-engine-state/1"
VOICE_STATE_SCHEMA = "euterpe.voice-state/1"
MAX_RENDER_AHEAD = 2
MAX_RETAINED_RENDER_FILES = 8
MAX_CUTUP_FILES = 8
MAX_CUTUP_BYTES = 4 * 1024 * 1024
MAX_CUTUP_DURATION_SECONDS = 9.0
MAX_SEEN_IDS = 512
MAX_STATE_BYTES = 64 * 1024
MAX_ENGINE_STATE_RELOAD_BYTES = 1024 * 1024
MAX_SUMMARY_BYTES = 64 * 1024
MAX_QUEUE_BYTES = 12 * 1024
MAX_RENDER_BYTES = 16 * 1024 * 1024
# Long corpus lines at phoneme/breath levels can exceed the renderer bound.
MAX_RENDER_TEXT_BYTES = 1024
MAX_BOUNDED_REALISATION_ATTEMPTS = 8
EXCEPTION_BACKOFF_SECONDS = 0.5
MAX_CONSECUTIVE_LOOP_ERRORS = 5
RENDER_TIMEOUT_SECONDS = 30.0
FALLBACK_AFTER_SECONDS = 90.0
DEFAULT_SEED = "euterpe-blake-voice-seed-only"
BLACKHOLE_DEVICE = "BlackHole 16ch"
STREAM_TIMEOUT_MARGIN_SECONDS = 2.0
MAX_STREAM_DURATION_SECONDS = 60.0
PLAYBACK_POLL_SECONDS = 0.05
CUTUP_LOT_PROBABILITY = 0.08
UTTERANCE_GAPS = {
    "whole_line": 0.60,
    "erasure": 0.50,
    "cut_up": 0.35,
    "scatter": 0.25,
    "syllable": 0.20,
    "phoneme": 0.12,
    "vowel_drone": 0.50,
    "breath": 0.25,
}
_RENDER_NAME = re.compile(r"[0-9a-f]{32}\.aiff\Z")
_CUTUP_NAME = re.compile(r"[0-9a-f]{32}\.aiff\Z")
_TEXT_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,63}\Z")


class VoiceEngineError(RuntimeError):
    """Content-free, stable voice-engine failure."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _unix_timestamp() -> float:
    try:
        value = float(time.time())
        return value if math.isfinite(value) else 0.0
    except (OSError, OverflowError, TypeError, ValueError):
        return 0.0


def _append_status(
    ledger: ChanceLedger | str | os.PathLike[str],
    *,
    event: str,
    reason: str,
    details: Mapping[str, object] | None = None,
) -> bool:
    try:
        target = ledger if isinstance(ledger, ChanceLedger) else ChanceLedger(ledger)
        target.path.parent.mkdir(parents=True, exist_ok=True)
        record: dict[str, object] = {
            "t": _unix_timestamp(),
            "phase": "voice_engine",
            "event": event,
            "reason": reason[:160],
        }
        if details:
            record.update(details)
        return bool(target.append("status", record))
    except Exception:
        return False


def _emit_stderr_json(record: Mapping[str, object]) -> bool:
    try:
        line = json.dumps(
            record,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ) + "\n"
    except (TypeError, ValueError):
        line = '{"event":"logging-error","reason":"invalid_json"}\n'
    streams = []
    for stream in (sys.stderr, sys.__stderr__):
        if stream is not None and all(stream is not item for item in streams):
            streams.append(stream)
    for stream in streams:
        try:
            stream.write(line)
            stream.flush()
            return True
        except (BrokenPipeError, OSError, ValueError):
            continue
    try:
        os.write(2, line.encode("utf-8"))
        return True
    except (BrokenPipeError, OSError, UnicodeEncodeError):
        return False


def _mute_broken_stdout() -> None:
    original = sys.stdout
    sys.stdout = io.StringIO()
    if original is sys.__stdout__:
        try:
            descriptor = os.open(os.devnull, os.O_WRONLY)
            try:
                os.dup2(descriptor, 1)
            finally:
                os.close(descriptor)
        except OSError:
            pass


def _write_stdout_json(record: Mapping[str, object]) -> bool:
    try:
        line = json.dumps(
            record,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        )
        sys.stdout.write(line + "\n")
        sys.stdout.flush()
        return True
    except (BrokenPipeError, OSError, ValueError):
        _mute_broken_stdout()
        return False


def _json_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _reject_constant(_value: str) -> None:
    raise ValueError("non-finite JSON constant")


def _relative_tmp_path(path: str | os.PathLike[str]) -> Path:
    try:
        relative = Path(path)
    except (TypeError, ValueError):
        raise VoiceEngineError("invalid_runtime_path") from None
    if (
        relative.is_absolute()
        or not relative.parts
        or relative.parts[0] != "tmp"
        or ".." in relative.parts
        or "\\" in os.fspath(path)
    ):
        raise VoiceEngineError("path_outside_tmp")
    candidate = REPO_ROOT / relative
    probe = REPO_ROOT
    for part in relative.parts:
        probe = probe / part
        if probe.is_symlink():
            raise VoiceEngineError("symlinked_runtime_path")
    try:
        candidate.resolve(strict=False).relative_to((REPO_ROOT / TMP_ROOT).resolve())
    except (OSError, ValueError):
        raise VoiceEngineError("path_outside_tmp") from None
    return relative


def _read_json(
    path: str | os.PathLike[str],
    *,
    limit: int,
    missing_ok: bool = False,
) -> object | None:
    relative = _relative_tmp_path(path)
    target = REPO_ROOT / relative
    if target.is_symlink():
        raise VoiceEngineError("symlinked_runtime_path")
    try:
        with target.open("rb") as source:
            payload = source.read(limit + 1)
    except FileNotFoundError:
        if missing_ok:
            return None
        raise VoiceEngineError("runtime_file_missing") from None
    except OSError:
        raise VoiceEngineError("runtime_file_unavailable") from None
    if len(payload) > limit:
        raise VoiceEngineError("runtime_file_too_large")
    try:
        return json.loads(
            payload.decode("utf-8"),
            parse_constant=_reject_constant,
            object_pairs_hook=_json_pairs,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError):
        raise VoiceEngineError("invalid_runtime_json") from None


def _atomic_write_json(path: str | os.PathLike[str], value: object) -> None:
    relative = _relative_tmp_path(path)
    target = REPO_ROOT / relative
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        _relative_tmp_path(relative)
        payload = json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
        temporary = target.with_name(f".{target.name}.{uuid.uuid4().hex}.tmp")
        descriptor = os.open(
            temporary,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
        try:
            with os.fdopen(descriptor, "wb") as output:
                if output.write(payload) != len(payload):
                    raise OSError("short write")
                output.flush()
                os.fsync(output.fileno())
            _relative_tmp_path(relative)
            os.replace(temporary, target)
        finally:
            try:
                temporary.unlink()
            except FileNotFoundError:
                pass
    except VoiceEngineError:
        raise
    except (OSError, TypeError, ValueError, UnicodeEncodeError):
        raise VoiceEngineError("engine_state_write_failed") from None


def _finite_number(value: object, code: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise VoiceEngineError(code)
    try:
        result = float(value)
    except (OverflowError, TypeError, ValueError):
        raise VoiceEngineError(code) from None
    if not math.isfinite(result):
        raise VoiceEngineError(code)
    return result


def _validated_state(value: object) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise VoiceEngineError("invalid_dissolution_state")
    index = _finite_number(value.get("index"), "invalid_dissolution_state")
    region = value.get("region")
    if not 0.0 <= index <= 1.0 or type(region) is not str or not region:
        raise VoiceEngineError("invalid_dissolution_state")
    return dict(value)


def _voice_control_flags(value: object) -> dict[str, bool]:
    if not isinstance(value, Mapping):
        raise VoiceEngineError("invalid_dissolution_state")
    flags = value.get("flags", {})
    if not isinstance(flags, Mapping):
        raise VoiceEngineError("invalid_state_flags")
    result: dict[str, bool] = {}
    for name in ("frozen", "silenced", "ending", "stop"):
        flag = flags.get(name, False)
        if type(flag) is not bool:
            raise VoiceEngineError("invalid_state_flags")
        result[name] = flag
    return result


def _feature_data(value: object) -> tuple[dict[str, object], dict[str, float] | None]:
    if not isinstance(value, Mapping):
        return {}, None
    snapshot: dict[str, object] = {
        "fresh": value.get("fresh") is True,
        "observed_at_unix": None,
        "accepted": {},
        "output": {},
    }
    observed = value.get("observed_at_unix")
    if type(observed) in (int, float):
        try:
            snapshot["observed_at_unix"] = _finite_number(
                observed, "invalid_summary"
            )
        except VoiceEngineError:
            pass
    accepted: dict[str, object] = {}
    frame: dict[str, float] = {}
    accepted_source = value.get("accepted")
    if isinstance(accepted_source, Mapping):
        for name in ("pitch_class", "loudness", "brightness", "density", "tempo"):
            entry = accepted_source.get(name)
            if not isinstance(entry, Mapping):
                continue
            raw_value = entry.get("value")
            confidence = entry.get("confidence")
            try:
                confidence_value = _finite_number(confidence, "invalid_summary")
            except VoiceEngineError:
                continue
            if not 0.0 <= confidence_value <= 1.0:
                continue
            if raw_value is None:
                accepted[name] = {"value": None, "confidence": confidence_value}
                continue
            try:
                numeric = _finite_number(raw_value, "invalid_summary")
            except VoiceEngineError:
                continue
            accepted[name] = {"value": numeric, "confidence": confidence_value}
            frame[name] = numeric
    snapshot["accepted"] = accepted
    output_source = value.get("output")
    output: dict[str, object] = {}
    if isinstance(output_source, Mapping):
        output["fresh"] = output_source.get("fresh") is True
        for name in ("loudness_db", "brightness_hz", "observed_at_unix"):
            raw = output_source.get(name)
            if raw is None:
                output[name] = None
                continue
            try:
                numeric = _finite_number(raw, "invalid_summary")
            except VoiceEngineError:
                output[name] = None
                continue
            output[name] = numeric
            if name != "observed_at_unix":
                frame[name] = numeric
    snapshot["output"] = output
    return snapshot, frame or None


def _extended80_to_float(raw: bytes) -> float:
    if len(raw) != 10:
        raise VoiceEngineError("invalid_audio_file")
    sign_exponent = int.from_bytes(raw[:2], "big")
    exponent = sign_exponent & 0x7FFF
    mantissa = int.from_bytes(raw[2:], "big")
    if exponent == 0 or exponent == 0x7FFF or mantissa == 0:
        raise VoiceEngineError("invalid_audio_file")
    try:
        value = math.ldexp(mantissa / float(1 << 63), exponent - 16383)
    except (OverflowError, ValueError):
        raise VoiceEngineError("invalid_audio_file") from None
    if sign_exponent & 0x8000:
        value = -value
    if not math.isfinite(value) or value <= 0.0:
        raise VoiceEngineError("invalid_audio_file")
    return value


def _aiff_duration_seconds(path: Path) -> float:
    try:
        size = path.stat().st_size
        if size < 12:
            raise VoiceEngineError("invalid_audio_file")
        with path.open("rb") as source:
            header = source.read(12)
            if header[:4] != b"FORM" or header[8:12] not in {b"AIFF", b"AIFC"}:
                raise VoiceEngineError("invalid_audio_file")
            form_end = 8 + int.from_bytes(header[4:8], "big")
            if form_end < 12 or form_end > size:
                raise VoiceEngineError("invalid_audio_file")
            offset = 12
            frames: int | None = None
            sample_rate: float | None = None
            has_sound_data = False
            while offset + 8 <= form_end:
                source.seek(offset)
                chunk = source.read(8)
                if len(chunk) != 8:
                    raise VoiceEngineError("invalid_audio_file")
                chunk_name = chunk[:4]
                chunk_size = int.from_bytes(chunk[4:], "big")
                chunk_data = offset + 8
                chunk_end = chunk_data + chunk_size
                if chunk_end > form_end:
                    raise VoiceEngineError("invalid_audio_file")
                if chunk_name == b"COMM":
                    if chunk_size < 18:
                        raise VoiceEngineError("invalid_audio_file")
                    comm = source.read(18)
                    channels = int.from_bytes(comm[:2], "big")
                    frames = int.from_bytes(comm[2:6], "big")
                    sample_bits = int.from_bytes(comm[6:8], "big")
                    sample_rate = _extended80_to_float(comm[8:18])
                    if channels <= 0 or sample_bits <= 0 or frames <= 0:
                        raise VoiceEngineError("invalid_audio_file")
                elif chunk_name == b"SSND":
                    has_sound_data = chunk_size >= 8
                offset = chunk_end + (chunk_size & 1)
            if frames is None or sample_rate is None or not has_sound_data:
                raise VoiceEngineError("invalid_audio_file")
            duration = frames / sample_rate
            if not math.isfinite(duration) or duration <= 0.0:
                raise VoiceEngineError("invalid_audio_file")
            return duration
    except VoiceEngineError:
        raise
    except (OSError, OverflowError, ValueError, ZeroDivisionError):
        raise VoiceEngineError("invalid_audio_file") from None


def audio_duration_seconds(path: str | os.PathLike[str]) -> float:
    """Read WAV/AIFF duration without the removed ``aifc`` module."""
    try:
        candidate = Path(path)
        if (
            candidate.is_symlink()
            or not candidate.is_file()
            or candidate.stat().st_size <= 0
        ):
            raise VoiceEngineError("invalid_audio_file")
        suffix = candidate.suffix.casefold()
        if suffix == ".wav":
            with wave.open(str(candidate), "rb") as source:
                frames = source.getnframes()
                rate = source.getframerate()
                if frames <= 0 or rate <= 0:
                    raise VoiceEngineError("invalid_audio_file")
                duration = frames / rate
                if not math.isfinite(duration) or duration <= 0.0:
                    raise VoiceEngineError("invalid_audio_file")
                return duration
        if suffix in {".aiff", ".aif"}:
            return _aiff_duration_seconds(candidate)
        raise VoiceEngineError("invalid_audio_file")
    except VoiceEngineError:
        raise
    except (OSError, EOFError, wave.Error, OverflowError, ValueError, ZeroDivisionError):
        raise VoiceEngineError("invalid_audio_file") from None


def discover_sox() -> str | None:
    """Find SoX without ever substituting a system audio output."""
    found = shutil.which("sox")
    if found:
        return found
    homebrew = Path("/opt/homebrew/bin/sox")
    if homebrew.is_file() and os.access(homebrew, os.X_OK):
        return str(homebrew)
    return None


@dataclass(frozen=True)
class RenderedUtterance:
    """A successfully published AIFF and the metadata needed by the next task."""

    id: str
    path: Path
    passage: str
    line: int | None
    level: str
    mode: str
    voice: str
    pbas: int
    rate: int
    volume: float

    def to_json(self) -> dict[str, object]:
        return {
            "id": self.id,
            "file": self.path.name,
            "passage": self.passage,
            "line": self.line,
            "level": self.level,
            "mode": self.mode,
            "voice": self.voice,
            "pbas": self.pbas,
            "rate": self.rate,
            "volume": self.volume,
        }


class SoxStreamPlayer:
    """Supervise one SoX playback at a time, exclusively into BlackHole 1–2."""

    def __init__(
        self,
        *,
        render_directory: str | os.PathLike[str] = DEFAULT_RENDER_DIR,
        state_path: str | os.PathLike[str] = DEFAULT_STATE,
        device: str = BLACKHOLE_DEVICE,
        sox_path: str | None = None,
        auto_discover: bool = True,
        popen_factory: Callable[..., Any] = subprocess.Popen,
        monotonic: Callable[[], float] = time.monotonic,
        sleep_fn: Callable[[float], None] = time.sleep,
        shutdown_requested: Callable[[], bool] | None = None,
    ):
        if device != BLACKHOLE_DEVICE:
            raise VoiceEngineError("device_not_allowed")
        if (
            not callable(popen_factory)
            or not callable(monotonic)
            or not callable(sleep_fn)
            or (shutdown_requested is not None and not callable(shutdown_requested))
        ):
            raise VoiceEngineError("invalid_player_dependency")
        self.render_directory = _relative_tmp_path(render_directory)
        self.state_path = _relative_tmp_path(state_path)
        self.device = device
        self.sox_path = sox_path if sox_path is not None else (
            discover_sox() if auto_discover else None
        )
        self.popen_factory = popen_factory
        self.monotonic = monotonic
        self.sleep_fn = sleep_fn
        self.shutdown_requested = shutdown_requested or (lambda: False)

    @property
    def available(self) -> bool:
        return type(self.sox_path) is str and bool(self.sox_path)

    def _stop_requested(self) -> bool:
        if self.shutdown_requested():
            return True
        try:
            state = _read_json(self.state_path, limit=MAX_STATE_BYTES)
            flags = _voice_control_flags(state)
        except VoiceEngineError:
            return True
        return flags["silenced"] or flags["frozen"] or flags["stop"]

    def _ending_requested(self) -> bool:
        try:
            state = _read_json(self.state_path, limit=MAX_STATE_BYTES)
            flags = _voice_control_flags(state)
        except VoiceEngineError:
            return True
        return flags["ending"]

    @staticmethod
    def _terminate(process: Any) -> None:
        try:
            process.terminate()
        except (OSError, ProcessLookupError):
            pass
        try:
            process.wait(timeout=0.15)
            return
        except subprocess.TimeoutExpired:
            pass
        except (OSError, ProcessLookupError):
            return
        try:
            process.kill()
        except (OSError, ProcessLookupError):
            pass
        try:
            process.wait(timeout=0.05)
        except (subprocess.TimeoutExpired, OSError, ProcessLookupError):
            pass

    def _audio_file(self, path: str | os.PathLike[str]) -> tuple[Path, float, int]:
        relative = _relative_tmp_path(path)
        if relative.parent != self.render_directory or not _RENDER_NAME.fullmatch(
            relative.name
        ):
            raise VoiceEngineError("invalid_render_target")
        candidate = REPO_ROOT / relative
        if candidate.is_symlink() or not candidate.is_file():
            raise VoiceEngineError("render_output_invalid")
        size = candidate.stat().st_size
        if not 0 < size <= MAX_RENDER_BYTES:
            raise VoiceEngineError("render_output_invalid")
        duration = audio_duration_seconds(candidate)
        try:
            if candidate.suffix.casefold() == ".wav":
                with wave.open(str(candidate), "rb") as source:
                    channels = source.getnchannels()
            else:
                with candidate.open("rb") as source:
                    source.seek(12)
                    channels = 1
                    while True:
                        header = source.read(8)
                        if len(header) != 8:
                            break
                        chunk_size = int.from_bytes(header[4:], "big")
                        if header[:4] == b"COMM":
                            channels = int.from_bytes(source.read(2), "big")
                            break
                        source.seek(chunk_size + (chunk_size & 1), os.SEEK_CUR)
            if channels not in (1, 2):
                channels = 1
        except (OSError, EOFError, wave.Error, ValueError):
            channels = 1
        if duration > MAX_STREAM_DURATION_SECONDS:
            raise VoiceEngineError("stream_duration_out_of_bounds")
        return candidate, duration, channels

    def play(self, path: str | os.PathLike[str]) -> str:
        """Play one AIFF, or return a stable status without speaker fallback."""
        if not self.available:
            return "stream-unavailable"
        if self._stop_requested() or self._ending_requested():
            return "interrupted"
        try:
            audio_path, duration, channels = self._audio_file(path)
        except VoiceEngineError:
            return "stream-invalid"
        if self._stop_requested() or self._ending_requested():
            return "interrupted"
        relative_path = audio_path.relative_to(REPO_ROOT).as_posix()
        voice_channels = ["1", "1"] if channels == 1 else ["1", "2"]
        remix = voice_channels + ["0"] * 14
        argv = [
            self.sox_path,
            "-q",
            relative_path,
            "-t",
            "coreaudio",
            "-c",
            "16",
            self.device,
            "remix",
            *remix,
        ]
        try:
            process = self.popen_factory(
                argv,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                shell=False,
                start_new_session=True,
                close_fds=True,
                cwd=REPO_ROOT,
            )
        except FileNotFoundError:
            self.sox_path = None
            return "stream-unavailable"
        except (OSError, subprocess.SubprocessError):
            return "stream-failed"

        timeout_seconds = duration + STREAM_TIMEOUT_MARGIN_SECONDS
        started = self.monotonic()
        while True:
            try:
                return_code = process.poll()
            except (OSError, subprocess.SubprocessError):
                self._terminate(process)
                return "stream-failed"
            if return_code is not None:
                return "played" if return_code == 0 else "stream-failed"
            if self._stop_requested():
                self._terminate(process)
                return "interrupted"
            elapsed = self.monotonic() - started
            remaining = timeout_seconds - elapsed
            if remaining <= 0.0:
                self._terminate(process)
                return "stream-timeout"
            self.sleep_fn(min(PLAYBACK_POLL_SECONDS, remaining))

    def wait_gap(self, level: str) -> bool:
        """Wait the ladder-specific inter-utterance gap, interruptibly."""
        gap = UTTERANCE_GAPS.get(level)
        if gap is None:
            raise VoiceEngineError("invalid_text_level")
        deadline = self.monotonic() + gap
        while True:
            if self._stop_requested():
                return False
            remaining = deadline - self.monotonic()
            if remaining <= 0.0:
                return True
            self.sleep_fn(min(PLAYBACK_POLL_SECONDS, remaining))


class SayRenderer:
    """Bounded local renderer: fixed argv, no shell, and text supplied on stdin."""

    def __init__(
        self,
        render_directory: str | os.PathLike[str],
        *,
        timeout_seconds: float = RENDER_TIMEOUT_SECONDS,
        shutdown_requested: Callable[[], bool] | None = None,
    ):
        self.render_directory = _relative_tmp_path(render_directory)
        self.timeout_seconds = _finite_number(timeout_seconds, "invalid_render_timeout")
        if not 0.0 < self.timeout_seconds <= RENDER_TIMEOUT_SECONDS:
            raise VoiceEngineError("invalid_render_timeout")
        if shutdown_requested is not None and not callable(shutdown_requested):
            raise VoiceEngineError("invalid_renderer_dependency")
        self.shutdown_requested = shutdown_requested or (lambda: False)

    @staticmethod
    def _signal_and_reap(process: subprocess.Popen[bytes]) -> None:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError, OSError):
            pass
        try:
            process.wait(timeout=0.25)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError, OSError):
                pass
            try:
                process.wait(timeout=1.0)
            except subprocess.TimeoutExpired:
                process.wait()

    def render(self, text: str, voice: str, destination: Path) -> Path:
        if voice not in INSTRUMENT_VOICE_PALETTE or voice.casefold() == "karen":
            raise VoiceEngineError("voice_not_in_instrument_palette")
        if type(text) is not str or not text or len(text.encode("utf-8")) > MAX_RENDER_TEXT_BYTES:
            raise VoiceEngineError("invalid_render_text")
        if voice in NATURAL_VOICES:
            text = re.sub(
                r"\[\[rate (\d+)\]\]",
                lambda match: f"[[rate {max(40, round(int(match.group(1)) * NATURAL_RATE_SCALE))}]]",
                text,
            )
        relative = _relative_tmp_path(destination)
        if relative.parent != self.render_directory or relative.suffix != ".aiff":
            raise VoiceEngineError("invalid_render_target")
        target = REPO_ROOT / relative
        partial = target.with_name(f".{target.stem}.partial.aiff")
        for candidate in (target, partial):
            if candidate.exists() or candidate.is_symlink():
                raise VoiceEngineError("render_target_exists")
        process: subprocess.Popen[bytes] | None = None
        try:
            process = subprocess.Popen(
                [
                    "/usr/bin/say",
                    "-v",
                    voice,
                    "--file-format=AIFF",
                    "--data-format=BEI24@48000",
                    "-o",
                    partial.relative_to(REPO_ROOT).as_posix(),
                    "-f",
                    "-",
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                shell=False,
                start_new_session=True,
                close_fds=True,
                cwd=REPO_ROOT,
            )
            deadline = time.monotonic() + self.timeout_seconds
            input_payload: bytes | None = text.encode("utf-8")
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0.0:
                    self._signal_and_reap(process)
                    raise VoiceEngineError("say_render_timeout")
                try:
                    process.communicate(
                        input=input_payload,
                        timeout=min(0.25, remaining),
                    )
                    break
                except subprocess.TimeoutExpired:
                    input_payload = None
                    if self.shutdown_requested():
                        self._signal_and_reap(process)
                        raise VoiceEngineError("render_interrupted") from None
            if process.returncode != 0:
                raise VoiceEngineError("say_render_failed")
            if partial.is_symlink() or not partial.is_file():
                raise VoiceEngineError("say_render_output_invalid")
            size = partial.stat().st_size
            if not 0 < size <= MAX_RENDER_BYTES:
                raise VoiceEngineError("say_render_output_invalid")
            if target.exists() or target.is_symlink():
                raise VoiceEngineError("render_target_exists")
            os.replace(partial, target)
            return relative
        except VoiceEngineError:
            raise
        except (OSError, UnicodeEncodeError, subprocess.SubprocessError):
            raise VoiceEngineError("say_render_failed") from None
        finally:
            if process is not None and process.poll() is None:
                self._signal_and_reap(process)
            for candidate in (partial,):
                try:
                    candidate.unlink()
                except OSError:
                    pass


class VoiceEngine:
    """Consume each queue id once and keep at most two ready renders ahead."""

    def __init__(
        self,
        *,
        renderer: Any | None = None,
        queue_path: str | os.PathLike[str] = DEFAULT_QUEUE,
        state_path: str | os.PathLike[str] = DEFAULT_STATE,
        summary_path: str | os.PathLike[str] = DEFAULT_SUMMARY,
        ledger_path: str | os.PathLike[str] = DEFAULT_LEDGER,
        engine_state_path: str | os.PathLike[str] = DEFAULT_ENGINE_STATE,
        render_directory: str | os.PathLike[str] = DEFAULT_RENDER_DIR,
        cutup_directory: str | os.PathLike[str] = DEFAULT_CUTUP_DIR,
        voice_state_path: str | os.PathLike[str] = DEFAULT_VOICE_STATE,
        config_path: str | os.PathLike[str] = DEFAULT_CONFIG,
        available_voices: tuple[str, ...] | list[str] | None = None,
        preferred_voice: str | None = None,
        spelled_texture_probability: object = SPELLED_TEXTURE_PROBABILITY,
        seed: str | None = None,
        clock: Callable[[], float] = time.monotonic,
        unix_clock: Callable[[], float] = time.time,
        shutdown_requested: Callable[[], bool] | None = None,
    ):
        if (
            not callable(clock)
            or not callable(unix_clock)
            or (
                shutdown_requested is not None
                and not callable(shutdown_requested)
            )
        ):
            raise VoiceEngineError("invalid_clock")
        self.queue_path = _relative_tmp_path(queue_path)
        self.state_path = _relative_tmp_path(state_path)
        self.summary_path = _relative_tmp_path(summary_path)
        self.ledger_path = _relative_tmp_path(ledger_path)
        self.engine_state_path = _relative_tmp_path(engine_state_path)
        self.render_directory = _relative_tmp_path(render_directory)
        self.cutup_directory = _relative_tmp_path(cutup_directory)
        self.voice_state_path = _relative_tmp_path(voice_state_path)
        self.config_path = _relative_tmp_path(config_path)
        self.clock = clock
        self.unix_clock = unix_clock
        self.shutdown_requested = shutdown_requested or (lambda: False)
        self.corpus = load_corpus()
        installed = (
            discover_instrument_voices()
            if available_voices is None
            else instrument_voice_palette(available_voices)
        )
        self.available_voices = tuple(installed)
        if not self.available_voices:
            raise VoiceEngineError("no_instrument_voices_installed")
        if preferred_voice is not None and preferred_voice not in self.available_voices:
            raise VoiceEngineError("preferred_voice_not_installed")
        self.preferred_voice = preferred_voice
        self.spelled_texture_probability = validate_spelled_texture_probability(
            spelled_texture_probability
        )
        self.renderer = (
            renderer
            if renderer is not None
            else SayRenderer(
                self.render_directory,
                shutdown_requested=self.shutdown_requested,
            )
        )
        self.ledger = ChanceLedger(self.ledger_path)
        self.seed = self._load_seed(seed)
        self.sequence = 0
        self._seen_ids: list[str] = []
        self._seen: set[str] = set()
        self.ready: list[RenderedUtterance] = []
        self.claimed: RenderedUtterance | None = None
        self.status = "ready"
        self.cutups_ready: list[str] = []
        self.erasure_cycle = ErasureCycle()
        self._noticed_text_ids: set[str] = set()
        self.handled_speak_seq: int | None = None
        self.last_text_at = self._now()
        try:
            (REPO_ROOT / self.render_directory).mkdir(parents=True, exist_ok=True)
            _relative_tmp_path(self.render_directory)
            (REPO_ROOT / self.cutup_directory).mkdir(parents=True, exist_ok=True)
            _relative_tmp_path(self.cutup_directory)
        except (OSError, VoiceEngineError):
            raise VoiceEngineError("render_directory_unavailable") from None
        self._load_engine_state()
        self._cleanup_retention()
        self.cutups_ready = self._cleanup_cutup_retention()
        self._persist_voice_state()

    @property
    def rendered_ahead(self) -> int:
        """Number of generated items waiting at the playback hand-off hook."""
        return len(self.ready)

    def _now(self) -> float:
        try:
            value = self.clock()
        except Exception:
            raise VoiceEngineError("clock_unavailable") from None
        return _finite_number(value, "clock_unavailable")

    def _unix_now(self) -> float:
        try:
            value = self.unix_clock()
        except Exception:
            raise VoiceEngineError("clock_unavailable") from None
        return _finite_number(value, "clock_unavailable")

    def _load_seed(self, supplied: str | None) -> str:
        if (
            type(supplied) is str
            and supplied
            and len(supplied) <= 128
            and not any(ord(char) < 0x20 or ord(char) == 0x7F for char in supplied)
        ):
            return supplied
        for path, limit in (
            (self.config_path, 4 * 1024),
            (self.state_path, MAX_STATE_BYTES),
        ):
            try:
                raw = _read_json(path, limit=limit, missing_ok=True)
            except VoiceEngineError:
                continue
            if isinstance(raw, Mapping):
                candidate = raw.get("seed")
                if (
                    type(candidate) is str
                    and candidate
                    and len(candidate) <= 128
                    and not any(ord(char) < 0x20 or ord(char) == 0x7F for char in candidate)
                ):
                    return candidate
        return DEFAULT_SEED

    def _state_document(self) -> dict[str, object]:
        return {
            "schema": ENGINE_STATE_SCHEMA,
            "sequence": self.sequence,
            "handled_speak_seq": self.handled_speak_seq,
            "seen_ids": self._seen_ids[-MAX_SEEN_IDS:],
            "ready": [item.to_json() for item in self.ready],
            "claimed": None if self.claimed is None else self.claimed.to_json(),
            "erasures": self.erasure_cycle.to_json(),
        }

    def _persist(self) -> None:
        document = self._state_document()
        try:
            payload = json.dumps(
                document,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            ).encode("utf-8")
        except (TypeError, ValueError, UnicodeEncodeError):
            raise VoiceEngineError("invalid_engine_state") from None
        if len(payload) > MAX_STATE_BYTES:
            raise VoiceEngineError("engine_state_too_large")
        _atomic_write_json(self.engine_state_path, document)

    def _persist_voice_state(self) -> None:
        self.cutups_ready = self._cleanup_cutup_retention()
        self._write_voice_state()

    def _write_voice_state(self) -> None:
        _atomic_write_json(
            self.voice_state_path,
            {
                "schema": VOICE_STATE_SCHEMA,
                "status": self.status,
                "cutups_ready": list(self.cutups_ready),
            },
        )

    def publish_status(self, status: str) -> None:
        if type(status) is not str or status not in {
            "ready",
            "stream-unavailable",
            "stream-playing",
            "interrupted",
            "stream-invalid",
            "stream-failed",
            "stream-timeout",
        }:
            raise VoiceEngineError("invalid_stream_status")
        self.status = status
        self._persist_voice_state()

    def _cleanup_cutup_retention(self, *, reserve_bytes: int = 0) -> list[str]:
        if type(reserve_bytes) is not int or not 0 <= reserve_bytes <= MAX_CUTUP_BYTES:
            raise VoiceEngineError("invalid_cutup_reservation")
        directory = REPO_ROOT / self.cutup_directory
        try:
            files: list[tuple[int, str, Path, int]] = []
            for path in directory.iterdir():
                if path.is_symlink():
                    path.unlink()
                    continue
                if not path.is_file():
                    continue
                if not _CUTUP_NAME.fullmatch(path.name):
                    path.unlink()
                    continue
                size = path.stat().st_size
                try:
                    duration = audio_duration_seconds(path)
                except VoiceEngineError:
                    path.unlink()
                    continue
                if (
                    size <= 0
                    or size > MAX_CUTUP_BYTES
                    or duration > MAX_CUTUP_DURATION_SECONDS
                ):
                    path.unlink()
                    continue
                files.append((path.stat().st_mtime_ns, path.name, path, size))
            files.sort(key=lambda item: (item[0], item[1]))
            total_bytes = sum(item[3] for item in files)
            while files and (
                len(files) + (1 if reserve_bytes else 0) > MAX_CUTUP_FILES
                or total_bytes + reserve_bytes > MAX_CUTUP_BYTES
            ):
                _mtime, _name, oldest, size = files.pop(0)
                oldest.unlink()
                total_bytes -= size
            return [
                (self.cutup_directory / item[1]).as_posix()
                for item in files
            ]
        except (OSError, VoiceEngineError):
            raise VoiceEngineError("cutup_directory_unavailable") from None

    def _retain_cutup(self, utterance: RenderedUtterance) -> str | None:
        try:
            relative_source = _relative_tmp_path(utterance.path)
            if relative_source.parent != self.render_directory or not _RENDER_NAME.fullmatch(
                relative_source.name
            ):
                return None
            source_path = REPO_ROOT / relative_source
            if source_path.is_symlink() or not source_path.is_file():
                return None
            source_size = source_path.stat().st_size
            duration = audio_duration_seconds(source_path)
            if (
                source_size <= 0
                or source_size > MAX_CUTUP_BYTES
                or duration > MAX_CUTUP_DURATION_SECONDS
            ):
                return None

            target_relative = self.cutup_directory / source_path.name
            _relative_tmp_path(target_relative)
            target = REPO_ROOT / target_relative
            if target.exists() or target.is_symlink():
                return None
            self.cutups_ready = self._cleanup_cutup_retention(
                reserve_bytes=source_size
            )
            self._write_voice_state()
            temporary_relative = (
                self.cutup_directory.parent
                / f".cutup-copy-{uuid.uuid4().hex}.tmp"
            )
            _relative_tmp_path(temporary_relative)
            temporary = REPO_ROOT / temporary_relative
            descriptor = os.open(
                temporary,
                os.O_WRONLY
                | os.O_CREAT
                | os.O_EXCL
                | getattr(os, "O_NOFOLLOW", 0),
                0o600,
            )
            copied = 0
            try:
                with os.fdopen(descriptor, "wb") as output:
                    with source_path.open("rb") as source:
                        while True:
                            block = source.read(64 * 1024)
                            if not block:
                                break
                            copied += len(block)
                            if copied > MAX_CUTUP_BYTES:
                                raise VoiceEngineError("cutup_too_large")
                            if output.write(block) != len(block):
                                raise OSError("short cut-up copy")
                    output.flush()
                    os.fsync(output.fileno())
                if copied != source_size:
                    raise VoiceEngineError("cutup_source_changed")
                _relative_tmp_path(target_relative)
                os.replace(temporary, target)
            finally:
                try:
                    temporary.unlink()
                except FileNotFoundError:
                    pass
            self._persist_voice_state()
            return target_relative.as_posix()
        except (OSError, VoiceEngineError):
            try:
                if "temporary" in locals():
                    temporary.unlink()
            except OSError:
                pass
            try:
                if "target" in locals() and target.exists():
                    target.unlink()
            except OSError:
                pass
            try:
                self.cutups_ready = self._cleanup_cutup_retention()
            except VoiceEngineError:
                pass
            return None

    def _load_engine_state(self) -> None:
        try:
            document = _read_json(
                self.engine_state_path,
                limit=MAX_ENGINE_STATE_RELOAD_BYTES,
                missing_ok=True,
            )
            if document is None:
                return
            self._restore_engine_state(document)
        except (BlakeVoiceError, VoiceEngineError) as exc:
            code = getattr(exc, "code", "invalid_engine_state")
            if code not in {
                "runtime_file_too_large",
                "invalid_runtime_json",
                "invalid_engine_state",
                "invalid_erasure_state",
            }:
                raise
            self.sequence = 0
            self._seen_ids = []
            self._seen = set()
            self.ready = []
            self.claimed = None
            self.erasure_cycle = ErasureCycle()
            _append_status(
                self.ledger,
                event="engine-state-reset",
                reason=code,
            )
            self._persist()

    def _restore_engine_state(self, document: object) -> None:
        if (
            not isinstance(document, Mapping)
            or set(document)
            != {"schema", "sequence", "handled_speak_seq", "seen_ids", "ready", "claimed", "erasures"}
            or document.get("schema") != ENGINE_STATE_SCHEMA
            or type(document.get("sequence")) is not int
            or not 0 <= document["sequence"] <= (1 << 31) - 1
            or not isinstance(document.get("seen_ids"), list)
            or not isinstance(document.get("ready"), list)
            or len(document["ready"]) > MAX_RENDER_AHEAD
            or (
                document.get("handled_speak_seq") is not None
                and (
                    type(document["handled_speak_seq"]) is not int
                    or document["handled_speak_seq"] < 0
                )
            )
        ):
            raise VoiceEngineError("invalid_engine_state")
        seen_ids = document["seen_ids"]
        if any(
            type(item) is not str
            or not (item.startswith("invalid:") or _TEXT_ID.fullmatch(item))
            for item in seen_ids
        ):
            raise VoiceEngineError("invalid_engine_state")
        retained_seen_ids = seen_ids[-MAX_SEEN_IDS:]
        self.sequence = document["sequence"]
        self.handled_speak_seq = document["handled_speak_seq"]
        self._seen_ids = list(retained_seen_ids)
        self._seen = set(retained_seen_ids)
        self.erasure_cycle.restore(document["erasures"], self.corpus)
        for raw in document["ready"]:
            item = self._restore_ready(raw)
            if item is not None:
                self.ready.append(item)
        if document["claimed"] is not None:
            self.claimed = self._restore_ready(document["claimed"])
        if len(seen_ids) > MAX_SEEN_IDS:
            _append_status(
                self.ledger,
                event="engine-state-recovered",
                reason="seen_ids_truncated",
            )
            self._persist()

    def _restore_ready(self, raw: object) -> RenderedUtterance | None:
        fields = {"id", "file", "passage", "line", "level", "mode", "voice", "pbas", "rate", "volume"}
        if not isinstance(raw, Mapping) or set(raw) != fields:
            raise VoiceEngineError("invalid_engine_state")
        filename = raw.get("file")
        if type(filename) is not str or not _RENDER_NAME.fullmatch(filename):
            raise VoiceEngineError("invalid_engine_state")
        level = raw.get("level")
        if type(level) is not str or level not in LADDER_LEVELS:
            raise VoiceEngineError("invalid_engine_state")
        mode = raw.get("mode")
        voice = raw.get("voice")
        try:
            volume = _finite_number(raw.get("volume"), "invalid_engine_state")
        except VoiceEngineError:
            volume = float("nan")
        if (
            type(raw.get("id")) is not str
            or not (
                _TEXT_ID.fullmatch(raw["id"])
                or re.fullmatch(r"invalid:[0-9a-f]{64}", raw["id"])
            )
            or type(raw.get("passage")) is not str
            or type(mode) is not str
            or mode not in {"considered", "cast"}
            or type(voice) is not str
            or voice not in self.available_voices
            or type(raw.get("pbas")) is not int
            or not 1 <= raw["pbas"] <= 127
            or type(raw.get("rate")) is not int
            or not 1 <= raw["rate"] <= 1000
            or type(raw.get("volume")) not in (int, float)
            or not math.isfinite(volume)
            or not 0.0 <= volume <= 1.0
            or (raw.get("line") is not None and type(raw.get("line")) is not int)
        ):
            raise VoiceEngineError("invalid_engine_state")
        path = self.render_directory / filename
        absolute = REPO_ROOT / path
        if absolute.is_symlink():
            raise VoiceEngineError("symlinked_render")
        if not absolute.is_file():
            return None
        info = absolute.stat()
        if not 0 < info.st_size <= MAX_RENDER_BYTES:
            return None
        return RenderedUtterance(
            id=raw["id"],
            path=path,
            passage=raw["passage"],
            line=raw["line"],
            level=level,
            mode=mode,
            voice=voice,
            pbas=raw["pbas"],
            rate=raw["rate"],
            volume=volume,
        )

    def _read_queue(self) -> list[object]:
        document = _read_json(
            self.queue_path,
            limit=MAX_QUEUE_BYTES,
            missing_ok=True,
        )
        if document is None:
            return []
        if (
            not isinstance(document, Mapping)
            or set(document) != {"schema", "entries"}
            or document.get("schema") != TEXT_QUEUE_SCHEMA
            or not isinstance(document.get("entries"), list)
            or len(document["entries"]) > MAX_QUEUE_ENTRIES
        ):
            raise VoiceEngineError("invalid_text_queue")
        return list(document["entries"])

    def _read_state(self) -> dict[str, Any]:
        return _validated_state(
            _read_json(self.state_path, limit=MAX_STATE_BYTES)
        )

    def is_ending(self) -> bool:
        """Whether the END coda has latched and no new voice may start."""
        return _voice_control_flags(self._read_state())["ending"]

    def _read_summary(self) -> object:
        return _read_json(
            self.summary_path,
            limit=MAX_SUMMARY_BYTES,
            missing_ok=True,
        )

    @staticmethod
    def _marker(entry: object) -> str:
        if isinstance(entry, Mapping):
            entry_id = entry.get("id")
            if type(entry_id) is str and _TEXT_ID.fullmatch(entry_id):
                return entry_id
        try:
            payload = json.dumps(
                entry,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            ).encode("utf-8")
        except (TypeError, ValueError, UnicodeEncodeError):
            payload = repr(type(entry)).encode("utf-8")
        return "invalid:" + hashlib.sha256(payload).hexdigest()

    def _remember(self, marker: str) -> None:
        if marker in self._seen:
            return
        self._seen.add(marker)
        self._seen_ids.append(marker)
        while len(self._seen_ids) > MAX_SEEN_IDS:
            expired = self._seen_ids.pop(0)
            self._seen.discard(expired)

    def _reject(self, marker: str, code: str) -> None:
        self.ledger.append(
            "rejected",
            {
                "t": self._unix_now(),
                "phase": "voice_engine",
                "id": marker[:80],
                "code": code[:80],
            },
        )
        self._remember(marker)
        self._persist()

    def _next_entry(
        self, entries: list[object], *, index: float, now: float
    ) -> tuple[str, dict[str, object]] | None:
        for raw in entries:
            marker = self._marker(raw)
            if marker in self._seen:
                continue
            try:
                validation_index = (
                    index
                    if isinstance(raw, Mapping) and "voice" in raw
                    else None
                )
                valid = validate_text_entry(
                    raw, self.corpus, index=validation_index
                )
            except BlakeVoiceError as exc:
                self._reject(marker, exc.code)
                continue
            requested_voice = valid.get("voice")
            if requested_voice is not None and requested_voice not in self.available_voices:
                self._reject(marker, "voice_not_installed")
                continue
            if marker not in self._noticed_text_ids:
                self._noticed_text_ids.add(marker)
                self.last_text_at = now
            return marker, valid
        return None

    def _fallback_entry(
        self,
        *,
        lot_value: float,
        sequence: int,
    ) -> dict[str, object]:
        passages = self.corpus["passages"]
        chosen_passage = passages[min(len(passages) - 1, int(lot_value * len(passages)))]
        line_seed = (lot_value * 1.618033988749895) % 1.0
        line = min(len(chosen_passage["lines"]) - 1, int(line_seed * len(chosen_passage["lines"])))
        return {
            "id": f"fallback:{sequence}",
            "level": "auto",
            "passage": chosen_passage["id"],
            "line": line,
            "mode": "cast",
        }

    def _select_voice(self, entry: Mapping[str, object], lot_value: float) -> str:
        requested = entry.get("voice")
        if requested is not None:
            if type(requested) is not str or requested not in self.available_voices:
                raise VoiceEngineError("voice_not_installed")
            return requested
        if self.preferred_voice is not None:
            return self.preferred_voice
        return self.available_voices[
            min(len(self.available_voices) - 1, int(lot_value * len(self.available_voices)))
        ]

    def _bounded_realisation(
        self,
        entry: Mapping[str, object],
        *,
        state: Mapping[str, Any],
        lot: object,
        force_whole_line: bool,
    ) -> object:
        """Realise one entry, keeping the speech score inside the render bound.

        Phoneme and breath levels join one atom per source word, so a long
        corpus line can exceed the renderer's text bound. Fall back to a
        deterministic shorter subset of the same realised words rather than
        failing the utterance.
        """

        def realise(candidate: Mapping[str, object]) -> object:
            return realise_entry(
                candidate,
                corpus=self.corpus,
                index=state["index"],
                lot=lot,
                state=state,
                erasure_cycle=self.erasure_cycle,
                force_whole_line=force_whole_line,
                spelled_probability=self.spelled_texture_probability,
            )

        realised = realise(entry)
        if len(realised.text.encode("utf-8")) <= MAX_RENDER_TEXT_BYTES:
            return realised
        words = list(getattr(realised, "source_tokens", ()) or ())
        for attempt in range(MAX_BOUNDED_REALISATION_ATTEMPTS):
            count = len(words) >> (attempt + 1)
            if count < 1:
                break
            candidate = {
                key: value
                for key, value in entry.items()
                if key not in {"tokens", "line"}
            }
            candidate["tokens"] = words[:count]
            try:
                shortened = realise(candidate)
            except BlakeVoiceError:
                continue
            if len(shortened.text.encode("utf-8")) <= MAX_RENDER_TEXT_BYTES:
                return shortened
        raise VoiceEngineError("render_text_too_long")

    def _render_entry(
        self,
        marker: str,
        entry: Mapping[str, object],
        *,
        state: Mapping[str, Any],
        summary: object,
        fallback: bool,
        force_whole_line: bool = False,
        speak_seq: int | None = None,
    ) -> RenderedUtterance:
        if self.sequence >= (1 << 31) - 1:
            raise VoiceEngineError("utterance_sequence_overflow")
        tick = self.sequence + 1
        snapshot, frame = _feature_data(summary)
        lot = cast_lot(self.seed, tick, frame)
        unix_now = self._unix_now()
        lot_recorded = self.ledger.record_lot(lot, frame, unix_now)
        erasure_before = self.erasure_cycle.to_json()
        try:
            voice = self._select_voice(entry, lot.value)
            realised = self._bounded_realisation(
                entry,
                state=state,
                lot=lot,
                force_whole_line=(
                    force_whole_line or voice in NATURAL_VOICES
                ),
            )
            filename = f"{uuid.uuid4().hex}.aiff"
            relative_path = self.render_directory / filename
            renderer = self.renderer
            method = getattr(renderer, "render", None)
            if self.shutdown_requested():
                raise VoiceEngineError("render_interrupted")
            if callable(method):
                result = method(realised.text, voice, relative_path)
            elif callable(renderer):
                result = renderer(realised.text, voice, relative_path)
            else:
                raise VoiceEngineError("invalid_renderer")
            if result is not None and Path(result) != relative_path:
                raise VoiceEngineError("renderer_output_path_mismatch")
            absolute_path = REPO_ROOT / relative_path
            if absolute_path.is_symlink() or not absolute_path.is_file():
                raise VoiceEngineError("render_output_invalid")
            size = absolute_path.stat().st_size
            if not 0 < size <= MAX_RENDER_BYTES:
                raise VoiceEngineError("render_output_invalid")
            utterance = RenderedUtterance(
                id=marker,
                path=relative_path,
                passage=realised.passage_id,
                line=realised.line,
                level=realised.level,
                mode=realised.mode,
                voice=voice,
                pbas=realised.pbas,
                rate=realised.rate,
                volume=realised.volume,
            )
            self.ready.append(utterance)
            self.sequence = tick
            self._remember(marker)
            try:
                self._persist()
            except VoiceEngineError:
                self.ready.pop()
                self.sequence = tick - 1
                self._seen.discard(marker)
                if self._seen_ids and self._seen_ids[-1] == marker:
                    self._seen_ids.pop()
                try:
                    absolute_path.unlink()
                except OSError:
                    pass
                self.erasure_cycle.restore(erasure_before, self.corpus)
                raise

            self.ledger.append(
                "action",
                {
                    "t": unix_now,
                    "action": "blake_voice_render",
                    "id": marker,
                    "passage": realised.passage_id,
                    "line": realised.line,
                    "level": realised.level,
                    "mode": realised.mode,
                    "voice": voice,
                    "pbas": realised.pbas,
                    "rate": realised.rate,
                    "volume": realised.volume,
                    "texture": realised.texture,
                    "source_tokens": list(realised.source_tokens),
                    "token_sources": [
                        {"token": token, "source_word": source_word}
                        for token, source_word in realised.token_sources
                    ],
                    "index": float(state["index"]),
                    "feature_snapshot": snapshot,
                    "lot": lot.value,
                    "lot_recorded": lot_recorded,
                    "fallback": fallback,
                    "render": relative_path.as_posix(),
                    "size_bytes": size,
                    **(
                        {"trigger": "speak_cue", "seq": speak_seq}
                        if speak_seq is not None else {}
                    ),
                },
            )
            if (
                utterance.level in {"cut_up", "scatter", "syllable"}
                or lot.value < CUTUP_LOT_PROBABILITY
            ):
                self._retain_cutup(utterance)
            self._cleanup_retention()
            return utterance
        except Exception:
            self.erasure_cycle.restore(erasure_before, self.corpus)
            raise

    def fill_ahead(self, *, max_new_renders: int | None = None) -> list[RenderedUtterance]:
        """Fill available render slots, never exceeding two files ahead."""
        if max_new_renders is not None and (
            type(max_new_renders) is not int or max_new_renders < 0
        ):
            raise VoiceEngineError("invalid_render_limit")
        produced: list[RenderedUtterance] = []
        while (
            len(self.ready) < MAX_RENDER_AHEAD
            and (max_new_renders is None or len(produced) < max_new_renders)
        ):
            state = self._read_state()
            if _voice_control_flags(state)["ending"]:
                break
            index = float(state["index"])
            summary = self._read_summary()
            _snapshot, frame = _feature_data(summary)
            entries = self._read_queue()
            now = self._now()
            candidate = self._next_entry(entries, index=index, now=now)
            fallback = False
            if candidate is None:
                if now - self.last_text_at < FALLBACK_AFTER_SECONDS:
                    break
                tick = self.sequence + 1
                fallback_lot = cast_lot(self.seed, tick, frame)
                entry = self._fallback_entry(
                    lot_value=fallback_lot.value,
                    sequence=tick,
                )
                marker = self._marker(entry)
                fallback = True
            else:
                marker, entry = candidate
            try:
                utterance = self._render_entry(
                    marker,
                    entry,
                    state=state,
                    summary=summary,
                    fallback=fallback,
                )
            except BlakeVoiceError as exc:
                self._reject(marker, exc.code)
                continue
            except VoiceEngineError as exc:
                code = getattr(exc, "code", "voice_engine_failed")
                if code in {"render_interrupted", "invalid_runtime_path"}:
                    raise
                self._reject(marker, code)
                continue
            produced.append(utterance)
        return produced

    def handle_speak_cue(self) -> RenderedUtterance | None:
        """Render a fresh performer SPEAK request ahead of queued material."""
        state = self._read_state()
        raw_seq = state.get("speak_seq", 0)
        if type(raw_seq) is not int or raw_seq < 0:
            raise VoiceEngineError("invalid_speak_sequence")
        if self.handled_speak_seq is None:
            self.handled_speak_seq = raw_seq
            self._persist()
            return None
        if raw_seq < self.handled_speak_seq:
            # Meso restarted and restarted its own press counter. Adopt the
            # lower sequence instead of swallowing every later SPEAK press.
            self.handled_speak_seq = 0
            self._persist()
        if raw_seq <= self.handled_speak_seq:
            return None
        self.handled_speak_seq = raw_seq
        self._persist()
        flags = _voice_control_flags(state)
        if flags["ending"] or flags["frozen"] or flags["silenced"]:
            reason = (
                "ending"
                if flags["ending"]
                else "frozen_or_silenced"
            )
            self.ledger.append("action", {
                "t": self._unix_now(), "trigger": "speak_cue", "seq": raw_seq,
                "action": "suppressed", "reason": reason,
            })
            return None
        passages = self.corpus["passages"]
        passage_id = None
        for raw in reversed(self._read_queue()):
            try:
                validation_index = (
                    state["index"]
                    if isinstance(raw, Mapping) and "voice" in raw
                    else None
                )
                passage_id = validate_text_entry(
                    raw, self.corpus, index=validation_index
                )["passage"]
                break
            except BlakeVoiceError:
                continue
        if passage_id is None:
            passage_lot = cast_lot(self.seed, self.sequence + 1, None)
            passage_id = passages[
                min(len(passages) - 1, int(passage_lot.value * len(passages)))
            ]["id"]
        selected_passage = next(item for item in passages if item["id"] == passage_id)
        line_lot = cast_lot(self.seed, self.sequence + raw_seq + 1, None)
        line = min(
            len(selected_passage["lines"]) - 1,
            int(line_lot.value * len(selected_passage["lines"])),
        )
        entry = {
            "id": f"speak:{raw_seq}", "level": "whole_line",
            "passage": passage_id, "line": line, "mode": "cast",
        }
        try:
            utterance = self._render_entry(
                self._marker(entry), entry, state=state, summary=self._read_summary(),
                fallback=False, force_whole_line=True, speak_seq=raw_seq,
            )
        except (BlakeVoiceError, VoiceEngineError) as exc:
            code = getattr(exc, "code", "voice_engine_failed")
            if code in {"render_interrupted", "invalid_runtime_path"}:
                raise
            self._reject(self._marker(entry), code)
            return None
        self.ready.insert(0, self.ready.pop())
        self._persist()
        return utterance

    def next_render_for_playback(self) -> RenderedUtterance | None:
        """Claim the oldest ready file for the supervised stream player.

        Only one item can be claimed at a time. The caller releases it with
        ``finish_playback`` after playback completes or is interrupted.
        """
        if self.is_ending():
            return None
        if self.claimed is not None:
            return None
        if not self.ready:
            return None
        utterance = self.ready.pop(0)
        self.claimed = utterance
        try:
            self._persist()
        except VoiceEngineError:
            self.claimed = None
            self.ready.insert(0, utterance)
            raise
        return utterance

    def finish_playback(self, utterance_id: str) -> bool:
        """Release a claimed item after downstream playback has finished."""
        if self.claimed is None or self.claimed.id != utterance_id:
            return False
        finished = self.claimed
        self.claimed = None
        try:
            self._persist()
        except VoiceEngineError:
            self.claimed = finished
            raise
        self._cleanup_retention()
        return True

    def _cleanup_retention(self) -> None:
        directory = REPO_ROOT / self.render_directory
        try:
            files = []
            for path in directory.iterdir():
                if path.is_symlink() or not path.is_file() or not _RENDER_NAME.fullmatch(path.name):
                    continue
                files.append((path.stat().st_mtime_ns, path.name, path))
        except OSError:
            raise VoiceEngineError("render_directory_unavailable") from None
        if len(files) <= MAX_RETAINED_RENDER_FILES:
            return
        protected = {item.path.name for item in self.ready}
        if self.claimed is not None:
            protected.add(self.claimed.path.name)
        removable = sorted(
            (item for item in files if item[1] not in protected),
            key=lambda item: (item[0], item[1]),
        )
        excess = len(files) - MAX_RETAINED_RENDER_FILES
        for _mtime, _name, path in removable[:excess]:
            try:
                path.unlink()
            except OSError:
                raise VoiceEngineError("render_retention_failed") from None


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m euterpe.voice_engine")
    parser.add_argument("--queue", default=DEFAULT_QUEUE.as_posix())
    parser.add_argument("--state", default=DEFAULT_STATE.as_posix())
    parser.add_argument("--summary", default=DEFAULT_SUMMARY.as_posix())
    parser.add_argument("--ledger", default=DEFAULT_LEDGER.as_posix())
    parser.add_argument("--engine-state", default=DEFAULT_ENGINE_STATE.as_posix())
    parser.add_argument("--render-dir", default=DEFAULT_RENDER_DIR.as_posix())
    parser.add_argument("--cutup-dir", default=DEFAULT_CUTUP_DIR.as_posix())
    parser.add_argument("--voice-state", default=DEFAULT_VOICE_STATE.as_posix())
    parser.add_argument("--config", default=DEFAULT_CONFIG.as_posix())
    parser.add_argument("--device", default=BLACKHOLE_DEVICE)
    parser.add_argument("--voice")
    parser.add_argument(
        "--spelled-texture-probability",
        type=float,
        default=SPELLED_TEXTURE_PROBABILITY,
        help="lot probability for spelled phoneme/breath texture (default: 0.15)",
    )
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--max-renders", type=int)
    parser.add_argument("--poll-seconds", type=float, default=0.25)
    return parser


def _install_shutdown_handlers(signal_state: list[int | None]) -> dict[int, Any]:
    previous: dict[int, Any] = {}

    def request_shutdown(signum: int, _frame: Any) -> None:
        signal_state[0] = signum

    for name in ("SIGTERM", "SIGINT", "SIGHUP"):
        signum = getattr(signal, name, None)
        if signum is None:
            continue
        try:
            previous[signum] = signal.signal(signum, request_shutdown)
        except (OSError, ValueError):
            continue
    return previous


def _restore_signal_handlers(previous: Mapping[int, Any]) -> None:
    for signum, handler in previous.items():
        try:
            signal.signal(signum, handler)
        except (OSError, ValueError):
            pass


def _signal_reason(signum: int) -> str:
    try:
        name = signal.Signals(signum).name.casefold()
    except (ValueError, TypeError):
        name = str(signum)
    return f"signal_{name}"


def _log_unexpected_exception(
    exc: Exception,
    *,
    phase: str,
    ledger: ChanceLedger | str | os.PathLike[str],
    consecutive: int | None = None,
) -> None:
    details: dict[str, object] = {
        "event": "error",
        "phase": phase,
        "exception_type": type(exc).__name__,
        "message": str(exc)[:240],
        "traceback": traceback.format_exc(),
    }
    if consecutive is not None:
        details["consecutive"] = consecutive
    _emit_stderr_json(details)
    _append_status(
        ledger,
        event=f"{phase}-error",
        reason=type(exc).__name__,
        details={
            "message": str(exc)[:240],
            **({"consecutive": consecutive} if consecutive is not None else {}),
        },
    )


def main(
    argv: list[str] | None = None,
    *,
    renderer: Any | None = None,
    available_voices: tuple[str, ...] | list[str] | None = None,
    clock: Callable[[], float] = time.monotonic,
    unix_clock: Callable[[], float] = time.time,
    sleep_fn: Callable[[float], None] = time.sleep,
    stream_player: SoxStreamPlayer | None = None,
    max_iterations: int | None = None,
    stop_file_path: str | os.PathLike[str] = DEFAULT_STOP_FILE_PATH,
) -> int:
    signal_state: list[int | None] = [None]
    previous_handlers = _install_shutdown_handlers(signal_state)
    args: argparse.Namespace | None = None
    engine: VoiceEngine | None = None
    ledger_target: ChanceLedger | str | os.PathLike[str] = DEFAULT_LEDGER
    exit_reason = "normal"
    exit_code = 0
    stop_file_seen = [False]
    control_error_logged = [False]

    def poll_stop_file() -> bool:
        try:
            requested = stop_requested(
                "voice_engine",
                stop_file_path=stop_file_path,
            )
            if requested:
                stop_file_seen[0] = True
            return requested
        except RunControlError as exc:
            if not control_error_logged[0]:
                print(f"voice engine stop control rejected: {exc}", file=sys.stderr)
                control_error_logged[0] = True
            return False

    def shutdown_requested() -> bool:
        return signal_state[0] is not None or poll_stop_file()

    try:
        try:
            args = _build_parser().parse_args(argv)
        except SystemExit as exc:
            exit_code = exc.code if type(exc.code) is int else 2
            exit_reason = "help" if exit_code == 0 else "argument_error"
        else:
            ledger_target = args.ledger
            try:
                clear_stop_file(
                    "voice_engine",
                    stop_file_path=stop_file_path,
                )
            except RunControlError as exc:
                print(f"voice engine stop control rejected: {exc}", file=sys.stderr)
                control_error_logged[0] = True
            if args.max_renders is not None and args.max_renders < 0:
                exit_code = 2
                exit_reason = "invalid_render_limit"
            elif (
                not math.isfinite(args.poll_seconds)
                or not 0.0 < args.poll_seconds <= 10.0
            ):
                exit_code = 2
                exit_reason = "invalid_poll_interval"
            else:
                try:
                    if args.device != BLACKHOLE_DEVICE:
                        raise VoiceEngineError("device_not_allowed")
                    player = stream_player or SoxStreamPlayer(
                        render_directory=args.render_dir,
                        state_path=args.state,
                        device=args.device,
                        shutdown_requested=shutdown_requested,
                    )
                    engine = VoiceEngine(
                        renderer=renderer,
                        queue_path=args.queue,
                        state_path=args.state,
                        summary_path=args.summary,
                        ledger_path=args.ledger,
                        engine_state_path=args.engine_state,
                        render_directory=args.render_dir,
                        cutup_directory=args.cutup_dir,
                        voice_state_path=args.voice_state,
                        config_path=args.config,
                        available_voices=available_voices,
                        preferred_voice=args.voice,
                        spelled_texture_probability=args.spelled_texture_probability,
                        clock=clock,
                        unix_clock=unix_clock,
                        shutdown_requested=shutdown_requested,
                    )
                    ledger_target = engine.ledger
                    engine.publish_status(
                        "ready" if player.available else "stream-unavailable"
                    )
                except (BlakeVoiceError, VoiceEngineError, OSError, ValueError) as exc:
                    exit_code = 2
                    exit_reason = getattr(exc, "code", "voice_engine_failed")
                    _append_status(
                        ledger_target,
                        event="startup-error",
                        reason=exit_reason,
                    )
                except Exception as exc:
                    exit_code = 2
                    exit_reason = "startup_error"
                    _log_unexpected_exception(
                        exc,
                        phase="startup",
                        ledger=ledger_target,
                    )
                else:
                    total = 0
                    iterations = 0
                    consecutive_errors = 0
                    while True:
                        if signal_state[0] is not None:
                            exit_reason = _signal_reason(signal_state[0])
                            break
                        if poll_stop_file():
                            exit_reason = "stop-file"
                            break
                        remaining = (
                            None
                            if args.max_renders is None
                            else max(0, args.max_renders - total)
                        )
                        if remaining == 0:
                            exit_reason = "max_renders"
                            break
                        try:
                            if engine.is_ending():
                                if args.once:
                                    exit_reason = "once"
                                    break
                                iterations += 1
                                if (
                                    max_iterations is not None
                                    and iterations >= max_iterations
                                ):
                                    exit_reason = "max_iterations"
                                    break
                                sleep_fn(min(args.poll_seconds, 1.0))
                                continue
                            engine.handle_speak_cue()
                            if poll_stop_file():
                                exit_reason = "stop-file"
                                break
                            rendered = engine.fill_ahead(max_new_renders=remaining)
                            if poll_stop_file():
                                exit_reason = "stop-file"
                                break
                            total += len(rendered)
                            stdout_closed = False
                            for item in rendered:
                                size = (REPO_ROOT / item.path).stat().st_size
                                if not _write_stdout_json(
                                    {
                                        "id": item.id,
                                        "path": item.path.as_posix(),
                                        "size_bytes": size,
                                    }
                                ):
                                    exit_reason = "stdout_closed"
                                    stdout_closed = True
                                    break
                            if stdout_closed:
                                break
                            if player.available:
                                utterance = engine.next_render_for_playback()
                                if utterance is not None:
                                    engine.publish_status("stream-playing")
                                    playback_status = player.play(utterance.path)
                                    engine.finish_playback(utterance.id)
                                    engine.publish_status(
                                        "ready"
                                        if playback_status == "played"
                                        else playback_status
                                    )
                                    if playback_status == "played":
                                        player.wait_gap(utterance.level)
                            if stop_file_seen[0]:
                                exit_reason = "stop-file"
                                break
                            iterations += 1
                            if signal_state[0] is not None:
                                exit_reason = _signal_reason(signal_state[0])
                                break
                            if args.once:
                                exit_reason = "once"
                                break
                            if (
                                max_iterations is not None
                                and iterations >= max_iterations
                            ):
                                exit_reason = "max_iterations"
                                break
                            sleep_fn(min(args.poll_seconds, 1.0))
                            consecutive_errors = 0
                        except (BlakeVoiceError, VoiceEngineError) as exc:
                            if stop_file_seen[0]:
                                exit_reason = "stop-file"
                            elif signal_state[0] is not None:
                                exit_reason = _signal_reason(signal_state[0])
                            else:
                                exit_code = 2
                                exit_reason = getattr(
                                    exc, "code", "voice_engine_failed"
                                )
                                _append_status(
                                    engine.ledger,
                                    event="runtime-error",
                                    reason=exit_reason,
                                )
                            break
                        except BrokenPipeError:
                            _mute_broken_stdout()
                            exit_reason = "stdout_closed"
                            break
                        except Exception as exc:
                            consecutive_errors += 1
                            iterations += 1
                            _log_unexpected_exception(
                                exc,
                                phase="loop",
                                ledger=engine.ledger,
                                consecutive=consecutive_errors,
                            )
                            if consecutive_errors >= MAX_CONSECUTIVE_LOOP_ERRORS:
                                exit_code = 2
                                exit_reason = "repeated_loop_errors"
                                break
                            try:
                                sleep_fn(EXCEPTION_BACKOFF_SECONDS)
                            except Exception as backoff_exc:
                                consecutive_errors += 1
                                _log_unexpected_exception(
                                    backoff_exc,
                                    phase="backoff",
                                    ledger=engine.ledger,
                                    consecutive=consecutive_errors,
                                )
                                if consecutive_errors >= MAX_CONSECUTIVE_LOOP_ERRORS:
                                    exit_code = 2
                                    exit_reason = "repeated_loop_errors"
                                    break
                            if (
                                max_iterations is not None
                                and iterations >= max_iterations
                            ):
                                exit_reason = "max_iterations"
                                break
                            continue
    except Exception as exc:
        exit_code = 2
        exit_reason = "voice_engine_failed"
        _log_unexpected_exception(
            exc,
            phase="main",
            ledger=engine.ledger if engine is not None else ledger_target,
        )
    finally:
        if signal_state[0] is not None:
            exit_reason = _signal_reason(signal_state[0])
            exit_code = 0
        if stop_file_seen[0] or exit_reason == "stop-file":
            exit_reason = "stop-file"
            try:
                remove_stop_file(
                    "voice_engine",
                    stop_file_path=stop_file_path,
                )
            except RunControlError as exc:
                print(f"voice engine stop control cleanup failed: {exc}", file=sys.stderr)
        _append_status(
            engine.ledger if engine is not None else ledger_target,
            event="exit",
            reason=exit_reason,
        )
        _emit_stderr_json({"event": "exit", "reason": exit_reason})
        _restore_signal_handlers(previous_handlers)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
