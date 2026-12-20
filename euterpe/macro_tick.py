"""Bounded, file-driven macro ticks for the single Ableton MCP client.

This module validates and describes MCP calls; it never connects to Live.
All mutable/runtime files are confined to this repository's ``tmp/`` tree.
"""

from __future__ import annotations

from collections.abc import Mapping
import argparse
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
import time
from typing import Any

from euterpe.chance_ledger import (
    AUGURY_RATES,
    RUPTURES,
    ChanceLedger,
    cast_augury,
    cast_lot,
)
from euterpe.dissolution_score import REGION_DURATIONS_SECONDS
from euterpe.fragments import (
    CLEANED_CAPTURE_SOURCE,
    DEFAULT_RING_SIZE,
    FragmentError,
    capture_filename_metadata,
    check_fragment_file,
    is_capture_filename,
)
from euterpe.meso_protocol import (
    MACRO_INBOX_SCHEMA,
    ROTATION_LAYERS,
    _feature_frame,
    _summary_is_fresh,
    parse_dissolution_config,
    parse_macro_inbox,
)
from euterpe.rotations import near_periods, resolve_rotation
from euterpe.tempo_follow import decide as decide_tempo
from euterpe.tempo_follow import ledger_record as tempo_ledger_record
from euterpe.tempo_source import (
    TempoSourceConfig,
    TempoSourceConfigError,
    parse_operator_config_json,
    verified_tempo_from_summary,
)
from euterpe.write_gate import (
    OperatingMode,
    OperatorContextFixture,
    PerformanceState,
    TargetFixture,
    TargetRole,
    WriteAction,
    WriteRequest,
    evaluate_write,
)
from euterpe.set_check import ROLE_LAYERS, check_set, routing_is_valid
from euterpe.score_osc import MAP_VERSION, SAMPLER_SLOT_IDS
from euterpe.blake_corpus import load_corpus
from euterpe.blake_voice import BlakeVoiceError, validate_text_entry
from euterpe.voice_engine import (
    VOICE_STATE_SCHEMA,
    VoiceEngineError,
    audio_duration_seconds,
)


ALLOWLIST_SCHEMA = "euterpe.macro-allowlist/2"
MOVES_SCHEMA = "euterpe.macro-moves/1"
MODE_SCHEMA = "euterpe.macro-mode/1"
TEXT_QUEUE_SCHEMA = "euterpe.text-queue/1"
BRIEF_MAX_BYTES = 48 * 1024
FRAGMENT_INVENTORY_MAX = 12
ALLOWLIST_MAX_BYTES = 16 * 1024
MODE_MAX_BYTES = 4 * 1024
MOVES_MAX_BYTES = 16 * 1024
RESULTS_MAX_BYTES = 16 * 1024
SNAPSHOT_MAX_BYTES = 8 * 1024 * 1024
STATE_MAX_BYTES = 64 * 1024
SUMMARY_MAX_BYTES = 64 * 1024
TEXT_QUEUE_MAX_BYTES = 12 * 1024
FRAGMENT_MAX_BYTES = 4 * 1024 * 1024
CUTUP_MAX_FILES = 8
CUTUP_MAX_DURATION_SECONDS = 9.0
MAX_MOVES = 12
MAX_CLIP_INDEX = 127
MAX_RHYTHM_BARS = 512
MAX_STEPS_PER_BAR = 64
MAX_LEDGER_SCAN_BYTES = 256 * 1024
LIVE_MOVE_KINDS = frozenset(
    {
        "device_param",
        "send",
        "fader",
        "clip_fire",
        "clip_stop",
        "rhythm",
        "humanize",
        "fragment_ring",
        "gesture",
        "tempo_follow",
    }
)

REPO_ROOT = Path(__file__).resolve().parents[1]
TMP_ROOT = REPO_ROOT / "tmp"
DEFAULT_SNAPSHOT = "tmp/dissolution/snapshot.json"
DEFAULT_STATE = "tmp/dissolution/state.json"
DEFAULT_SUMMARY = "tmp/live-analysis/feature-summary.json"
DEFAULT_OPERATOR_CONFIG = "tmp/live-analysis/operator.json"
DEFAULT_CONFIG = "tmp/dissolution/config.json"
DEFAULT_MODE = "tmp/dissolution/mode.json"
DEFAULT_LEDGER = "tmp/dissolution/ledger.jsonl"
DEFAULT_MACRO = "tmp/dissolution/macro.json"
DEFAULT_TEXT_QUEUE = "tmp/dissolution/text-queue.json"
DEFAULT_VOICE_STATE = "tmp/dissolution/voice-state.json"
DEFAULT_CUTUP_DIR = "tmp/dissolution/cutups"
DEFAULT_MOVES = "tmp/dissolution/moves.json"
DEFAULT_RESULTS = "tmp/dissolution/results.json"
DEFAULT_ROUTING = "tmp/dissolution/routing.json"
DAMPING_MODES = {
    "kleros": "embrace",
    "mnemosyne": "compensate",
    "auguries": "compensate",
    "fearful_symmetry": "embrace",
    "a_grain_of_sand": "embrace",
}


def _recorded_map_version() -> int | None:
    try:
        text = (REPO_ROOT / "docs/dissolution-engine.md").read_text(encoding="utf-8")
        match = re.search(r"^Recorded map version:\s*(\d+)\s*$", text, re.MULTILINE)
        return int(match.group(1)) if match else None
    except (OSError, ValueError):
        return None


def _set_check(snapshot: Mapping[str, Any], allowlist: "MacroAllowlist", routing: object) -> dict[str, object]:
    check_roles = {
        role: name
        for role, name in allowlist.roles.items()
        if role not in RETURN_ROLES
    }
    result = check_set(snapshot, routing, check_roles, _recorded_map_version())
    failing_codes = [
        str(item["code"]) for item in result.checks if item["ok"] is not True
    ]
    return {
        "checks": [{"id": item["id"], "ok": item["ok"], "code": item["code"]} for item in result.checks],
        "disabled_layers": sorted(result.disabled_layers),
        "performance_ok": result.performance_ok,
        "failing_codes": failing_codes,
    }

ROLE_IDS = frozenset(
    {
        "drone",
        "choir",
        "choir_rhythm",
        "slices_a",
        "slices_b",
        "slices_audio",
        "voice",
        "mnemosyne_ring",
        "lottery_in",
        "auguries_choir",
        "auguries_mnemosyne",
        "auguries_voice",
        "karen",
        "auguries_cues",
        "grain",
        "gate_mod",
        "resonator_midi",
        "program_bus",
        "output_tap",
        "return_reverb",
        "return_delay",
    }
)
RETURN_ROLES = frozenset({"return_reverb", "return_delay"})
FORBIDDEN_ROLES = frozenset({"lottery_in", "program_bus", "output_tap"})
SEND_NAMES = ("A", "B", "C", "D")
VALID_CUES = frozenset(
    {"next", "prev", "speak", "silence", "capture", "denser", "sparser", "freeze", "end"}
)
OPERATOR_ONLY_CUES = frozenset({"next", "prev", "end"})
MACRO_CUES = VALID_CUES - OPERATOR_ONLY_CUES
_PARAM_FORBIDDEN_WORDS = frozenset(
    {
        "gain",
        "input",
        "trim",
        "volume",
        "arm",
        "routing",
        "monitoring",
        "kill",
        "mute",
        "solo",
        "master",
        "main",
        "return",
        "limiter",
    }
)
_HUMANIZE_DEFAULTS = {
    "timing": 0.01,
    "velocity": 8,
    "duration": 0.1,
    "drift": 0.3,
}
_RHYTHM_DEFAULT_NOTES = {
    "gate_mod": 60,
    "drone": 48,
    "choir_rhythm": 60,
    "resonator_midi": 60,
    "slices_a": 60,
    "slices_b": 60,
    "grain": 60,
}
_CUTUP_NAME = re.compile(r"[0-9a-f]{32}\.(?:aiff|wav)\Z")
_FRAGMENT_CLIP_NAME = re.compile(r"frag-(?P<created_at>\d+)-(?P<sequence>\d+)\Z")


class MacroTickError(ValueError):
    """A stable, content-free macro tick error."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _reject_constant(_value: str) -> None:
    raise ValueError("non-finite JSON constant")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _strict_loads(payload: str, *, limit: int, code: str) -> object:
    if type(payload) is not str:
        raise MacroTickError(code)
    try:
        if len(payload.encode("utf-8")) > limit:
            raise MacroTickError("document_too_large")
        return json.loads(
            payload,
            parse_constant=_reject_constant,
            object_pairs_hook=_unique_object,
        )
    except MacroTickError:
        raise
    except (UnicodeEncodeError, TypeError, ValueError):
        raise MacroTickError(code) from None


def _finite_number(value: object, code: str = "invalid_number") -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise MacroTickError(code)
    try:
        number = float(value)
    except (OverflowError, TypeError, ValueError):
        raise MacroTickError(code) from None
    if not math.isfinite(number):
        raise MacroTickError(code)
    return number


def _bounded_number(value: object, low: float, high: float, code: str) -> float:
    number = _finite_number(value, code)
    if not low <= number <= high:
        raise MacroTickError(code)
    return number


def _safe_string(value: object, *, maximum: int, code: str) -> str:
    if type(value) is not str or not value or len(value) > maximum:
        raise MacroTickError(code)
    if value != value.strip() or any(ord(char) < 0x20 or ord(char) == 0x7F for char in value):
        raise MacroTickError(code)
    return value


def _is_forbidden_param(param: object) -> bool:
    if type(param) is not str:
        return True
    compact = re.sub(r"[^a-z]", "", param.casefold())
    words = set(re.findall(r"[a-z]+", param.casefold()))
    if words & _PARAM_FORBIDDEN_WORDS:
        return True
    return any(
        word != "main" and (compact == word or compact.startswith(word))
        for word in _PARAM_FORBIDDEN_WORDS
    ) or "returntrack" in compact


def _is_forbidden_device_param(role: object, device: object, param: object) -> bool:
    # This is the sole approved gain target: it is a frequency-selective EQ
    # band on the drone, with its bounded range enforced by the allowlist.
    if (role, device, param) == ("drone", "EQ Eight", "4 Gain A"):
        return False
    return _is_limiter_name(device) or _is_forbidden_param(param)


def _is_limiter_name(device: object) -> bool:
    return type(device) is str and "limiter" in device.casefold()


def _resolve_repo_path(
    path: str | os.PathLike[str],
    *,
    roots: tuple[Path, ...],
    must_exist: bool,
    code: str = "path_unavailable",
) -> Path:
    """Resolve a project path under an approved root and reject symlinks."""
    try:
        supplied = Path(path)
        candidate = supplied if supplied.is_absolute() else REPO_ROOT / supplied
        candidate = Path(os.path.abspath(candidate))
        matched_root = None
        for root in roots:
            root_path = root if root.is_absolute() else REPO_ROOT / root
            root_path = Path(os.path.abspath(root_path))
            try:
                candidate.relative_to(root_path)
                matched_root = root_path
                break
            except ValueError:
                continue
        if matched_root is None or candidate == matched_root:
            raise MacroTickError("path_outside_allowed_roots")
        probe = candidate
        while probe != REPO_ROOT:
            if probe.is_symlink():
                raise MacroTickError("symlinked_path")
            if probe.parent == probe:
                raise MacroTickError("path_outside_repository")
            probe = probe.parent
        resolved = candidate.resolve(strict=must_exist)
        resolved.relative_to(matched_root.resolve(strict=False))
        if must_exist and not resolved.is_file():
            raise MacroTickError(code)
        return resolved
    except MacroTickError:
        raise
    except (OSError, TypeError, ValueError):
        raise MacroTickError(code) from None


def _tmp_path(path: str | os.PathLike[str], *, must_exist: bool = True) -> Path:
    return _resolve_repo_path(
        path,
        roots=(TMP_ROOT,),
        must_exist=must_exist,
    )


def _read_json_file(
    path: str | os.PathLike[str],
    *,
    roots: tuple[Path, ...],
    limit: int,
    code: str,
    missing_ok: bool = False,
) -> object | None:
    try:
        resolved = _resolve_repo_path(
            path,
            roots=roots,
            must_exist=True,
            code=code,
        )
    except MacroTickError as exc:
        if missing_ok and exc.code == code and not Path(
            path if Path(path).is_absolute() else REPO_ROOT / path
        ).exists():
            return None
        raise
    try:
        with resolved.open("rb") as source:
            payload = source.read(limit + 1)
        if len(payload) > limit:
            raise MacroTickError("document_too_large")
        return _strict_loads(payload.decode("utf-8"), limit=limit, code=code)
    except MacroTickError:
        raise
    except (OSError, UnicodeDecodeError, ValueError):
        raise MacroTickError(code) from None


def _read_tmp_json(
    path: str | os.PathLike[str],
    *,
    limit: int,
    code: str,
    missing_ok: bool = False,
) -> object | None:
    return _read_json_file(
        path,
        roots=(TMP_ROOT,),
        limit=limit,
        code=code,
        missing_ok=missing_ok,
    )


def _json_bytes(value: object, *, code: str = "invalid_json_value") -> bytes:
    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError):
        raise MacroTickError(code) from None


def _atomic_write_tmp(path: str | os.PathLike[str], value: object) -> None:
    target = _tmp_path(path, must_exist=False)
    payload = _json_bytes(value)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target = _tmp_path(target, must_exist=False)
        descriptor, name = tempfile.mkstemp(
            prefix=f".{target.name}.", suffix=".tmp", dir=target.parent
        )
        temporary = Path(name)
        try:
            with os.fdopen(descriptor, "wb") as output:
                if output.write(payload) != len(payload):
                    raise OSError("short write")
                output.flush()
                os.fsync(output.fileno())
            _tmp_path(target, must_exist=False)
            os.replace(temporary, target)
            temporary = None
        finally:
            if temporary is not None:
                try:
                    temporary.unlink()
                except OSError:
                    pass
    except MacroTickError:
        raise
    except OSError:
        raise MacroTickError("atomic_write_failed") from None


def _allowlist_number(value: object, code: str) -> float:
    return _finite_number(value, code)


class MacroAllowlist:
    """Validated, immutable-by-convention version 2 allowlist."""

    def __init__(
        self,
        *,
        set_identity: str,
        roles: Mapping[str, str],
        device_params: tuple[dict[str, object], ...],
        sends: tuple[dict[str, object], ...],
        faders: tuple[dict[str, object], ...],
        clip_roles: tuple[str, ...],
        rhythm_roles: tuple[str, ...],
        ring: dict[str, object],
        gestures: dict[str, object],
        tempo_range: tuple[float, float],
        fragment_dir: str,
        nudge_max: float,
    ) -> None:
        self.set_identity = set_identity
        self.roles = dict(roles)
        self.device_params = device_params
        self.sends = sends
        self.faders = faders
        self.clip_roles = clip_roles
        self.rhythm_roles = rhythm_roles
        self.ring = ring
        self.gestures = gestures
        self.tempo_range = tempo_range
        self.fragment_dir = fragment_dir
        self.nudge_max = nudge_max


def parse_allowlist_json(payload: str) -> MacroAllowlist:
    """Parse a strict, bounded ``euterpe.macro-allowlist/2`` document."""
    data = _strict_loads(payload, limit=ALLOWLIST_MAX_BYTES, code="invalid_allowlist_json")
    required = {
        "schema",
        "set_identity",
        "roles",
        "device_params",
        "sends",
        "faders",
        "clip_roles",
        "rhythm_roles",
        "ring",
        "gestures",
        "tempo_range",
        "fragment_dir",
        "nudge_max",
    }
    if (
        not isinstance(data, dict)
        or not required.issubset(data)
        or set(data) - required - {"slices"}
        or data["schema"] != ALLOWLIST_SCHEMA
    ):
        raise MacroTickError("invalid_allowlist_schema")

    set_identity = _safe_string(data["set_identity"], maximum=256, code="invalid_set_identity")
    roles_value = data["roles"]
    if not isinstance(roles_value, dict) or set(roles_value) != ROLE_IDS:
        raise MacroTickError("invalid_roles")
    roles = {
        role: _safe_string(name, maximum=128, code="invalid_role_name")
        for role, name in roles_value.items()
    }
    if len(set(roles.values())) != len(roles):
        raise MacroTickError("duplicate_role_name")

    def parse_bound_entries(
        field: str,
        required_fields: set[str],
        key_fields: tuple[str, ...],
        forbidden_role_check: bool,
    ) -> tuple[dict[str, object], ...]:
        entries = data[field]
        if not isinstance(entries, list) or len(entries) > 96:
            raise MacroTickError(f"invalid_{field}")
        result: list[dict[str, object]] = []
        seen: set[tuple[object, ...]] = set()
        for item in entries:
            if not isinstance(item, dict) or set(item) != required_fields:
                raise MacroTickError(f"invalid_{field}_entry")
            role = item.get("role")
            if type(role) is not str or role not in ROLE_IDS:
                raise MacroTickError(f"invalid_{field}_role")
            if forbidden_role_check and role in FORBIDDEN_ROLES:
                raise MacroTickError("forbidden_target")
            key = tuple(item[name] for name in key_fields)
            try:
                hash(key)
            except TypeError:
                raise MacroTickError(f"invalid_{field}_entry") from None
            if key in seen:
                raise MacroTickError(f"duplicate_{field}_entry")
            seen.add(key)
            result.append(dict(item))
        return tuple(result)

    params = parse_bound_entries(
        "device_params",
        {"role", "device", "param", "min", "max", "max_step"},
        ("role", "device", "param"),
        True,
    )
    for item in params:
        device = _safe_string(item["device"], maximum=80, code="invalid_device_name")
        param = _safe_string(item["param"], maximum=80, code="invalid_parameter_name")
        if _is_forbidden_device_param(item["role"], device, param):
            raise MacroTickError("forbidden_target")
        minimum = _allowlist_number(item["min"], "invalid_parameter_range")
        maximum = _allowlist_number(item["max"], "invalid_parameter_range")
        max_step = _allowlist_number(item["max_step"], "invalid_parameter_step")
        if minimum >= maximum or max_step <= 0 or max_step > maximum - minimum:
            raise MacroTickError("invalid_parameter_range")
        item.update({"device": device, "param": param, "min": minimum, "max": maximum, "max_step": max_step})

    sends = parse_bound_entries(
        "sends",
        {"role", "send", "min", "max", "max_step"},
        ("role", "send"),
        True,
    )
    for item in sends:
        if item["send"] not in SEND_NAMES:
            raise MacroTickError("invalid_send_name")
        minimum = _allowlist_number(item["min"], "invalid_send_range")
        maximum = _allowlist_number(item["max"], "invalid_send_range")
        max_step = _allowlist_number(item["max_step"], "invalid_send_step")
        if minimum < 0 or minimum >= maximum or maximum > 1 or max_step <= 0 or max_step > maximum - minimum:
            raise MacroTickError("invalid_send_range")
        item.update({"min": minimum, "max": maximum, "max_step": max_step})

    faders = parse_bound_entries(
        "faders",
        {"role", "ceiling", "max_up_step"},
        ("role",),
        True,
    )
    for item in faders:
        ceiling = _allowlist_number(item["ceiling"], "invalid_fader_ceiling")
        step = _allowlist_number(item["max_up_step"], "invalid_fader_step")
        if not 0 < ceiling <= 1 or not 0 < step <= ceiling:
            raise MacroTickError("invalid_fader_ceiling")
        item.update({"ceiling": ceiling, "max_up_step": step})
    if any(item["role"] in RETURN_ROLES for item in (*sends, *faders)):
        raise MacroTickError("return_track_device_params_only")

    def role_list(field: str, *, forbidden: bool = True) -> tuple[str, ...]:
        value = data[field]
        if not isinstance(value, list) or len(value) > len(ROLE_IDS):
            raise MacroTickError(f"invalid_{field}")
        if any(type(role) is not str or role not in ROLE_IDS for role in value):
            raise MacroTickError(f"invalid_{field}")
        if len(set(value)) != len(value):
            raise MacroTickError(f"duplicate_{field}_role")
        if forbidden and set(value) & FORBIDDEN_ROLES:
            raise MacroTickError("forbidden_target")
        return tuple(value)

    clip_roles = role_list("clip_roles")
    rhythm_roles = role_list("rhythm_roles")
    if set(clip_roles) & RETURN_ROLES or set(rhythm_roles) & RETURN_ROLES:
        raise MacroTickError("return_track_device_params_only")
    if not set(rhythm_roles) <= {
        "drone", "choir_rhythm", "slices_a", "slices_b", "gate_mod",
        "resonator_midi", "grain",
    }:
        raise MacroTickError("invalid_rhythm_roles")

    ring_value = data["ring"]
    if (
        not isinstance(ring_value, dict)
        or set(ring_value) != {"role", "slots"}
        or ring_value["role"] != "mnemosyne_ring"
        or not isinstance(ring_value["slots"], list)
        or not ring_value["slots"]
        or len(ring_value["slots"]) > 64
        or any(type(slot) is not int or not 0 <= slot <= MAX_CLIP_INDEX for slot in ring_value["slots"])
        or len(set(ring_value["slots"])) != len(ring_value["slots"])
    ):
        raise MacroTickError("invalid_ring")
    ring = {"role": "mnemosyne_ring", "slots": tuple(ring_value["slots"])}

    gestures_value = data["gestures"]
    if (
        not isinstance(gestures_value, dict)
        or set(gestures_value) != {"roles", "scene_name", "min_beats", "max_beats"}
    ):
        raise MacroTickError("invalid_gestures")
    gesture_roles_value = gestures_value["roles"]
    if (
        not isinstance(gesture_roles_value, list)
        or not gesture_roles_value
        or any(
            type(role) is not str
            or role not in {"drone", "choir"}
            or role not in ROLE_IDS
            for role in gesture_roles_value
        )
        or len(set(gesture_roles_value)) != len(gesture_roles_value)
    ):
        raise MacroTickError("invalid_gesture_roles")
    gesture_roles = tuple(gesture_roles_value)
    gesture_scene_name = _safe_string(
        gestures_value["scene_name"], maximum=128, code="invalid_gesture_scene_name"
    )
    min_beats = gestures_value["min_beats"]
    max_beats = gestures_value["max_beats"]
    if (
        type(min_beats) is not int
        or type(max_beats) is not int
        or not 1 <= min_beats <= max_beats <= 128
    ):
        raise MacroTickError("invalid_gesture_beats")
    if any(
        not any(item["role"] == role for item in faders)
        for role in gesture_roles
    ):
        raise MacroTickError("invalid_gesture_roles")
    gestures = {
        "roles": gesture_roles,
        "scene_name": gesture_scene_name,
        "min_beats": min_beats,
        "max_beats": max_beats,
    }

    tempo = data["tempo_range"]
    if (
        not isinstance(tempo, list)
        or len(tempo) != 2
    ):
        raise MacroTickError("invalid_tempo_range")
    tempo_range = (
        _bounded_number(tempo[0], 20.0, 999.0, "invalid_tempo_range"),
        _bounded_number(tempo[1], 20.0, 999.0, "invalid_tempo_range"),
    )
    if tempo_range[0] >= tempo_range[1]:
        raise MacroTickError("invalid_tempo_range")

    fragment_dir = data["fragment_dir"]
    if fragment_dir != "tmp/dissolution/fragments":
        raise MacroTickError("invalid_fragment_dir")
    nudge_max = _bounded_number(data["nudge_max"], 0.0, 0.1, "invalid_nudge_max")
    if nudge_max == 0:
        raise MacroTickError("invalid_nudge_max")
    return MacroAllowlist(
        set_identity=set_identity,
        roles=roles,
        device_params=params,
        sends=sends,
        faders=faders,
        clip_roles=clip_roles,
        rhythm_roles=rhythm_roles,
        ring=ring,
        gestures=gestures,
        tempo_range=tempo_range,
        fragment_dir=fragment_dir,
        nudge_max=nudge_max,
    )


def load_allowlist(path: str | os.PathLike[str]) -> MacroAllowlist:
    value = _read_json_file(
        path,
        roots=(REPO_ROOT / "docs", TMP_ROOT),
        limit=ALLOWLIST_MAX_BYTES,
        code="invalid_allowlist_json",
    )
    if not isinstance(value, dict):
        raise MacroTickError("invalid_allowlist_schema")
    return parse_allowlist_json(_json_bytes(value).decode("utf-8"))


def parse_moves_json(payload: str) -> dict[str, object]:
    """Parse the bounded envelope; individual moves are validated/logged later."""
    data = _strict_loads(payload, limit=MOVES_MAX_BYTES, code="invalid_moves_json")
    if (
        not isinstance(data, dict)
        or set(data) != {"schema", "tick", "moves"}
        or data["schema"] != MOVES_SCHEMA
        or type(data["tick"]) is not int
        or not 0 <= data["tick"] <= (1 << 31) - 1
        or not isinstance(data["moves"], list)
        or len(data["moves"]) > MAX_MOVES
        or any(not isinstance(move, dict) for move in data["moves"])
    ):
        raise MacroTickError("invalid_moves_schema")
    return data


def _move_fields(move: Mapping[str, object]) -> tuple[str, set[str]]:
    kind = move.get("kind")
    if type(kind) is str and kind in {"fragment_slices", "cutup_slices"}:
        raise MacroTickError("unsupported_live_action")
    fields = {
        "device_param": {"role", "device", "param", "value"},
        "send": {"role", "send", "value"},
        "fader": {"role", "value"},
        "clip_fire": {"role", "clip_index"},
        "clip_stop": {"role", "clip_index"},
        "rhythm": {"role", "clip_index", "rotation", "density", "phase", "steps_per_bar"},
        "humanize": {"role", "clip_index", "phase", "drift_bars"},
        "gesture": {"role", "target", "to", "beats", "shape"},
        "fragment_ring": {"slot", "file", "warp_mode", "pitch_coarse", "gain"},
        "tempo_follow": set(),
        "text": {"entries"},
        "index_nudge": {"value"},
        "palette": {"layer", "rotation"},
        "pitch_recast": {"pitch_classes"},
        "cue": {"name"},
    }
    if type(kind) is not str or kind not in fields:
        raise MacroTickError("unknown_kind")
    allowed = {"kind", "mode", "reason", *fields[kind]}
    if kind == "rhythm":
        if "note" in move:
            allowed.add("note")
        if ("length_steps" in move) == ("bars" in move):
            raise MacroTickError("invalid_move_schema")
        allowed.add("length_steps" if "length_steps" in move else "bars")
    if "lot_tick" in move:
        allowed.add("lot_tick")
    if "augury_tick" in move:
        allowed.add("augury_tick")
    if set(move) != allowed:
        raise MacroTickError("invalid_move_schema")
    return kind, fields[kind]


def _move_mode_reason(move: Mapping[str, object]) -> tuple[str, str]:
    mode = move.get("mode")
    if type(mode) is not str or mode not in {"considered", "cast"}:
        raise MacroTickError("invalid_move_mode")
    if "lot_tick" in move and (
        type(move["lot_tick"]) is not int
        or not 0 <= move["lot_tick"] <= (1 << 31) - 1
    ):
        raise MacroTickError("invalid_lot_tick")
    if "augury_tick" in move and (
        mode != "cast"
        or type(move["augury_tick"]) is not int
        or not 0 <= move["augury_tick"] <= (1 << 31) - 1
    ):
        raise MacroTickError("invalid_augury_tick")
    reason = move.get("reason")
    if type(reason) is not str or not 1 <= len(reason) <= 200:
        raise MacroTickError("invalid_move_reason")
    if any(ord(char) < 0x20 or ord(char) == 0x7F for char in reason):
        raise MacroTickError("invalid_move_reason")
    return mode, reason


def _track_rows(snapshot: Mapping[str, Any]) -> list[tuple[int, Mapping[str, Any]]]:
    tracks = snapshot.get("tracks")
    if not isinstance(tracks, list):
        raise MacroTickError("invalid_snapshot_tracks")
    result = []
    for position, track in enumerate(tracks):
        if not isinstance(track, Mapping):
            continue
        name = track.get("name", track.get("track_name"))
        if type(name) is not str:
            continue
        index = track.get("track_index", track.get("index", position))
        if type(index) is not int or index < 0:
            raise MacroTickError("invalid_snapshot_track_index")
        result.append((index, track))
    indices = [index for index, _track in result]
    if len(indices) != len(set(indices)):
        raise MacroTickError("duplicate_snapshot_track_index")
    return result


def _return_track_rows(
    snapshot: Mapping[str, Any],
) -> list[tuple[int, Mapping[str, Any]]]:
    tracks = snapshot.get("return_tracks", [])
    if not isinstance(tracks, list):
        raise MacroTickError("invalid_snapshot_return_tracks")
    result = []
    for position, track in enumerate(tracks):
        if not isinstance(track, Mapping):
            continue
        name = track.get("name", track.get("track_name"))
        if type(name) is not str:
            continue
        index = track.get("return_track_index", track.get("index", position))
        if type(index) is not int or index < 0:
            raise MacroTickError("invalid_snapshot_return_track_index")
        result.append((index, track))
    indices = [index for index, _track in result]
    if len(indices) != len(set(indices)):
        raise MacroTickError("duplicate_snapshot_return_track_index")
    return result


def resolve_roles(
    snapshot: Mapping[str, Any], allowlist: MacroAllowlist
) -> tuple[dict[str, int], list[dict[str, str]]]:
    """Resolve only exact, unique Live track names; no fuzzy matching."""
    rows = _track_rows(snapshot)
    return_rows = _return_track_rows(snapshot)
    resolved: dict[str, int] = {}
    missing: list[dict[str, str]] = []
    for role in sorted(ROLE_IDS):
        role_rows = return_rows if role in RETURN_ROLES else rows
        matches = [
            (index, track)
            for index, track in role_rows
            if track.get("name", track.get("track_name")) == allowlist.roles[role]
        ]
        if not matches:
            missing.append({"role": role, "reason": "missing"})
        elif len(matches) != 1:
            missing.append({"role": role, "reason": "ambiguous"})
        else:
            resolved[role] = matches[0][0]
    return resolved, missing


def _set_identity_present(snapshot: Mapping[str, Any], identity: str) -> bool:
    scenes = snapshot.get("scenes")
    return isinstance(scenes, list) and any(
        isinstance(scene, Mapping) and scene.get("name") == identity
        for scene in scenes
    )


def _role_failure(
    role: str, resolved: Mapping[str, int], missing: list[dict[str, str]]
) -> None:
    if role in resolved:
        return
    reason = next((item["reason"] for item in missing if item["role"] == role), "missing")
    raise MacroTickError("role_ambiguous" if reason == "ambiguous" else "role_missing")


def _track_for_role(
    snapshot: Mapping[str, Any],
    allowlist: MacroAllowlist,
    role: str,
    resolved: Mapping[str, int],
) -> Mapping[str, Any]:
    expected_index = resolved[role]
    rows = (
        _return_track_rows(snapshot)
        if role in RETURN_ROLES
        else _track_rows(snapshot)
    )
    for index, track in rows:
        name = track.get("name", track.get("track_name"))
        if index == expected_index and name == allowlist.roles[role]:
            return track
    raise MacroTickError("role_missing")


def _is_forbidden_track(track: Mapping[str, Any]) -> bool:
    for key in ("is_return_track", "is_return", "is_master_track", "is_master"):
        if track.get(key) is True:
            return True
    track_type = track.get("track_type", track.get("type"))
    if type(track_type) is str:
        type_words = set(re.findall(r"[a-z]+", track_type.casefold()))
        type_compact = re.sub(r"[^a-z]", "", track_type.casefold())
        if type_words & {"return", "master", "main"} or type_compact.startswith(
            ("return", "master", "main")
        ):
            return True
    name = track.get("name", track.get("track_name"))
    if type(name) is str:
        name_words = set(re.findall(r"[a-z]+", name.casefold()))
        name_compact = re.sub(r"[^a-z]", "", name.casefold())
        if name_words & {"return", "master", "main"} or name_compact.startswith(
            ("return", "master", "main")
        ):
            return True
    return False


def _device_rows(track: Mapping[str, Any]) -> list[tuple[int, Mapping[str, Any]]]:
    devices = track.get("devices", [])
    if not isinstance(devices, list):
        return []
    result = []
    for position, device in enumerate(devices):
        if not isinstance(device, Mapping):
            continue
        name = device.get("name", device.get("device_name"))
        if type(name) is not str:
            continue
        index = device.get("device_index", device.get("index", position))
        if type(index) is not int or index < 0:
            raise MacroTickError("invalid_snapshot_device_index")
        result.append((index, device))
    indices = [index for index, _device in result]
    if len(indices) != len(set(indices)):
        raise MacroTickError("duplicate_snapshot_device_index")
    return result


def _device_matches(device: Mapping[str, Any], device_name: str) -> bool:
    if device.get("name", device.get("device_name")) == device_name:
        return True
    class_aliases = {"Sampler": "MultiSampler", "Simpler": "OriginalSimpler"}
    return device.get("class_name", device.get("class_display_name")) == class_aliases.get(device_name)


def _named_value(entries: object, name: str) -> float | None:
    if isinstance(entries, Mapping):
        raw = entries.get(name)
        if isinstance(raw, Mapping):
            raw = raw.get("value")
        try:
            return _finite_number(raw, "invalid_snapshot_value")
        except MacroTickError:
            return None
    if isinstance(entries, list):
        matches = []
        for entry in entries:
            if not isinstance(entry, Mapping):
                continue
            entry_name = entry.get("name", entry.get("send_name", entry.get("parameter_name")))
            if entry_name == name:
                raw = entry.get("value")
                try:
                    matches.append(_finite_number(raw, "invalid_snapshot_value"))
                except MacroTickError:
                    return None
        return matches[0] if len(matches) == 1 else None
    return None


def _device_param_current(
    track: Mapping[str, Any], device_name: str, param_name: str
) -> tuple[int, float] | None:
    devices = [
        (index, device)
        for index, device in _device_rows(track)
        if _device_matches(device, device_name)
    ]
    if len(devices) != 1:
        return None
    index, device = devices[0]
    params = device.get("parameters", device.get("params", {}))
    value = _named_value(params, param_name)
    return None if value is None else (index, value)


def _device_param_details(
    track: Mapping[str, Any], device_name: str, param_name: str
) -> tuple[int, int, float]:
    devices = [
        (index, device)
        for index, device in _device_rows(track)
        if _device_matches(device, device_name)
    ]
    if not devices:
        raise MacroTickError("device_missing")
    if len(devices) != 1:
        raise MacroTickError("device_ambiguous")
    device_index, device = devices[0]
    params = device.get("parameters", device.get("params", []))
    if not isinstance(params, list):
        raise MacroTickError("gesture_parameter_missing")
    matches = [
        param
        for param in params
        if isinstance(param, Mapping) and param.get("name", param.get("parameter_name")) == param_name
    ]
    if not matches:
        raise MacroTickError("gesture_parameter_missing")
    if len(matches) != 1:
        raise MacroTickError("gesture_parameter_ambiguous")
    parameter = matches[0]
    parameter_index = parameter.get("parameter_index", parameter.get("index"))
    if type(parameter_index) is not int or parameter_index < 0:
        raise MacroTickError("invalid_snapshot_parameter_index")
    current = _finite_number(parameter.get("value"), "current_value_unknown")
    return device_index, parameter_index, current


def _send_current(track: Mapping[str, Any], send: str) -> float | None:
    sends = track.get("sends")
    if isinstance(sends, Mapping):
        return _named_value(sends, send)
    if isinstance(sends, list):
        send_index = SEND_NAMES.index(send)
        indexed_rows = [
            item
            for item in sends
            if isinstance(item, Mapping) and "index" in item
        ]
        if indexed_rows:
            matches = [
                item for item in indexed_rows
                if type(item.get("index")) is int and item["index"] == send_index
            ]
            if len(matches) != 1:
                return None
            raw = matches[0].get("value")
            try:
                return _finite_number(raw, "invalid_snapshot_value")
            except MacroTickError:
                return None
        named = _named_value(sends, send)
        if named is not None:
            return named
        # Internal snapshots may expose sends as an index-ordered value array.
        if send_index < len(sends):
            item = sends[send_index]
            raw = item.get("value") if isinstance(item, Mapping) else item
            try:
                return _finite_number(raw, "invalid_snapshot_value")
            except MacroTickError:
                return None
    return None


def _fader_current(track: Mapping[str, Any]) -> float | None:
    value = track.get("volume", track.get("track_volume", track.get("fader")))
    if isinstance(value, Mapping):
        value = value.get("value")
    try:
        return _finite_number(value, "invalid_snapshot_value")
    except MacroTickError:
        return None


def _resolve_device_index(
    track: Mapping[str, Any], device_name: str
) -> int:
    matches = [
        index
        for index, device in _device_rows(track)
        if _device_matches(device, device_name)
    ]
    if not matches:
        raise MacroTickError("device_missing")
    if len(matches) != 1:
        raise MacroTickError("device_ambiguous")
    return matches[0]


def _clip_slots(track: Mapping[str, Any]) -> object:
    return track.get("clip_slots", track.get("clips"))


def _clip_slot_at(track: Mapping[str, Any], slot: int) -> object:
    slots = _clip_slots(track)
    if not isinstance(slots, list):
        raise MacroTickError("clip_state_unknown")
    indexed_rows = [
        item for item in slots if isinstance(item, Mapping) and "index" in item
    ]
    if indexed_rows:
        if len(indexed_rows) != len(slots):
            raise MacroTickError("invalid_snapshot_clip_index")
        indices = [item.get("index") for item in indexed_rows]
        if (
            any(type(index) is not int or index < 0 for index in indices)
            or len(set(indices)) != len(indices)
        ):
            raise MacroTickError("invalid_snapshot_clip_index")
        matches = [
            item for item in indexed_rows
            if item.get("index") == slot
        ]
        if len(matches) != 1:
            raise MacroTickError("clip_index_out_of_bounds")
        return matches[0]
    if slot >= len(slots):
        raise MacroTickError("clip_index_out_of_bounds")
    return slots[slot]


def _clip_name(entry: object) -> str | None:
    if not isinstance(entry, Mapping):
        return None
    clip = entry.get("clip")
    if isinstance(clip, Mapping) and type(clip.get("name")) is str:
        return clip["name"]
    return entry.get("name") if type(entry.get("name")) is str else None


def _clip_is_playing(entry: object) -> bool:
    if not isinstance(entry, Mapping):
        return False
    if entry.get("is_playing") is True or entry.get("playing") is True:
        return True
    clip = entry.get("clip")
    return isinstance(clip, Mapping) and (
        clip.get("is_playing") is True or clip.get("playing") is True
    )


def _gesture_scene_slot(snapshot: Mapping[str, Any], scene_name: str) -> int:
    scenes = snapshot.get("scenes")
    if not isinstance(scenes, list):
        raise MacroTickError("gesture_scene_missing")
    matches: list[tuple[int, Mapping[str, Any]]] = []
    for position, scene in enumerate(scenes):
        if not isinstance(scene, Mapping) or scene.get("name") != scene_name:
            continue
        index = scene.get("index", position)
        if type(index) is not int or index < 0:
            raise MacroTickError("gesture_scene_missing")
        matches.append((index, scene))
    if len(matches) != 1:
        raise MacroTickError("gesture_scene_missing")
    return matches[0][0]


def _gesture_track_busy(track: Mapping[str, Any], carrier_slot: int) -> bool:
    slots = _clip_slots(track)
    if not isinstance(slots, list):
        raise MacroTickError("clip_state_unknown")
    for position, entry in enumerate(slots):
        slot = (
            entry.get("index", position)
            if isinstance(entry, Mapping)
            else position
        )
        if type(slot) is not int or slot < 0:
            raise MacroTickError("invalid_snapshot_clip_index")
        if slot != carrier_slot and _clip_is_playing(entry):
            return True
    return False


def _check_clip_index(track: Mapping[str, Any], clip_index: object) -> int:
    if type(clip_index) is not int or not 0 <= clip_index <= MAX_CLIP_INDEX:
        raise MacroTickError("clip_index_out_of_bounds")
    _clip_slot_at(track, clip_index)
    return clip_index


def _clip_is_present(track: Mapping[str, Any], slot: int) -> bool:
    entry = _clip_slot_at(track, slot)
    if entry is None:
        return False
    if isinstance(entry, Mapping):
        has_clip = entry.get("has_clip")
        if type(has_clip) is bool:
            return has_clip
        return entry.get("clip") is not None or entry.get("name") is not None
    return bool(entry)


def _fragment_file(
    allowlist: MacroAllowlist, filename: object
) -> tuple[Path, str]:
    value = _safe_string(filename, maximum=512, code="invalid_fragment_file")
    fragment_root = _resolve_repo_path(
        allowlist.fragment_dir,
        roots=(TMP_ROOT,),
        must_exist=False,
        code="invalid_fragment_dir",
    )
    supplied = Path(value)
    if supplied.is_absolute():
        candidate = supplied
    elif supplied.parts[: len(Path(allowlist.fragment_dir).parts)] == Path(
        allowlist.fragment_dir
    ).parts:
        candidate = REPO_ROOT / supplied
    else:
        candidate = fragment_root / supplied
    try:
        candidate = Path(os.path.abspath(candidate))
        candidate.relative_to(fragment_root)
    except (OSError, ValueError):
        raise MacroTickError("fragment_path_outside_directory") from None
    try:
        # A fragment cannot use a symlink for itself or any parent component.
        probe = candidate
        while probe != fragment_root:
            if probe.is_symlink():
                raise MacroTickError("symlinked_fragment")
            if probe.parent == probe:
                raise MacroTickError("fragment_path_outside_directory")
            probe = probe.parent
        resolved = candidate.resolve(strict=True)
        resolved.relative_to(fragment_root.resolve(strict=False))
        info = resolved.stat()
        if not resolved.is_file():
            raise MacroTickError("fragment_file_missing")
        if info.st_size <= 0 or info.st_size > FRAGMENT_MAX_BYTES:
            raise MacroTickError("fragment_too_large")
    except MacroTickError:
        raise
    except (OSError, ValueError):
        raise MacroTickError("fragment_file_missing") from None
    relative = resolved.relative_to(REPO_ROOT).as_posix()
    return resolved, relative


def _cutup_file(filename: object) -> tuple[Path, str]:
    value = _safe_string(filename, maximum=128, code="invalid_cutup_file")
    supplied = Path(value)
    if (
        supplied.is_absolute()
        or supplied.as_posix() != value
        or ".." in supplied.parts
        or supplied.parts[:3] != ("tmp", "dissolution", "cutups")
        or len(supplied.parts) != 4
        or not _CUTUP_NAME.fullmatch(supplied.name)
    ):
        raise MacroTickError("cutup_path_outside_directory")
    candidate = REPO_ROOT / supplied
    try:
        resolved = _resolve_repo_path(
            candidate,
            roots=(TMP_ROOT,),
            must_exist=True,
            code="cutup_file_missing",
        )
    except MacroTickError as exc:
        if exc.code == "symlinked_path":
            raise MacroTickError("symlinked_cutup") from None
        if exc.code == "path_outside_allowed_roots":
            raise MacroTickError("cutup_path_outside_directory") from None
        raise
    try:
        size = resolved.stat().st_size
        if size <= 0 or size > FRAGMENT_MAX_BYTES:
            raise MacroTickError("cutup_too_large")
        duration = audio_duration_seconds(resolved)
    except VoiceEngineError:
        raise MacroTickError("invalid_cutup_audio") from None
    if duration > CUTUP_MAX_DURATION_SECONDS:
        raise MacroTickError("cutup_duration_out_of_bounds")
    return resolved, resolved.relative_to(REPO_ROOT).as_posix()


def _voice_cutups_ready(path: str | os.PathLike[str]) -> list[str]:
    value = _read_tmp_json(
        path,
        limit=4 * 1024,
        code="invalid_voice_state",
        missing_ok=True,
    )
    if value is None:
        return []
    if (
        not isinstance(value, Mapping)
        or set(value) != {"schema", "status", "cutups_ready"}
        or value.get("schema") != VOICE_STATE_SCHEMA
        or type(value.get("status")) is not str
        or not isinstance(value.get("cutups_ready"), list)
        or len(value["cutups_ready"]) > CUTUP_MAX_FILES
    ):
        raise MacroTickError("invalid_voice_state")
    ready: list[str] = []
    for raw_path in value["cutups_ready"]:
        if type(raw_path) is not str:
            continue
        try:
            _resolved, relative = _cutup_file(raw_path)
        except MacroTickError:
            continue
        if relative not in ready:
            ready.append(relative)
    return ready


def _find_param_allowlist(
    allowlist: MacroAllowlist, role: str, device: str, param: str
) -> Mapping[str, object] | None:
    for item in allowlist.device_params:
        if item["role"] == role and item["device"] == device and item["param"] == param:
            return item
    return None


def _find_send_allowlist(
    allowlist: MacroAllowlist, role: str, send: str
) -> Mapping[str, object] | None:
    for item in allowlist.sends:
        if item["role"] == role and item["send"] == send:
            return item
    return None


def _find_fader_allowlist(
    allowlist: MacroAllowlist, role: str
) -> Mapping[str, object] | None:
    for item in allowlist.faders:
        if item["role"] == role:
            return item
    return None


def _call(tool: str, **args: object) -> dict[str, object]:
    return {"tool": tool, "args": args}


def _check_role_target(
    role: object,
    *,
    resolved: Mapping[str, int],
    missing: list[dict[str, str]],
    snapshot: Mapping[str, Any],
    allowlist: MacroAllowlist,
) -> tuple[str, int, Mapping[str, Any]]:
    if type(role) is not str or role not in ROLE_IDS:
        raise MacroTickError("invalid_role")
    if role in FORBIDDEN_ROLES:
        raise MacroTickError("forbidden_target")
    _role_failure(role, resolved, missing)
    track = _track_for_role(snapshot, allowlist, role, resolved)
    if role not in RETURN_ROLES and _is_forbidden_track(track):
        raise MacroTickError("forbidden_track_type")
    return role, resolved[role], track


def _live_action(move_kind: str) -> WriteAction:
    if move_kind in {"clip_fire", "clip_stop"}:
        return WriteAction.PLAY_REHEARSED_CLIP
    return WriteAction.SET_MUSICAL_PARAMETER


def _parse_mode_file(
    path: str | os.PathLike[str],
    *,
    set_identity: str,
) -> OperatorContextFixture:
    value = _read_tmp_json(
        path,
        limit=MODE_MAX_BYTES,
        code="invalid_mode_file",
        missing_ok=True,
    )
    if value is None:
        raise MacroTickError("mode_file_missing")
    required = {
        "schema",
        "mode",
        "set_name",
        "scratch_authorized",
        "isolated",
        "verified",
        "owner_armed",
        "armed_set_name",
        "current_state",
        "allowlisted_actions",
        "rehearsed_actions",
        "kill_latched",
    }
    if not isinstance(value, dict) or set(value) != required or value["schema"] != MODE_SCHEMA:
        raise MacroTickError("invalid_mode_file")
    if _safe_string(value["set_name"], maximum=256, code="invalid_mode_file") != set_identity:
        raise MacroTickError("mode_set_name_mismatch")
    try:
        mode = OperatingMode(value["mode"])
        current_state = PerformanceState(value["current_state"])
        armed_set_name = value["armed_set_name"]
        if armed_set_name is not None:
            armed_set_name = _safe_string(
                armed_set_name, maximum=256, code="invalid_mode_file"
            )
        allowlisted_names = value["allowlisted_actions"]
        rehearsed_names = value["rehearsed_actions"]
        if (
            not isinstance(allowlisted_names, list)
            or not isinstance(rehearsed_names, list)
            or any(type(item) is not str for item in allowlisted_names + rehearsed_names)
        ):
            raise MacroTickError("invalid_mode_file")
        action_map = {
            "play_rehearsed_clip": WriteAction.PLAY_REHEARSED_CLIP,
            "set_musical_parameter": WriteAction.SET_MUSICAL_PARAMETER,
        }
        if any(item not in action_map for item in allowlisted_names + rehearsed_names):
            raise MacroTickError("invalid_mode_file")
        for field in ("scratch_authorized", "isolated", "verified", "owner_armed", "kill_latched"):
            if type(value[field]) is not bool:
                raise MacroTickError("invalid_mode_file")
        if mode in {OperatingMode.DEVELOPMENT, OperatingMode.REHEARSAL}:
            if value["owner_armed"] or armed_set_name is not None:
                raise MacroTickError("invalid_mode_file")
            target = TargetFixture(
                set_identity,
                TargetRole.SCRATCH_SET,
                owner_authorized=value["scratch_authorized"],
                isolated=value["isolated"],
            )
            show_identity = None
            targets = (target,)
        else:
            target = TargetFixture(
                set_identity,
                TargetRole.SHOW_SET,
                verified=value["verified"],
            )
            show_identity = set_identity
            targets = (target,)
        return OperatorContextFixture(
            mode=mode,
            targets=targets,
            show_target_identity=show_identity,
            owner_armed=value["owner_armed"],
            armed_target_identity=armed_set_name,
            current_state=current_state,
            allowlisted_actions=frozenset(action_map[item] for item in allowlisted_names),
            rehearsed_actions=frozenset(action_map[item] for item in rehearsed_names),
            kill_latched=value["kill_latched"],
        )
    except MacroTickError:
        raise
    except (TypeError, ValueError):
        raise MacroTickError("invalid_mode_file") from None


def _gate_live_move(
    mode_path: str | os.PathLike[str],
    *,
    set_identity: str,
    move_kind: str,
) -> None:
    context = _parse_mode_file(mode_path, set_identity=set_identity)
    action = (
        WriteAction.SCRATCH_WRITE
        if context.mode in {OperatingMode.DEVELOPMENT, OperatingMode.REHEARSAL}
        else _live_action(move_kind)
    )
    decision = evaluate_write(
        context,
        WriteRequest(target_identity=set_identity, action=action),
    )
    if not decision.accepted:
        raise MacroTickError(decision.reason)


def _fresh_frame(summary: object, now_unix: float) -> tuple[dict[str, float] | None, bool]:
    fresh, accepted = _summary_is_fresh(summary, now_unix)
    if not fresh:
        return None, False
    frame = _feature_frame(accepted)
    verified_bpm = verified_tempo_from_summary(summary)
    if verified_bpm is not None:
        frame["verified_tempo_bpm"] = verified_bpm
    return frame or None, True


def _live_bpm(snapshot: Mapping[str, Any]) -> float:
    session = snapshot.get("session")
    if session is not None:
        if not isinstance(session, Mapping):
            raise MacroTickError("invalid_snapshot_tempo")
        raw: object = session.get("tempo")
    else:
        raw = snapshot.get("tempo_bpm", snapshot.get("live_bpm", snapshot.get("tempo")))
    if isinstance(raw, Mapping):
        raw = raw.get("bpm", raw.get("value"))
    return _bounded_number(raw, 20.0, 999.0, "invalid_snapshot_tempo")


def _state_capture_active(state: Mapping[str, Any]) -> bool:
    return _state_flags(state)["capture_active"]


def _state_flags(state: Mapping[str, Any]) -> dict[str, bool]:
    flags = state.get("flags")
    if flags is None:
        flags = {}
    if not isinstance(flags, Mapping):
        raise MacroTickError("invalid_state_flags")
    names = ("frozen", "silenced", "ending", "macro_stale", "capture_active")
    result = {name: False for name in names}
    for name in names:
        value = flags.get(name, False)
        if type(value) is not bool:
            raise MacroTickError("invalid_state_flags")
        result[name] = value
    top_capture = state.get("capture_active")
    if top_capture is not None:
        if type(top_capture) is not bool:
            raise MacroTickError("invalid_capture_flag")
        result["capture_active"] = result["capture_active"] or top_capture
    return result


def _load_operator_config(
    path: str | os.PathLike[str],
    *,
    allow_missing: bool,
) -> TempoSourceConfig | None:
    raw = _read_tmp_json(
        path,
        limit=4 * 1024,
        code="invalid_operator_config",
        missing_ok=allow_missing,
    )
    if raw is None:
        return None
    try:
        return parse_operator_config_json(_json_bytes(raw).decode("utf-8"))
    except TempoSourceConfigError as exc:
        raise MacroTickError(exc.code) from None


def _state_seed(state: Mapping[str, Any]) -> str | None:
    seed = state.get("seed")
    if type(seed) is str and seed and len(seed) <= 128 and not any(
        ord(char) < 0x20 or ord(char) == 0x7F for char in seed
    ):
        return seed
    return None


def _lot_seed(
    config_path: str | os.PathLike[str],
    state: Mapping[str, Any],
) -> str:
    state_seed = _state_seed(state)
    config = _read_tmp_json(
        config_path,
        limit=4 * 1024,
        code="invalid_dissolution_config",
        missing_ok=True,
    )
    if config is not None:
        try:
            parsed = parse_dissolution_config(
                _json_bytes(config).decode("utf-8"),
                default_seed=state_seed or "macro-tick-unset-seed",
            )
        except ValueError:
            raise MacroTickError("invalid_dissolution_config") from None
        if isinstance(config, Mapping) and "seed" in config:
            return parsed.seed
    if state_seed is None:
        raise MacroTickError("seed_missing")
    return state_seed


def _ledger_records(path: str | os.PathLike[str]) -> list[dict[str, Any]]:
    try:
        resolved = _tmp_path(path, must_exist=False)
        if not resolved.exists():
            return []
        if resolved.is_symlink() or not resolved.is_file():
            raise MacroTickError("ledger_unavailable")
        with resolved.open("rb") as source:
            source.seek(0, os.SEEK_END)
            size = source.tell()
            source.seek(max(0, size - MAX_LEDGER_SCAN_BYTES))
            payload = source.read(MAX_LEDGER_SCAN_BYTES)
        if size > MAX_LEDGER_SCAN_BYTES:
            first_newline = payload.find(b"\n")
            if first_newline >= 0:
                payload = payload[first_newline + 1 :]
        lines = payload.decode("utf-8").splitlines()
        records: list[dict[str, Any]] = []
        for line in lines[-4096:]:
            try:
                value = _strict_loads(line, limit=8 * 1024, code="invalid_ledger_line")
            except MacroTickError:
                continue
            if isinstance(value, dict):
                records.append(value)
        return records
    except MacroTickError:
        raise
    except (OSError, UnicodeDecodeError):
        raise MacroTickError("ledger_unavailable") from None


def _last_augury_at(records: list[dict[str, Any]]) -> float | None:
    for record in reversed(records):
        if record.get("kind") != "augury" or record.get("outcome") != "augury":
            continue
        try:
            return _finite_number(record.get("t"), "invalid_ledger_time")
        except MacroTickError:
            continue
    return None


def _checked_fragments(
    allowlist: MacroAllowlist, state: Mapping[str, Any]
) -> list[tuple[float, str]]:
    """Return state-registered fragments that still pass the file checks."""
    records = state.get("fragments_ready")
    if not isinstance(records, list):
        return []
    fragment_root = _resolve_repo_path(
        allowlist.fragment_dir,
        roots=(TMP_ROOT,),
        must_exist=False,
        code="invalid_fragment_dir",
    )
    ready: list[tuple[float, str]] = []
    seen: set[str] = set()
    for item in records:
        if not isinstance(item, Mapping):
            continue
        filename = item.get("path")
        fragment_id = item.get("id")
        created_at = item.get("created_at")
        seconds = item.get("seconds")
        byte_count = item.get("bytes")
        generation = item.get("generation")
        lineage = item.get("lineage")
        playing = item.get("playing")
        try:
            created_at_number = float(created_at)
            seconds_number = float(seconds)
        except (OverflowError, TypeError, ValueError):
            continue
        if (
            type(fragment_id) is not str
            or type(created_at) not in (int, float)
            or not math.isfinite(created_at_number)
            or created_at_number < 0
            or type(seconds) not in (int, float)
            or not math.isfinite(seconds_number)
            or not 0 < seconds_number <= 9.0
            or type(byte_count) is not int
            or not 0 < byte_count <= FRAGMENT_MAX_BYTES
            or type(generation) is not int
            or generation < 0
            or not isinstance(lineage, list)
            or len(lineage) > DEFAULT_RING_SIZE
            or any(type(value) is not int or value < 0 for value in lineage)
            or (lineage and generation != max(lineage) + 1)
            or (not lineage and generation != 0)
            or type(playing) is not bool
        ):
            continue
        if type(filename) is not str:
            continue
        try:
            path, relative = _fragment_file(allowlist, filename)
            if (
                path.stem != fragment_id
                or not is_capture_filename(path.name)
                or relative in seen
            ):
                continue
            expected_source, expected_label = capture_filename_metadata(path.name)
            source, label = item.get("source"), item.get("label")
            if (source is not None or label is not None) and (
                source != expected_source or label != expected_label
            ):
                continue
            actual_seconds, actual_size = check_fragment_file(
                path,
                directory=fragment_root,
                require_24_bit=expected_source == CLEANED_CAPTURE_SOURCE,
            )
        except (MacroTickError, FragmentError, OSError, ValueError):
            continue
        if (
            actual_size != byte_count
            or not math.isclose(actual_seconds, seconds_number, abs_tol=0.05)
        ):
            continue
        ready.append((created_at_number, relative))
        seen.add(relative)
    return sorted(ready, key=lambda entry: (-entry[0], entry[1]))


def _empty_ring_slot(
    snapshot: Mapping[str, Any],
    allowlist: MacroAllowlist,
    resolved: Mapping[str, int],
) -> int | None:
    role = str(allowlist.ring["role"])
    if role not in resolved:
        return None
    try:
        track = _track_for_role(snapshot, allowlist, role, resolved)
        for slot in allowlist.ring["slots"]:
            if not _clip_is_present(track, int(slot)):
                return int(slot)
    except MacroTickError:
        return None
    return None


def _clip_is_explicitly_not_playing(entry: object) -> bool:
    if not isinstance(entry, Mapping):
        return False
    clip = entry.get("clip")
    return (
        entry.get("is_playing") is False
        or entry.get("playing") is False
        or isinstance(clip, Mapping)
        and (clip.get("is_playing") is False or clip.get("playing") is False)
    )


def _oldest_nonplaying_ring_slot(
    snapshot: Mapping[str, Any],
    allowlist: MacroAllowlist,
    resolved: Mapping[str, int],
) -> int | None:
    role = str(allowlist.ring["role"])
    if role not in resolved:
        return None
    oldest: tuple[tuple[int, int, int], int] | None = None
    try:
        track = _track_for_role(snapshot, allowlist, role, resolved)
        for slot_value in allowlist.ring["slots"]:
            slot = int(slot_value)
            entry = _clip_slot_at(track, slot)
            if (
                not _clip_is_present(track, slot)
                or _clip_is_playing(entry)
                or not _clip_is_explicitly_not_playing(entry)
            ):
                continue
            name = _clip_name(entry)
            match = _FRAGMENT_CLIP_NAME.fullmatch(name) if name is not None else None
            if match is None:
                continue
            order = (
                int(match.group("created_at")),
                int(match.group("sequence")),
                slot,
            )
            if oldest is None or order < oldest[0]:
                oldest = (order, slot)
    except MacroTickError:
        return None
    return None if oldest is None else oldest[1]


def _prescribed_augury(
    rupture: str,
    *,
    tick: int,
    region: str,
    state: Mapping[str, Any],
    lot_value: object,
    snapshot: Mapping[str, Any],
    allowlist: MacroAllowlist,
    resolved: Mapping[str, int],
    routing: object,
) -> tuple[list[dict[str, object]], str | None, str | None]:
    """Map one deterministic rupture to the current bounded macro vocabulary."""
    flags = _state_flags(state)
    if flags["ending"]:
        return [], "ending", None
    if flags["frozen"]:
        return [], "frozen", None
    if flags["silenced"]:
        return [], "silenced", None
    if rupture not in RUPTURES:
        return [], "invalid_rupture", None

    reason = f"augury {rupture.replace('_', ' ')}"
    common: dict[str, object] = {
        "mode": "cast",
        "augury_tick": tick,
        "reason": reason,
    }
    if rupture == "silence":
        return [
            {**common, "kind": "cue", "name": "silence"}
        ], None, "After 10 s of silence, resume with a sparser cue on the next tick."
    if rupture == "reveal_line":
        return [{**common, "kind": "cue", "name": "speak"}], None, None
    if rupture == "reverse_index":
        age = _finite_number(
            state.get("age_seconds", 0.0), "invalid_state_region_age"
        )
        if region == "mnemosyne":
            tendency = -1.0 if age < REGION_DURATIONS_SECONDS[region] / 2.0 else 1.0
        else:
            # Kleros holds high; the other non-Mnemosyne trajectories rise
            # toward their region target, including the final grain.
            tendency = 1.0
        return [
            {
                **common,
                "kind": "index_nudge",
                "value": -tendency * allowlist.nudge_max,
            }
        ], None, None
    if rupture == "register_leap":
        allowed = state.get("drone_allowed_pitch_classes")
        if (
            not isinstance(allowed, (list, tuple))
            or not 1 <= len(allowed) <= 6
            or any(type(value) is not int or not 0 <= value <= 11 for value in allowed)
            or len(set(allowed)) != len(allowed)
        ):
            drone_pitch = state.get("drone_pitch_class")
            if type(drone_pitch) is not int or not 0 <= drone_pitch <= 11:
                return [], "pitch_set_unavailable", None
            allowed = [drone_pitch]
        try:
            value = _bounded_number(lot_value, 0.0, 1.0, "invalid_augury_lot")
            rate = AUGURY_RATES[region]
        except (KeyError, MacroTickError):
            return [], "pitch_set_unavailable", None
        if rate <= 0.0:
            return [], "pitch_set_unavailable", None
        semitones = 5 if value < rate / 2.0 else 7
        pitch_classes = sorted(
            {(int(pitch_class) + semitones) % 12 for pitch_class in allowed}
        )
        drone_pitch = state.get("drone_pitch_class")
        if type(drone_pitch) is int and 0 <= drone_pitch <= 11:
            pitch_classes = [pitch for pitch in pitch_classes if pitch != drone_pitch]
            if not pitch_classes:
                pitch_classes = [(drone_pitch + semitones) % 12]
        return [
            {
                **common,
                "kind": "pitch_recast",
                "pitch_classes": pitch_classes,
            }
        ], None, None

    # A fragment return is a Live write, so only prescribe it when the same
    # checks used by validate_moves permit the capture/ring path.
    set_status = check_set(snapshot, routing, allowlist.roles, _recorded_map_version())
    if not set_status.performance_ok or not routing_is_valid(snapshot, routing):
        return [], "set_check_failed", None
    if "capture" in set_status.disabled_layers:
        return [], "capture_layer_disabled", None
    if not _set_identity_present(snapshot, allowlist.set_identity):
        return [], "set_identity_mismatch", None
    slot = _empty_ring_slot(snapshot, allowlist, resolved)
    replacing = False
    if slot is None:
        slot = _oldest_nonplaying_ring_slot(snapshot, allowlist, resolved)
        replacing = slot is not None
    if slot is None:
        if str(allowlist.ring["role"]) not in resolved:
            return [], "ring_track_unavailable", None
        return [], "ring_full_or_unavailable", None
    fragments = _checked_fragments(allowlist, state)
    if not fragments:
        return [], "no_ready_fragment", None
    _created_at, filename = fragments[0]
    return [
        {
            **common,
            **(
                {"reason": f"{reason}; replace oldest non-playing fragment slot"}
                if replacing
                else {}
            ),
            "kind": "fragment_ring",
            "slot": slot,
            "file": filename,
            "warp_mode": "Texture",
            "pitch_coarse": 0,
            "gain": 0.7,
        }
    ], None, None


def _fragment_inventory(allowlist: MacroAllowlist) -> list[dict[str, object]]:
    root = _resolve_repo_path(
        allowlist.fragment_dir,
        roots=(TMP_ROOT,),
        must_exist=False,
        code="invalid_fragment_dir",
    )
    if not root.exists():
        return []
    if root.is_symlink() or not root.is_dir():
        raise MacroTickError("invalid_fragment_dir")
    ready = []
    try:
        for path in root.iterdir():
            if (
                path.is_symlink()
                or not path.is_file()
                or path.suffix.lower() != ".wav"
            ):
                continue
            info = path.stat()
            if 0 < info.st_size <= FRAGMENT_MAX_BYTES:
                ready.append(
                    {
                        "file": path.name[:128],
                        "size": info.st_size,
                        "mtime": round(info.st_mtime, 3),
                    }
                )
    except OSError:
        raise MacroTickError("fragment_directory_unavailable") from None
    # Evicted fragments stay on disk so Live's ring clips keep their files;
    # the brief lists only the newest ones.
    return sorted(
        ready, key=lambda entry: (-float(entry["mtime"]), str(entry["file"]))
    )[:FRAGMENT_INVENTORY_MAX]


def _summary_essentials(summary: object, now_unix: float) -> dict[str, object]:
    fresh_frame, fresh = _fresh_frame(summary, now_unix)
    accepted_source = summary.get("accepted") if isinstance(summary, Mapping) else None
    sources = summary.get("sources") if isinstance(summary, Mapping) else None
    mic_source = sources.get("lottery_in") if isinstance(sources, Mapping) else None
    mic_stalled = (
        mic_source.get("stalled") is True
        if isinstance(mic_source, Mapping)
        else False
    )
    accepted: dict[str, dict[str, object]] = {}
    if isinstance(accepted_source, Mapping):
        for name in ("tempo", "pitch_class", "loudness", "brightness", "density"):
            entry = accepted_source.get(name)
            if isinstance(entry, Mapping) and set(entry) == {"value", "confidence"}:
                try:
                    confidence = _bounded_number(
                        entry["confidence"], 0.0, 1.0, "invalid_summary"
                    )
                    value = entry["value"]
                    if value is not None:
                        value = _finite_number(value, "invalid_summary")
                    accepted[name] = {"value": value, "confidence": confidence}
                except MacroTickError:
                    continue
    raw_output = summary.get("output") if isinstance(summary, Mapping) else None
    output: dict[str, object] = {}
    if isinstance(raw_output, Mapping):
        output["fresh"] = raw_output.get("fresh") is True
        for key in ("loudness_db", "brightness_hz", "observed_at_unix"):
            value = raw_output.get(key)
            if value is None:
                output[key] = None
            else:
                try:
                    output[key] = _finite_number(value, "invalid_summary")
                except MacroTickError:
                    output[key] = None
    return {
        "fresh": fresh,
        "accepted": accepted if fresh else {},
        "output": output,
        "frame_available": fresh_frame is not None,
        "mic_stalled": mic_stalled,
    }


def _brief_room(summary: object, *, summary_fresh: bool) -> dict[str, object]:
    raw = summary.get("room") if isinstance(summary, Mapping) else None
    output = summary.get("output") if isinstance(summary, Mapping) else None
    if (
        not summary_fresh
        or not isinstance(summary, Mapping)
        or summary.get("schema") != "euterpe.feature-summary/4"
        or not isinstance(raw, Mapping)
        or raw.get("fresh") is not True
        or not isinstance(output, Mapping)
        or output.get("fresh") is not True
    ):
        return {"fresh": False, "damping": None, "loudness_ratio": None}
    try:
        damping = _bounded_number(raw.get("damping"), 0.0, 1.0, "invalid_summary")
        ratio = _bounded_number(
            raw.get("loudness_ratio_db"), -126.0, 126.0, "invalid_summary"
        )
        confidence = _bounded_number(
            raw.get("confidence"), 0.5, 1.0, "invalid_summary"
        )
        output_brightness = _bounded_number(
            output.get("brightness_hz"), 0.0, 24_000.0, "invalid_summary"
        )
        output_loudness = _bounded_number(
            output.get("loudness_db"), -120.0, 6.0, "invalid_summary"
        )
        observed_at = _finite_number(
            output.get("observed_at_unix"), "invalid_summary"
        )
    except MacroTickError:
        return {"fresh": False, "damping": None, "loudness_ratio": None}
    if output_loudness <= -60.0 or output_brightness <= 0.0 or observed_at < 0:
        return {"fresh": False, "damping": None, "loudness_ratio": None}
    del confidence
    return {"fresh": True, "damping": damping, "loudness_ratio": ratio}


def _brief_self_echo(state: Mapping[str, Any]) -> dict[str, object]:
    raw = state.get("self_echo")
    if not isinstance(raw, Mapping):
        return {"active": False, "seconds": 0.0, "confidence": 0.0}
    try:
        seconds = _bounded_number(raw.get("seconds", 0.0), 0.0, 1_000_000.0, "invalid_self_echo")
        confidence = _bounded_number(
            raw.get("confidence", 0.0), 0.0, 1.0, "invalid_self_echo"
        )
    except MacroTickError:
        return {"active": False, "seconds": 0.0, "confidence": 0.0}
    active = raw.get("active") is True
    if not active:
        seconds = 0.0
        confidence = 0.0
    return {"active": active, "seconds": seconds, "confidence": confidence}


def _lock_escape_since_macro_tick(
    records: list[dict[str, Any]],
    state: Mapping[str, Any],
) -> bool:
    last_tick_value = state.get("last_macro_tick_monotonic")
    try:
        last_tick = (
            None
            if last_tick_value is None
            else _finite_number(last_tick_value, "invalid_state_time")
        )
    except MacroTickError:
        return False
    if last_tick is None:
        return False
    for record in reversed(records):
        if record.get("kind") != "status" or record.get("event") != "lock-escape":
            continue
        try:
            escaped_at = _finite_number(record.get("t"), "invalid_ledger_time")
        except MacroTickError:
            continue
        return escaped_at >= last_tick
    return False


def _record_damping_mode_choice(
    ledger_path: str | os.PathLike[str],
    records: list[dict[str, Any]],
    *,
    region: str,
    mode: str,
    tick: int,
    now_unix: float,
) -> None:
    previous = next(
        (
            record
            for record in reversed(records)
            if record.get("kind") == "status"
            and record.get("event") == "damping-mode"
        ),
        None,
    )
    if previous is not None and previous.get("region") == region and previous.get("mode") == mode:
        return
    _append_ledger(
        _chance_ledger(ledger_path),
        "status",
        {
            "t": now_unix,
            "tick": tick,
            "event": "damping-mode",
            "region": region,
            "mode": mode,
        },
    )


def _resolved_current_values(
    snapshot: Mapping[str, Any],
    allowlist: MacroAllowlist,
    resolved: Mapping[str, int],
) -> dict[str, object]:
    current: dict[str, object] = {"device_params": [], "sends": [], "faders": []}
    for item in allowlist.device_params:
        role = str(item["role"])
        value = None
        if role in resolved:
            track = _track_for_role(snapshot, allowlist, role, resolved)
            found = _device_param_current(track, str(item["device"]), str(item["param"]))
            if found is not None:
                value = found[1]
        current["device_params"].append(
            {
                "role": role,
                **({"track_type": "return"} if role in RETURN_ROLES else {}),
                "device": item["device"],
                "param": item["param"],
                "value": value,
            }
        )
    for item in allowlist.sends:
        role = str(item["role"])
        value = None
        if role in resolved:
            value = _send_current(
                _track_for_role(snapshot, allowlist, role, resolved),
                str(item["send"]),
            )
        current["sends"].append({"role": role, "send": item["send"], "value": value})
    for item in allowlist.faders:
        role = str(item["role"])
        value = None
        if role in resolved:
            value = _fader_current(_track_for_role(snapshot, allowlist, role, resolved))
        current["faders"].append({"role": role, "value": value})
    return current


def _vocabulary(
    allowlist: MacroAllowlist,
    resolved: Mapping[str, int],
    current_values: Mapping[str, object],
    live_bpm: float,
) -> dict[str, object]:
    current_param = {
        (item["role"], item["device"], item["param"]): item["value"]
        for item in current_values["device_params"]  # type: ignore[index]
    }
    current_send = {
        (item["role"], item["send"]): item["value"]
        for item in current_values["sends"]  # type: ignore[index]
    }
    current_fader = {
        item["role"]: item["value"]
        for item in current_values["faders"]  # type: ignore[index]
    }
    gesture_roles = allowlist.gestures["roles"]
    assert isinstance(gesture_roles, tuple)
    gesture_targets: list[dict[str, object]] = []
    for role in gesture_roles:
        fader = _find_fader_allowlist(allowlist, role)
        if fader is not None:
            gesture_targets.append(
                {
                    "role": role,
                    "target": "volume",
                    "min": 0.0,
                    "max": fader["ceiling"],
                    "current": current_fader.get(role),
                    "enabled": role in resolved,
                }
            )
        for item in allowlist.device_params:
            if item["role"] != role:
                continue
            gesture_targets.append(
                {
                    "role": role,
                    "target": {"device": item["device"], "param": item["param"]},
                    "min": item["min"],
                    "max": item["max"],
                    "current": current_param[(item["role"], item["device"], item["param"])],
                    "enabled": role in resolved,
                }
            )
    return {
        "device_params": [
            {
                "role": item["role"],
                **({"track_type": "return"} if item["role"] in RETURN_ROLES else {}),
                "device": item["device"],
                "param": item["param"],
                "min": item["min"],
                "max": item["max"],
                "max_step": item["max_step"],
                "current": current_param[(item["role"], item["device"], item["param"])],
                "enabled": item["role"] in resolved,
            }
            for item in allowlist.device_params
        ],
        "sends": [
            {
                "role": item["role"],
                "send": item["send"],
                "min": item["min"],
                "max": item["max"],
                "max_step": item["max_step"],
                "current": current_send[(item["role"], item["send"])],
                "enabled": item["role"] in resolved,
            }
            for item in allowlist.sends
        ],
        "faders": [
            {
                "role": item["role"],
                "ceiling": item["ceiling"],
                "max_up_step": item["max_up_step"],
                "current": current_fader[item["role"]],
                "enabled": item["role"] in resolved,
            }
            for item in allowlist.faders
        ],
        "gestures": {
            "roles": list(gesture_roles),
            "scene_name": allowlist.gestures["scene_name"],
            "min_beats": allowlist.gestures["min_beats"],
            "max_beats": allowlist.gestures["max_beats"],
            "live_bpm": live_bpm,
            "seconds_to_beats": "seconds * live_bpm / 60",
            "targets": gesture_targets,
        },
        "clip_roles": [role for role in allowlist.clip_roles if role in resolved],
        "rhythm_roles": [role for role in allowlist.rhythm_roles if role in resolved],
        "fragment_ring": {
            "role": allowlist.ring["role"],
            "slots": list(allowlist.ring["slots"]),
            "enabled": allowlist.ring["role"] in resolved,
            "max_bytes": FRAGMENT_MAX_BYTES,
        },
        "tempo_range": list(allowlist.tempo_range),
        "tempo_follow": {"computed_only": True},
        "nudge_max": allowlist.nudge_max,
        "palette_layers": list(ROTATION_LAYERS),
        "pitch_recast": {
            "pitch_classes": "unique integers 0-11",
            "min_items": 1,
            "max_items": 6,
        },
        "cue_names": sorted(MACRO_CUES),
        "text": {
            "schema": TEXT_QUEUE_SCHEMA,
            "max_entries": 8,
            "max_entry_json_bytes": 300,
        },
        "decision_modes": ["considered", "cast"],
        "max_moves": MAX_MOVES,
    }


def _compact_sampler_state(value: object) -> dict[str, object] | None:
    """Project bounded sampler readiness and counters into the macro brief."""
    if not isinstance(value, Mapping):
        return None
    slots: dict[str, dict[str, object]] = {}
    for slot_name in SAMPLER_SLOT_IDS:
        slot = value.get(slot_name)
        if not isinstance(slot, Mapping):
            continue
        compact: dict[str, object] = {}
        ready = slot.get("ready")
        generation = slot.get("generation")
        if type(ready) is bool:
            compact["ready"] = ready
        if type(generation) is int and 0 <= generation <= (1 << 31) - 1:
            compact["generation"] = generation
        if compact:
            slots[slot_name] = compact
    result: dict[str, object] = {"slots": slots}
    counters = value.get("counters")
    if isinstance(counters, Mapping):
        compact_counters: dict[str, dict[str, int]] = {}
        for name in ("triggered", "suppressed"):
            source = counters.get(name)
            if not isinstance(source, Mapping):
                continue
            values: dict[str, int] = {}
            for channel in ("2", "4", "6"):
                count = source.get(channel)
                if type(count) is int and 0 <= count <= (1 << 31) - 1:
                    values[channel] = count
            if values:
                compact_counters[name] = values
        if compact_counters:
            result["counters"] = compact_counters
    return result


def build_brief(
    *,
    snapshot: Mapping[str, Any],
    state: Mapping[str, Any],
    summary: object,
    allowlist: MacroAllowlist,
    operator_config: TempoSourceConfig | None,
    tick: int,
    config_path: str | os.PathLike[str] = DEFAULT_CONFIG,
    ledger_path: str | os.PathLike[str] = DEFAULT_LEDGER,
    voice_state_path: str | os.PathLike[str] = DEFAULT_VOICE_STATE,
    now_unix: float | None = None,
    routing: object = None,
) -> dict[str, object]:
    """Return a compact brief, trimming audio inventories before enforcing 32 KiB."""
    now = time.time() if now_unix is None else _finite_number(now_unix, "invalid_clock")
    if type(tick) is not int or not 0 <= tick <= (1 << 31) - 1:
        raise MacroTickError("invalid_tick")
    resolved, missing = resolve_roles(snapshot, allowlist)
    current = _resolved_current_values(snapshot, allowlist, resolved)
    flags = _state_flags(state)
    rotations = state.get("rotations", {})
    if not isinstance(rotations, Mapping):
        rotations = {}
    rotations_compact = {}
    for layer in ROTATION_LAYERS:
        rotation = rotations.get(layer)
        if isinstance(rotation, Mapping):
            rotations_compact[layer] = {
                key: rotation.get(key)
                for key in ("theta", "level", "phase")
                if type(rotation.get(key)) in (int, float)
                and math.isfinite(float(rotation[key]))
            }
    status = state.get("status", [])
    if isinstance(status, str):
        status = [status]
    if not isinstance(status, list):
        status = []
    status = [entry[:80] for entry in status[:8] if type(entry) is str]
    if not status:
        status = ["macro-stale" if flags.get("macro_stale") else "ready"]
    runaway = state.get("runaway", {})
    if not isinstance(runaway, Mapping):
        runaway = {}
    runaway_compact: dict[str, object] = {}
    for key in ("factor", "alert", "reason"):
        value = runaway.get(key)
        if type(value) in (int, float, bool):
            runaway_compact[key] = value
        elif type(value) is str:
            runaway_compact[key] = value[:80]
    live_bpm = _live_bpm(snapshot)
    capture_active = _state_capture_active(state)
    if operator_config is None:
        tempo_config = TempoSourceConfig(tempo_source="measured")
        tempo_decision = decide_tempo(
            tempo_config, None, live_bpm, capture_active=capture_active,
            bpm_range=allowlist.tempo_range,
        )
        operator_status = "missing"
    else:
        tempo_decision = decide_tempo(
            operator_config, summary if isinstance(summary, Mapping) else None,
            live_bpm, capture_active=capture_active, bpm_range=allowlist.tempo_range,
        )
        operator_status = "loaded"

    frame, frame_fresh = _fresh_frame(summary, now)
    summary_essentials = _summary_essentials(summary, now)
    cutups_ready = _voice_cutups_ready(voice_state_path)
    try:
        seed: str | None = _lot_seed(config_path, state)
    except MacroTickError as exc:
        if exc.code != "seed_missing":
            raise
        # A brief is still useful for an older meso state that omitted its
        # transient seed. Do not invent a seed or record an unreplayable lot.
        seed = None
    records = _ledger_records(ledger_path)
    last_augury = _last_augury_at(records)
    region = state.get("region")
    if type(region) is not str:
        region = "kleros"
    damping_mode = DAMPING_MODES.get(region, "embrace")
    lock_escape = _lock_escape_since_macro_tick(records, state)
    _record_damping_mode_choice(
        ledger_path,
        records,
        region=region,
        mode=damping_mode,
        tick=tick,
        now_unix=now,
    )
    if seed is None:
        augury = None
    else:
        try:
            augury = cast_augury(seed, tick, frame if frame_fresh else None, region, now, last_augury)
        except ValueError:
            raise MacroTickError("invalid_state_region") from None

    augury_existing = next(
        (
            record
            for record in reversed(records)
            if record.get("kind") == "augury"
            and record.get("tick") == tick
            and type(record.get("outcome")) is str
            and record.get("outcome") in {"none", "suppressed", "augury"}
        ),
        None,
    ) if seed is not None else None
    prescribed_moves: list[dict[str, object]] = []
    unavailable_reason: str | None = None
    resume_hint: str | None = None
    if augury is not None and augury.outcome == "augury":
        prescribed_moves, unavailable_reason, resume_hint = _prescribed_augury(
            str(augury.rupture),
            tick=tick,
            region=region,
            state=state,
            lot_value=augury.lot.value,
            snapshot=snapshot,
            allowlist=allowlist,
            resolved=resolved,
            routing=routing,
        )
    if augury is not None and augury_existing is None:
        augury_record: dict[str, object] = {
            "t": now,
            "tick": tick,
            "outcome": augury.outcome,
            "rupture": augury.rupture,
            "value": augury.lot.value,
            "frame_key": augury.lot.frame_key,
            "seed_only": augury.lot.seed_only,
        }
        if augury.outcome == "augury":
            augury_record["prescribed_moves"] = prescribed_moves
            if unavailable_reason is not None:
                augury_record["unavailable_reason"] = unavailable_reason
            if resume_hint is not None:
                augury_record["resume_hint"] = resume_hint
        _append_ledger(_chance_ledger(ledger_path), "augury", augury_record)
    if augury_existing is not None:
        augury_brief: dict[str, object] = {
            "outcome": augury_existing.get("outcome"),
            "rupture": augury_existing.get("rupture"),
            "value": augury_existing.get("value"),
            "seed_only": augury_existing.get("seed_only"),
        }
        stored_moves = augury_existing.get("prescribed_moves")
        if (
            isinstance(stored_moves, list)
            and len(stored_moves) <= MAX_MOVES
            and all(isinstance(move, Mapping) for move in stored_moves)
        ):
            augury_brief["prescribed_moves"] = [
                dict(move) for move in stored_moves if isinstance(move, Mapping)
            ]
        if type(augury_existing.get("unavailable_reason")) is str:
            augury_brief["unavailable_reason"] = augury_existing[
                "unavailable_reason"
            ]
        if type(augury_existing.get("resume_hint")) is str:
            augury_brief["resume_hint"] = augury_existing["resume_hint"]
    elif augury is not None:
        augury_brief = {
            "outcome": augury.outcome,
            "rupture": augury.rupture,
            "value": augury.lot.value,
            "seed_only": augury.lot.seed_only,
        }
        if augury.outcome == "augury":
            augury_brief["prescribed_moves"] = prescribed_moves
            if unavailable_reason is not None:
                augury_brief["unavailable_reason"] = unavailable_reason
            if resume_hint is not None:
                augury_brief["resume_hint"] = resume_hint
    else:
        augury_brief = {"outcome": "unavailable", "reason": "seed_missing"}

    state_compact = {
        "index": state.get("index"),
        "region": region,
        "flags": flags,
        "status": status,
        "density_bias": state.get("density_bias", 0.0),
        "rotations": rotations_compact,
    }
    sampler_state = _compact_sampler_state(state.get("sampler"))
    if sampler_state is not None:
        state_compact["sampler"] = sampler_state
    all_fragments = _fragment_inventory(allowlist)
    payload: dict[str, object] = {
        "schema": "euterpe.macro-brief/1",
        "tick": tick,
        "state": state_compact,
        "summary": summary_essentials,
        "mic_stalled": summary_essentials["mic_stalled"],
        "room": _brief_room(summary, summary_fresh=frame_fresh),
        "self_echo": _brief_self_echo(state),
        "damping_mode": damping_mode,
        "runaway": runaway_compact,
        "resolved_roles": resolved,
        "missing_roles": missing,
        "current_values": current,
        "tempo": {
            "action": tempo_decision.action,
            "target": tempo_decision.target,
            "new_bpm": tempo_decision.new_bpm,
            "source": tempo_decision.source,
            "operator_config": operator_status,
        },
        "fragments_ready": all_fragments,
        "cutups_ready": cutups_ready,
        "augury": augury_brief,
        "move_vocabulary": _vocabulary(allowlist, resolved, current, live_bpm),
        "set_identity_ok": _set_identity_present(snapshot, allowlist.set_identity),
        "set_check": _set_check(snapshot, allowlist, routing),
    }
    if lock_escape:
        payload["suggest"] = "recast_pitch_set"
    # The 32 KiB cap is applied after dropping the oldest inventory entries.
    inventory = payload["fragments_ready"]
    assert isinstance(inventory, list)
    original_count = len(inventory)
    while True:
        truncated = original_count - len(inventory)
        if truncated:
            payload["fragments_truncated"] = truncated
        else:
            payload.pop("fragments_truncated", None)
        if len(_json_bytes(payload)) <= BRIEF_MAX_BYTES:
            break
        if not inventory:
            raise MacroTickError("brief_too_large")
        inventory.pop()
    return payload


def _append_rejection(
    ledger_path: str | os.PathLike[str],
    *,
    tick: int,
    move_index: int,
    code: str,
    now_unix: float,
    phase: str = "validate",
) -> None:
    _append_ledger(
        _chance_ledger(ledger_path),
        "rejected",
        {
            "t": now_unix,
            "tick": tick,
            "move_index": move_index,
            "code": code[:80],
            "phase": phase,
        },
    )


def _append_ledger(ledger: ChanceLedger, kind: str, record: Mapping[str, object]) -> None:
    if not ledger.append(kind, record):
        raise MacroTickError("ledger_write_failed")


def _append_proposal(
    ledger: ChanceLedger,
    *,
    tick: int,
    move_index: int,
    move: Mapping[str, object],
    mode: str,
    analysis_frame: Mapping[str, float] | None,
    now_unix: float,
) -> None:
    record: dict[str, object] = {
        "t": now_unix,
        "tick": tick,
        "move_index": move_index,
        "mode": mode,
        "move_kind": move.get("kind"),
        "reason": move.get("reason"),
        "lot_tick": move.get("lot_tick", tick) if mode == "cast" else None,
        "proposal": dict(move),
        "analysis_frame": dict(analysis_frame) if analysis_frame is not None else None,
    }
    if len(_json_bytes(record)) > 7 * 1024:
        raise MacroTickError("ledger_record_too_large")
    _append_ledger(ledger, "considered" if mode == "considered" else "lot", record)


def _chance_ledger(path: str | os.PathLike[str]) -> ChanceLedger:
    ledger_file = _tmp_path(path, must_exist=False)
    try:
        ledger_file.parent.mkdir(parents=True, exist_ok=True)
    except OSError:
        raise MacroTickError("ledger_unavailable") from None
    return ChanceLedger(ledger_file)


def _validate_move(
    move: Mapping[str, object],
    *,
    snapshot: Mapping[str, Any],
    state: Mapping[str, Any],
    summary: object,
    allowlist: MacroAllowlist,
    resolved: Mapping[str, int],
    missing: list[dict[str, str]],
    mode_path: str | os.PathLike[str],
    operator_config_path: str | os.PathLike[str],
    tempo_config: TempoSourceConfig | None,
    live_bpm: float,
    now_unix: float,
    cue_holds: bool,
) -> tuple[str, list[dict[str, object]], dict[str, object] | None]:
    kind, _fields = _move_fields(move)
    mode, _reason = _move_mode_reason(move)
    role = move.get("role")
    if type(role) is str and role in RETURN_ROLES and kind != "device_param":
        raise MacroTickError("return_track_device_params_only")
    if kind in LIVE_MOVE_KINDS and not _set_identity_present(
        snapshot, allowlist.set_identity
    ):
        raise MacroTickError("set_identity_mismatch")
    if kind == "device_param":
        role = move.get("role")
        device = move.get("device")
        param = move.get("param")
        if type(role) is str and role in FORBIDDEN_ROLES:
            raise MacroTickError("forbidden_target")
        if _is_forbidden_device_param(role, device, param):
            raise MacroTickError("forbidden_target")
        if type(role) is not str or type(device) is not str or type(param) is not str:
            raise MacroTickError("invalid_move_schema")
        item = _find_param_allowlist(allowlist, role, device, param)
        if item is None:
            raise MacroTickError("parameter_not_allowlisted")
        _r, track_index, track = _check_role_target(
            role, resolved=resolved, missing=missing, snapshot=snapshot, allowlist=allowlist
        )
        found = _device_param_current(track, device, param)
        if found is None:
            raise MacroTickError("current_value_unknown")
        device_index, current = found
        value = _finite_number(move["value"], "invalid_parameter_value")
        if not float(item["min"]) <= value <= float(item["max"]):
            raise MacroTickError("value_out_of_bounds")
        if abs(value - current) > float(item["max_step"]) + 1e-9:
            raise MacroTickError("step_out_of_bounds")
        call_args: dict[str, object] = {
            "track_index": track_index,
            "device_index": device_index,
            "values": {param: value},
        }
        if role in RETURN_ROLES:
            call_args["track_type"] = "return"
        call = _call("set_device_parameters", **call_args)
    elif kind == "send":
        role, send = move.get("role"), move.get("send")
        if type(role) is str and role in FORBIDDEN_ROLES:
            raise MacroTickError("forbidden_target")
        item = _find_send_allowlist(allowlist, role, send) if type(role) is str and type(send) is str else None
        if item is None:
            raise MacroTickError("send_not_allowlisted")
        _r, track_index, track = _check_role_target(
            role, resolved=resolved, missing=missing, snapshot=snapshot, allowlist=allowlist
        )
        current = _send_current(track, send)
        if current is None:
            raise MacroTickError("current_value_unknown")
        value = _finite_number(move["value"], "invalid_send_value")
        if not float(item["min"]) <= value <= float(item["max"]):
            raise MacroTickError("value_out_of_bounds")
        if abs(value - current) > float(item["max_step"]) + 1e-9:
            raise MacroTickError("step_out_of_bounds")
        call = _call(
            "set_track_send",
            track_index=track_index,
            send_index=SEND_NAMES.index(send),
            value=value,
        )
    elif kind == "fader":
        role = move.get("role")
        if type(role) is str and role in FORBIDDEN_ROLES:
            raise MacroTickError("forbidden_target")
        item = _find_fader_allowlist(allowlist, role) if type(role) is str else None
        if item is None:
            raise MacroTickError("fader_not_allowlisted")
        _r, track_index, track = _check_role_target(
            role, resolved=resolved, missing=missing, snapshot=snapshot, allowlist=allowlist
        )
        current = _fader_current(track)
        if current is None:
            raise MacroTickError("current_value_unknown")
        value = _finite_number(move["value"], "invalid_fader_value")
        if not 0.0 <= value <= float(item["ceiling"]):
            raise MacroTickError("fader_value_out_of_bounds")
        if value > current and value - current > float(item["max_up_step"]) + 1e-9:
            raise MacroTickError("fader_up_step_out_of_bounds")
        call = _call("set_track_volume", track_index=track_index, volume=value)
    elif kind == "gesture":
        role = move.get("role")
        gesture_roles = allowlist.gestures["roles"]
        if type(role) is not str or role not in gesture_roles:
            raise MacroTickError("gesture_role_not_allowlisted")
        _r, track_index, track = _check_role_target(
            role, resolved=resolved, missing=missing, snapshot=snapshot, allowlist=allowlist
        )
        if track.get("is_midi_track") is not True:
            raise MacroTickError("gesture_track_not_midi")
        carrier_slot = _gesture_scene_slot(
            snapshot, str(allowlist.gestures["scene_name"])
        )
        slot_entry = _clip_slot_at(track, carrier_slot)
        slot_present = _clip_is_present(track, carrier_slot)
        if slot_present and _clip_name(slot_entry) != "EUT gesture":
            raise MacroTickError("gesture_slot_occupied")
        if _gesture_track_busy(track, carrier_slot):
            raise MacroTickError("gesture_track_busy")

        target = move.get("target")
        device_name: str | None = None
        param_name: str | None = None
        device_index: int | None = None
        parameter_index: int | None = None
        mixer_parameter = False
        if target == "volume":
            fader = _find_fader_allowlist(allowlist, role)
            if fader is None:
                raise MacroTickError("fader_not_allowlisted")
            minimum = 0.0
            maximum = float(fader["ceiling"])
            start = _fader_current(track)
            if start is None:
                raise MacroTickError("current_value_unknown")
            mixer_parameter = True
        elif isinstance(target, Mapping) and set(target) == {"device", "param"}:
            device_name = _safe_string(
                target["device"], maximum=80, code="invalid_gesture_target"
            )
            param_name = _safe_string(
                target["param"], maximum=80, code="invalid_gesture_target"
            )
            item = _find_param_allowlist(allowlist, role, device_name, param_name)
            if item is None:
                raise MacroTickError("parameter_not_allowlisted")
            minimum = float(item["min"])
            maximum = float(item["max"])
            device_index, parameter_index, start = _device_param_details(
                track, device_name, param_name
            )
        else:
            raise MacroTickError("invalid_gesture_target")

        to_value = _finite_number(move.get("to"), "invalid_gesture_value")
        if not minimum <= to_value <= maximum:
            raise MacroTickError("gesture_value_out_of_bounds")
        beats = move.get("beats")
        if (
            type(beats) is not int
            or not int(allowlist.gestures["min_beats"])
            <= beats
            <= int(allowlist.gestures["max_beats"])
        ):
            raise MacroTickError("gesture_beats_out_of_bounds")
        shape = move.get("shape")
        if type(shape) is not str or shape not in {"ramp", "swell"}:
            raise MacroTickError("invalid_gesture_shape")
        if shape == "ramp":
            points = [{"time": 0, "value": start}, {"time": beats, "value": to_value}]
        else:
            points = [
                {"time": 0, "value": start},
                {"time": beats / 2, "value": to_value},
                {"time": beats, "value": start},
            ]
        calls: list[dict[str, object]] = []
        if slot_present:
            calls.append(
                _call("delete_clip", track_index=track_index, clip_index=carrier_slot)
            )
        calls.extend(
            [
                _call(
                    "create_clip",
                    track_index=track_index,
                    clip_index=carrier_slot,
                    length=beats,
                ),
                _call(
                    "set_clip_name",
                    track_index=track_index,
                    clip_index=carrier_slot,
                    name="EUT gesture",
                ),
                _call(
                    "set_clip_loop",
                    track_index=track_index,
                    clip_index=carrier_slot,
                    looping=False,
                ),
            ]
        )
        automation_args: dict[str, object] = {
            "track_index": track_index,
            "clip_index": carrier_slot,
            "points": points,
            "interpolation": "linear",
            "resolution": 0.25,
            "clear_first": True,
        }
        if mixer_parameter:
            automation_args["mixer_parameter"] = "volume"
        else:
            assert (
                device_name is not None
                and param_name is not None
                and device_index is not None
                and parameter_index is not None
            )
            automation_args["device_index"] = device_index
            automation_args["parameter_index"] = parameter_index
        calls.extend(
            [
                _call("set_clip_automation", **automation_args),
                _call(
                    "fire_clip",
                    track_index=track_index,
                    clip_index=carrier_slot,
                ),
            ]
        )
        call = calls
    elif kind in {"clip_fire", "clip_stop"}:
        role = move.get("role")
        if type(role) is str and role in FORBIDDEN_ROLES:
            raise MacroTickError("forbidden_target")
        if type(role) is not str or role not in allowlist.clip_roles:
            raise MacroTickError("clip_role_not_allowlisted")
        _r, track_index, track = _check_role_target(
            role, resolved=resolved, missing=missing, snapshot=snapshot, allowlist=allowlist
        )
        clip_index = _check_clip_index(track, move.get("clip_index"))
        if role == allowlist.ring["role"] and clip_index not in allowlist.ring["slots"]:
            raise MacroTickError("ring_slot_not_allowlisted")
        tool = "fire_clip" if kind == "clip_fire" else "stop_clip"
        call = _call(tool, track_index=track_index, clip_index=clip_index)
    elif kind == "rhythm":
        role = move.get("role")
        if type(role) is str and role in FORBIDDEN_ROLES:
            raise MacroTickError("forbidden_target")
        if type(role) is not str or role not in allowlist.rhythm_roles:
            raise MacroTickError("rhythm_role_not_allowlisted")
        _r, track_index, track = _check_role_target(
            role, resolved=resolved, missing=missing, snapshot=snapshot, allowlist=allowlist
        )
        clip_index = _check_clip_index(track, move.get("clip_index"))
        rotation_spec = move["rotation"]
        if type(rotation_spec) is str and rotation_spec in {"golden", "cedra", "silver"}:
            rotation_name = rotation_spec
            try:
                theta = resolve_rotation(rotation_spec)
            except (ValueError, TypeError):
                raise MacroTickError("invalid_rotation") from None
        else:
            try:
                theta = resolve_rotation(
                    float(rotation_spec) if type(rotation_spec) is str else rotation_spec
                )  # type: ignore[arg-type]
            except (ValueError, TypeError, OverflowError):
                raise MacroTickError("invalid_rotation") from None
            rotation_name = str(rotation_spec) if type(rotation_spec) is str else str(theta)
        note = move.get("note", _RHYTHM_DEFAULT_NOTES[role])
        if type(note) is not int or not 0 <= note <= 127:
            raise MacroTickError("invalid_note")
        density = _bounded_number(move["density"], 0.0, 1.0, "invalid_density")
        phase = _bounded_number(move["phase"], 0.0, 1.0, "invalid_phase")
        if phase == 1.0:
            raise MacroTickError("invalid_phase")
        steps_per_bar = move["steps_per_bar"]
        if type(steps_per_bar) is not int or not 1 <= steps_per_bar <= MAX_STEPS_PER_BAR:
            raise MacroTickError("invalid_steps_per_bar")
        args: dict[str, object] = {
            "track_index": track_index,
            "clip_index": clip_index,
            "role": str(note),
            "steps_per_bar": steps_per_bar,
            "density": density,
            "rotation": rotation_name,
            "phase": phase,
            "velocity_low": 50,
            "velocity_high": 95,
            "replace": True,
        }
        if "length_steps" in move:
            length_steps = move["length_steps"]
            if (
                type(length_steps) is not int
                or not 1 <= length_steps <= 2000
                or length_steps not in near_periods(theta, max_denominator=2000)
            ):
                raise MacroTickError("invalid_near_period")
            args["length_steps"] = length_steps
        else:
            bars = move["bars"]
            if type(bars) is not int or not 1 <= bars <= MAX_RHYTHM_BARS:
                raise MacroTickError("invalid_bars")
            args["bars"] = bars
        call = [
            {"tool": "quasiperiodic_rhythm", "args": args},
            _call("fire_clip", track_index=track_index, clip_index=clip_index),
        ]
    elif kind == "humanize":
        role = move.get("role")
        if type(role) is str and role in FORBIDDEN_ROLES:
            raise MacroTickError("forbidden_target")
        if type(role) is not str or role not in allowlist.rhythm_roles:
            raise MacroTickError("rhythm_role_not_allowlisted")
        _r, track_index, track = _check_role_target(
            role, resolved=resolved, missing=missing, snapshot=snapshot, allowlist=allowlist
        )
        clip_index = _check_clip_index(track, move.get("clip_index"))
        phase = _bounded_number(move["phase"], 0.0, 1.0, "invalid_phase")
        drift_bars = move["drift_bars"]
        if phase == 1.0 or type(drift_bars) is not int or not 8 <= drift_bars <= 47:
            raise MacroTickError("invalid_humanize_range")
        operation = {
            "op": "humanize_structured",
            **_HUMANIZE_DEFAULTS,
            "drift_bars": drift_bars,
            "phase": phase,
        }
        call = _call(
            "transform_clip",
            track_index=track_index,
            clip_index=clip_index,
            operations=[operation],
        )
    elif kind == "fragment_ring":
        slot = move.get("slot")
        if type(slot) is not int or slot not in allowlist.ring["slots"]:
            raise MacroTickError("ring_slot_not_allowlisted")
        role = str(allowlist.ring["role"])
        _r, track_index, track = _check_role_target(
            role, resolved=resolved, missing=missing, snapshot=snapshot, allowlist=allowlist
        )
        path, _relative = _fragment_file(allowlist, move.get("file"))
        warp_mode = move.get("warp_mode")
        if type(warp_mode) is not str or warp_mode not in {"Texture", "Tones"}:
            raise MacroTickError("invalid_warp_mode")
        api_warp_mode = {"Texture": "texture", "Tones": "tones"}[str(warp_mode)]
        pitch = move.get("pitch_coarse")
        if type(pitch) is not int or not -24 <= pitch <= 24:
            raise MacroTickError("invalid_pitch_coarse")
        gain = _bounded_number(move.get("gain"), 0.0, 1.0, "invalid_clip_gain")
        present = _clip_is_present(track, slot)
        calls: list[dict[str, object]] = []
        if present:
            calls.append(_call("delete_clip", track_index=track_index, clip_index=slot))
        calls.append(_call("create_audio_clip", track_index=track_index, clip_index=slot, path=str(path)))
        calls.append(
            _call(
                "set_clip_warp",
                track_index=track_index,
                clip_index=slot,
                warping=True,
                warp_mode=api_warp_mode,
                pitch_coarse=pitch,
                gain=gain,
            )
        )
        call = calls
    elif kind == "tempo_follow":
        if tempo_config is None:
            raise MacroTickError("operator_config_missing")
        decision = decide_tempo(
            tempo_config,
            summary if isinstance(summary, Mapping) else None,
            live_bpm,
            capture_active=_state_capture_active(state),
            bpm_range=allowlist.tempo_range,
        )
        calls = (
            [_call("set_tempo", tempo=float(decision.new_bpm))]
            if decision.action == "step" and decision.new_bpm is not None
            else []
        )
        call = calls
    elif kind == "text":
        entries = move.get("entries")
        if not isinstance(entries, list) or len(entries) > 8:
            raise MacroTickError("invalid_text_entries")
        try:
            corpus = load_corpus()
        except (OSError, ValueError):
            raise MacroTickError("blake_corpus_unavailable") from None
        for entry in entries:
            encoded = _json_bytes(entry, code="invalid_text_entry")
            if len(encoded) > 300:
                raise MacroTickError("text_entry_too_large")
            try:
                validation_index = (
                    state.get("index")
                    if isinstance(entry, Mapping) and "voice" in entry
                    else None
                )
                validate_text_entry(entry, corpus, index=validation_index)
            except BlakeVoiceError as exc:
                raise MacroTickError(exc.code) from None
        call = []
    elif kind == "index_nudge":
        value = _finite_number(move["value"], "invalid_nudge")
        if abs(value) > allowlist.nudge_max:
            raise MacroTickError("nudge_out_of_bounds")
        call = []
    elif kind == "palette":
        layer = move.get("layer")
        if type(layer) is not str or layer not in ROTATION_LAYERS:
            raise MacroTickError("invalid_palette_layer")
        try:
            resolve_rotation(move["rotation"])  # validate the spec, preserve it for inbox
        except (ValueError, TypeError):
            raise MacroTickError("invalid_rotation") from None
        call = []
    elif kind == "pitch_recast":
        pitch_classes = move.get("pitch_classes")
        if (
            not isinstance(pitch_classes, list)
            or not 1 <= len(pitch_classes) <= 6
            or any(
                type(pitch_class) is not int or not 0 <= pitch_class <= 11
                for pitch_class in pitch_classes
            )
            or len(set(pitch_classes)) != len(pitch_classes)
        ):
            raise MacroTickError("invalid_pitch_recast")
        call = []
    elif kind == "cue":
        name = move.get("name")
        if type(name) is not str or name not in VALID_CUES:
            raise MacroTickError("invalid_cue")
        if name in OPERATOR_ONLY_CUES:
            raise MacroTickError("operator_cue_required")
        call = []
    else:
        raise MacroTickError("unknown_kind")

    if kind in LIVE_MOVE_KINDS:
        flags = _state_flags(state)
        if cue_holds or flags["frozen"]:
            raise MacroTickError("state_frozen")
        if flags["silenced"]:
            raise MacroTickError("state_silenced")
        if flags["ending"]:
            raise MacroTickError("state_ending")
        _gate_live_move(
            mode_path,
            set_identity=allowlist.set_identity,
            move_kind=kind,
        )
    elif kind in {"index_nudge", "palette", "pitch_recast"}:
        flags = _state_flags(state)
        if flags["frozen"] or flags["silenced"]:
            raise MacroTickError("state_frozen" if flags["frozen"] else "state_silenced")
    calls = call if isinstance(call, list) else [call] if isinstance(call, dict) else []
    non_live: dict[str, object] | None = None
    if kind == "text":
        non_live = {"text_entries": list(move["entries"])}
    elif kind == "index_nudge":
        non_live = {"considered_nudge": float(move["value"])}
    elif kind == "palette":
        non_live = {
            "palette": {str(move["layer"]): move["rotation"]},
            "rotation": {str(move["layer"]): move["rotation"]},
        }
    elif kind == "pitch_recast":
        non_live = {"pitch_recast": {"pitch_classes": list(move["pitch_classes"])}}
    elif kind == "cue":
        non_live = {"cue": str(move["name"])}
    return mode, calls, non_live


def _combine_non_live(
    base: dict[str, object],
    item: dict[str, object] | None,
    *,
    allowlist: MacroAllowlist,
) -> None:
    if item is None:
        return
    if "text_entries" in item:
        entries = base.setdefault("text_entries", [])
        assert isinstance(entries, list)
        additions = item["text_entries"]
        if len(entries) + len(additions) > 8:
            raise MacroTickError("text_queue_full")
        known_ids = {
            entry["id"]
            for entry in entries
            if isinstance(entry, Mapping) and type(entry.get("id")) is str
        }
        for entry in additions:
            if not isinstance(entry, Mapping) or type(entry.get("id")) is not str:
                raise MacroTickError("invalid_text_entry")
            if entry["id"] in known_ids:
                raise MacroTickError("duplicate_text_id")
            known_ids.add(entry["id"])
        entries.extend(additions)
    if "considered_nudge" in item:
        value = float(base.get("considered_nudge", 0.0)) + float(item["considered_nudge"])
        if abs(value) > allowlist.nudge_max + 1e-9:
            raise MacroTickError("nudge_sum_out_of_bounds")
        base["considered_nudge"] = value
    for key, destination in (("palette", "palettes"), ("rotation", "rotations")):
        if key in item:
            values = base.setdefault(destination, {})
            assert isinstance(values, dict)
            for layer, spec in item[key].items():
                if layer in values:
                    raise MacroTickError("duplicate_palette_layer")
                values[layer] = spec
    if "pitch_recast" in item:
        if "pitch_recast" in base:
            raise MacroTickError("duplicate_pitch_recast")
        base["pitch_recast"] = dict(item["pitch_recast"])
    if "cue" in item:
        if "cue" in base:
            raise MacroTickError("duplicate_cue")
        base["cue"] = item["cue"]


def _move_target_key(move: Mapping[str, object]) -> tuple[str, ...] | None:
    role = move.get("role")
    if type(role) is not str:
        return None
    kind = move.get("kind")
    if kind == "fader":
        return (role, "volume")
    if kind == "device_param":
        device = move.get("device")
        param = move.get("param")
        if type(device) is str and type(param) is str:
            return (role, "device", device, param)
    if kind == "gesture":
        target = move.get("target")
        if target == "volume":
            return (role, "volume")
        if (
            isinstance(target, Mapping)
            and set(target) == {"device", "param"}
            and type(target.get("device")) is str
            and type(target.get("param")) is str
        ):
            return (role, "device", str(target["device"]), str(target["param"]))
    return None


def validate_moves(
    *,
    moves_document: Mapping[str, object],
    snapshot: Mapping[str, Any],
    state: Mapping[str, Any],
    summary: object,
    allowlist: MacroAllowlist,
    mode_path: str | os.PathLike[str] = DEFAULT_MODE,
    operator_config_path: str | os.PathLike[str] = DEFAULT_OPERATOR_CONFIG,
    ledger_path: str | os.PathLike[str] = DEFAULT_LEDGER,
    now_unix: float | None = None,
    log_rejections: bool = True,
    log_proposals: bool = True,
    routing: object = None,
) -> dict[str, object]:
    """Validate each move independently and emit only exact MCP call specs."""
    data = parse_moves_json(_json_bytes(moves_document).decode("utf-8"))
    now = time.time() if now_unix is None else _finite_number(now_unix, "invalid_clock")
    tick = int(data["tick"])
    resolved, missing = resolve_roles(snapshot, allowlist)
    set_status = check_set(snapshot, routing, allowlist.roles, _recorded_map_version())
    routing_valid = routing_is_valid(snapshot, routing)
    live_bpm = _live_bpm(snapshot)
    tempo_config = _load_operator_config(operator_config_path, allow_missing=True)
    frame, frame_fresh = _fresh_frame(summary, now)
    analysis_frame = frame if frame_fresh else None
    ledger = _chance_ledger(ledger_path) if log_rejections or log_proposals else None
    raw_moves = data["moves"]
    assert isinstance(raw_moves, list)
    state_ending = _state_flags(state)["ending"]
    cue_holds = any(
        isinstance(move, Mapping)
        and move.get("kind") == "cue"
        and type(move.get("name")) is str
        and move.get("name") in {"freeze", "silence"}
        for move in raw_moves
    )
    accepted: list[dict[str, object]] = []
    rejected: list[dict[str, object]] = []
    gesture_roles_seen: set[str] = set()
    gesture_targets_seen: set[tuple[str, ...]] = set()
    direct_targets_seen: set[tuple[str, ...]] = set()
    tempo_follow_seen = False
    non_live_inbox: dict[str, object] = {
        "considered_nudge": 0.0,
        "palettes": {},
        "rotations": {},
        "text_entries": [],
    }
    for index, raw_move in enumerate(raw_moves):
        if not isinstance(raw_move, Mapping):
            code = "invalid_move_schema"
            rejected.append({"move_index": index, "code": code})
            if log_rejections:
                _append_rejection(
                    ledger_path,
                    tick=tick,
                    move_index=index,
                    code=code,
                    now_unix=now,
                )
            continue
        try:
            if state_ending:
                raise MacroTickError("state_ending")
            kind = raw_move.get("kind")
            move_role = raw_move.get("role")
            if (
                kind == "gesture"
                and type(move_role) is str
                and move_role in gesture_roles_seen
            ):
                raise MacroTickError("duplicate_gesture")
            target_key = _move_target_key(raw_move)
            if kind == "gesture" and target_key in direct_targets_seen:
                raise MacroTickError("gesture_conflict")
            if (
                type(kind) is str
                and kind in {"device_param", "fader"}
                and target_key in gesture_targets_seen
            ):
                raise MacroTickError("gesture_conflict")
            if type(kind) is str and kind in LIVE_MOVE_KINDS and (
                not set_status.performance_ok or not routing_valid
            ):
                raise MacroTickError("set_check_failed")
            target_layer = None
            if type(kind) is str:
                if kind == "fragment_ring":
                    target_layer = "capture"
                elif kind == "text":
                    target_layer = "voice"
                elif kind in LIVE_MOVE_KINDS:
                    role = raw_move.get("role")
                    if type(role) is str and role in resolved:
                        target_layer = ROLE_LAYERS.get(role)
            if target_layer in set_status.disabled_layers:
                raise MacroTickError(f"layer_disabled:{target_layer}")
            if raw_move.get("kind") == "tempo_follow" and tempo_follow_seen:
                raise MacroTickError("duplicate_tempo_follow")
            if (
                "augury_tick" in raw_move
                and raw_move.get("augury_tick") != tick
            ):
                raise MacroTickError("augury_tick_mismatch")
            mode, calls, non_live = _validate_move(
                raw_move,
                snapshot=snapshot,
                state=state,
                summary=summary,
                allowlist=allowlist,
                resolved=resolved,
                missing=missing,
                mode_path=mode_path,
                operator_config_path=operator_config_path,
                tempo_config=tempo_config,
                live_bpm=live_bpm,
                now_unix=now,
                cue_holds=cue_holds,
            )
            # Merging may reject duplicate cues/palettes or a combined nudge.
            _combine_non_live(non_live_inbox, non_live, allowlist=allowlist)
            if log_proposals and ledger is not None:
                _append_proposal(
                    ledger,
                    tick=tick,
                    move_index=index,
                    move=raw_move,
                    mode=mode,
                    analysis_frame=analysis_frame,
                    now_unix=now,
                )
            accepted.append({"move_index": index, "calls": calls})
            if kind == "gesture" and type(move_role) is str:
                gesture_roles_seen.add(move_role)
                if target_key is not None:
                    gesture_targets_seen.add(target_key)
            elif kind in {"device_param", "fader"} and target_key is not None:
                direct_targets_seen.add(target_key)
            if raw_move.get("kind") == "tempo_follow":
                tempo_follow_seen = True
        except MacroTickError as exc:
            code = exc.code
            rejected.append({"move_index": index, "code": code})
            if log_rejections:
                _append_rejection(
                    ledger_path,
                    tick=tick,
                    move_index=index,
                    code=code,
                    now_unix=now,
                )

    if non_live_inbox["considered_nudge"] == 0.0:
        non_live_inbox.pop("considered_nudge")
    if not non_live_inbox["palettes"]:
        non_live_inbox.pop("palettes")
        non_live_inbox.pop("rotations")
    if not non_live_inbox["text_entries"]:
        non_live_inbox.pop("text_entries")
    if not non_live_inbox.get("cue"):
        non_live_inbox.pop("cue", None)
    return {"accepted": accepted, "inbox": non_live_inbox, "rejected": rejected}


def _load_snapshot(path: str | os.PathLike[str]) -> Mapping[str, Any]:
    value = _read_tmp_json(path, limit=SNAPSHOT_MAX_BYTES, code="invalid_snapshot")
    if not isinstance(value, Mapping):
        raise MacroTickError("invalid_snapshot")
    return value


def _load_routing(path: str | os.PathLike[str]) -> object:
    """Load routing evidence, treating absent or malformed evidence as unavailable."""
    try:
        return _read_tmp_json(
            path,
            limit=SNAPSHOT_MAX_BYTES,
            code="invalid_routing",
            missing_ok=True,
        )
    except MacroTickError:
        return None


def _load_state(path: str | os.PathLike[str]) -> Mapping[str, Any]:
    value = _read_tmp_json(path, limit=STATE_MAX_BYTES, code="invalid_state")
    if not isinstance(value, Mapping):
        raise MacroTickError("invalid_state")
    return value


def _load_summary(path: str | os.PathLike[str]) -> Mapping[str, Any] | None:
    value = _read_tmp_json(
        path,
        limit=SUMMARY_MAX_BYTES,
        code="invalid_summary",
        missing_ok=True,
    )
    if value is None:
        return None
    if not isinstance(value, Mapping):
        raise MacroTickError("invalid_summary")
    return value


def _load_moves(path: str | os.PathLike[str]) -> dict[str, object]:
    value = _read_tmp_json(path, limit=MOVES_MAX_BYTES, code="invalid_moves_json")
    if not isinstance(value, dict):
        raise MacroTickError("invalid_moves_schema")
    return parse_moves_json(_json_bytes(value).decode("utf-8"))


def _load_results(path: str | os.PathLike[str]) -> list[dict[str, object]]:
    value = _read_tmp_json(path, limit=RESULTS_MAX_BYTES, code="invalid_results_json")
    if not isinstance(value, list) or len(value) > MAX_MOVES:
        raise MacroTickError("invalid_results_schema")
    results: dict[int, dict[str, object]] = {}
    for item in value:
        if (
            not isinstance(item, dict)
            or set(item) != {"move_index", "ok", "detail"}
            or type(item["move_index"]) is not int
            or not 0 <= item["move_index"] < MAX_MOVES
            or type(item["ok"]) is not bool
            or type(item["detail"]) is not str
            or len(item["detail"]) > 1000
        ):
            raise MacroTickError("invalid_results_schema")
        if item["move_index"] in results:
            raise MacroTickError("duplicate_result")
        results[item["move_index"]] = dict(item)
    return list(results.values())


def _effective_tick(snapshot: Mapping[str, Any], state: Mapping[str, Any], ledger_path: str | os.PathLike[str]) -> int:
    del snapshot, state
    macro_path = _tmp_path(DEFAULT_MACRO, must_exist=False)
    if macro_path.exists():
        value = _read_tmp_json(DEFAULT_MACRO, limit=8 * 1024, code="invalid_macro_inbox")
        if isinstance(value, Mapping):
            try:
                return int(parse_macro_inbox(_json_bytes(value).decode("utf-8")).seq) + 1
            except ValueError:
                raise MacroTickError("invalid_macro_inbox") from None
    records = _ledger_records(ledger_path)
    ticks = [record.get("tick") for record in records if type(record.get("tick")) is int]
    return max(ticks, default=0) + 1


def _available_fragments(allowlist: MacroAllowlist) -> list[dict[str, object]]:
    return _fragment_inventory(allowlist)


def run_brief(
    *,
    snapshot_path: str | os.PathLike[str] = DEFAULT_SNAPSHOT,
    state_path: str | os.PathLike[str] = DEFAULT_STATE,
    summary_path: str | os.PathLike[str] = DEFAULT_SUMMARY,
    allowlist_path: str | os.PathLike[str],
    operator_config_path: str | os.PathLike[str] = DEFAULT_OPERATOR_CONFIG,
    config_path: str | os.PathLike[str] = DEFAULT_CONFIG,
    ledger_path: str | os.PathLike[str] = DEFAULT_LEDGER,
    voice_state_path: str | os.PathLike[str] = DEFAULT_VOICE_STATE,
    tick: int | None = None,
    now_unix: float | None = None,
    routing_path: str | os.PathLike[str] | None = None,
) -> dict[str, object]:
    allowlist = load_allowlist(allowlist_path)
    snapshot = _load_snapshot(snapshot_path)
    state = _load_state(state_path)
    summary = _load_summary(summary_path)
    operator_config = _load_operator_config(operator_config_path, allow_missing=True)
    actual_tick = _effective_tick(snapshot, state, ledger_path) if tick is None else tick
    return build_brief(
        snapshot=snapshot,
        state=state,
        summary=summary,
        allowlist=allowlist,
        operator_config=operator_config,
        tick=actual_tick,
        config_path=config_path,
        ledger_path=ledger_path,
        voice_state_path=voice_state_path,
        now_unix=now_unix,
        routing=_load_routing(routing_path or DEFAULT_ROUTING),
    )


def run_lot(
    *,
    tick: int,
    state_path: str | os.PathLike[str] = DEFAULT_STATE,
    summary_path: str | os.PathLike[str] = DEFAULT_SUMMARY,
    config_path: str | os.PathLike[str] = DEFAULT_CONFIG,
    ledger_path: str | os.PathLike[str] = DEFAULT_LEDGER,
    now_unix: float | None = None,
) -> dict[str, object]:
    if type(tick) is not int or not 0 <= tick <= (1 << 31) - 1:
        raise MacroTickError("invalid_tick")
    state = _load_state(state_path)
    summary = _load_summary(summary_path)
    seed = _lot_seed(config_path, state)
    now = time.time() if now_unix is None else _finite_number(now_unix, "invalid_clock")
    frame, fresh = _fresh_frame(summary, now)
    lot = cast_lot(seed, tick, frame if fresh else None)
    if not _chance_ledger(ledger_path).record_lot(lot, frame if fresh else None, now):
        raise MacroTickError("ledger_write_failed")
    return {
        "tick": lot.tick,
        "value": lot.value,
        "seed_only": lot.seed_only,
        "frame_key": lot.frame_key,
    }


def run_validate(
    *,
    moves_path: str | os.PathLike[str] = DEFAULT_MOVES,
    snapshot_path: str | os.PathLike[str] = DEFAULT_SNAPSHOT,
    state_path: str | os.PathLike[str] = DEFAULT_STATE,
    summary_path: str | os.PathLike[str] = DEFAULT_SUMMARY,
    allowlist_path: str | os.PathLike[str],
    mode_path: str | os.PathLike[str] = DEFAULT_MODE,
    operator_config_path: str | os.PathLike[str] = DEFAULT_OPERATOR_CONFIG,
    ledger_path: str | os.PathLike[str] = DEFAULT_LEDGER,
    now_unix: float | None = None,
    routing_path: str | os.PathLike[str] | None = None,
) -> dict[str, object]:
    moves = _load_moves(moves_path)
    return validate_moves(
        moves_document=moves,
        snapshot=_load_snapshot(snapshot_path),
        state=_load_state(state_path),
        summary=_load_summary(summary_path),
        allowlist=load_allowlist(allowlist_path),
        mode_path=mode_path,
        operator_config_path=operator_config_path,
        ledger_path=ledger_path,
        now_unix=now_unix,
        routing=_load_routing(routing_path or DEFAULT_ROUTING),
    )


def _previous_seq(macro_path: str | os.PathLike[str]) -> int:
    previous = _read_tmp_json(
        macro_path,
        limit=8 * 1024,
        code="invalid_macro_inbox",
        missing_ok=True,
    )
    if previous is None:
        return 0
    try:
        return parse_macro_inbox(_json_bytes(previous).decode("utf-8")).seq
    except ValueError:
        raise MacroTickError("invalid_macro_inbox") from None


def _append_text_queue(
    queue_path: str | os.PathLike[str],
    entries: list[object],
) -> None:
    if not entries:
        return
    if len(entries) > 8:
        raise MacroTickError("invalid_text_entries")
    old = _read_tmp_json(
        queue_path,
        limit=TEXT_QUEUE_MAX_BYTES,
        code="invalid_text_queue",
        missing_ok=True,
    )
    if old is None:
        existing: list[object] = []
    elif (
        isinstance(old, dict)
        and set(old) == {"schema", "entries"}
        and old.get("schema") == TEXT_QUEUE_SCHEMA
        and isinstance(old.get("entries"), list)
    ):
        existing = list(old["entries"])
        if len(existing) > 32:
            raise MacroTickError("invalid_text_queue")
    else:
        raise MacroTickError("invalid_text_queue")
    try:
        corpus = load_corpus()
    except (OSError, ValueError):
        raise MacroTickError("blake_corpus_unavailable") from None
    for entry in existing + entries:
        try:
            encoded = _json_bytes(entry, code="invalid_text_entry")
            if len(encoded) > 300:
                raise MacroTickError("text_entry_too_large")
            validate_text_entry(entry, corpus)
        except BlakeVoiceError as exc:
            raise MacroTickError(exc.code) from None
    all_entries = existing + entries
    ids = [entry.get("id") for entry in all_entries if isinstance(entry, Mapping)]
    if len(ids) != len(all_entries) or len(ids) != len(set(ids)):
        raise MacroTickError("duplicate_text_id")
    combined = all_entries[-32:]
    document = {"schema": TEXT_QUEUE_SCHEMA, "entries": combined}
    if len(_json_bytes(document)) > TEXT_QUEUE_MAX_BYTES:
        raise MacroTickError("text_queue_too_large")
    _atomic_write_tmp(queue_path, document)


def _record_augury_commit(
    *,
    ledger_path: str | os.PathLike[str],
    tick: int,
    raw_moves: list[object],
    accepted_by_index: Mapping[int, Mapping[str, object]],
    rejected_moves: object,
    result_by_index: Mapping[int, Mapping[str, object]],
    now_unix: float,
    abort_reason: str | None = None,
) -> None:
    """Finalize one cast augury exactly once after the macro inbox is published."""
    records = _ledger_records(ledger_path)
    cast_record = next(
        (
            record
            for record in reversed(records)
            if record.get("kind") == "augury"
            and record.get("tick") == tick
            and type(record.get("outcome")) is str
            and record.get("outcome") == "augury"
        ),
        None,
    )
    if cast_record is None or any(
        record.get("kind") == "augury"
        and record.get("tick") == tick
        and type(record.get("outcome")) is str
        and record.get("outcome") in {"executed", "skipped"}
        for record in records
    ):
        return

    reason: str | None = abort_reason
    expected = cast_record.get("prescribed_moves")
    if abort_reason is None:
        if not isinstance(expected, list) or len(expected) > MAX_MOVES:
            reason = "prescription_missing"
            expected = []
        elif not expected:
            unavailable = cast_record.get("unavailable_reason")
            reason = (
                unavailable
                if type(unavailable) is str
                else "prescription_unavailable"
            )
        else:
            for prescribed in expected:
                if not isinstance(prescribed, Mapping):
                    reason = "invalid_prescription"
                    break
                matches = [
                    index
                    for index, move in enumerate(raw_moves)
                    if isinstance(move, Mapping) and dict(move) == dict(prescribed)
                ]
                if len(matches) != 1:
                    reason = "prescribed_move_not_committed"
                    break
                move_index = matches[0]
                accepted = accepted_by_index.get(move_index)
                if accepted is None:
                    code = "move_not_accepted"
                    if isinstance(rejected_moves, list):
                        rejected = next(
                            (
                                item
                                for item in rejected_moves
                                if isinstance(item, Mapping)
                                and item.get("move_index") == move_index
                            ),
                            None,
                        )
                        if rejected is not None and type(rejected.get("code")) is str:
                            code = str(rejected["code"])
                    reason = f"move_rejected:{code}"
                    break
                calls = accepted.get("calls")
                if not isinstance(calls, list):
                    reason = "invalid_execution_result"
                    break
                if calls:
                    result = result_by_index.get(move_index)
                    if result is None:
                        reason = "execution_result_missing"
                        break
                    if result.get("ok") is not True:
                        reason = "execution_failed"
                        break

    record: dict[str, object] = {
        "t": now_unix,
        "tick": tick,
        "outcome": "skipped" if reason is not None else "executed",
        "rupture": cast_record.get("rupture"),
    }
    if reason is not None:
        record["reason"] = reason[:200]
    _append_ledger(_chance_ledger(ledger_path), "augury", record)


def run_commit(
    *,
    moves_path: str | os.PathLike[str] = DEFAULT_MOVES,
    results_path: str | os.PathLike[str] = DEFAULT_RESULTS,
    snapshot_path: str | os.PathLike[str] = DEFAULT_SNAPSHOT,
    state_path: str | os.PathLike[str] = DEFAULT_STATE,
    summary_path: str | os.PathLike[str] = DEFAULT_SUMMARY,
    allowlist_path: str | os.PathLike[str],
    mode_path: str | os.PathLike[str] = DEFAULT_MODE,
    operator_config_path: str | os.PathLike[str] = DEFAULT_OPERATOR_CONFIG,
    ledger_path: str | os.PathLike[str] = DEFAULT_LEDGER,
    macro_path: str | os.PathLike[str] = DEFAULT_MACRO,
    text_queue_path: str | os.PathLike[str] = DEFAULT_TEXT_QUEUE,
    now_unix: float | None = None,
    routing_path: str | os.PathLike[str] | None = None,
) -> dict[str, object]:
    moves = _load_moves(moves_path)
    results = _load_results(results_path)
    result_by_index = {int(item["move_index"]): item for item in results}
    snapshot = _load_snapshot(snapshot_path)
    state = _load_state(state_path)
    summary = _load_summary(summary_path)
    allowlist = load_allowlist(allowlist_path)
    now = time.time() if now_unix is None else _finite_number(now_unix, "invalid_clock")
    validated = validate_moves(
        moves_document=moves,
        snapshot=snapshot,
        state=state,
        summary=summary,
        allowlist=allowlist,
        mode_path=mode_path,
        operator_config_path=operator_config_path,
        ledger_path=ledger_path,
        now_unix=now,
        log_rejections=False,
        log_proposals=False,
        routing=_load_routing(routing_path or DEFAULT_ROUTING),
    )
    accepted_by_index = {
        int(item["move_index"]): item for item in validated["accepted"]  # type: ignore[index]
    }
    tick = int(moves["tick"])
    raw_moves = moves["moves"]
    assert isinstance(raw_moves, list)
    missing_results = []
    for index, accepted_move in accepted_by_index.items():
        calls = accepted_move.get("calls")
        if isinstance(calls, list) and calls and index not in result_by_index:
            missing_results.append(index)
    if missing_results:
        _record_augury_commit(
            ledger_path=ledger_path,
            tick=tick,
            raw_moves=raw_moves,
            accepted_by_index=accepted_by_index,
            rejected_moves=validated["rejected"],
            result_by_index=result_by_index,
            now_unix=now,
            abort_reason="commit_aborted_result_missing",
        )
        raise MacroTickError("result_missing")
    tempo_decision = None
    tempo_move_index = None
    tempo_config = _load_operator_config(operator_config_path, allow_missing=True)
    if tempo_config is not None:
        live_bpm = _live_bpm(snapshot)
        tempo_decision = decide_tempo(
            tempo_config,
            summary if isinstance(summary, Mapping) else None,
            live_bpm,
            capture_active=_state_capture_active(state),
            bpm_range=allowlist.tempo_range,
        )
    ledger = _chance_ledger(ledger_path)
    rejected_moves = validated["rejected"]
    if isinstance(rejected_moves, list):
        for rejected_move in rejected_moves:
            if isinstance(rejected_move, Mapping):
                _append_rejection(
                    ledger_path,
                    tick=tick,
                    move_index=int(rejected_move["move_index"]),
                    code=str(rejected_move["code"]),
                    now_unix=now,
                    phase="commit_revalidation",
                )
    for index, accepted_move in accepted_by_index.items():
        move = raw_moves[index]
        if not isinstance(move, Mapping):
            continue
        kind = move.get("kind")
        if kind == "tempo_follow":
            tempo_move_index = index
        result = result_by_index.get(index)
        if result is None:
            continue
        calls = accepted_move["calls"]
        if isinstance(calls, list):
            for call in calls:
                if not isinstance(call, Mapping):
                    continue
                _append_ledger(
                    ledger,
                    "action",
                    {
                        "t": now,
                        "tick": tick,
                        "move_index": index,
                        "tool": call.get("tool"),
                        "args": call.get("args"),
                        "ok": result["ok"],
                        "detail": result["detail"],
                    },
                )
    if tempo_decision is not None and tempo_move_index is not None:
        _append_ledger(ledger, "tempo", tempo_ledger_record(tempo_decision, now))

    previous_seq = _previous_seq(macro_path)
    seq = previous_seq + 1
    if seq > (1 << 31) - 1:
        raise MacroTickError("macro_sequence_overflow")
    inbox = validated["inbox"]
    assert isinstance(inbox, Mapping)
    live_bpm = _live_bpm(snapshot)
    if (
        tempo_move_index is not None
        and result_by_index.get(tempo_move_index, {}).get("ok") is True
        and tempo_decision is not None
        and tempo_decision.action == "step"
        and tempo_decision.new_bpm is not None
        and tempo_move_index in accepted_by_index
        and any(
            call.get("tool") == "set_tempo"
            for call in accepted_by_index[tempo_move_index]["calls"]
        )
    ):
        live_bpm = float(tempo_decision.new_bpm)

    macro: dict[str, object] = {
        "schema": MACRO_INBOX_SCHEMA,
        "seq": seq,
        "t_unix": now,
        "live_bpm": live_bpm,
        "palettes": dict(inbox.get("palettes", {})),
    }
    if isinstance(inbox.get("pitch_recast"), Mapping):
        macro["pitch_recast"] = dict(inbox["pitch_recast"])
    if inbox.get("considered_nudge") is not None:
        macro["considered_nudge"] = inbox["considered_nudge"]
    rotations = inbox.get("rotations")
    if isinstance(rotations, Mapping) and rotations:
        macro["rotations"] = dict(rotations)
    cue_name = inbox.get("cue")
    if type(cue_name) is str:
        macro["cue"] = {"id": f"macro-{seq}", "name": cue_name}
    # Prove the exact output is accepted by the existing meso parser before
    # publishing it.
    parse_macro_inbox(_json_bytes(macro).decode("utf-8"))

    text_entries = inbox.get("text_entries", [])
    if isinstance(text_entries, list):
        _append_text_queue(text_queue_path, text_entries)
    _atomic_write_tmp(macro_path, macro)
    _record_augury_commit(
        ledger_path=ledger_path,
        tick=tick,
        raw_moves=raw_moves,
        accepted_by_index=accepted_by_index,
        rejected_moves=validated["rejected"],
        result_by_index=result_by_index,
        now_unix=now,
    )
    return macro


def _emit_json(value: object) -> None:
    try:
        payload = _json_bytes(value).decode("utf-8")
    except MacroTickError as exc:
        raise MacroTickError(exc.code) from None
    print(payload)


def _add_common_paths(
    parser: argparse.ArgumentParser,
    *,
    include_allowlist: bool,
    include_routing: bool = True,
) -> None:
    parser.add_argument("--snapshot", default=DEFAULT_SNAPSHOT)
    parser.add_argument("--state", default=DEFAULT_STATE)
    parser.add_argument("--summary", default=DEFAULT_SUMMARY)
    parser.add_argument("--operator-config", default=DEFAULT_OPERATOR_CONFIG)
    parser.add_argument("--ledger", default=DEFAULT_LEDGER)
    if include_routing:
        parser.add_argument("--routing", default=DEFAULT_ROUTING)
    if include_allowlist:
        parser.add_argument("--allowlist", required=True)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m euterpe.macro_tick")
    commands = parser.add_subparsers(dest="command", required=True)
    brief = commands.add_parser("brief")
    _add_common_paths(brief, include_allowlist=True)
    brief.add_argument("--tick", type=int)
    brief.add_argument("--config", default=DEFAULT_CONFIG)
    brief.add_argument("--voice-state", default=DEFAULT_VOICE_STATE)

    lot = commands.add_parser("lot")
    lot.add_argument("--tick", type=int, required=True)
    lot.add_argument("--state", default=DEFAULT_STATE)
    lot.add_argument("--summary", default=DEFAULT_SUMMARY)
    lot.add_argument("--config", default=DEFAULT_CONFIG)
    lot.add_argument("--ledger", default=DEFAULT_LEDGER)

    validate = commands.add_parser("validate")
    _add_common_paths(validate, include_allowlist=True)
    validate.add_argument("--moves", default=DEFAULT_MOVES)
    validate.add_argument("--mode", default=DEFAULT_MODE)

    commit = commands.add_parser("commit")
    _add_common_paths(commit, include_allowlist=True)
    commit.add_argument("--moves", default=DEFAULT_MOVES)
    commit.add_argument("--results", default=DEFAULT_RESULTS)
    commit.add_argument("--mode", default=DEFAULT_MODE)
    commit.add_argument("--macro", default=DEFAULT_MACRO)
    commit.add_argument("--text-queue", default=DEFAULT_TEXT_QUEUE)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        if args.command == "brief":
            result = run_brief(
                snapshot_path=args.snapshot,
                state_path=args.state,
                summary_path=args.summary,
                allowlist_path=args.allowlist,
                operator_config_path=args.operator_config,
                config_path=args.config,
                ledger_path=args.ledger,
                voice_state_path=args.voice_state,
                tick=args.tick,
                routing_path=args.routing,
            )
        elif args.command == "lot":
            result = run_lot(
                tick=args.tick,
                state_path=args.state,
                summary_path=args.summary,
                config_path=args.config,
                ledger_path=args.ledger,
            )
        elif args.command == "validate":
            result = run_validate(
                moves_path=args.moves,
                snapshot_path=args.snapshot,
                state_path=args.state,
                summary_path=args.summary,
                allowlist_path=args.allowlist,
                mode_path=args.mode,
                operator_config_path=args.operator_config,
                ledger_path=args.ledger,
                routing_path=args.routing,
            )
        else:
            result = run_commit(
                moves_path=args.moves,
                results_path=args.results,
                snapshot_path=args.snapshot,
                state_path=args.state,
                summary_path=args.summary,
                allowlist_path=args.allowlist,
                mode_path=args.mode,
                operator_config_path=args.operator_config,
                ledger_path=args.ledger,
                routing_path=args.routing,
                macro_path=args.macro,
                text_queue_path=args.text_queue,
            )
        _emit_json(result)
        return 0
    except MacroTickError as exc:
        print(json.dumps({"error": exc.code}, separators=(",", ":")), file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        del exc
        print('{"error":"macro_tick_failed"}', file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "ALLOWLIST_SCHEMA",
    "ALLOWLIST_MAX_BYTES",
    "BRIEF_MAX_BYTES",
    "MacroAllowlist",
    "MacroTickError",
    "MOVES_SCHEMA",
    "MODE_SCHEMA",
    "build_brief",
    "load_allowlist",
    "main",
    "parse_allowlist_json",
    "parse_moves_json",
    "run_brief",
    "run_commit",
    "run_lot",
    "run_validate",
    "validate_moves",
]
