"""Validated, readiness-gated inventory for the local Max sampler."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import re
import stat
import wave

from euterpe.choir_assets import (
    PHONEMES,
    MANIFEST_NAME,
    inspect_choir_assets,
)
from euterpe.fragments import (
    FRAGMENT_DIR,
    FragmentRecord,
    FragmentState,
    check_fragment_file,
)
from euterpe.meso_protocol import LedgerEvent
from euterpe.score_osc import (
    SAMPLER_SLOT_IDS,
    ScoreOscError,
    encode_sampler_load,
)
from euterpe.voice_engine import (
    DEFAULT_CUTUP_DIR,
    DEFAULT_RENDER_DIR,
    DEFAULT_VOICE_STATE,
    MAX_CUTUP_BYTES,
    MAX_CUTUP_DURATION_SECONDS,
    VoiceEngineError,
    audio_duration_seconds,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FRAGMENT_DIR = Path(FRAGMENT_DIR)
SAMPLER_ACK_TIMEOUT_SECONDS = 3.0
SAMPLER_RETRY_BASE_SECONDS = 1.0
SAMPLER_RETRY_MAX_SECONDS = 30.0
# Max quarantines a timed-out read for up to its own 5-second load timeout.
SAMPLER_LATE_ACK_GUARD_SECONDS = 5.0
MAX_RENDER_BYTES = 16 * 1024 * 1024
MAX_RENDER_SECONDS = 60.0
MAX_SAMPLER_COUNTER = (1 << 31) - 1
_RENDER_FILENAME = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\.(?:wav|aiff)\Z",
    re.IGNORECASE,
)
_VOICE_RENDER_FILENAME = re.compile(r"[0-9a-f]{32}\.aiff\Z")


class MesoSamplerError(ValueError):
    """A content-free error for an invalid meso sampler configuration."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class _PendingLoad:
    path: str
    generation: int
    sent_at: float
    deadline: float
    signature: tuple[int, int, int, int]
    duration: float


@dataclass
class _Slot:
    path: str | None = None
    ready: bool = False
    generation: int = 0
    pending: _PendingLoad | None = None
    signature: tuple[int, int, int, int] | None = None
    duration: float = 0.0
    busy_until: float = 0.0
    failures: int = 0
    retry_at: float = 0.0


def _relative_tmp(path: str | os.PathLike[str]) -> Path:
    try:
        supplied = Path(path)
        candidate = Path(
            os.path.abspath(
                supplied if supplied.is_absolute() else REPO_ROOT / supplied
            )
        )
        candidate.relative_to(REPO_ROOT / "tmp")
        if candidate == REPO_ROOT / "tmp":
            raise ValueError
        probe = candidate
        while probe != REPO_ROOT:
            if probe.is_symlink() or probe.parent == probe:
                raise ValueError
            probe = probe.parent
        candidate.resolve(strict=False).relative_to(
            (REPO_ROOT / "tmp").resolve(strict=False)
        )
        return candidate
    except (OSError, TypeError, ValueError):
        raise MesoSamplerError("runtime_path_outside_tmp") from None


def _safe_project_path(path: Path) -> bool:
    try:
        candidate = Path(os.path.abspath(path))
        candidate.relative_to(REPO_ROOT)
        probe = candidate
        while probe != REPO_ROOT:
            if probe.is_symlink() or probe.parent == probe:
                return False
            probe = probe.parent
        candidate.resolve(strict=False).relative_to(REPO_ROOT.resolve(strict=False))
        return True
    except (OSError, TypeError, ValueError):
        return False


def _safe_file_signature(path: Path) -> tuple[int, int, int, int] | None:
    try:
        if not _safe_project_path(path):
            return None
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size <= 0:
            return None
        return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
    except OSError:
        return None


def _aiff_channels(path: Path) -> int | None:
    """Read the AIFF COMM channel count without accepting AIFC."""
    try:
        size = path.stat().st_size
        with path.open("rb") as source:
            header = source.read(12)
            if len(header) != 12 or header[:4] != b"FORM" or header[8:] != b"AIFF":
                return None
            form_end = 8 + int.from_bytes(header[4:8], "big")
            if form_end < 12 or form_end > size:
                return None
            offset = 12
            while offset + 8 <= form_end:
                source.seek(offset)
                chunk = source.read(8)
                if len(chunk) != 8:
                    return None
                chunk_size = int.from_bytes(chunk[4:], "big")
                chunk_start = offset + 8
                if chunk_size > form_end - chunk_start:
                    return None
                if chunk[:4] == b"COMM":
                    if chunk_size < 18:
                        return None
                    raw_channels = source.read(2)
                    if len(raw_channels) != 2:
                        return None
                    return int.from_bytes(raw_channels, "big")
                offset = chunk_start + chunk_size + (chunk_size & 1)
    except (OSError, ValueError):
        return None
    return None


def _validate_render_file(path: Path) -> tuple[float, tuple[int, int, int, int]] | None:
    signature = _safe_file_signature(path)
    if signature is None or signature[2] > MAX_RENDER_BYTES:
        return None
    if not _RENDER_FILENAME.fullmatch(path.name):
        return None
    try:
        duration = audio_duration_seconds(path)
    except VoiceEngineError:
        return None
    if not 0.0 < duration <= MAX_RENDER_SECONDS:
        return None
    suffix = path.suffix.casefold()
    try:
        if suffix == ".wav":
            with wave.open(str(path), "rb") as audio:
                channels = audio.getnchannels()
                width = audio.getsampwidth()
                frames = audio.getnframes()
                if (
                    audio.getcomptype() != "NONE"
                    or channels not in (1, 2)
                    or width not in (1, 2, 3, 4)
                    or audio.getframerate() <= 0
                    or frames <= 0
                    or len(audio.readframes(frames)) != frames * channels * width
                ):
                    return None
        elif suffix == ".aiff":
            if _aiff_channels(path) not in (1, 2):
                return None
        else:
            return None
    except (OSError, EOFError, wave.Error, ValueError):
        return None
    if _safe_file_signature(path) != signature:
        return None
    return duration, signature


class MesoSampler:
    """Manage loads, readiness acknowledgements, and the fixed 11-slot inventory.

    The Max acknowledgement has no path or request token. Loads are therefore
    serialized per slot: an obsolete in-flight load must acknowledge or time
    out before a newer path can be sent to that slot.
    """

    def __init__(
        self,
        *,
        render_dir: str | os.PathLike[str] = DEFAULT_RENDER_DIR,
        cutup_dir: str | os.PathLike[str] = DEFAULT_CUTUP_DIR,
        fragment_dir: str | os.PathLike[str] = DEFAULT_FRAGMENT_DIR,
        voice_state_path: str | os.PathLike[str] = DEFAULT_VOICE_STATE,
        choir_dir: str | os.PathLike[str] = Path("assets/choir"),
    ):
        self.render_dir = _relative_tmp(render_dir)
        self.cutup_dir = _relative_tmp(cutup_dir)
        self.fragment_dir = _relative_tmp(fragment_dir)
        self.voice_state_path = _relative_tmp(voice_state_path)
        self.choir_dir = Path(choir_dir)
        if self.choir_dir.is_absolute():
            try:
                self.choir_dir = self.choir_dir.relative_to(REPO_ROOT)
            except ValueError:
                raise MesoSamplerError("invalid_choir_directory") from None
        if self.choir_dir != Path("assets/choir"):
            raise MesoSamplerError("invalid_choir_directory")
        self.slots = {slot: _Slot() for slot in SAMPLER_SLOT_IDS}
        self.started = False
        self._initial_render_scan = False
        self._seen_renders: set[str] = set()
        self._render_queue: list[str] = []
        self._render_validation_cache: dict[
            str,
            tuple[
                tuple[int, int, int, int],
                tuple[float, tuple[int, int, int, int]] | None,
            ],
        ] = {}
        self._blake_next = 0
        self._choir_valid = False
        self._choir_cache_key: tuple[object, ...] | None = None
        self._choir_cache: tuple[Path, ...] = ()
        self._choir_reference_midi_pitch: int | None = None
        self.trigger_counts = {channel: 0 for channel in (2, 4, 6)}
        self.suppressed_counts = {channel: 0 for channel in (2, 4, 6)}

    def _relative(self, path: Path) -> str:
        try:
            return path.relative_to(REPO_ROOT).as_posix()
        except ValueError:
            raise MesoSamplerError("sampler_path_outside_project") from None

    @staticmethod
    def _clock(now: float) -> float:
        if isinstance(now, bool) or type(now) not in (int, float):
            raise MesoSamplerError("invalid_sampler_clock")
        try:
            value = float(now)
        except (OverflowError, ValueError):
            raise MesoSamplerError("invalid_sampler_clock") from None
        if not math.isfinite(value):
            raise MesoSamplerError("invalid_sampler_clock")
        return value

    def _path_for_slot(self, slot: str, relative: str) -> Path:
        if slot.startswith("choir-"):
            expected = f"assets/choir/{slot.removeprefix('choir-')}.wav"
            if relative != expected:
                raise MesoSamplerError("invalid_sampler_path")
            return REPO_ROOT / expected
        candidate = Path(relative)
        root = self.render_dir if slot.startswith("blake-") else self.fragment_dir
        if candidate.is_absolute() or candidate.parent.as_posix() != self._relative(root):
            raise MesoSamplerError("invalid_sampler_path")
        return root / candidate.name

    def _slot_file_info(
        self, slot: str, relative: str
    ) -> tuple[float, tuple[int, int, int, int]] | None:
        try:
            path = self._path_for_slot(slot, relative)
            encode_sampler_load(slot, relative)
        except MesoSamplerError:
            return None
        except ScoreOscError:
            return None
        if slot.startswith("blake-"):
            return self._render_file_info(path, relative)
        if slot.startswith("fragment-"):
            signature = _safe_file_signature(path)
            if signature is None:
                return None
            try:
                seconds, _size = check_fragment_file(
                    path, directory=self.fragment_dir
                )
                with wave.open(str(path), "rb") as audio:
                    channels = audio.getnchannels()
                    width = audio.getsampwidth()
                    frames = audio.getnframes()
                    if (
                        channels != 2
                        or width not in (1, 2, 3, 4)
                        or len(audio.readframes(frames)) != frames * channels * width
                    ):
                        return None
            except (
                OSError,
                EOFError,
                OverflowError,
                ValueError,
                ZeroDivisionError,
                wave.Error,
            ):
                return None
            if _safe_file_signature(path) != signature:
                return None
            return seconds, signature
        if slot.startswith("choir-"):
            assets = self._validated_choir_assets()
            if path not in assets:
                return None
            signature = _safe_file_signature(path)
            if signature is None:
                return None
            try:
                duration = audio_duration_seconds(path)
            except VoiceEngineError:
                return None
            if duration > 10.0 or _safe_file_signature(path) != signature:
                return None
            return duration, signature
        return None

    def _render_file_info(
        self, path: Path, relative: str | None = None
    ) -> tuple[float, tuple[int, int, int, int]] | None:
        if relative is None:
            try:
                relative = self._relative(path)
            except MesoSamplerError:
                return None
        signature = _safe_file_signature(path)
        if signature is None:
            self._render_validation_cache.pop(relative, None)
            return None
        cached = self._render_validation_cache.get(relative)
        if cached is not None and cached[0] == signature:
            return cached[1]
        info = _validate_render_file(path)
        if _safe_file_signature(path) != signature:
            self._render_validation_cache.pop(relative, None)
            return None
        if info is not None and info[1] != signature:
            info = None
        self._render_validation_cache[relative] = (signature, info)
        return info

    def _validated_choir_assets(self) -> tuple[Path, ...]:
        choir_root = REPO_ROOT / self.choir_dir
        signatures = tuple(
            _safe_file_signature(choir_root / f"{phoneme}.wav")
            for phoneme in PHONEMES
        )
        manifest_signature = _safe_file_signature(choir_root / MANIFEST_NAME)
        cache_key: tuple[object, ...] = (
            (REPO_ROOT / "assets").is_symlink(),
            choir_root.is_symlink(),
            manifest_signature,
            signatures,
        )
        if self._choir_cache_key == cache_key:
            return self._choir_cache
        try:
            inventory = (
                inspect_choir_assets(choir_root)
                if not cache_key[0] and not cache_key[1]
                else None
            )
        except (OSError, ValueError):
            inventory = None
        assets = inventory[0] if inventory is not None else ()
        manifest = inventory[1] if inventory is not None else None
        valid = (
            tuple(path.name.removesuffix(".wav") for path in assets) == PHONEMES
            and isinstance(manifest, Mapping)
        )
        checked_signatures = tuple(
            _safe_file_signature(choir_root / f"{phoneme}.wav")
            for phoneme in PHONEMES
        )
        if (
            checked_signatures != signatures
            or _safe_file_signature(choir_root / MANIFEST_NAME) != manifest_signature
        ):
            self._choir_cache_key = None
            self._choir_cache = ()
            self._choir_valid = False
            self._choir_reference_midi_pitch = None
            return ()
        self._choir_cache_key = cache_key
        self._choir_cache = assets if valid else ()
        self._choir_valid = valid
        self._choir_reference_midi_pitch = (
            manifest["reference_midi_pitch"]
            if valid and type(manifest.get("reference_midi_pitch")) is int
            else None
        )
        return self._choir_cache

    def _set_path(self, slot_name: str, path: str | None, now: float) -> None:
        slot = self.slots[slot_name]
        if slot.path == path:
            return
        slot.path = path
        slot.ready = False
        slot.signature = None
        slot.duration = 0.0
        slot.generation = min(MAX_SAMPLER_COUNTER, slot.generation + 1)
        slot.failures = 0
        slot.retry_at = now

    def restore(self, sampler: object, fragments: FragmentState, now: float) -> None:
        """Restore only validated paths; Max readiness is never trusted across runs."""
        if not isinstance(sampler, Mapping):
            return
        records = {record.path for record in fragments.records}
        for slot_name in SAMPLER_SLOT_IDS:
            item = sampler.get(slot_name)
            if not isinstance(item, Mapping):
                continue
            path = item.get("path")
            generation = item.get("generation", 0)
            if (
                type(path) is not str
                or type(generation) is not int
                or not 0 <= generation <= MAX_SAMPLER_COUNTER
                or self._slot_file_info(slot_name, path) is None
                or (
                    slot_name.startswith("fragment-")
                    and path not in records
                )
            ):
                continue
            slot = self.slots[slot_name]
            slot.path = path
            slot.generation = generation
            slot.ready = False
            slot.signature = None
            slot.pending = None
            slot.retry_at = now
        counters = sampler.get("counters")
        if isinstance(counters, Mapping):
            for target, source in (
                (self.trigger_counts, counters.get("triggered")),
                (self.suppressed_counts, counters.get("suppressed")),
            ):
                if not isinstance(source, Mapping):
                    continue
                for channel in target:
                    value = source.get(str(channel), 0)
                    if type(value) is int and 0 <= value <= MAX_SAMPLER_COUNTER:
                        target[channel] = value

    def _cutup_names(self) -> set[str]:
        try:
            _relative_tmp(self.voice_state_path)
            if self.voice_state_path.is_symlink():
                return set()
            with self.voice_state_path.open("rb") as source:
                raw = source.read(64 * 1024 + 1)
            if len(raw) > 64 * 1024:
                return set()
            state = json.loads(raw.decode("utf-8"))
        except (OSError, UnicodeDecodeError, TypeError, ValueError):
            return set()
        names: set[str] = set()
        if not isinstance(state, Mapping):
            return names
        paths = state.get("cutups_ready")
        if not isinstance(paths, list):
            return names
        for value in paths[:8]:
            if type(value) is not str:
                continue
            candidate = Path(value)
            if (
                not candidate.is_absolute()
                and candidate.parent == self.cutup_dir.relative_to(REPO_ROOT)
                and _VOICE_RENDER_FILENAME.fullmatch(candidate.name)
            ):
                cutup_path = self.cutup_dir / candidate.name
                render_path = self.render_dir / candidate.name
                try:
                    _relative_tmp(cutup_path)
                    info = cutup_path.lstat()
                    duration = audio_duration_seconds(cutup_path)
                    render_info = self._render_file_info(render_path)
                except (OSError, VoiceEngineError, MesoSamplerError):
                    continue
                if (
                    stat.S_ISREG(info.st_mode)
                    and 0 < info.st_size <= MAX_CUTUP_BYTES
                    and duration <= MAX_CUTUP_DURATION_SECONDS
                    and render_info is not None
                ):
                    names.add(candidate.name)
        return names

    def _discover_renders(
        self,
    ) -> list[tuple[str, int, str]]:
        directory = self.render_dir
        try:
            _relative_tmp(directory)
        except MesoSamplerError:
            return []
        if directory.is_symlink() or not directory.is_dir():
            return []
        preferred = self._cutup_names()
        candidates: list[tuple[bool, int, str, str]] = []
        try:
            present: set[str] = set()
            for path in directory.iterdir():
                relative = self._relative(path)
                present.add(relative)
                if path.is_symlink() or not path.is_file():
                    continue
                info = self._render_file_info(path, relative)
                if info is None:
                    continue
                candidates.append(
                    (path.name in preferred, path.stat().st_mtime_ns, path.name, relative)
                )
            self._render_validation_cache = {
                relative: entry
                for relative, entry in self._render_validation_cache.items()
                if relative in present
            }
        except OSError:
            return []
        candidates.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
        return [(relative, mtime, name) for _priority, mtime, name, relative in candidates]

    def _set_initial_inventory(
        self, fragments: FragmentState, now: float
    ) -> None:
        records = sorted(fragments.records, key=lambda record: record.created_at)
        valid_fragment_paths = {record.path for record in records}
        for slot_name in (f"fragment-{index}" for index in range(6)):
            slot = self.slots[slot_name]
            if slot.path not in valid_fragment_paths:
                self._set_path(slot_name, None, now)
        assigned = {
            slot.path
            for slot_name, slot in self.slots.items()
            if slot_name.startswith("fragment-") and slot.path is not None
        }
        for record in records:
            if record.path in assigned:
                continue
            free = next(
                (
                    f"fragment-{index}"
                    for index in range(6)
                    if self.slots[f"fragment-{index}"].path is None
                ),
                None,
            )
            if free is None:
                break
            if self._slot_file_info(free, record.path) is None:
                continue
            self._set_path(free, record.path, now)
            assigned.add(record.path)

        renders = self._discover_renders()
        if not self._initial_render_scan:
            self._seen_renders.update(relative for relative, _mtime, _name in renders)
            current = {
                slot.path
                for name, slot in self.slots.items()
                if name.startswith("blake-") and slot.path is not None
            }
            free_slots = [
                name
                for name in ("blake-a", "blake-b")
                if self.slots[name].path is None
            ]
            for relative, _mtime, _name in renders:
                if relative in current:
                    continue
                if not free_slots:
                    break
                slot_name = free_slots.pop(0)
                self._set_path(slot_name, relative, now)
                current.add(relative)
            self._blake_next = 0 if self.slots["blake-a"].path is not None else 1
            self._initial_render_scan = True
        else:
            for relative, _mtime, _name in renders:
                if relative not in self._seen_renders:
                    self._seen_renders.add(relative)
                    self._render_queue.append(relative)
            self._render_queue = list(dict.fromkeys(self._render_queue))

        assets = self._validated_choir_assets()
        if self._choir_valid:
            for phoneme, asset in zip(PHONEMES, assets):
                name = f"choir-{phoneme}"
                self._set_path(name, self._relative(asset), now)
        else:
            for phoneme in PHONEMES:
                self._set_path(f"choir-{phoneme}", None, now)

    def _queue_render(self, now: float) -> None:
        if not self._render_queue:
            return
        relative = self._render_queue[0]
        if any(
            slot.path == relative
            for name, slot in self.slots.items()
            if name.startswith("blake-")
        ):
            self._render_queue.pop(0)
            return
        candidates = ("blake-a", "blake-b")
        chosen: str | None = None
        for offset in range(2):
            name = candidates[(self._blake_next + offset) % 2]
            slot = self.slots[name]
            if slot.pending is None and now >= slot.busy_until:
                chosen = name
                break
        if chosen is None:
            return
        self._set_path(chosen, relative, now)
        self._blake_next = 1 - candidates.index(chosen)
        self._render_queue.pop(0)

    def _retry_delay(self, failures: int) -> float:
        return min(
            SAMPLER_RETRY_MAX_SECONDS,
            SAMPLER_RETRY_BASE_SECONDS * (2 ** min(max(0, failures - 1), 10)),
        )

    def _expire_loads(self, now: float) -> tuple[LedgerEvent, ...]:
        events = []
        for name, slot in self.slots.items():
            pending = slot.pending
            if pending is None or now < pending.deadline:
                continue
            slot.pending = None
            slot.ready = False
            slot.signature = None
            slot.failures = min(MAX_SAMPLER_COUNTER, slot.failures + 1)
            backoff = self._retry_delay(slot.failures)
            slot.retry_at = max(
                now + backoff,
                pending.sent_at
                + SAMPLER_ACK_TIMEOUT_SECONDS
                + SAMPLER_LATE_ACK_GUARD_SECONDS,
            )
            events.append(
                LedgerEvent(
                    "status",
                    {
                        "t": now,
                        "phase": "meso_sampler",
                        "event": "sampler-load-timeout",
                        "slot": name,
                        "path": pending.path,
                        "generation": pending.generation,
                        "current": pending.path == slot.path
                        and pending.generation == slot.generation,
                        "retry_at": slot.retry_at,
                    },
                )
            )
        return tuple(events)

    def _invalidate_changed_files(self, now: float) -> tuple[LedgerEvent, ...]:
        events = []
        for name, slot in self.slots.items():
            if slot.path is None or not slot.ready:
                continue
            try:
                path = self._path_for_slot(name, slot.path)
            except MesoSamplerError:
                path = None
            if (
                path is not None
                and slot.signature is not None
                and _safe_file_signature(path) == slot.signature
            ):
                continue
            try:
                info = self._slot_file_info(name, slot.path)
            except (OSError, ValueError):
                info = None
            if info is not None and info[1] == slot.signature:
                continue
            slot.ready = False
            slot.signature = None
            slot.generation = min(MAX_SAMPLER_COUNTER, slot.generation + 1)
            slot.retry_at = now
            events.append(
                LedgerEvent(
                    "status",
                    {
                        "t": now,
                        "phase": "meso_sampler",
                        "event": "sampler-path-invalidated",
                        "slot": name,
                        "path": slot.path,
                        "generation": slot.generation,
                    },
                )
            )
        return tuple(events)

    def _start_loads(
        self, now: float
    ) -> tuple[tuple[bytes, ...], tuple[LedgerEvent, ...]]:
        packets: list[bytes] = []
        events: list[LedgerEvent] = []
        for name, slot in self.slots.items():
            if (
                slot.path is None
                or slot.ready
                or slot.pending is not None
                or now < slot.retry_at
            ):
                continue
            info = self._slot_file_info(name, slot.path)
            if info is None:
                continue
            duration, signature = info
            try:
                packet = encode_sampler_load(name, slot.path)
            except ScoreOscError as exc:
                events.append(
                    LedgerEvent(
                        "status",
                        {
                            "t": now,
                            "phase": "meso_sampler",
                            "event": "sampler-load-rejected",
                            "slot": name,
                            "path": slot.path,
                            "reason": exc.code,
                        },
                    )
                )
                continue
            slot.ready = False
            slot.signature = None
            slot.generation = min(MAX_SAMPLER_COUNTER, slot.generation + 1)
            slot.pending = _PendingLoad(
                path=slot.path,
                generation=slot.generation,
                sent_at=now,
                deadline=now + SAMPLER_ACK_TIMEOUT_SECONDS,
                signature=signature,
                duration=duration,
            )
            packets.append(packet)
            events.append(
                LedgerEvent(
                    "status",
                    {
                        "t": now,
                        "phase": "meso_sampler",
                        "event": "sampler-load",
                        "slot": name,
                        "path": slot.path,
                        "generation": slot.generation,
                        "timeout_seconds": SAMPLER_ACK_TIMEOUT_SECONDS,
                    },
                )
            )
        return tuple(packets), tuple(events)

    def start(
        self,
        now: float,
        fragments: FragmentState,
        saved_sampler: object = None,
    ) -> tuple[tuple[bytes, ...], tuple[LedgerEvent, ...]]:
        now = self._clock(now)
        if self.started:
            return self.sync(now, fragments)
        self.restore(saved_sampler, fragments, now)
        self._set_initial_inventory(fragments, now)
        self.started = True
        return self.sync(now, fragments)

    def sync(
        self, now: float, fragments: FragmentState
    ) -> tuple[tuple[bytes, ...], tuple[LedgerEvent, ...]]:
        now = self._clock(now)
        self._set_initial_inventory(fragments, now)
        self._queue_render(now)
        events = list(self._expire_loads(now))
        events.extend(self._invalidate_changed_files(now))
        packets, loads = self._start_loads(now)
        events.extend(loads)
        return packets, tuple(events)

    def acknowledge(
        self, slot_name: str, ready: bool, now: float
    ) -> LedgerEvent:
        now = self._clock(now)
        if type(slot_name) is not str or slot_name not in self.slots or type(ready) is not bool:
            raise MesoSamplerError("invalid_sampler_ack")
        slot = self.slots[slot_name]
        pending = slot.pending
        if pending is None:
            return LedgerEvent(
                "status",
                {
                    "t": now,
                    "phase": "meso_sampler",
                    "event": "sampler-ack-stale",
                    "slot": slot_name,
                    "ready": ready,
                    "reason": "no_pending_load",
                },
            )
        if now >= pending.deadline:
            slot.pending = None
            slot.ready = False
            slot.signature = None
            slot.failures = min(MAX_SAMPLER_COUNTER, slot.failures + 1)
            slot.retry_at = max(
                now + self._retry_delay(slot.failures),
                pending.sent_at
                + SAMPLER_ACK_TIMEOUT_SECONDS
                + SAMPLER_LATE_ACK_GUARD_SECONDS,
            )
            return LedgerEvent(
                "status",
                {
                    "t": now,
                    "phase": "meso_sampler",
                    "event": "sampler-ack-stale",
                    "slot": slot_name,
                    "path": pending.path,
                    "generation": pending.generation,
                    "ready": ready,
                    "reason": "load_deadline_expired",
                    "retry_at": slot.retry_at,
                },
            )
        slot.pending = None
        current = pending.path == slot.path and pending.generation == slot.generation
        if not current:
            slot.ready = False
            slot.signature = None
            slot.retry_at = min(slot.retry_at, now)
            return LedgerEvent(
                "status",
                {
                    "t": now,
                    "phase": "meso_sampler",
                    "event": "sampler-ack-stale",
                    "slot": slot_name,
                    "path": pending.path,
                    "generation": pending.generation,
                    "current_path": slot.path,
                    "current_generation": slot.generation,
                    "ready": ready,
                    "reason": "superseded_load",
                },
            )
        current_info = self._slot_file_info(slot_name, pending.path)
        if (
            ready
            and current_info is not None
            and current_info[1] == pending.signature
        ):
            slot.ready = True
            slot.signature = pending.signature
            slot.duration = pending.duration
            slot.failures = 0
            slot.retry_at = 0.0
            outcome = "sampler-loaded"
            reason = None
        else:
            slot.ready = False
            slot.signature = None
            slot.failures = min(MAX_SAMPLER_COUNTER, slot.failures + 1)
            slot.retry_at = now + self._retry_delay(slot.failures)
            outcome = "sampler-load-failed"
            reason = "status_0" if not ready else "path_changed_or_invalid"
        record: dict[str, object] = {
            "t": now,
            "phase": "meso_sampler",
            "event": outcome,
            "slot": slot_name,
            "path": pending.path,
            "generation": pending.generation,
            "ready": slot.ready,
            "retry_at": slot.retry_at if not slot.ready else None,
        }
        if reason is not None:
            record["reason"] = reason
        return LedgerEvent("status", record)

    def eligible_slots(
        self, now: float, fragments: FragmentState
    ) -> dict[str, dict[str, object]]:
        now = self._clock(now)
        self._validated_choir_assets()
        eligible: dict[str, dict[str, object]] = {}
        fragment_generations = {
            record.path: record.generation for record in fragments.records
        }
        for name, slot in self.slots.items():
            if (
                slot.path is None
                or not slot.ready
                or slot.pending is not None
                or slot.signature is None
            ):
                continue
            try:
                path = self._path_for_slot(name, slot.path)
            except MesoSamplerError:
                continue
            if _safe_file_signature(path) != slot.signature:
                continue
            item: dict[str, object] = {
                "path": slot.path,
                "ready": True,
                "generation": slot.generation,
                "fragment_generation": fragment_generations.get(slot.path, 0),
                "busy": now < slot.busy_until,
            }
            if name.startswith("choir-"):
                if self._choir_reference_midi_pitch is None:
                    continue
                item["reference_midi_pitch"] = self._choir_reference_midi_pitch
            eligible[name] = item
        return eligible

    def trigger_is_ready(
        self, slot_name: str, path: str, generation: int
    ) -> bool:
        slot = self.slots.get(slot_name)
        if (
            slot is None
            or not slot.ready
            or slot.pending is not None
            or slot.path != path
            or slot.generation != generation
            or slot.signature is None
        ):
            return False
        try:
            candidate = self._path_for_slot(slot_name, path)
        except MesoSamplerError:
            return False
        return _safe_file_signature(candidate) == slot.signature

    def refresh_fragment_playing(
        self, fragments: FragmentState, now: float
    ) -> FragmentState:
        records = []
        slot_by_path = {
            slot.path: slot
            for name, slot in self.slots.items()
            if name.startswith("fragment-") and slot.path is not None
        }
        changed = False
        for record in fragments.records:
            slot = slot_by_path.get(record.path)
            playing = slot is not None and now < slot.busy_until
            changed = changed or record.playing != playing
            records.append(
                record if record.playing == playing else FragmentRecord(
                    record.id,
                    record.path,
                    record.created_at,
                    record.seconds,
                    record.bytes,
                    record.generation,
                    record.parent_generations,
                    playing,
                )
            )
        return fragments if not changed else FragmentState(
            records=tuple(records),
            last_capture_at=fragments.last_capture_at,
            capture_active=fragments.capture_active,
            ring_size=fragments.ring_size,
            cooldown=fragments.cooldown,
        )

    def mark_triggered(
        self,
        slot_name: str,
        *,
        now: float,
        length: float,
        transpose: float,
    ) -> None:
        slot = self.slots.get(slot_name)
        if slot is None or not slot.ready or slot.path is None:
            return
        playback_rate = 2.0 ** (float(transpose) / 12.0)
        duration = max(0.001, slot.duration * float(length) / playback_rate)
        slot.busy_until = now + duration

    def record_trigger_counters(
        self, triggers: tuple[object, ...], suppressed_channels: tuple[int, ...]
    ) -> None:
        for trigger in triggers:
            channel = getattr(trigger, "channel", None)
            if channel in self.trigger_counts:
                self.trigger_counts[channel] = min(
                    MAX_SAMPLER_COUNTER, self.trigger_counts[channel] + 1
                )
        for channel in suppressed_channels:
            if channel in self.suppressed_counts:
                self.suppressed_counts[channel] = min(
                    MAX_SAMPLER_COUNTER, self.suppressed_counts[channel] + 1
                )

    def state_payload(self) -> dict[str, object]:
        return {
            name: {
                "path": slot.path,
                "ready": bool(slot.ready and slot.pending is None),
                "generation": slot.generation,
            }
            for name, slot in self.slots.items()
        } | {"counters": self.counters_payload()}

    def counters_payload(self) -> dict[str, dict[str, int]]:
        return {
            "triggered": {
                str(channel): value
                for channel, value in self.trigger_counts.items()
            },
            "suppressed": {
                str(channel): value
                for channel, value in self.suppressed_counts.items()
            },
        }

