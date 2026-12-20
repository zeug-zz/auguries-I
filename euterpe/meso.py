"""Thin 50 ms runner for the pure meso score core.

Run with ``python -m euterpe.meso``. Runtime inputs and outputs are confined to
the repository's ``tmp/`` tree; score OSC is sent only by ``ScoreSender`` to
127.0.0.1:9002. The runner owns clocks, files, ledger appends, signals and the
sender, while ``meso_core`` owns deterministic score transitions.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import signal
import socket
import sys
import tempfile
import threading
import time
import traceback
from typing import Any

from euterpe.chance_ledger import ChanceLedger, Lot
from euterpe.meso_core import (
    CONFIG_MAX_BYTES,
    MACRO_INBOX_MAX_BYTES,
    MesoConfig,
    MesoCore,
    MesoError,
    MesoState,
    default_config,
    parse_dissolution_config,
    parse_macro_inbox,
)
from euterpe.meso_protocol import (
    LOOP_SECONDS,
    ROTATION_DEFAULTS,
    STATE_MAX_BYTES,
    STATE_SECONDS,
    LedgerEvent,
    SamplerTrigger,
    restore_meso_state,
)
from euterpe.cue_events import CueEvent, CueEventGate
from euterpe.fragments import (
    CLEANED_CAPTURE_SOURCE,
    FRAGMENT_DIR,
    FragmentError,
    FragmentRecord,
    FragmentState,
    abort_capture,
    capture_filename_metadata,
    check_fragment_file,
    complete_capture,
    detect_trigger,
    is_capture_filename,
    ledger_record as fragment_ledger_record,
    request_capture,
)
from euterpe.meso_sampler import (
    DEFAULT_CUTUP_DIR,
    DEFAULT_RENDER_DIR,
    DEFAULT_VOICE_STATE,
    MesoSampler,
    MesoSamplerError,
)
from euterpe.ortf_features import CLEANED_EVIDENCE_SOURCE
from euterpe.regions import CUE_POLICIES
from euterpe.rotations import current_rotation, resolve_rotation
from euterpe.runctl import (
    RunControlError,
    clear_stop_file,
    remove_stop_file,
    stop_requested,
)
from euterpe.score_osc import (
    CAPTURE_ACK_PORT,
    CUE_PORT,
    DEFAULT_CAPTURE_SECONDS,
    MAX_CAPTURE_ACK_PACKET_BYTES,
    MAX_CUE_PACKET_BYTES,
    MAX_CAPTURE_SECONDS,
    MAX_SAMPLER_ACK_PACKET_BYTES,
    SCORE_PORT,
    ScoreOscError,
    ScoreSender,
    decode_capture_ack,
    decode_cue,
    decode_sampler_loaded,
    encode_alloff,
    encode_capture,
    encode_sampler_slice,
    encode_status,
)


DEFAULT_SUMMARY_PATH = Path("tmp/live-analysis/feature-summary.json")
DEFAULT_MACRO_PATH = Path("tmp/dissolution/macro.json")
DEFAULT_CONFIG_PATH = Path("tmp/dissolution/config.json")
DEFAULT_STATE_PATH = Path("tmp/dissolution/state.json")
DEFAULT_LEDGER_PATH = Path("tmp/dissolution/ledger.jsonl")
DEFAULT_STOP_FILE_PATH = Path("tmp/dissolution/control/meso.stop")
DEFAULT_CLEANED_EVIDENCE_PATH = Path(
    "tmp/tascam-wet-stem-mix/cleaned-evidence.json"
)
CAPTURE_TIMEOUT_SECONDS = 5.0
CUE_DEBOUNCE_SECONDS = 0.4
CLEANED_EVIDENCE_MAX_BYTES = 8 * 1024
_REPO_ROOT = Path(__file__).resolve().parents[1]
_TMP_ROOT = _REPO_ROOT / "tmp"
_CLEANED_EVIDENCE_ROOT = _TMP_ROOT / "tascam-wet-stem-mix"


class MesoRunnerError(ValueError):
    """A safe-path or runner contract error."""


def resolve_tmp_path(path: str | os.PathLike[str]) -> Path:
    """Resolve an input/output path while rejecting traversal and symlinks."""
    try:
        supplied = Path(path)
        candidate = Path(os.path.abspath(supplied if supplied.is_absolute() else _REPO_ROOT / supplied))
        candidate.relative_to(_TMP_ROOT)
        if candidate == _TMP_ROOT:
            raise ValueError
        probe = candidate
        while probe != _REPO_ROOT:
            if probe.is_symlink() or probe.parent == probe:
                raise ValueError
            probe = probe.parent
        candidate.resolve(strict=False).relative_to(_TMP_ROOT.resolve(strict=False))
    except (OSError, TypeError, ValueError):
        raise MesoRunnerError("runtime_path_outside_tmp") from None
    return candidate


def resolve_cleaned_evidence_path(path: str | os.PathLike[str]) -> Path:
    """Resolve an opt-in cleaned-evidence handoff inside its dedicated tmp tree."""
    try:
        supplied = Path(path)
        if supplied.is_absolute():
            raise ValueError
        candidate = resolve_tmp_path(supplied)
        candidate.relative_to(_CLEANED_EVIDENCE_ROOT)
        if candidate == _CLEANED_EVIDENCE_ROOT:
            raise ValueError
    except (MesoRunnerError, OSError, TypeError, ValueError):
        raise MesoRunnerError("cleaned_evidence_path_invalid") from None
    return candidate


def _json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _reject_json_constant(_value: str) -> None:
    raise ValueError("non-finite JSON value")


def _read_document(path: Path, limit: int) -> object | None:
    try:
        target = resolve_tmp_path(path)
        with target.open("rb") as source:
            payload = source.read(limit + 1)
        if len(payload) > limit:
            return None
        return json.loads(
            payload.decode("utf-8"),
            object_pairs_hook=_json_object,
            parse_constant=_reject_json_constant,
        )
    except (MesoRunnerError, OSError, UnicodeDecodeError, TypeError, ValueError):
        return None


def _atomic_write_json(path: Path, payload: Mapping[str, object]) -> None:
    target = resolve_tmp_path(path)
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    target.parent.mkdir(parents=True, exist_ok=True)
    target = resolve_tmp_path(target)
    temporary: Path | None = None
    try:
        descriptor, name = tempfile.mkstemp(
            prefix=f".{target.name}.", suffix=".tmp", dir=target.parent
        )
        temporary = Path(name)
        with os.fdopen(descriptor, "wb") as output:
            if output.write(encoded) != len(encoded):
                raise OSError("short state write")
            output.flush()
            os.fsync(output.fileno())
        target = resolve_tmp_path(target)
        os.replace(temporary, target)
        temporary = None
    finally:
        if temporary is not None:
            try:
                temporary.unlink()
            except OSError:
                pass


def state_payload(
    state: MesoState,
    status: tuple[str, ...],
    *,
    cue: Mapping[str, object] | None = None,
    updated_at_unix: float | None = None,
) -> dict[str, object]:
    """Return score state plus the meso-owned tempo, rotations, notes and flags."""
    score = state.score
    payload: dict[str, object] = {
        "schema": "euterpe.dissolution-state/1",
        "index": score.index,
        "target": score.target,
        "region": score.region,
        "age_seconds": max(0.0, score.updated_at - score.region_started_at),
        "updated_at_monotonic": score.updated_at,
        "transition_glide_rate": score.transition_glide_rate,
        "last_macro_tick_monotonic": score.last_macro_tick_at,
        "active_palettes": dict(score.active_palettes),
        "flags": {
            name: getattr(score, name)
            for name in ("frozen", "silenced", "ending", "macro_stale")
        },
        "density_bias": score.density_bias,
        "live_bpm": state.live_bpm,
        "rotations": {
            layer: {
                "theta": float(current_rotation(erosion)),
                "theta_target": _rotation_spec(erosion.theta_target),
                "level": erosion.level,
                "phase": state.phases[layer],
            }
            for layer, erosion in state.rotations.items()
        },
        "held_notes": {
            str(channel): sorted(pitch for ch, pitch in state.held_notes if ch == channel)
            for channel in range(1, 7)
        },
        "drone_pitch_class": state.drone_pitch_class,
        "drone_allowed_pitch_classes": (
            None
            if state.drone_allowed_pitch_classes is None
            else list(state.drone_allowed_pitch_classes)
        ),
        "self_echo": {
            "active": state.self_echo_active,
            "seconds": state.self_echo_seconds,
            "confidence": state.self_echo_confidence,
        },
        "heartbeat_seq": state.heartbeat_seq,
        "layer_flags": dict(state.layer_flags),
        "last_macro_seq": state.last_macro_seq,
        "seen_cue_ids": sorted(state.seen_cue_ids),
        "runaway": {
            "factor": state.runaway.factor,
            "alert": state.runaway.alert,
            "reason": state.runaway.reason,
        },
        "status": sorted(set(status)),
        "cue": None if cue is None else dict(cue),
    }
    if updated_at_unix is not None:
        payload["updated_at_unix"] = updated_at_unix
    return payload


def _rotation_spec(theta: float) -> str | float:
    """Keep named palette rotations reconstructible without changing brief theta."""
    for spec in ROTATION_DEFAULTS.values():
        if isinstance(spec, str) and math.isclose(
            resolve_rotation(spec), theta, abs_tol=1e-12
        ):
            return spec
    return float(theta)


class MesoRunner:
    """Own file input, loop timing, OSC sends and the best-effort ledger."""

    def __init__(
        self,
        *,
        config: MesoConfig,
        sender: Any | None = None,
        monotonic_clock: Callable[[], float] = time.monotonic,
        unix_clock: Callable[[], float] = time.time,
        sleep_fn: Callable[[float], None] = time.sleep,
        summary_path: str | os.PathLike[str] = DEFAULT_SUMMARY_PATH,
        macro_path: str | os.PathLike[str] = DEFAULT_MACRO_PATH,
        config_path: str | os.PathLike[str] = DEFAULT_CONFIG_PATH,
        state_path: str | os.PathLike[str] = DEFAULT_STATE_PATH,
        ledger_path: str | os.PathLike[str] = DEFAULT_LEDGER_PATH,
        stop_file_path: str | os.PathLike[str] = DEFAULT_STOP_FILE_PATH,
        cue_port: int = CUE_PORT,
        status_port: int = SCORE_PORT,
        capture_ack_port: int = CAPTURE_ACK_PORT,
        fragment_dir: str | os.PathLike[str] = FRAGMENT_DIR,
        capture_seconds: float = DEFAULT_CAPTURE_SECONDS,
        render_dir: str | os.PathLike[str] = DEFAULT_RENDER_DIR,
        cutup_dir: str | os.PathLike[str] = DEFAULT_CUTUP_DIR,
        voice_state_path: str | os.PathLike[str] = DEFAULT_VOICE_STATE,
        cleaned_evidence_path: str | os.PathLike[str] | None = None,
    ):
        if not all(callable(item) for item in (monotonic_clock, unix_clock, sleep_fn)):
            raise MesoRunnerError("invalid_runner_clock")
        if type(cue_port) is not int or not 0 <= cue_port <= 65535:
            raise MesoRunnerError("invalid_cue_port")
        if type(status_port) is not int or not 1024 <= status_port <= 65535:
            raise MesoRunnerError("invalid_status_port")
        if type(capture_ack_port) is not int or not 0 <= capture_ack_port <= 65535:
            raise MesoRunnerError("invalid_capture_ack_port")
        if (
            type(capture_seconds) not in (int, float)
            or not math.isfinite(capture_seconds)
            or not 0 < capture_seconds <= MAX_CAPTURE_SECONDS
        ):
            raise MesoRunnerError("invalid_capture_seconds")
        self.core = MesoCore(config)
        self.config = config
        self.sender = (
            sender if sender is not None else ScoreSender(port=status_port)
        )
        self.monotonic_clock = monotonic_clock
        self.unix_clock = unix_clock
        self.sleep_fn = sleep_fn
        self.summary_path = resolve_tmp_path(summary_path)
        self.macro_path = resolve_tmp_path(macro_path)
        self.config_path = resolve_tmp_path(config_path)
        resolved_cleaned_path = (
            None
            if cleaned_evidence_path is None
            else resolve_cleaned_evidence_path(cleaned_evidence_path)
        )
        self.cleaned_evidence_path = (
            None
            if resolved_cleaned_path is None
            else resolved_cleaned_path.relative_to(_REPO_ROOT)
        )
        self.composition_status: dict[str, object] | None = (
            None
            if self.cleaned_evidence_path is None
            else {
                "mode": "cleaned",
                "source": CLEANED_EVIDENCE_SOURCE,
                "available": False,
                "error": "cleaned_evidence_not_read",
            }
        )
        self.state_path = resolve_tmp_path(state_path)
        self.ledger_path = resolve_tmp_path(ledger_path)
        self.stop_file_path = stop_file_path
        self.fragment_dir = resolve_tmp_path(fragment_dir)
        self.sampler = MesoSampler(
            render_dir=render_dir,
            cutup_dir=cutup_dir,
            fragment_dir=fragment_dir,
            voice_state_path=voice_state_path,
        )
        self.restored_sampler: object = None
        self.capture_seconds = float(capture_seconds)
        self.ledger = ChanceLedger(self.ledger_path)
        self.ledger_error = False
        self.send_error = False
        self.state_write_error = False
        self.exit_reason = "normal"
        self._control_error_logged = False
        self.restore_status: str | None = None
        self.monotonic_offset = 0.0
        self.cue_revision = 0
        self.cue_session_id = f"meso-{os.urandom(16).hex()}"
        self.cue_gate = CueEventGate(
            session_id=self.cue_session_id,
            max_age=1.0,
        )
        self.last_cue_event: CueEvent | None = None
        self.last_cue_packet_at: float | None = None
        self.last_received_cue_at: dict[str, float] = {}
        self.pending_cue_reset: LedgerEvent | None = None
        self.last_cue: dict[str, object] | None = None
        self.last_cue_status: str | None = None
        self.speak_seq = 0
        self.capture_seq = 0
        self.last_speak: dict[str, object] | None = None
        self.last_capture: dict[str, object] | None = None
        self.fragments_state = FragmentState()
        self.capture_deadline: float | None = None
        self.capture_trigger: str | None = None
        self.capture_requested_at: float | None = None
        self.capture_requested_seconds: float | None = None
        self.capture_requested_unix_ms: int | None = None
        self.last_capture_requested_unix_ms: int | None = None
        self.previous_summary: object | None = None
        self.cue_socket: socket.socket | None = None
        cue_socket: socket.socket | None = None
        capture_ack_socket: socket.socket | None = None
        try:
            cue_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            cue_socket.bind(("127.0.0.1", cue_port))
            cue_socket.setblocking(False)
            self.cue_socket = cue_socket
            self.cue_port = int(cue_socket.getsockname()[1])
            capture_ack_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            capture_ack_socket.bind(("127.0.0.1", capture_ack_port))
            capture_ack_socket.setblocking(False)
            self.capture_ack_socket = capture_ack_socket
            self.capture_ack_port = int(capture_ack_socket.getsockname()[1])
        except OSError:
            if capture_ack_socket is not None:
                capture_ack_socket.close()
            if cue_socket is not None:
                cue_socket.close()
            if self.cue_socket is not None:
                self.cue_socket = None
                raise MesoRunnerError("capture_ack_listener_failed") from None
            raise MesoRunnerError("cue_listener_failed") from None

    def _send(self, packets: tuple[bytes, ...]) -> bool:
        all_ok = True
        for packet in packets:
            previous_errors = getattr(self.sender, "send_errors", None)
            try:
                self.sender.send(packet)
            except Exception:
                self.send_error = True
                all_ok = False
                continue
            current_errors = getattr(self.sender, "send_errors", None)
            if (
                type(previous_errors) is int
                and type(current_errors) is int
                and current_errors > previous_errors
            ):
                self.send_error = True
                all_ok = False
        return all_ok

    def _send_sampler_triggers(
        self, triggers: tuple[SamplerTrigger, ...], now: float
    ) -> tuple[tuple[SamplerTrigger, ...], tuple[int, ...]]:
        sent: list[SamplerTrigger] = []
        suppressed: list[int] = []
        for trigger in triggers:
            if not self.sampler.trigger_is_ready(
                trigger.slot, trigger.path, trigger.generation
            ):
                suppressed.append(trigger.channel)
                continue
            try:
                packet = encode_sampler_slice(
                    trigger.channel,
                    trigger.slot,
                    trigger.start,
                    trigger.length,
                    trigger.transpose,
                    trigger.reverse,
                    trigger.gain,
                )
            except ScoreOscError:
                suppressed.append(trigger.channel)
                continue
            if not self._send((packet,)):
                suppressed.append(trigger.channel)
                continue
            self.sampler.mark_triggered(
                trigger.slot,
                now=now,
                length=trigger.length,
                transpose=trigger.transpose,
            )
            sent.append(trigger)
        return tuple(sent), tuple(suppressed)

    def _restore_state(
        self, now_monotonic: float, now_unix: float
    ) -> tuple[MesoState, bool, str | None]:
        fresh = self.core.initial_state(now_monotonic)
        try:
            target = resolve_tmp_path(self.state_path)
            with target.open("rb") as source:
                raw = source.read(STATE_MAX_BYTES + 1)
        except FileNotFoundError:
            return fresh, False, None
        except MesoRunnerError:
            return fresh, False, "state_path_invalid"
        except OSError:
            return fresh, False, "state_read_failed"
        if len(raw) > STATE_MAX_BYTES:
            return fresh, False, "state_document_too_large"
        try:
            payload = json.loads(
                raw.decode("utf-8"),
                object_pairs_hook=_json_object,
                parse_constant=_reject_json_constant,
            )
        except (UnicodeDecodeError, TypeError, ValueError):
            return fresh, False, "invalid_state_json"
        try:
            state, speak_seq, capture_seq = restore_meso_state(
                payload,
                now_monotonic=now_monotonic,
                now_unix=now_unix,
                config=self.config,
            )
        except MesoError as exc:
            return fresh, False, exc.code
        self.speak_seq = speak_seq
        self.capture_seq = capture_seq
        self.fragments_state = self._restore_fragment_inventory(payload)
        saved_sampler = payload.get("sampler")
        self.restored_sampler = saved_sampler if isinstance(saved_sampler, Mapping) else None
        return state, True, None

    def _restore_fragment_inventory(self, payload: Mapping[str, Any]) -> FragmentState:
        """Restore only files that still pass the fragment manager's checks."""
        saved = payload.get("fragments_ready")
        if not isinstance(saved, list) or len(saved) > FragmentState().ring_size:
            return FragmentState()
        relative_dir = self.fragment_dir.relative_to(_REPO_ROOT).as_posix()
        records: list[FragmentRecord] = []
        seen_paths: set[str] = set()
        for item in saved:
            if not isinstance(item, Mapping):
                continue
            fragment_path = item.get("path")
            fragment_id = item.get("id")
            created_at = item.get("created_at")
            seconds = item.get("seconds")
            size = item.get("bytes")
            generation = item.get("generation")
            lineage = item.get("lineage")
            source = item.get("source")
            label = item.get("label")
            try:
                created_at_number = float(created_at)
                seconds_number = float(seconds)
            except (OverflowError, TypeError, ValueError):
                continue
            if (
                type(fragment_path) is not str
                or type(fragment_id) is not str
                or type(created_at) not in (int, float)
                or not math.isfinite(created_at_number)
                or type(seconds) not in (int, float)
                or not math.isfinite(seconds_number)
                or not 0.0 < seconds_number <= 9.0
                or type(size) is not int
                or type(generation) is not int
                or not 0 <= generation <= (1 << 31) - 1
                or not isinstance(lineage, list)
                or len(lineage) > FragmentState().ring_size
                or any(
                    type(value) is not int
                    or not 0 <= value <= (1 << 31) - 1
                    for value in lineage
                )
                or created_at_number < 0
                or (bool(lineage) and generation != max(lineage) + 1)
                or (not lineage and generation != 0)
            ):
                continue
            candidate = Path(fragment_path)
            if (
                candidate.is_absolute()
                or candidate.parent.as_posix() != relative_dir
                or not is_capture_filename(candidate.name)
                or candidate.stem != fragment_id
                or fragment_path in seen_paths
            ):
                continue
            try:
                expected_source, expected_label = capture_filename_metadata(
                    candidate.name
                )
            except FragmentError:
                continue
            if (
                self.cleaned_evidence_path is not None
                and expected_source != CLEANED_CAPTURE_SOURCE
            ):
                continue
            if (
                (source is None) != (label is None)
                or (
                    source is not None
                    and (source, label) != (expected_source, expected_label)
                )
            ):
                continue
            # The distinct cleaned filename is the validated compatibility
            # marker; infer its fixed metadata when restoring pre-metadata rows.
            source, label = expected_source, expected_label
            try:
                absolute = self._safe_fragment_path(_REPO_ROOT / candidate)
                actual_seconds, actual_size = check_fragment_file(
                    absolute,
                    directory=self.fragment_dir,
                    require_24_bit=source == CLEANED_CAPTURE_SOURCE,
                )
            except (MesoRunnerError, FragmentError, OSError):
                continue
            if (
                not math.isclose(actual_seconds, seconds_number, abs_tol=0.05)
                or actual_size != size
            ):
                continue
            records.append(
                FragmentRecord(
                    id=fragment_id,
                    path=fragment_path,
                    created_at=created_at_number,
                    seconds=actual_seconds,
                    bytes=actual_size,
                    generation=generation,
                    parent_generations=tuple(lineage),
                    # Startup sends /eu/alloff; playback cannot be presumed active.
                    playing=False,
                    source=source,
                    label=label,
                )
            )
            seen_paths.add(fragment_path)
        return FragmentState(records=tuple(records))

    def _read_summary(self) -> object | None:
        return _read_document(self.summary_path, 8 * 1024)

    def _read_cleaned_evidence(self) -> tuple[object | None, str | None]:
        """Read the current bounded envelope; never retain or fall back to an older one."""
        if self.cleaned_evidence_path is None:
            return None, None
        try:
            target = resolve_cleaned_evidence_path(self.cleaned_evidence_path)
            with target.open("rb") as source:
                payload = source.read(CLEANED_EVIDENCE_MAX_BYTES + 1)
        except FileNotFoundError:
            return None, "cleaned_evidence_missing"
        except (MesoRunnerError, OSError):
            return None, "cleaned_evidence_read_failed"
        if len(payload) > CLEANED_EVIDENCE_MAX_BYTES:
            return None, "cleaned_evidence_too_large"
        try:
            document = json.loads(
                payload.decode("utf-8"),
                object_pairs_hook=_json_object,
                parse_constant=_reject_json_constant,
            )
        except (UnicodeDecodeError, TypeError, ValueError, RecursionError):
            return None, "cleaned_evidence_malformed"
        return document, None

    def _read_macro(self):
        try:
            target = resolve_tmp_path(self.macro_path)
            with target.open("rb") as source:
                payload = source.read(MACRO_INBOX_MAX_BYTES + 1)
            if len(payload) > MACRO_INBOX_MAX_BYTES:
                return None, True
            return parse_macro_inbox(payload.decode("utf-8")), False
        except FileNotFoundError:
            return None, False
        except (MesoError, MesoRunnerError, OSError, UnicodeDecodeError, ValueError):
            return None, True

    def _read_config(self) -> tuple[MesoConfig, bool]:
        try:
            target = resolve_tmp_path(self.config_path)
            with target.open("rb") as source:
                payload = source.read(CONFIG_MAX_BYTES + 1)
            if len(payload) > CONFIG_MAX_BYTES:
                return self.config, True
            config = parse_dissolution_config(
                payload.decode("utf-8"), default_seed=self.config.seed
            )
            return config, False
        except FileNotFoundError:
            return self.config, False
        except (MesoError, MesoRunnerError, OSError, UnicodeDecodeError, ValueError):
            return self.config, True

    def _record_events(self, events) -> None:
        all_ok = True
        for event in events:
            try:
                resolve_tmp_path(self.ledger_path)
                if event.kind == "lot":
                    lot = event.record["lot"]
                    if not isinstance(lot, Lot):
                        all_ok = False
                        continue
                    ok = self.ledger.record_lot(
                        lot,
                        event.record.get("frame"),
                        float(event.record["t"]),
                    )
                else:
                    ok = self.ledger.append(event.kind, event.record)
                all_ok = all_ok and ok
            except Exception:
                all_ok = False
        if events:
            self.ledger_error = not all_ok
        elif self.ledger.last_error is None and self.ledger_error:
            self.ledger_error = False

    def _capture_event(
        self,
        trigger: str,
        outcome: str,
        now: float,
        *,
        generation: int | None = None,
        lineage=(),
        **details: object,
    ) -> LedgerEvent:
        record = fragment_ledger_record(
            trigger,
            outcome,
            generation,
            lineage,
            now=now,
        )
        record.update(details)
        return LedgerEvent("capture", record)

    def _safe_fragment_path(self, path: str | os.PathLike[str]) -> Path:
        candidate = resolve_tmp_path(path)
        try:
            candidate.relative_to(resolve_tmp_path(self.fragment_dir))
        except ValueError:
            raise MesoRunnerError("fragment_path_outside_directory") from None
        return candidate

    def _ensure_fragment_dir(self) -> None:
        target = resolve_tmp_path(self.fragment_dir)
        target.mkdir(parents=True, exist_ok=True)
        resolve_tmp_path(target)

    def _clear_capture(self) -> None:
        self.fragments_state = abort_capture(self.fragments_state)
        self.capture_deadline = None
        self.capture_trigger = None
        self.capture_requested_at = None
        self.capture_requested_seconds = None
        self.capture_requested_unix_ms = None

    def _discard_unregistered_fragment(
        self,
        filename: str,
        *,
        not_before_ms: int | None,
        not_after_ms: int,
    ) -> None:
        try:
            path = self._capture_ack_path(filename)
            timestamp_ms = int(filename[5:].split("-", 1)[0])
        except MesoRunnerError:
            return
        except (IndexError, ValueError):
            return
        if (
            not_before_ms is None
            or timestamp_ms < not_before_ms
            or timestamp_ms > not_after_ms
        ):
            return
        registered = {
            resolve_tmp_path(_REPO_ROOT / record.path)
            for record in self.fragments_state.records
        }
        if path in registered:
            return
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass

    def _begin_capture(
        self,
        trigger: str,
        region: str,
        now: float,
        *,
        origin: str | None = None,
    ) -> tuple[LedgerEvent, ...]:
        origin_details = {} if origin is None else {"origin": origin}
        try:
            self._ensure_fragment_dir()
        except (MesoRunnerError, OSError):
            return (
                self._capture_event(
                    trigger,
                    "rejected",
                    now,
                    region=region,
                    reason="fragment_directory_unavailable",
                    **origin_details,
                ),
            )
        next_state, outcome = request_capture(
            self.fragments_state, trigger, region, now
        )
        if outcome == "cooldown":
            return (
                LedgerEvent(
                    "capture-cooldown",
                    {
                        "t": now,
                        "trigger": trigger,
                        "region": region,
                        "reason": "cooldown",
                        **origin_details,
                    },
                ),
            )
        if outcome != "start":
            return (
                self._capture_event(
                    trigger,
                    outcome,
                    now,
                    region=region,
                    **origin_details,
                ),
            )
        try:
            requested_unix = float(self.unix_clock())
            if not math.isfinite(requested_unix):
                raise ValueError
            requested_unix_ms = int(requested_unix * 1000)
        except (OverflowError, TypeError, ValueError):
            return (
                self._capture_event(
                    trigger,
                    "rejected",
                    now,
                    region=region,
                    reason="invalid_capture_clock",
                    **origin_details,
                ),
            )
        try:
            packet = encode_capture(self.capture_seconds)
        except ScoreOscError as exc:
            self.fragments_state = abort_capture(next_state)
            return (
                self._capture_event(
                    trigger,
                    "rejected",
                    now,
                    region=region,
                    reason=exc.code,
                    **origin_details,
                ),
            )
        self.fragments_state = next_state
        self.capture_deadline = now + CAPTURE_TIMEOUT_SECONDS
        self.capture_trigger = trigger
        self.capture_requested_at = now
        self.capture_requested_seconds = self.capture_seconds
        self.capture_requested_unix_ms = requested_unix_ms
        self.last_capture_requested_unix_ms = requested_unix_ms
        self._send((packet,))
        return (
            self._capture_event(
                trigger,
                "requested",
                now,
                region=region,
                seconds=self.capture_seconds,
                timeout_seconds=CAPTURE_TIMEOUT_SECONDS,
                **origin_details,
            ),
        )

    def _expire_capture(self, now: float) -> tuple[LedgerEvent, ...]:
        if (
            not self.fragments_state.capture_active
            or self.capture_deadline is None
            or now < self.capture_deadline
        ):
            return ()
        trigger = self.capture_trigger or "unknown"
        self._clear_capture()
        return (
            self._capture_event(
                trigger,
                "timeout",
                now,
                timeout_seconds=CAPTURE_TIMEOUT_SECONDS,
            ),
        )

    def _capture_ack_path(self, filename: str) -> Path:
        if type(filename) is not str:
            raise MesoRunnerError("invalid_capture_filename")
        candidate = self._safe_fragment_path(self.fragment_dir / filename)
        try:
            if candidate.parent != self.fragment_dir:
                raise ValueError
        except (TypeError, ValueError):
            raise MesoRunnerError("invalid_capture_filename") from None
        return candidate

    def _read_capture_ack(self, now: float) -> tuple[LedgerEvent, ...]:
        """Process at most one bounded, loopback-only Max acknowledgement."""
        try:
            packet, address = self.capture_ack_socket.recvfrom(
                max(MAX_CAPTURE_ACK_PACKET_BYTES, MAX_SAMPLER_ACK_PACKET_BYTES) + 1
            )
        except BlockingIOError:
            return ()
        except OSError:
            return (
                self._capture_event(
                    "ack",
                    "receive-error",
                    now,
                ),
            )
        try:
            source = ipaddress.ip_address(address[0])
        except (IndexError, TypeError, ValueError):
            source = None
        if source is None or not source.is_loopback:
            return (
                self._capture_event(
                    "ack",
                    "rejected",
                    now,
                    reason="non_loopback",
                ),
            )
        try:
            sampler_ack = decode_sampler_loaded(packet)
        except ScoreOscError as sampler_error:
            if packet.startswith(b"/eu/sampler/loaded\0"):
                return (
                    LedgerEvent(
                        "status",
                        {
                            "t": now,
                            "phase": "meso_sampler",
                            "event": "sampler-ack-rejected",
                            "reason": sampler_error.code,
                        },
                    ),
                )
            sampler_ack = None
        if sampler_ack is not None:
            try:
                event = self.sampler.acknowledge(
                    sampler_ack.slot, sampler_ack.ready, now
                )
            except MesoSamplerError as exc:
                event = LedgerEvent(
                    "status",
                    {
                        "t": now,
                        "phase": "meso_sampler",
                        "event": "sampler-ack-rejected",
                        "slot": sampler_ack.slot,
                        "ready": sampler_ack.ready,
                        "reason": exc.code,
                    },
                )
            return (event,)
        try:
            acknowledgement = decode_capture_ack(packet)
        except ScoreOscError as exc:
            details = {}
            if exc.received_typetag is not None:
                details["received_typetag"] = exc.received_typetag
            return (
                self._capture_event(
                    "ack",
                    "rejected",
                    now,
                    reason=exc.code,
                    **details,
                ),
            )
        if acknowledgement.status == "busy":
            was_active = self.fragments_state.capture_active
            trigger = self.capture_trigger or "ack"
            self._clear_capture()
            return (
                self._capture_event(
                    trigger,
                    "busy",
                    now,
                    reason="max_busy" if was_active else "unsolicited_busy",
                ),
            )

        assert acknowledgement.filename is not None
        assert acknowledgement.seconds is not None
        if (
            not self.fragments_state.capture_active
            or self.capture_deadline is None
            or now >= self.capture_deadline
        ):
            try:
                now_unix_ms = int(float(self.unix_clock()) * 1000) + 1000
            except (OverflowError, TypeError, ValueError):
                now_unix_ms = 0
            self._discard_unregistered_fragment(
                acknowledgement.filename,
                not_before_ms=self.last_capture_requested_unix_ms,
                not_after_ms=now_unix_ms,
            )
            return (
                self._capture_event(
                    "ack",
                    "rejected",
                    now,
                    reason="stale_ack",
                    filename=acknowledgement.filename,
                ),
            )
        try:
            filename_timestamp_ms = int(
                acknowledgement.filename[5:].split("-", 1)[0]
            )
            now_unix_ms = int(float(self.unix_clock()) * 1000) + 1000
        except (OverflowError, TypeError, ValueError):
            filename_timestamp_ms = -1
            now_unix_ms = 0
        if (
            self.capture_requested_unix_ms is None
            or filename_timestamp_ms < self.capture_requested_unix_ms
            or filename_timestamp_ms > now_unix_ms
        ):
            self._discard_unregistered_fragment(
                acknowledgement.filename,
                not_before_ms=self.last_capture_requested_unix_ms,
                not_after_ms=now_unix_ms,
            )
            return (
                self._capture_event(
                    "ack",
                    "rejected",
                    now,
                    reason="stale_ack",
                    filename=acknowledgement.filename,
                ),
            )
        source, label = capture_filename_metadata(
            acknowledgement.filename
        )
        trigger = self.capture_trigger or "ack"
        if (
            self.cleaned_evidence_path is not None
            and source != CLEANED_CAPTURE_SOURCE
        ):
            self._discard_unregistered_fragment(
                acknowledgement.filename,
                not_before_ms=self.capture_requested_unix_ms,
                not_after_ms=now_unix_ms,
            )
            self._clear_capture()
            return (
                self._capture_event(
                    trigger,
                    "rejected",
                    now,
                    reason="cleaned_capture_required",
                    filename=acknowledgement.filename,
                ),
            )
        try:
            self._ensure_fragment_dir()
            path = self._capture_ack_path(acknowledgement.filename)
            existing_path = resolve_tmp_path(path)
            if any(
                existing_path == resolve_tmp_path(_REPO_ROOT / record.path)
                for record in self.fragments_state.records
            ):
                raise MesoRunnerError("duplicate_capture_filename")
            seconds, size = check_fragment_file(
                path,
                directory=self.fragment_dir,
                require_24_bit=source == CLEANED_CAPTURE_SOURCE,
            )
            if abs(seconds - acknowledgement.seconds) > 0.05:
                raise FragmentError("capture_ack_duration_mismatch")
            if (
                self.capture_requested_seconds is None
                or seconds > self.capture_requested_seconds + 0.05
                or acknowledgement.seconds > self.capture_requested_seconds + 0.05
            ):
                raise FragmentError("capture_exceeds_requested_duration")
        except (MesoRunnerError, FragmentError) as exc:
            code = getattr(exc, "code", str(exc))
            if code != "duplicate_capture_filename":
                self._discard_unregistered_fragment(
                    acknowledgement.filename,
                    not_before_ms=self.capture_requested_unix_ms,
                    not_after_ms=now_unix_ms,
                )
            self._clear_capture()
            return (
                self._capture_event(
                    trigger,
                    "rejected",
                    now,
                    reason=code,
                    filename=acknowledgement.filename,
                    ack_seconds=acknowledgement.seconds,
                ),
            )
        except OSError:
            self._discard_unregistered_fragment(
                acknowledgement.filename,
                not_before_ms=self.capture_requested_unix_ms,
                not_after_ms=now_unix_ms,
            )
            self._clear_capture()
            return (
                self._capture_event(
                    trigger,
                    "rejected",
                    now,
                    reason="fragment_io_error",
                    filename=acknowledgement.filename,
                ),
            )

        relative_path = path.relative_to(_REPO_ROOT).as_posix()
        playing_generations = tuple(
            record.generation
            for record in self.fragments_state.records
            if record.playing
        )
        next_state, record, eviction = complete_capture(
            self.fragments_state,
            relative_path,
            seconds,
            size,
            now,
            playing_generations,
            source=source,
            label=label,
        )
        self.capture_deadline = None
        self.capture_trigger = None
        self.capture_requested_at = None
        self.capture_requested_seconds = None
        self.capture_requested_unix_ms = None
        if eviction == "ring-overflow":
            self._clear_capture()
            try:
                path.unlink()
            except OSError:
                pass
            return (
                self._capture_event(
                    trigger,
                    "rejected",
                    now,
                    reason="ring-overflow",
                    filename=acknowledgement.filename,
                ),
            )
        self.fragments_state = next_state
        assert record is not None
        evicted_paths = eviction if isinstance(eviction, tuple) else ()
        return (
            self._capture_event(
                trigger,
                "accepted",
                now,
                generation=record.generation,
                lineage=record.parent_generations,
                filename=acknowledgement.filename,
                path=record.path,
                seconds=record.seconds,
                bytes=record.bytes,
                **(
                    {"source": record.source, "label": record.label}
                    if record.source is not None
                    else {}
                ),
                evicted=list(evicted_paths),
            ),
        )

    def _publish(self, state: MesoState, status: tuple[str, ...]) -> None:
        current = set(status)
        if self.restore_status is not None:
            current.add(self.restore_status)
        if self.last_cue_status is not None:
            current.add(self.last_cue_status)
        if self.ledger_error:
            current.add("ledger-error")
        if self.send_error:
            current.add("osc-send-error")
        if self.state_write_error:
            current.add("state-write-error")
        if self.composition_status is not None:
            current.add(
                "composition-cleaned"
                if self.composition_status.get("available") is True
                else "composition-cleaned-unavailable"
            )
        try:
            score_updated_at_unix = float(self.unix_clock()) - max(
                0.0,
                float(self.monotonic_clock())
                + self.monotonic_offset
                - state.score.updated_at,
            )
            document = {
                **state_payload(
                    state,
                    tuple(current),
                    cue=self.last_cue,
                    updated_at_unix=score_updated_at_unix,
                ),
                "sampler": self.sampler.state_payload(),
                "speak_seq": self.speak_seq,
                "capture_seq": self.capture_seq,
                "last_speak": self.last_speak,
                "last_capture": self.last_capture,
                "capture_active": self.fragments_state.capture_active,
                "fragments_ready": [
                    {
                        "id": record.id,
                        "path": record.path,
                        "created_at": record.created_at,
                        "seconds": record.seconds,
                        "bytes": record.bytes,
                        "generation": record.generation,
                        "lineage": list(record.parent_generations),
                        "playing": record.playing,
                        **(
                            {"source": record.source, "label": record.label}
                            if record.source is not None
                            else {}
                        ),
                    }
                    for record in self.fragments_state.records
                ],
            }
            if self.composition_status is not None:
                document["composition"] = dict(self.composition_status)
            _atomic_write_json(
                self.state_path,
                document,
            )
            self.state_write_error = False
        except (MesoRunnerError, OSError, TypeError, ValueError):
            self.state_write_error = True

    def _cue_record(
        self,
        *,
        now: float,
        cue: str | None,
        sequence: int | None,
        accepted: bool,
        reason: str,
    ) -> LedgerEvent:
        record: dict[str, object] = {
            "t": now,
            "event": "cue",
            "cue": cue,
            "seq": sequence,
            "accepted": accepted,
            "reason": reason,
        }
        self.last_cue = {
            "name": cue,
            "seq": sequence,
            "accepted": accepted,
            "reason": reason,
            "received_at_monotonic": now,
        }
        cue_label = cue if cue in CUE_POLICIES else "unknown"
        sequence_label = str(sequence) if sequence is not None else "-"
        decision_label = "accepted" if accepted else "rejected"
        self.last_cue_status = (
            f"cue:{cue_label}:{sequence_label}:{decision_label}:{reason}"
        )[:80]
        if accepted and cue == "speak":
            self._mark_speak_requested()
        elif accepted and cue == "capture":
            self._mark_capture_requested()
        return LedgerEvent("action" if accepted else "rejected", record)

    def _mark_speak_requested(self) -> None:
        self.speak_seq += 1
        self.last_speak = {
            "seq": self.speak_seq,
            "t_unix": float(self.unix_clock()),
        }

    def _mark_capture_requested(self) -> None:
        self.capture_seq += 1
        self.last_capture = {
            "seq": self.capture_seq,
            "t_unix": float(self.unix_clock()),
        }

    def _read_cue(self, now: float) -> tuple[str | None, LedgerEvent | None, bool]:
        """Read and decide one loopback cue without queuing deferred work."""
        assert self.cue_socket is not None
        try:
            packet, address = self.cue_socket.recvfrom(MAX_CUE_PACKET_BYTES + 1)
        except BlockingIOError:
            return None, None, False
        except OSError:
            return None, self._cue_record(
                now=now,
                cue=None,
                sequence=None,
                accepted=False,
                reason="cue_receive_error",
            ), True

        try:
            source = ipaddress.ip_address(address[0])
        except (IndexError, TypeError, ValueError):
            source = None
        if source is None or not source.is_loopback:
            event = self._cue_record(
                now=now,
                cue=None,
                sequence=None,
                accepted=False,
                reason="non_loopback",
            )
            return None, event, True

        try:
            cue_name, sequence = decode_cue(packet)
        except ScoreOscError as exc:
            event = self._cue_record(
                now=now,
                cue=None,
                sequence=None,
                accepted=False,
                reason=exc.code,
            )
            return None, event, True

        previous_event = self.last_cue_event
        previous_sequence = self.cue_gate.last_sequence
        reset = (
            previous_sequence > 0
            and sequence <= previous_sequence
            and self.last_cue_packet_at is not None
            and now - self.last_cue_packet_at >= 1.0
        )
        if reset:
            self.cue_gate = CueEventGate(
                session_id=self.cue_session_id,
                max_age=1.0,
            )
            self.last_cue_event = None
            previous_event = None
        self.last_cue_packet_at = now
        if previous_event is not None and sequence == previous_event.sequence:
            issued_at = previous_event.issued_at
            revision = previous_event.state_revision
        else:
            issued_at = now
            revision = self.cue_revision
        event = CueEvent(
            session_id=self.cue_session_id,
            sequence=sequence,
            cue=cue_name,
            state_revision=revision,
            issued_at=issued_at,
        )
        decision = self.cue_gate.check(
            event,
            now=now,
            current_revision=self.cue_revision,
        )
        if self.cue_gate.last_sequence > 0:
            self.last_cue_event = event
        accepted = decision.accepted
        reason = decision.reason
        if accepted and cue_name == "kill":
            accepted = False
            reason = "live_owned_kill"
        if accepted and cue_name != "kill":
            previous_received_at = self.last_received_cue_at.get(cue_name)
            if (
                previous_received_at is not None
                and now - previous_received_at < CUE_DEBOUNCE_SECONDS
            ):
                accepted = False
                reason = "debounced"
            self.last_received_cue_at[cue_name] = now
        cue_to_apply = cue_name if accepted else None
        record = self._cue_record(
            now=now,
            cue=cue_name,
            sequence=sequence,
            accepted=accepted,
            reason=reason,
        )
        if reset:
            self.pending_cue_reset = LedgerEvent(
                "status",
                {
                    "t": now,
                    "event": "cue-seq-reset",
                    "previous_seq": previous_sequence,
                    "seq": sequence,
                },
            )
        return cue_to_apply, record, True

    def _send_status(self, state: MesoState) -> None:
        score = state.score
        packet = encode_status(
            {
                "region_index": score.region_state.region_index,
                "dissolution_index": score.index,
                "frozen": score.frozen,
                "silenced": score.silenced,
                "ending": score.ending,
                "macro_stale": score.macro_stale,
                "runaway_alert": state.runaway.alert,
                "self_echo_active": state.self_echo_active,
                "pitch_class": (
                    state.drone_pitch_class
                    if state.drone_pitch_class is not None
                    else -1
                ),
            }
        )
        self._send((packet,))

    def _stop_file_is_present(self) -> bool:
        try:
            return stop_requested("meso", stop_file_path=self.stop_file_path)
        except RunControlError as exc:
            if not self._control_error_logged:
                print(f"meso stop control rejected: {exc}", file=sys.stderr)
                self._control_error_logged = True
            return False

    def run(self, *, stop_event: Any, max_iterations: int | None = None) -> MesoState:
        is_set = getattr(stop_event, "is_set", None)
        if not callable(is_set):
            raise MesoRunnerError("invalid_stop_event")
        if max_iterations is not None and (
            type(max_iterations) is not int or max_iterations < 0
        ):
            raise MesoRunnerError("invalid_max_iterations")
        self.exit_reason = "normal"
        try:
            clear_stop_file("meso", stop_file_path=self.stop_file_path)
        except RunControlError as exc:
            print(f"meso stop control rejected: {exc}", file=sys.stderr)
            self._control_error_logged = True
        clock_now = float(self.monotonic_clock())
        now_unix = float(self.unix_clock())
        self._send((encode_alloff(),))
        state, restored, restore_error = self._restore_state(clock_now, now_unix)
        self.monotonic_offset = state.last_now - clock_now
        now = state.last_now
        if restored:
            self.restore_status = "state-restored"
        elif restore_error is not None:
            self.restore_status = "state-restore-failed"
        next_publish = now
        iterations = 0
        consecutive_tick_failures = 0
        try:
            try:
                self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
            except OSError:
                self.ledger_error = True
            if restored:
                self._record_events(
                    (
                        LedgerEvent(
                            "status",
                            {
                                "t": now,
                                "status": "state-restored",
                                "region": state.score.region,
                                "index": state.score.index,
                            },
                        ),
                    )
                )
            elif restore_error is not None:
                self._record_events(
                    (
                        LedgerEvent(
                            "status",
                            {
                                "t": now,
                                "status": "state-restore-failed",
                                "reason": restore_error,
                            },
                        ),
                    )
                )
            if (
                (max_iterations is None or max_iterations > 0)
                and not is_set()
                and not state.score.ending
            ):
                sampler_packets, sampler_events = self.sampler.start(
                    now,
                    self.fragments_state,
                    self.restored_sampler,
                )
                self._send(sampler_packets)
                self._record_events(sampler_events)
            while not is_set() and (
                max_iterations is None or iterations < max_iterations
            ):
                if self._stop_file_is_present():
                    self.exit_reason = "stop-file"
                    break
                tick_clock_started = float(self.monotonic_clock())
                tick_started = tick_clock_started + self.monotonic_offset
                self.fragments_state = self.sampler.refresh_fragment_playing(
                    self.fragments_state, tick_started
                )
                capture_seq_before = self.capture_seq
                cue_name, cue_event, cue_arrived = self._read_cue(tick_started)
                coda_active = state.score.ending or cue_name == "end"
                capture_region = state.score.region
                sampler_events = []
                if not coda_active:
                    sampler_packets, sampler_sync_events = self.sampler.sync(
                        tick_started, self.fragments_state
                    )
                    self._send(sampler_packets)
                    sampler_events.extend(sampler_sync_events)
                capture_events = list(self._expire_capture(tick_started))
                capture_events.extend(self._read_capture_ack(tick_started))
                sampler_ack_events = [
                    event
                    for event in capture_events
                    if event.record.get("phase") == "meso_sampler"
                ]
                capture_events = [
                    event
                    for event in capture_events
                    if event.record.get("phase") != "meso_sampler"
                ]
                sampler_events.extend(sampler_ack_events)
                mira_capture_requested = self.capture_seq > capture_seq_before
                if mira_capture_requested:
                    if coda_active:
                        capture_events.append(
                            self._capture_event(
                                "cue",
                                "suppressed",
                                tick_started,
                                region=state.score.region,
                                reason="ending",
                            )
                        )
                    else:
                        capture_events.extend(
                            self._begin_capture(
                                "cue", state.score.region, tick_started
                            )
                        )
                inbox, inbox_invalid = self._read_macro()
                mira_cue_accepted = (
                    cue_event is not None
                    and cue_event.record.get("accepted") is True
                )
                macro_capture_suppressed = (
                    coda_active
                    and not mira_cue_accepted
                    and inbox is not None
                    and inbox.cue is not None
                    and inbox.cue.name == "capture"
                    and (
                        state.last_macro_seq is None
                        or inbox.seq > state.last_macro_seq
                    )
                    and inbox.cue.identifier not in state.seen_cue_ids
                )
                active_config, config_invalid = self._read_config()
                self.config = active_config
                summary = self._read_summary()
                cleaned_evidence = None
                cleaned_read_error = None
                tick_options: dict[str, object] = {}
                if self.cleaned_evidence_path is not None:
                    cleaned_evidence, cleaned_read_error = (
                        self._read_cleaned_evidence()
                    )
                    self.composition_status = {
                        "mode": "cleaned",
                        "source": CLEANED_EVIDENCE_SOURCE,
                        "available": False,
                        "error": (
                            cleaned_read_error
                            if cleaned_read_error is not None
                            else "cleaned_evidence_unvalidated"
                        ),
                    }
                    tick_options["cleaned_evidence"] = cleaned_evidence
                try:
                    result = self.core.tick(
                        state,
                        tick_started,
                        summary,
                        inbox,
                        now_unix=float(self.unix_clock()),
                        config=active_config,
                        macro_invalid=inbox_invalid,
                        config_invalid=config_invalid,
                        ledger_error=self.ledger_error,
                        cue=cue_name,
                        sampler_slots=self.sampler.eligible_slots(
                            tick_started, self.fragments_state
                        ),
                        **tick_options,
                    )
                except Exception:
                    consecutive_tick_failures += 1
                    traceback.print_exc(file=sys.stderr)
                    self._record_events((*capture_events, *sampler_events))
                    reason = f"tick_exception:{consecutive_tick_failures}"
                    self._record_events((LedgerEvent(
                        "status",
                        {"t": tick_started, "status": "tick-error", "reason": reason},
                    ),))
                    self._send((encode_alloff(),))
                    self._publish(state, ("tick-error",))
                    self._send_status(state)
                    if consecutive_tick_failures >= 5:
                        print("meso exiting: 5 consecutive tick failures", file=sys.stderr)
                        break
                    iterations += 1
                    if max_iterations is not None and iterations >= max_iterations:
                        break
                    elapsed = max(
                        0.0, float(self.monotonic_clock()) - tick_clock_started
                    )
                    self.sleep_fn(max(LOOP_SECONDS, min(1.0, LOOP_SECONDS * consecutive_tick_failures) - elapsed))
                    continue
                consecutive_tick_failures = 0
                if self.cleaned_evidence_path is not None:
                    available = (
                        result.composition_error is None
                        and result.composition_features is not None
                    )
                    self.composition_status = {
                        "mode": "cleaned",
                        "source": CLEANED_EVIDENCE_SOURCE,
                        "available": available,
                        "error": (
                            cleaned_read_error
                            or result.composition_error
                            or (None if available else "cleaned_features_unavailable")
                        ),
                    }
                state = result.state
                macro_capture_requested = False
                macro_speak_requested = False
                if macro_capture_suppressed:
                    macro_capture_requested = True
                    capture_events.append(
                        self._capture_event(
                            "cue",
                            "suppressed",
                            tick_started,
                            region=capture_region,
                            reason="ending",
                            origin="macro",
                        )
                    )
                elif result.macro_cue is not None:
                    if result.macro_cue.name == "capture":
                        self._mark_capture_requested()
                        macro_capture_requested = True
                        capture_events.extend(
                            self._begin_capture(
                                "cue",
                                capture_region,
                                tick_started,
                                origin="macro",
                            )
                        )
                    elif result.macro_cue.name == "speak":
                        self._mark_speak_requested()
                        macro_speak_requested = True
                cue_capture_requested = (
                    mira_capture_requested or macro_capture_requested
                )
                if (
                    not cue_capture_requested
                    and "summary-stale" not in result.status
                    and self.previous_summary is not None
                ):
                    trigger = detect_trigger(self.previous_summary, summary)
                    if trigger is not None:
                        if coda_active:
                            capture_events.append(
                                self._capture_event(
                                    trigger,
                                    "suppressed",
                                    tick_started,
                                    region=state.score.region,
                                    reason="ending",
                                )
                            )
                        else:
                            capture_events.extend(
                                self._begin_capture(
                                    trigger, state.score.region, tick_started
                                )
                            )
                self.previous_summary = summary
                if cue_name is not None:
                    self.cue_revision += 1
                self._send(result.packets)
                sent_triggers, suppressed_triggers = self._send_sampler_triggers(
                    result.sampler_triggers, tick_started
                )
                self.sampler.record_trigger_counters(
                    sent_triggers,
                    (*result.sampler_suppressed, *suppressed_triggers),
                )
                self.fragments_state = self.sampler.refresh_fragment_playing(
                    self.fragments_state, tick_started
                )
                events = (
                    result.events
                    if cue_event is None
                    else (*result.events, cue_event)
                )
                events = (*events, *capture_events, *sampler_events)
                if self.pending_cue_reset is not None:
                    events = (*events, self.pending_cue_reset)
                    self.pending_cue_reset = None
                self._record_events(events)
                publish_due = (
                    tick_started >= next_publish
                    or bool(capture_events)
                    or cue_arrived
                    or macro_speak_requested
                )
                if publish_due:
                    self._publish(state, result.status)
                    next_publish = tick_started + STATE_SECONDS
                if cue_arrived or publish_due:
                    self._send_status(state)
                iterations += 1
                if max_iterations is not None and iterations >= max_iterations:
                    break
                elapsed = max(
                    0.0, float(self.monotonic_clock()) - tick_clock_started
                )
                self.sleep_fn(max(0.0, LOOP_SECONDS - elapsed))
        finally:
            if self.fragments_state.capture_active:
                self._record_events(
                    (
                        self._capture_event(
                            self.capture_trigger or "unknown",
                            "shutdown-abort",
                            float(self.monotonic_clock()) + self.monotonic_offset,
                        ),
                    )
                )
                self.fragments_state = abort_capture(self.fragments_state)
            self.capture_deadline = None
            self.capture_trigger = None
            self.capture_requested_at = None
            self.capture_requested_seconds = None
            stopped = self.core.shutdown(state)
            self._send(stopped.packets)
            state = stopped.state
            self._publish(state, ("stopped",))
            self._send_status(state)
            if self.exit_reason == "stop-file":
                self._record_events(
                    (
                        LedgerEvent(
                            "status",
                            {
                                "t": float(self.monotonic_clock())
                                + self.monotonic_offset,
                                "phase": "meso",
                                "event": "exit",
                                "reason": "stop-file",
                            },
                        ),
                    )
                )
                try:
                    remove_stop_file(
                        "meso", stop_file_path=self.stop_file_path
                    )
                except RunControlError as exc:
                    print(f"meso stop control cleanup failed: {exc}", file=sys.stderr)
            close = getattr(self.sender, "close", None)
            if callable(close):
                try:
                    close()
                except Exception:
                    pass
            if self.cue_socket is not None:
                try:
                    self.cue_socket.close()
                except OSError:
                    pass
                self.cue_socket = None
            capture_ack_socket = getattr(self, "capture_ack_socket", None)
            if capture_ack_socket is not None:
                try:
                    capture_ack_socket.close()
                except OSError:
                    pass
                self.capture_ack_socket = None
        return state


def _load_config(path: Path, generated_seed: str) -> tuple[MesoConfig, bool]:
    try:
        target = resolve_tmp_path(path)
        with target.open("rb") as source:
            payload = source.read(CONFIG_MAX_BYTES + 1)
        if len(payload) > CONFIG_MAX_BYTES:
            raise MesoError("document_too_large")
        return parse_dissolution_config(payload.decode("utf-8"), default_seed=generated_seed), False
    except FileNotFoundError:
        return default_config(generated_seed), False
    except (MesoError, MesoRunnerError, OSError, UnicodeDecodeError, ValueError):
        return default_config(generated_seed), True


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run Euterpe's local meso conductor.")
    parser.add_argument(
        "--cleaned-evidence",
        metavar="PROJECT_TMP_JSON",
        help=(
            "opt into residual-only composition features from a bounded JSON "
            f"handoff under tmp/tascam-wet-stem-mix/ (e.g. "
            f"{DEFAULT_CLEANED_EVIDENCE_PATH.as_posix()}; disabled by default)"
        ),
    )
    return parser


def main(
    argv: list[str] | None = None,
    *,
    stop_event: Any | None = None,
    max_iterations: int | None = None,
    sender: Any | None = None,
    monotonic_clock: Callable[[], float] = time.monotonic,
    unix_clock: Callable[[], float] = time.time,
    sleep_fn: Callable[[float], None] = time.sleep,
    runtime_paths: Mapping[str, str | os.PathLike[str]] | None = None,
    runtime_ports: Mapping[str, int] | None = None,
    stop_file_path: str | os.PathLike[str] = DEFAULT_STOP_FILE_PATH,
) -> int:
    """Run until SIGINT/SIGTERM or an injected stop/iteration bound."""
    args = _parser().parse_args(argv)
    event = stop_event if stop_event is not None else threading.Event()
    previous_handlers: dict[int, Any] = {}

    def request_shutdown(_signum: int, _frame: Any) -> None:
        event.set()

    try:
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                previous_handlers[sig] = signal.signal(sig, request_shutdown)
            except ValueError:
                pass
        paths = {} if runtime_paths is None else dict(runtime_paths)
        allowed_path_names = {
            "summary", "macro", "config", "state", "ledger", "fragments"
        }
        if not set(paths) <= allowed_path_names:
            raise MesoRunnerError("invalid_runtime_paths")
        ports = {} if runtime_ports is None else dict(runtime_ports)
        if not set(ports) <= {"cue", "status", "capture_ack"}:
            raise MesoRunnerError("invalid_runtime_ports")
        cue_port = ports.get("cue", CUE_PORT)
        status_port = ports.get("status", SCORE_PORT)
        capture_ack_port = ports.get("capture_ack", CAPTURE_ACK_PORT)
        if type(cue_port) is not int or not 0 <= cue_port <= 65535:
            raise MesoRunnerError("invalid_cue_port")
        if type(status_port) is not int or not 1024 <= status_port <= 65535:
            raise MesoRunnerError("invalid_status_port")
        if type(capture_ack_port) is not int or not 0 <= capture_ack_port <= 65535:
            raise MesoRunnerError("invalid_capture_ack_port")
        config_path = resolve_tmp_path(paths.get("config", DEFAULT_CONFIG_PATH))
        config, _ = _load_config(
            config_path, os.urandom(16).hex()
        )
        runner = MesoRunner(
            config=config,
            sender=sender,
            monotonic_clock=monotonic_clock,
            unix_clock=unix_clock,
            sleep_fn=sleep_fn,
            summary_path=paths.get("summary", DEFAULT_SUMMARY_PATH),
            macro_path=paths.get("macro", DEFAULT_MACRO_PATH),
            config_path=config_path,
            state_path=paths.get("state", DEFAULT_STATE_PATH),
            ledger_path=paths.get("ledger", DEFAULT_LEDGER_PATH),
            stop_file_path=stop_file_path,
            cue_port=cue_port,
            status_port=status_port,
            capture_ack_port=capture_ack_port,
            fragment_dir=paths.get("fragments", FRAGMENT_DIR),
            cleaned_evidence_path=args.cleaned_evidence,
        )
        runner.run(stop_event=event, max_iterations=max_iterations)
        if runner.exit_reason == "stop-file":
            print(
                json.dumps(
                    {"event": "exit", "reason": "stop-file"},
                    sort_keys=True,
                    separators=(",", ":"),
                ),
                file=sys.stderr,
            )
    except (MesoRunnerError, MesoError, OSError, ValueError) as exc:
        code = getattr(exc, "code", None)
        if not isinstance(code, str):
            code = "meso_failed"
        print(f"meso failed: {code}", file=sys.stderr)
        return 2
    finally:
        for sig, handler in previous_handlers.items():
            try:
                signal.signal(sig, handler)
            except ValueError:
                pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
