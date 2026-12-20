"""Validate the bounded, locally rendered phoneme-choir inventory."""

from __future__ import annotations

from datetime import date
import json
import math
from pathlib import Path
import re
import stat
import wave


PHONEMES = ("ah", "ee", "oo")
MANIFEST_NAME = "choir.json"
MANIFEST_SCHEMA = "euterpe.phoneme-choir/1"
MAX_ASSET_BYTES = 4 * 1024 * 1024
MAX_MANIFEST_BYTES = 64 * 1024
MIN_DURATION_SECONDS = 3.0
MAX_DURATION_SECONDS = 10.0
SAMPLE_RATE = 48_000
SAMPLE_WIDTH_BYTES = 3
SAMPLE_CHANNELS = 1
REFERENCE_TOLERANCE_SEMITONES = 2.0
_MAX_24 = (1 << 23) - 1
_MACOS_VERSION = re.compile(r"\d+\.\d+(?:\.\d+)?\Z")


def _reject_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate manifest key")
        result[key] = value
    return result


def _reject_json_constant(_value):
    raise ValueError("non-finite manifest value")


def _finite_number(value):
    if isinstance(value, bool) or type(value) not in (int, float):
        return None
    try:
        result = float(value)
    except (OverflowError, TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _midi_hz(pitch: int) -> float:
    return 440.0 * 2.0 ** ((pitch - 69) / 12.0)


def _peak_dbfs(raw_pcm: bytes) -> float | None:
    if not raw_pcm or len(raw_pcm) % SAMPLE_WIDTH_BYTES:
        return None
    peak = 0
    for offset in range(0, len(raw_pcm), SAMPLE_WIDTH_BYTES):
        value = int.from_bytes(
            raw_pcm[offset : offset + SAMPLE_WIDTH_BYTES], "little"
        )
        if value & (1 << 23):
            value -= 1 << 24
        peak = max(peak, abs(value))
    if peak == 0:
        return None
    return 20.0 * math.log10(peak / _MAX_24)


def _valid_manifest(manifest) -> bool:
    if not isinstance(manifest, dict) or set(manifest) != {
        "schema",
        "renderer",
        "converter",
        "render_date",
        "macos_version",
        "reference_midi_pitch",
        "sample_rate_hz",
        "bit_depth",
        "channels",
        "samples",
    }:
        return False
    if (
        manifest.get("schema") != MANIFEST_SCHEMA
        or manifest.get("renderer") != "/usr/bin/say (text mode)"
        or manifest.get("converter") != "/usr/bin/afconvert"
        or type(manifest.get("sample_rate_hz")) is not int
        or manifest["sample_rate_hz"] != SAMPLE_RATE
        or type(manifest.get("bit_depth")) is not int
        or manifest["bit_depth"] != SAMPLE_WIDTH_BYTES * 8
        or type(manifest.get("channels")) is not int
        or manifest["channels"] != SAMPLE_CHANNELS
        or type(manifest.get("reference_midi_pitch")) is not int
        or not 0 <= manifest["reference_midi_pitch"] <= 127
        or type(manifest.get("render_date")) is not str
        or type(manifest.get("macos_version")) is not str
        or not _MACOS_VERSION.fullmatch(manifest["macos_version"])
    ):
        return False
    try:
        date.fromisoformat(manifest["render_date"])
    except ValueError:
        return False
    samples = manifest.get("samples")
    if not isinstance(samples, list) or len(samples) != len(PHONEMES):
        return False
    return tuple(
        sample.get("vowel") if isinstance(sample, dict) else None
        for sample in samples
    ) == PHONEMES


def _valid_sample_manifest(sample, *, vowel: str, reference_midi_pitch: int) -> bool:
    if not isinstance(sample, dict) or set(sample) != {
        "vowel",
        "file",
        "voices",
        "reference_midi_pitch",
        "duration_seconds",
        "peak_dbfs",
        "file_size_bytes",
    }:
        return False
    if (
        sample.get("vowel") != vowel
        or sample.get("file") != f"{vowel}.wav"
        or type(sample.get("reference_midi_pitch")) is not int
        or sample["reference_midi_pitch"] != reference_midi_pitch
        or type(sample.get("file_size_bytes")) is not int
        or sample["file_size_bytes"] <= 0
    ):
        return False
    duration = _finite_number(sample.get("duration_seconds"))
    peak_dbfs = _finite_number(sample.get("peak_dbfs"))
    if (
        duration is None
        or not MIN_DURATION_SECONDS <= duration <= MAX_DURATION_SECONDS
        or peak_dbfs is None
        or not -6.5 <= peak_dbfs <= -5.5
    ):
        return False
    voices = sample.get("voices")
    if not isinstance(voices, list) or not 3 <= len(voices) <= 4:
        return False
    reference_hz = _midi_hz(reference_midi_pitch)
    voice_names = set()
    for voice in voices:
        if not isinstance(voice, dict) or set(voice) != {
            "voice",
            "pbas",
            "measured_f0_hz",
        }:
            return False
        measured_f0 = _finite_number(voice.get("measured_f0_hz"))
        if (
            type(voice.get("voice")) is not str
            or not voice["voice"].strip()
            or voice["voice"].casefold() == "karen"
            or type(voice.get("pbas")) is not int
            or not 1 <= voice["pbas"] <= 127
            or measured_f0 is None
            or not 50.0 <= measured_f0 <= 1_000.0
            or abs(12.0 * math.log2(measured_f0 / reference_hz))
            > REFERENCE_TOLERANCE_SEMITONES
        ):
            return False
        folded_name = voice["voice"].casefold()
        if folded_name in voice_names:
            return False
        voice_names.add(folded_name)
    return True


def inspect_choir_assets(directory):
    """Return ``(paths, manifest)`` only when all exact files and metadata agree."""
    try:
        supplied_root = Path(directory)
        if supplied_root.is_symlink():
            return None
        root = supplied_root.resolve(strict=True)
        if not root.is_dir():
            return None

        manifest_path = root / MANIFEST_NAME
        manifest_info = manifest_path.lstat()
        if (
            not stat.S_ISREG(manifest_info.st_mode)
            or manifest_info.st_size <= 0
            or manifest_info.st_size > MAX_MANIFEST_BYTES
        ):
            return None
        manifest_bytes = manifest_path.read_bytes()
        if len(manifest_bytes) != manifest_info.st_size:
            return None
        manifest = json.loads(
            manifest_bytes.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_json_constant,
        )
        if not _valid_manifest(manifest):
            return None

        expected_wavs = {f"{vowel}.wav" for vowel in PHONEMES}
        if any(
            path.suffix.casefold() == ".wav" and path.name not in expected_wavs
            for path in root.iterdir()
        ):
            return None
        samples = {sample["vowel"]: sample for sample in manifest["samples"]}
        reference_midi_pitch = manifest["reference_midi_pitch"]
        assets = []
        for vowel in PHONEMES:
            path = root / f"{vowel}.wav"
            info = path.lstat()
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_size <= 0
                or info.st_size > MAX_ASSET_BYTES
            ):
                return None
            sample_manifest = samples[vowel]
            if not _valid_sample_manifest(
                sample_manifest,
                vowel=vowel,
                reference_midi_pitch=reference_midi_pitch,
            ):
                return None
            with wave.open(str(path), "rb") as audio:
                channels = audio.getnchannels()
                width = audio.getsampwidth()
                rate = audio.getframerate()
                frames = audio.getnframes()
                duration = frames / rate if rate > 0 else 0.0
                if (
                    audio.getcomptype() != "NONE"
                    or channels != SAMPLE_CHANNELS
                    or width != SAMPLE_WIDTH_BYTES
                    or rate != SAMPLE_RATE
                    or frames <= 0
                    or not MIN_DURATION_SECONDS <= duration <= MAX_DURATION_SECONDS
                ):
                    return None
                payload_size = frames * channels * width
                raw_pcm = audio.readframes(frames)
                if len(raw_pcm) != payload_size or payload_size + 44 > MAX_ASSET_BYTES:
                    return None
            recorded_duration = float(sample_manifest["duration_seconds"])
            recorded_peak = float(sample_manifest["peak_dbfs"])
            actual_peak = _peak_dbfs(raw_pcm)
            if (
                info.st_size != sample_manifest["file_size_bytes"]
                or not math.isclose(
                    duration, recorded_duration, rel_tol=0.0, abs_tol=0.0001
                )
                or actual_peak is None
                or not math.isclose(
                    actual_peak, recorded_peak, rel_tol=0.0, abs_tol=0.02
                )
                or not -6.5 <= actual_peak <= -5.5
            ):
                return None
            assets.append(path)
        return tuple(assets), manifest
    except (
        OSError,
        UnicodeDecodeError,
        TypeError,
        ValueError,
        EOFError,
        ZeroDivisionError,
        wave.Error,
    ):
        return None


def resolve_choir_assets(directory):
    """Return exact local choir paths, or an empty tuple if any are unusable."""
    inventory = inspect_choir_assets(directory)
    return inventory[0] if inventory is not None else ()
