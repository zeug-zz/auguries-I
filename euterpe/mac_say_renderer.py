"""Fixed, fail-closed process supervisor for native macOS speech.

The renderer is deliberately injectable and is not composed into bridge
startup. It owns at most one ``/usr/bin/say`` process group, never invokes a
shell, and sends bounded text only through stdin. Render files are retained
only after a successful process exit; partial, failed, timed-out, or canceled
renders are removed. Existing or stale request artifacts are never reused or
overwritten.
"""

from __future__ import annotations

from collections.abc import Callable
import math
import os
from pathlib import PurePosixPath
import re
import signal
import stat
import subprocess
import threading
import time
from typing import Protocol

from euterpe.mac_say_bridge import PROJECT_ROOT
from euterpe.mac_say_contracts import (
    InstalledVoice,
    OperatorConfig,
    RouteKind,
    SpeechRoute,
    is_valid_text,
)
from euterpe.mac_say_context import PerformanceContextSnapshot
from euterpe.mac_say_queue import (
    REQUEST_TIMEOUT_SECONDS,
    RenderHandle,
    RenderRequest,
    RenderStartGate,
)


SAY_EXECUTABLE = "/usr/bin/say"
DEFAULT_TERM_GRACE_SECONDS = 0.25
DEFAULT_KILL_REAP_SECONDS = 0.25
_REQUEST_ID = re.compile(r"[0-9a-f]{32}\Z")
_STDIN_EVIDENCE = ("-f", "-")


class RendererError(RuntimeError):
    """Content-free, fail-closed renderer error."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


class _PopenLike(Protocol):
    pid: int
    stdin: object
    returncode: int | None

    def wait(self, timeout: float | None = None) -> int: ...


InventoryProvider = Callable[[], OperatorConfig]
# The verifier receives the exact fixed direct argv, including configured voice
# and device plus ``-f -``; it must affirm both stdin acceptance and that route.
DirectRouteVerifier = Callable[[tuple[str, ...]], bool]
PopenFactory = Callable[..., _PopenLike]
KillProcessGroup = Callable[[int, int], None]
Clock = Callable[[], float]


def _finite_positive(value: object, *, maximum: float) -> float:
    if type(value) not in (int, float):
        raise ValueError("invalid renderer duration")
    result = float(value)
    if not math.isfinite(result) or result <= 0 or result > maximum:
        raise ValueError("invalid renderer duration")
    return result


def _now(clock: Clock) -> float:
    try:
        value = clock()
    except Exception:
        raise RendererError("renderer_clock_unavailable") from None
    if type(value) not in (int, float):
        raise RendererError("renderer_clock_unavailable")
    result = float(value)
    if not math.isfinite(result):
        raise RendererError("renderer_clock_unavailable")
    return result


def _validated_request(request: object) -> tuple[RenderRequest, bytes]:
    if type(request) is not RenderRequest:
        raise RendererError("invalid_render_request")
    try:
        valid_deadline = (
            type(request.expires_at) in (int, float)
            and math.isfinite(float(request.expires_at))
        )
    except (OverflowError, ValueError):
        valid_deadline = False
    if (
        type(request.request_id) is not str
        or _REQUEST_ID.fullmatch(request.request_id) is None
        or type(request.mode) is not str
        or request.mode not in {"host", "instrument"}
        or type(request.voice) is not InstalledVoice
        or type(request.route) is not SpeechRoute
        or type(request.context) is not PerformanceContextSnapshot
        or type(request.generation) is not int
        or request.generation < 0
        or not valid_deadline
        or not is_valid_text(request.text)
    ):
        raise RendererError("invalid_render_request")
    try:
        payload = request.text.encode("utf-8")
    except UnicodeEncodeError:
        raise RendererError("invalid_render_request") from None
    # The shared speech contract caps both Unicode code points and UTF-8 bytes.
    if not payload or len(payload) > 512:
        raise RendererError("invalid_render_request")
    return request, payload


def _fixed_argv(request: RenderRequest, output_path: str | None) -> tuple[str, ...]:
    args = [SAY_EXECUTABLE, "-v", request.voice.voice_id]
    if request.route.kind is RouteKind.DIRECT:
        if request.route.intended_device is None or output_path is not None:
            raise RendererError("invalid_render_route")
        args.extend(("-a", request.route.intended_device))
    else:
        if output_path is None or request.route.intended_device is not None:
            raise RendererError("invalid_render_route")
        args.extend(("-o", output_path))
    args.extend(_STDIN_EVIDENCE)
    return tuple(args)


def _open_private_render_directory(render_directory: str) -> int:
    """Open/create a canonical project-local render directory without links."""
    if type(render_directory) is not str:
        raise RendererError("invalid_render_directory")
    path = PurePosixPath(render_directory)
    parts = path.parts
    if (
        "\\" in render_directory
        or not parts
        or parts[:2] != ("tmp", "mac-say")
        or ".." in parts
        or "." in parts
        or "/".join(parts) != render_directory
    ):
        raise RendererError("invalid_render_directory")
    if not all(
        hasattr(os, attribute) for attribute in ("O_DIRECTORY", "O_NOFOLLOW")
    ):
        raise RendererError("safe_render_path_unavailable")

    flags = (
        os.O_RDONLY
        | os.O_DIRECTORY
        | os.O_NOFOLLOW
        | getattr(os, "O_CLOEXEC", 0)
    )
    try:
        current_fd = os.open(os.fspath(PROJECT_ROOT), flags)
    except OSError:
        raise RendererError("project_root_unavailable") from None

    try:
        root_info = os.fstat(current_fd)
        if not stat.S_ISDIR(root_info.st_mode) or root_info.st_uid != os.getuid():
            raise RendererError("unsafe_project_root")
        for index, part in enumerate(parts):
            try:
                next_fd = os.open(part, flags, dir_fd=current_fd)
            except FileNotFoundError:
                try:
                    os.mkdir(part, mode=0o700, dir_fd=current_fd)
                except FileExistsError:
                    pass
                next_fd = os.open(part, flags, dir_fd=current_fd)
            except OSError:
                raise RendererError("unsafe_render_directory") from None

            metadata = os.fstat(next_fd)
            mode = stat.S_IMODE(metadata.st_mode)
            if (
                not stat.S_ISDIR(metadata.st_mode)
                or metadata.st_uid != os.getuid()
                or (
                    index == 0
                    and (mode & 0o022 or mode & 0o700 != 0o700)
                )
                or (
                    index > 0
                    and (mode & 0o077 or mode & 0o700 != 0o700)
                )
            ):
                os.close(next_fd)
                raise RendererError("unsafe_render_directory")
            os.close(current_fd)
            current_fd = next_fd
        result_fd = current_fd
        current_fd = -1
        return result_fd
    except RendererError:
        raise
    except OSError:
        raise RendererError("unsafe_render_directory") from None
    finally:
        if current_fd >= 0:
            try:
                os.close(current_fd)
            except OSError:
                pass


def _stat_at(directory_fd: int, name: str) -> os.stat_result | None:
    try:
        return os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
    except FileNotFoundError:
        return None
    except OSError:
        raise RendererError("render_target_unavailable") from None


def _remove_reservation_if_same(
    directory_fd: int,
    name: str,
    identity: tuple[int, int],
) -> None:
    try:
        info = _stat_at(directory_fd, name)
        if (
            info is not None
            and stat.S_ISREG(info.st_mode)
            and info.st_uid == os.getuid()
            and (info.st_dev, info.st_ino) == identity
        ):
            os.unlink(name, dir_fd=directory_fd)
    except (OSError, RendererError):
        pass


def _unlink_if_same(
    directory_fd: int,
    name: str,
    identity: tuple[int, int],
) -> None:
    try:
        info = _stat_at(directory_fd, name)
        if (
            info is not None
            and stat.S_ISREG(info.st_mode)
            and info.st_uid == os.getuid()
            and (info.st_dev, info.st_ino) == identity
        ):
            os.unlink(name, dir_fd=directory_fd)
    except (OSError, RendererError):
        pass


class _RenderArtifact:
    """Reserve ``.<id>.reserve`` and publish ``<id>.aiff`` after success.

    The say process writes to a hidden ``.<id>.partial.aiff`` path. Existing
    final, partial, or reservation entries are stale/owned artifacts and are
    never replaced or removed by a later request.
    """

    def __init__(
        self,
        directory_fd: int,
        *,
        partial_name: str,
        final_name: str,
        reservation_name: str,
        reservation_identity: tuple[int, int],
        partial_path: str,
        final_path: str,
    ):
        self.directory_fd = directory_fd
        self.partial_name = partial_name
        self.final_name = final_name
        self.reservation_name = reservation_name
        self.reservation_identity = reservation_identity
        self.partial_path = partial_path
        self.final_path = final_path
        self._closed = False

    @classmethod
    def reserve(cls, request: RenderRequest) -> _RenderArtifact:
        route = request.route
        if (
            route.kind is not RouteKind.RENDER
            or route.render_directory is None
        ):
            raise RendererError("invalid_render_route")
        directory_fd = _open_private_render_directory(route.render_directory)
        partial_name = f".{request.request_id}.partial.aiff"
        final_name = f"{request.request_id}.aiff"
        reservation_name = f".{request.request_id}.reserve"
        reservation_fd: int | None = None
        reservation_identity: tuple[int, int] | None = None
        try:
            reservation_fd = os.open(
                reservation_name,
                os.O_WRONLY
                | os.O_CREAT
                | os.O_EXCL
                | os.O_NOFOLLOW
                | getattr(os, "O_CLOEXEC", 0),
                0o600,
                dir_fd=directory_fd,
            )
            reservation_info = os.fstat(reservation_fd)
            reservation_identity = (
                reservation_info.st_dev,
                reservation_info.st_ino,
            )
            if (
                not stat.S_ISREG(reservation_info.st_mode)
                or reservation_info.st_uid != os.getuid()
                or stat.S_IMODE(reservation_info.st_mode) != 0o600
            ):
                raise RendererError("unsafe_render_reservation")
            for name in (partial_name, final_name):
                if _stat_at(directory_fd, name) is not None:
                    raise RendererError("render_target_exists")
        except FileExistsError:
            os.close(directory_fd)
            raise RendererError("render_target_exists") from None
        except RendererError:
            if reservation_identity is not None:
                _remove_reservation_if_same(
                    directory_fd,
                    reservation_name,
                    reservation_identity,
                )
            os.close(directory_fd)
            raise
        except OSError:
            if reservation_identity is not None:
                _remove_reservation_if_same(
                    directory_fd,
                    reservation_name,
                    reservation_identity,
                )
            os.close(directory_fd)
            raise RendererError("render_target_unavailable") from None
        finally:
            if reservation_fd is not None:
                try:
                    os.close(reservation_fd)
                except OSError:
                    pass

        if reservation_identity is None:
            os.close(directory_fd)
            raise RendererError("unsafe_render_reservation")
        base = PROJECT_ROOT / route.render_directory
        return cls(
            directory_fd,
            partial_name=partial_name,
            final_name=final_name,
            reservation_name=reservation_name,
            reservation_identity=reservation_identity,
            partial_path=os.fspath(base / partial_name),
            final_path=os.fspath(base / final_name),
        )

    def commit(self) -> None:
        if self._closed:
            raise RendererError("render_target_unavailable")
        identity: tuple[int, int] | None = None
        try:
            info = _stat_at(self.directory_fd, self.partial_name)
            if (
                info is None
                or not stat.S_ISREG(info.st_mode)
                or info.st_uid != os.getuid()
                or info.st_size <= 0
                or stat.S_IMODE(info.st_mode) != 0o600
            ):
                raise RendererError("render_output_invalid")
            identity = (info.st_dev, info.st_ino)
            # link() is an atomic no-overwrite publication of the completed
            # file. A stale target cannot be replaced by this request.
            os.link(
                self.partial_name,
                self.final_name,
                src_dir_fd=self.directory_fd,
                dst_dir_fd=self.directory_fd,
                follow_symlinks=False,
            )
            published = _stat_at(self.directory_fd, self.final_name)
            if (
                published is None
                or not stat.S_ISREG(published.st_mode)
                or (published.st_dev, published.st_ino)
                != (info.st_dev, info.st_ino)
            ):
                _unlink_if_same(
                    self.directory_fd,
                    self.final_name,
                    identity,
                )
                raise RendererError("render_output_invalid")
            try:
                os.unlink(self.partial_name, dir_fd=self.directory_fd)
            except OSError:
                _unlink_if_same(
                    self.directory_fd,
                    self.final_name,
                    identity,
                )
                raise
            self._remove_reservation()
            self._close()
        except RendererError:
            if identity is not None:
                _unlink_if_same(
                    self.directory_fd,
                    self.final_name,
                    identity,
                )
            raise
        except OSError:
            if identity is not None:
                _unlink_if_same(
                    self.directory_fd,
                    self.final_name,
                    identity,
                )
            raise RendererError("render_commit_failed") from None

    def abort(self) -> None:
        if self._closed:
            return
        self._remove_partial()
        self._remove_reservation()
        self._close()

    def _remove_partial(self) -> None:
        try:
            info = _stat_at(self.directory_fd, self.partial_name)
            if (
                info is not None
                and stat.S_ISREG(info.st_mode)
                and info.st_uid == os.getuid()
            ):
                os.unlink(self.partial_name, dir_fd=self.directory_fd)
        except (OSError, RendererError):
            pass

    def _remove_reservation(self) -> None:
        _remove_reservation_if_same(
            self.directory_fd,
            self.reservation_name,
            self.reservation_identity,
        )

    def _close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            os.close(self.directory_fd)
        except OSError:
            pass


class _ManagedSayProcess:
    """One owned process group plus its reaper, timeout, and output lifecycle."""

    def __init__(
        self,
        process: _PopenLike,
        *,
        completion: Callable[[str], None],
        deadline: float,
        clock: Clock,
        kill_process_group: KillProcessGroup,
        term_grace: float,
        kill_reap_grace: float,
        artifact: _RenderArtifact | None,
        on_reaped: Callable[[_ManagedSayProcess], None],
    ):
        self.process = process
        self.output_path = artifact.final_path if artifact is not None else None
        self._completion = completion
        self._deadline = deadline
        self._clock = clock
        self._kill_process_group = kill_process_group
        self._term_grace = term_grace
        self._kill_reap_grace = kill_reap_grace
        self._artifact = artifact
        self._on_reaped = on_reaped
        self._cancel_requested = threading.Event()
        self._done = threading.Event()
        self._monitor_lock = threading.Lock()
        self._input_lock = threading.Lock()
        self._signal_lock = threading.Lock()
        self._monitor_started = False
        self._term_sent = False
        self._kill_sent = False

    def activate(self, payload: bytes) -> None:
        self._ensure_monitor()
        with self._input_lock:
            if self._cancel_requested.is_set() or self._done.is_set():
                raise RendererError("renderer_canceled")
            stream = getattr(self.process, "stdin", None)
            if stream is None:
                raise RendererError("renderer_stdin_unavailable")
            try:
                stream.write(payload)
                stream.flush()
                stream.close()
            except Exception:
                raise RendererError("renderer_stdin_failed") from None

    def cancel(self) -> None:
        """Request cancellation, escalate the owned group, and bound the wait."""
        if self._done.is_set():
            return
        self._cancel_requested.set()
        self._close_stdin()
        try:
            self._ensure_monitor()
        except Exception:
            # The fallback still kills and synchronously reaps the direct child.
            self._fallback_reap()
            return

        self._send_term_once()
        if not self._done.wait(self._term_grace):
            self._send_kill_once()
            self._done.wait(self._kill_reap_grace)
        elif self._group_exists():
            # The say process may have exited while a same-group descendant
            # remains. Kill that group before releasing ownership.
            self._send_kill_once()

    def _ensure_monitor(self) -> None:
        with self._monitor_lock:
            if self._monitor_started:
                return
            thread = threading.Thread(
                target=self._monitor,
                name="mac-say-reaper",
                daemon=False,
            )
            try:
                thread.start()
            except Exception:
                raise RendererError("renderer_monitor_unavailable") from None
            self._monitor_started = True

    def _close_stdin(self) -> None:
        with self._input_lock:
            stream = getattr(self.process, "stdin", None)
            if stream is not None:
                try:
                    stream.close()
                except Exception:
                    pass

    def _send_term_once(self) -> None:
        with self._signal_lock:
            if self._term_sent:
                return
            self._term_sent = True
        self._signal_group(signal.SIGTERM)

    def _send_kill_once(self) -> None:
        with self._signal_lock:
            if self._kill_sent:
                return
            self._kill_sent = True
        self._signal_group(signal.SIGKILL)

    def _signal_group(self, selected_signal: int) -> None:
        try:
            self._kill_process_group(int(self.process.pid), selected_signal)
        except (ProcessLookupError, PermissionError, OSError):
            pass
        except Exception:
            pass

    def _group_exists(self) -> bool:
        try:
            self._kill_process_group(int(self.process.pid), 0)
            return True
        except ProcessLookupError:
            return False
        except Exception:
            # Uncertainty about the group is not permission to leave it running.
            return True

    def _terminate_and_reap(self) -> int:
        self._send_term_once()
        try:
            return_code = self.process.wait(timeout=self._term_grace)
        except subprocess.TimeoutExpired:
            self._send_kill_once()
            try:
                return self.process.wait(timeout=self._kill_reap_grace)
            except subprocess.TimeoutExpired:
                # SIGKILL is not catchable. Keep this non-daemon reaper attached
                # until the child is actually collected rather than orphaning it.
                return self.process.wait()
        except Exception:
            self._send_kill_once()
            return self.process.wait()
        if self._group_exists():
            self._send_kill_once()
        return return_code

    def _monitor(self) -> None:
        timed_out = False
        return_code: int | None = None
        try:
            remaining = max(0.0, self._deadline - _now(self._clock))
            if remaining <= 0:
                timed_out = True
                return_code = self._terminate_and_reap()
            else:
                try:
                    return_code = self.process.wait(timeout=remaining)
                except subprocess.TimeoutExpired:
                    timed_out = True
                    return_code = self._terminate_and_reap()
        except Exception:
            timed_out = True
            self._send_term_once()
            self._send_kill_once()
            try:
                return_code = self.process.wait()
            except Exception:
                return_code = getattr(self.process, "returncode", None)

        canceled = self._cancel_requested.is_set()
        outcome = "failed"
        if canceled:
            outcome = "canceled"
        elif not timed_out and return_code == 0:
            try:
                if self._artifact is not None:
                    self._artifact.commit()
                outcome = "process_finished"
            except RendererError:
                outcome = "failed"
        if outcome != "process_finished" and self._artifact is not None:
            self._artifact.abort()

        self._done.set()
        try:
            self._on_reaped(self)
        except Exception:
            pass
        try:
            self._completion(outcome)
        except Exception:
            pass

    def _fallback_reap(self) -> None:
        self._send_term_once()
        try:
            return_code = self.process.wait(timeout=self._term_grace)
        except subprocess.TimeoutExpired:
            self._send_kill_once()
            try:
                return_code = self.process.wait(timeout=self._kill_reap_grace)
            except subprocess.TimeoutExpired:
                return_code = self.process.wait()
        except Exception:
            self._send_kill_once()
            try:
                return_code = self.process.wait()
            except Exception:
                return_code = getattr(self.process, "returncode", None)
        del return_code
        if self._artifact is not None:
            self._artifact.abort()
        self._done.set()
        try:
            self._on_reaped(self)
        except Exception:
            pass
        try:
            self._completion("canceled")
        except Exception:
            pass


class MacSayRenderer:
    """Injected worker implementing the queue's fenced native-render contract.

    Direct output additionally requires an injected verifier to affirm the
    exact fixed argv, including the configured voice/device and stdin form.
    Importing or constructing this worker never starts ``say``.
    """

    def __init__(
        self,
        inventory: InventoryProvider,
        *,
        direct_route_verified: DirectRouteVerifier | None = None,
        popen: PopenFactory = subprocess.Popen,
        kill_process_group: KillProcessGroup = os.killpg,
        clock: Clock = time.monotonic,
        timeout_seconds: float = REQUEST_TIMEOUT_SECONDS,
        term_grace_seconds: float = DEFAULT_TERM_GRACE_SECONDS,
        kill_reap_seconds: float = DEFAULT_KILL_REAP_SECONDS,
    ):
        if not callable(inventory):
            raise ValueError("trusted say inventory is required")
        if direct_route_verified is not None and not callable(
            direct_route_verified
        ):
            raise ValueError("invalid direct route verifier")
        if not callable(popen) or not callable(kill_process_group):
            raise ValueError("invalid process adapter")
        if not callable(clock):
            raise ValueError("invalid renderer clock")
        self._inventory = inventory
        self._direct_route_verified = direct_route_verified
        self._popen = popen
        self._kill_process_group = kill_process_group
        self._clock = clock
        self._timeout_seconds = _finite_positive(
            timeout_seconds, maximum=REQUEST_TIMEOUT_SECONDS
        )
        self._term_grace = _finite_positive(
            term_grace_seconds, maximum=5.0
        )
        self._kill_reap_grace = _finite_positive(
            kill_reap_seconds, maximum=5.0
        )
        self._owner_lock = threading.Lock()
        self._owner: object | _ManagedSayProcess | None = None

    def start(
        self,
        request: RenderRequest,
        completion: Callable[[str], None],
        start_gate: RenderStartGate,
    ) -> RenderHandle:
        request, payload = _validated_request(request)
        if not callable(completion) or not callable(start_gate):
            raise RendererError("invalid_renderer_callback")

        reservation = object()
        with self._owner_lock:
            if self._owner is not None:
                raise RendererError("renderer_busy")
            self._owner = reservation

        artifact: _RenderArtifact | None = None
        handle: _ManagedSayProcess | None = None
        try:
            config = self._read_inventory()
            self._verify_selected_targets(request, config)
            if request.route.kind is RouteKind.RENDER:
                artifact = _RenderArtifact.reserve(request)
                args = _fixed_argv(request, artifact.partial_path)
            else:
                args = _fixed_argv(request, None)
                verifier = self._direct_route_verified
                if verifier is None:
                    raise RendererError("direct_route_unverified")
                try:
                    verified = verifier(args) is True
                except Exception:
                    verified = False
                if not verified:
                    raise RendererError("direct_route_unverified")

            now = _now(self._clock)
            deadline = min(
                now + self._timeout_seconds,
                float(request.expires_at),
            )
            if deadline <= now:
                raise RendererError("request_expired")

            def spawn() -> RenderHandle:
                nonlocal handle
                try:
                    process = self._popen(
                        list(args),
                        stdin=subprocess.PIPE,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        shell=False,
                        start_new_session=True,
                        close_fds=True,
                        umask=0o077,
                    )
                except Exception:
                    raise RendererError("renderer_spawn_failed") from None
                handle = _ManagedSayProcess(
                    process,
                    completion=completion,
                    deadline=deadline,
                    clock=self._clock,
                    kill_process_group=self._kill_process_group,
                    term_grace=self._term_grace,
                    kill_reap_grace=self._kill_reap_grace,
                    artifact=artifact,
                    on_reaped=self._owner_reaped,
                )
                with self._owner_lock:
                    if self._owner is not reservation:
                        raise RendererError("renderer_start_fenced")
                    self._owner = handle
                return handle

            def activate(selected: RenderHandle) -> None:
                if selected is not handle or handle is None:
                    raise RendererError("renderer_start_fenced")
                handle.activate(payload)

            selected_handle = start_gate(spawn, activate)
            if selected_handle is None or selected_handle is not handle:
                if handle is not None:
                    handle.cancel()
                raise RendererError("renderer_start_fenced")
            return handle
        except RendererError:
            if handle is not None:
                handle.cancel()
            else:
                if artifact is not None:
                    artifact.abort()
                self._release_reservation(reservation)
            raise
        except Exception:
            if handle is not None:
                handle.cancel()
            else:
                if artifact is not None:
                    artifact.abort()
                self._release_reservation(reservation)
            raise RendererError("renderer_unavailable") from None

    def _read_inventory(self) -> OperatorConfig:
        try:
            config = self._inventory()
        except Exception:
            raise RendererError("say_inventory_unavailable") from None
        if type(config) is not OperatorConfig:
            raise RendererError("say_inventory_unavailable")
        return config

    @staticmethod
    def _verify_selected_targets(
        request: RenderRequest, config: OperatorConfig
    ) -> None:
        selected_voice_id = (
            config.host_voice_id
            if request.mode == "host"
            else config.instrument_voice_id
        )
        selected_route = (
            config.host_route
            if request.mode == "host"
            else config.instrument_route
        )
        voice = next(
            (
                candidate
                for candidate in config.installed_voices
                if candidate.voice_id == request.voice.voice_id
            ),
            None,
        )
        if (
            selected_voice_id != request.voice.voice_id
            or voice != request.voice
            or selected_route != request.route
        ):
            raise RendererError("configured_target_unavailable")
        if (
            request.route.kind is RouteKind.DIRECT
            and request.route.intended_device
            not in config.installed_output_devices
        ):
            raise RendererError("configured_target_unavailable")

    def _owner_reaped(self, handle: _ManagedSayProcess) -> None:
        with self._owner_lock:
            if self._owner is handle:
                self._owner = None

    def _release_reservation(self, reservation: object) -> None:
        with self._owner_lock:
            if self._owner is reservation:
                self._owner = None


__all__ = [
    "DEFAULT_KILL_REAP_SECONDS",
    "DEFAULT_TERM_GRACE_SECONDS",
    "DirectRouteVerifier",
    "MacSayRenderer",
    "RendererError",
    "SAY_EXECUTABLE",
]
