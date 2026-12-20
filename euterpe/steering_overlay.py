"""Conductor-owned, deterministic overlay for rehearsal vocaliser presets.

The overlay can adjust only ``pbas_lo``/``pbas_hi``, ``rate_lo``/``rate_hi``,
and ``gap_ms``. Rehearsal bounds are narrower than vocalise.py's clamps:
pbas 20–90 (with at least a six-point span), rate 60–400, and gap 200–3000
ms. The conductor's eight preset voices are validated but voice switching is
intentionally omitted.

Mapping is deterministic: a confident pitch class moves the existing pbas
range, preserving its span, to the nearest in-bounds integer center with that
pitch class. A confident tempo centers the existing rate span near
``tempo * 2`` and sets the gap near one beat (``60000 / tempo``), clamped to
the rehearsal bounds. Confident density shortens that gap by up to 40%;
confident low loudness lengthens it by up to 25%. Weak or invalid evidence
leaves the preset unchanged.
"""

from __future__ import annotations

import argparse
from collections.abc import Mapping
from dataclasses import dataclass
import math
import os
from pathlib import Path
import re
import sys
import time
from typing import Any

from euterpe.analysis_service import (
    DEFAULT_SUMMARY_PATH,
    _is_valid_summary,
    read_summary,
)
from euterpe.tempo_source import verified_tempo_from_summary


MAX_PRESET_BYTES = 8 * 1024
CONDUCTOR_VOICES = (
    "Fred",
    "Zarvox",
    "Albert",
    "Whisper",
    "Ralph",
    "Trinoids",
    "Kathy",
    "Junior",
    "Fiona",
    "Stephanie",
    "Zoe",
)
STEERING_KEYS = (
    "pbas_lo",
    "pbas_hi",
    "rate_lo",
    "rate_hi",
    "gap_ms",
    "voice",
)
_REQUIRED_STEERING_KEYS = frozenset(STEERING_KEYS)
_LINE_KEY = re.compile(r"[A-Za-z][A-Za-z0-9_]*\Z")
_NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?\Z")
_REPO_ROOT = Path(__file__).resolve().parents[1]
_TMP_ROOT = _REPO_ROOT / "tmp"


class SteeringOverlayError(ValueError):
    """Stable, content-free preset or configuration error."""


@dataclass(frozen=True)
class SteeringConfig:
    """Rehearsal bounds and the caller's explicit freshness time."""

    now_unix: float
    min_confidence: float = 0.70
    pbas_min: float = 20.0
    pbas_max: float = 90.0
    rate_min: float = 60.0
    rate_max: float = 400.0
    gap_min: float = 200.0
    gap_max: float = 3000.0
    allowed_voices: frozenset[str] = frozenset(CONDUCTOR_VOICES)


def _finite_number(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SteeringOverlayError("invalid_number")
    try:
        result = float(value)
    except (OverflowError, TypeError, ValueError):
        raise SteeringOverlayError("invalid_number") from None
    if not math.isfinite(result):
        raise SteeringOverlayError("invalid_number")
    return result


def _parse_number(value: str) -> float:
    if not _NUMBER.fullmatch(value):
        raise SteeringOverlayError("invalid_preset_number")
    try:
        result = float(value)
    except (OverflowError, ValueError):
        raise SteeringOverlayError("invalid_preset_number") from None
    if not math.isfinite(result):
        raise SteeringOverlayError("invalid_preset_number")
    return result


def _valid_config(config: object) -> bool:
    if not isinstance(config, SteeringConfig):
        return False
    try:
        _finite_number(config.now_unix)
        confidence = _finite_number(config.min_confidence)
        pbas_min = _finite_number(config.pbas_min)
        pbas_max = _finite_number(config.pbas_max)
        rate_min = _finite_number(config.rate_min)
        rate_max = _finite_number(config.rate_max)
        gap_min = _finite_number(config.gap_min)
        gap_max = _finite_number(config.gap_max)
    except SteeringOverlayError:
        return False
    return (
        0.0 <= confidence <= 1.0
        and 20.0 <= pbas_min < pbas_max <= 90.0
        and 60.0 <= rate_min < rate_max <= 400.0
        and 200.0 <= gap_min < gap_max <= 3000.0
        and isinstance(config.allowed_voices, frozenset)
        and bool(config.allowed_voices)
        and config.allowed_voices.issubset(CONDUCTOR_VOICES)
    )


def _parse_preset(
    preset_lines: str | Mapping[str, object],
    *,
    allowed_voices: frozenset[str] = frozenset(CONDUCTOR_VOICES),
) -> dict[str, str]:
    if isinstance(preset_lines, str):
        try:
            encoded = preset_lines.encode("utf-8")
        except UnicodeEncodeError:
            raise SteeringOverlayError("invalid_preset_encoding") from None
        if len(encoded) > MAX_PRESET_BYTES:
            raise SteeringOverlayError("preset_too_large")
        if "\x00" in preset_lines:
            raise SteeringOverlayError("malformed_preset")
        lines = preset_lines.splitlines()
        items: list[tuple[object, object]] = []
        for line in lines:
            key, separator, value = line.partition("=")
            if not separator:
                raise SteeringOverlayError("malformed_preset")
            items.append((key, value))
    elif isinstance(preset_lines, Mapping):
        items = list(preset_lines.items())
        encoded_size = 0
        for key, value in items:
            if isinstance(key, str) and isinstance(value, str):
                encoded_size += len(f"{key}={value}\n".encode("utf-8"))
        if encoded_size > MAX_PRESET_BYTES:
            raise SteeringOverlayError("preset_too_large")
    else:
        raise SteeringOverlayError("malformed_preset")

    if not items or len(items) > 128:
        raise SteeringOverlayError("malformed_preset")
    preset: dict[str, str] = {}
    for key, value in items:
        if (
            not isinstance(key, str)
            or not _LINE_KEY.fullmatch(key)
            or key in preset
            or not isinstance(value, str)
            or not value
            or any(char in value for char in "\x00\r\n")
        ):
            raise SteeringOverlayError("malformed_preset")
        preset[key] = value

    if not _REQUIRED_STEERING_KEYS.issubset(preset):
        raise SteeringOverlayError("missing_steering_key")
    if preset["voice"] not in allowed_voices:
        raise SteeringOverlayError("voice_not_allowlisted")

    pbas_lo = _parse_number(preset["pbas_lo"])
    pbas_hi = _parse_number(preset["pbas_hi"])
    rate_lo = _parse_number(preset["rate_lo"])
    rate_hi = _parse_number(preset["rate_hi"])
    gap_ms = _parse_number(preset["gap_ms"])
    if not (1.0 <= pbas_lo < pbas_hi <= 127.0):
        raise SteeringOverlayError("invalid_pbas_range")
    if not (50.0 <= rate_lo < rate_hi <= 500.0):
        raise SteeringOverlayError("invalid_rate_range")
    if not 0.0 <= gap_ms <= 5000.0:
        raise SteeringOverlayError("invalid_gap")
    return preset


def _usable_summary(summary: object, config: SteeringConfig) -> bool:
    try:
        if not _is_valid_summary(summary, _finite_number(config.now_unix)):
            return False
        return isinstance(summary, dict) and summary.get("fresh") is True
    except Exception:
        return False


def _confidence_passes(item: object, threshold: float) -> bool:
    return (
        isinstance(item, dict)
        and _finite_number(item.get("confidence")) >= threshold
        and item.get("value") is not None
    )


def _format_number(value: float) -> str:
    rounded = round(value, 6)
    if rounded.is_integer():
        return str(int(rounded))
    return f"{rounded:.6f}".rstrip("0").rstrip(".")


def _centered_range(
    target: float,
    span: float,
    lower: float,
    upper: float,
) -> tuple[float, float] | None:
    if span < 6.0 or span > upper - lower:
        return None
    half_span = span / 2.0
    center = min(upper - half_span, max(lower + half_span, target))
    return center - half_span, center + half_span


def _pitch_centered_range(
    preset_low: float,
    preset_high: float,
    pitch_class: int,
    lower: float,
    upper: float,
) -> tuple[float, float] | None:
    span = preset_high - preset_low
    if span < 6.0 or span > upper - lower:
        return None
    min_center = math.ceil(lower + span / 2.0)
    max_center = math.floor(upper - span / 2.0)
    candidates = [
        center
        for center in range(min_center, max_center + 1)
        if center % 12 == pitch_class
    ]
    if not candidates:
        return None
    original_center = (preset_low + preset_high) / 2.0
    center = min(candidates, key=lambda value: (abs(value - original_center), value))
    return center - span / 2.0, center + span / 2.0


def overlay(
    preset_lines: str | Mapping[str, object],
    summary: dict[str, Any] | None,
    config: SteeringConfig,
) -> dict[str, str]:
    """Return a validated preset with any fresh, confident steering overlay.

    Invalid preset input raises ``SteeringOverlayError``. Invalid, expired,
    stale, absent, or weak summary evidence returns the parsed preset unchanged.
    The caller supplies ``config.now_unix`` so this core remains deterministic.
    """
    preset = _parse_preset(preset_lines)
    if not _valid_config(config):
        return preset
    if preset["voice"] not in config.allowed_voices:
        raise SteeringOverlayError("voice_not_allowlisted")
    if not _usable_summary(summary, config):
        return preset

    assert isinstance(summary, dict)
    accepted = summary["accepted"]
    result = dict(preset)
    threshold = float(config.min_confidence)

    pitch = accepted["pitch_class"]
    if _confidence_passes(pitch, threshold):
        pitch_value = pitch["value"]
        if type(pitch_value) is int and 0 <= pitch_value <= 11:
            shifted = _pitch_centered_range(
                _parse_number(preset["pbas_lo"]),
                _parse_number(preset["pbas_hi"]),
                pitch_value,
                float(config.pbas_min),
                float(config.pbas_max),
            )
            if shifted is not None:
                result["pbas_lo"], result["pbas_hi"] = (
                    _format_number(shifted[0]),
                    _format_number(shifted[1]),
                )

    tempo = verified_tempo_from_summary(summary)
    if tempo is not None and 50.0 <= tempo <= 180.0:
        old_rate_low = _parse_number(preset["rate_lo"])
        old_rate_high = _parse_number(preset["rate_hi"])
        rate_range = _centered_range(
            tempo * 2.0,
            old_rate_high - old_rate_low,
            float(config.rate_min),
            float(config.rate_max),
        )
        if rate_range is not None:
            result["rate_lo"], result["rate_hi"] = (
                _format_number(rate_range[0]),
                _format_number(rate_range[1]),
            )

        gap = 60_000.0 / tempo
        density = accepted["density"]
        if _confidence_passes(density, threshold):
            density_value = _finite_number(density["value"])
            gap *= 1.0 - 0.40 * (density_value / 20.0)
        loudness = accepted["loudness"]
        if _confidence_passes(loudness, threshold):
            loudness_value = _finite_number(loudness["value"])
            low_loudness = (6.0 - loudness_value) / 126.0
            gap *= 1.0 + 0.25 * low_loudness
        gap = min(float(config.gap_max), max(float(config.gap_min), gap))
        result["gap_ms"] = _format_number(gap)

    return result


def _resolve_tmp_path(path: str | os.PathLike[str]) -> Path:
    try:
        supplied = Path(path)
        candidate = Path(
            os.path.abspath(
                supplied if supplied.is_absolute() else _REPO_ROOT / supplied
            )
        )
    except (OSError, TypeError, ValueError):
        raise SteeringOverlayError("invalid_path") from None
    try:
        candidate.relative_to(_TMP_ROOT)
    except ValueError:
        raise SteeringOverlayError("path_outside_tmp") from None
    if candidate.name.casefold() == "steer.txt":
        raise SteeringOverlayError("protected_steering_path")

    probe = candidate
    while probe != _REPO_ROOT:
        if probe.is_symlink():
            raise SteeringOverlayError("symlinked_path")
        if probe.parent == probe:
            raise SteeringOverlayError("path_outside_repository")
        probe = probe.parent
    try:
        candidate.resolve(strict=False).relative_to(_TMP_ROOT.resolve(strict=False))
    except (OSError, ValueError):
        raise SteeringOverlayError("path_outside_tmp") from None
    return candidate


def _read_bounded(path: Path, limit: int) -> bytes:
    with path.open("rb") as source:
        payload = source.read(limit + 1)
    if len(payload) > limit:
        raise SteeringOverlayError("input_too_large")
    return payload


def _write_output(path: Path, payload: bytes) -> None:
    if path.name != "steer.tmp2":
        raise SteeringOverlayError("output_must_be_conductor_temp")
    if len(payload) > MAX_PRESET_BYTES or not path.parent.is_dir():
        raise SteeringOverlayError("invalid_output")
    created = False
    try:
        output = path.open("xb")
        created = True
        with output:
            written = output.write(payload)
            if written != len(payload):
                raise SteeringOverlayError("output_write_failed")
            output.flush()
    except Exception:
        if created:
            try:
                path.unlink()
            except OSError:
                pass
        raise


def _serialize_preset(preset: Mapping[str, str]) -> bytes:
    try:
        return ("\n".join(f"{key}={value}" for key, value in preset.items()) + "\n").encode(
            "utf-8"
        )
    except (UnicodeEncodeError, AttributeError):
        raise SteeringOverlayError("malformed_preset") from None


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Apply fresh bounded analysis evidence to a conductor temp preset."
    )
    parser.add_argument("--preset", required=True, help="conductor preset file under tmp/")
    parser.add_argument(
        "--summary",
        default=str(DEFAULT_SUMMARY_PATH),
        help="validated local feature summary under tmp/live-analysis/",
    )
    parser.add_argument("--out", required=True, help="new conductor temp file named steer.tmp2")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the fail-safe CLI; it never writes the vocaliser's steering file."""
    try:
        args = _parser().parse_args(argv)
    except SystemExit:
        return 0

    try:
        preset_path = _resolve_tmp_path(args.preset)
        preset_bytes = _read_bounded(preset_path, MAX_PRESET_BYTES)
    except (OSError, SteeringOverlayError):
        print("unchanged")
        return 0

    try:
        out_path = _resolve_tmp_path(args.out)
        if out_path == preset_path:
            raise SteeringOverlayError("input_output_collision")
        try:
            now_unix = time.time()
            summary = read_summary(args.summary, now_unix=now_unix)
            preset_text = preset_bytes.decode("utf-8")
            parsed_preset = _parse_preset(preset_text)
            merged = overlay(
                preset_text,
                summary,
                SteeringConfig(now_unix=now_unix),
            )
            if merged == parsed_preset:
                output_bytes = preset_bytes
                note = "unchanged"
            else:
                output_bytes = _serialize_preset(merged)
                changed = [
                    f"{key}={merged[key]}"
                    for key in STEERING_KEYS
                    if merged[key] != parsed_preset[key]
                ]
                note = "changed " + " ".join(changed)
        except Exception:
            output_bytes = preset_bytes
            note = "unchanged"
        _write_output(out_path, output_bytes)
    except Exception:
        # The conductor can still publish its original temporary preset. The
        # CLI intentionally does not turn malformed/stale analysis into failure.
        note = "unchanged"
    print(note)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
