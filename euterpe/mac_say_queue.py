"""Shared, bounded request lifecycle for the native macOS speech bridge.

This module owns admission and cancellation state, but deliberately does not
render audio.  A task-2.4 worker can be injected through the narrow
``SpeechWorker`` interface.  With no worker, admitted work remains accepted or
approved and cannot produce speech.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from enum import Enum
import hashlib
import hmac
import json
import math
import re
import secrets
import threading
import time
from typing import Protocol

from euterpe.mac_say_bridge import BridgeRequest
from euterpe.mac_say_context import (
    ContextInvalidation,
    ContextInvalidationKind,
    PerformanceContextSnapshot,
    PerformanceContextSource,
    require_current_context,
)
from euterpe.mac_say_contracts import (
    Articulation,
    ContractError,
    HostDraft,
    InstalledVoice,
    InstrumentPhonemeScore,
    InstrumentScore,
    InstrumentTextScore,
    OperatorConfig,
    RouteKind,
    SpeechRoute,
)
from euterpe.mac_say_operator import HostReview
from euterpe.mac_say_presets import (
    CompiledPreset,
    PRESET_VERSION,
    SupportStatus,
    compile_instrument_preset,
)


REQUEST_TIMEOUT_SECONDS = 30.0
MAX_DEDUPLICATION_KEYS = 256
MAX_STATUS_EVENTS = 512

_IDEMPOTENCY_KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z")
_MODES = frozenset({"host", "instrument"})


class QueueError(RuntimeError):
    """A content-free queue or lifecycle failure."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


class QueueStatus(str, Enum):
    SUBMITTED = "submitted"
    ACCEPTED = "accepted"
    QUEUED = "queued"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    STARTED = "started"
    PROCESS_FINISHED = "process_finished"
    FAILED = "failed"
    CANCELED = "canceled"
    EXPIRED = "expired"
    BUSY = "busy"
    REJECTED = "rejected"
    UNREADY = "unready"


@dataclass(frozen=True)
class QueueStatusEvent:
    request_id: str
    status: QueueStatus
    at: float
    generation: int


@dataclass(frozen=True)
class RenderRequest:
    """Immutable, fully bound input for the next-task renderer.

    For Host work, ``host_review`` is the exact value shown on the operator
    console.  Instrument text is the locally compiled representation, never
    caller-supplied renderer markup or options.
    """

    request_id: str
    mode: str
    text: str
    voice: InstalledVoice
    route: SpeechRoute
    context: PerformanceContextSnapshot
    expires_at: float
    generation: int
    articulation: Articulation | None = None
    preset_version: int | None = None
    host_review: HostReview | None = None


class RenderHandle(Protocol):
    """A renderer handle whose bounded cancel releases every owned resource."""

    def cancel(self) -> None:
        """Cancel this request and release its resources within a bounded time."""


RenderCompletion = Callable[[str], None]
RenderStartFactory = Callable[[], RenderHandle]
RenderStartActivation = Callable[[RenderHandle], None]
RenderStartGate = Callable[
    [RenderStartFactory, RenderStartActivation], RenderHandle | None
]


class SpeechWorker(Protocol):
    """Injected task-2.4 renderer boundary; implementations must be bounded."""

    def start(
        self,
        request: RenderRequest,
        completion: RenderCompletion,
        start_gate: RenderStartGate,
    ) -> RenderHandle:
        """Launch only through the queue's freshness/cancellation fence."""


def next_task_renderer(
    request: RenderRequest,
    completion: RenderCompletion,
    start_gate: RenderStartGate,
) -> RenderHandle:
    """Unconfigured default stays inert; inject a trusted renderer explicitly."""
    del request, completion, start_gate
    raise QueueError("renderer_not_configured")


@dataclass
class _Entry:
    request: RenderRequest
    idempotency_key: str
    status: QueueStatus
    approved: bool = False
    start_reserved: bool = False
    review_digest: str | None = None
    cancel_deadline: Callable[[], None] | None = None
    handle: RenderHandle | None = None


def _host_review_digest(review: HostReview) -> str:
    """Hash every HostReview field, including exact text and all bindings."""
    route = (
        ("direct", review.route.intended_device)
        if review.route.kind is RouteKind.DIRECT
        else ("render", review.route.render_directory)
    )
    value = (
        review.request_id,
        review.text,
        review.voice.voice_id,
        review.voice.host_classification.value,
        route,
        review.context.identity,
        float(review.expires_at),
    )
    encoded = json.dumps(
        value,
        ensure_ascii=True,
        allow_nan=False,
        separators=(",", ":"),
    ).encode("ascii")
    return hashlib.sha256(encoded).hexdigest()


def _thread_deadline_scheduler(
    deadline: float, callback: Callable[[], None], *, now: float
) -> Callable[[], None]:
    timer = threading.Timer(max(0.0, deadline - now), callback)
    timer.daemon = True
    timer.start()
    return timer.cancel


class SharedSpeechQueue:
    """One active plus one waiting request shared by Host and Instrument.

    The trusted context provider, immutable operator configuration, route
    verifier, preset verifier, monotonic clock, and renderer are all injected.
    Missing context/configuration/route proof keeps readiness off.  The queue
    never selects an alternate voice or route.
    """

    def __init__(
        self,
        config: OperatorConfig | None = None,
        *,
        context_source: PerformanceContextSource | None = None,
        route_verified: Callable[[str, SpeechRoute], bool] | None = None,
        preset_voice_verified: (
            Callable[[InstalledVoice, Articulation, int], bool] | None
        ) = None,
        routes_separated: Callable[[SpeechRoute, SpeechRoute], bool] | None = None,
        worker: SpeechWorker | None = None,
        clock: Callable[[], float] = time.monotonic,
        deadline_scheduler: Callable[
            [float, Callable[[], None], float], Callable[[], None]
        ]
        | None = None,
        deduplication_capacity: int = MAX_DEDUPLICATION_KEYS,
    ):
        if config is not None and type(config) is not OperatorConfig:
            raise ValueError("invalid operator configuration")
        if not callable(clock):
            raise ValueError("invalid queue clock")
        for callback, label in (
            (route_verified, "route verifier"),
            (preset_voice_verified, "preset verifier"),
            (routes_separated, "route separation verifier"),
        ):
            if callback is not None and not callable(callback):
                raise ValueError(f"invalid {label}")
        if worker is not None and not callable(getattr(worker, "start", None)):
            raise ValueError("invalid speech worker")
        if (
            type(deduplication_capacity) is not int
            or deduplication_capacity <= 0
            or deduplication_capacity > MAX_DEDUPLICATION_KEYS
        ):
            raise ValueError("invalid deduplication capacity")
        if deadline_scheduler is not None and not callable(deadline_scheduler):
            raise ValueError("invalid deadline scheduler")

        self._config = config
        self._context_source = context_source
        self._route_verified = route_verified
        self._preset_voice_verified = preset_voice_verified
        self._routes_separated = routes_separated
        self._worker = worker
        self._clock = clock
        self._deadline_scheduler = deadline_scheduler
        self._deduplication_capacity = deduplication_capacity

        self._lock = threading.RLock()
        self._generation = 0
        self._bridge_session_id: str | None = None
        self._active: _Entry | None = None
        self._waiting: _Entry | None = None
        self._armed_contexts: dict[str, PerformanceContextSnapshot] = {}
        self._seen_keys: set[str] = set()
        self._events: deque[QueueStatusEvent] = deque(maxlen=MAX_STATUS_EVENTS)
        self._closed = False
        self._unsubscribe: Callable[[], None] | None = None

        if context_source is not None:
            subscribe = getattr(context_source, "subscribe", None)
            if callable(subscribe):
                try:
                    self._unsubscribe = subscribe(self._context_invalidated)
                except Exception:
                    # Readiness and every lifecycle boundary still re-read the
                    # trusted source; notification failure is fail-closed.
                    self._unsubscribe = None

    @property
    def clock(self) -> Callable[[], float]:
        """Expose the same monotonic clock for the operator challenge layer."""
        return self._clock

    @property
    def active_request(self) -> RenderRequest | None:
        self.expire_due()
        with self._lock:
            return self._active.request if self._active is not None else None

    @property
    def waiting_request(self) -> RenderRequest | None:
        self.expire_due()
        with self._lock:
            return self._waiting.request if self._waiting is not None else None

    def get_status(self, request_id: str) -> str | None:
        """Return the current status for a live request, or ``None`` if terminal."""
        self.expire_due()
        with self._lock:
            for entry in (self._active, self._waiting):
                if entry is not None and entry.request.request_id == request_id:
                    return entry.status.value
            for event in reversed(self._events):
                if event.request_id == request_id:
                    return event.status.value
        return None

    @property
    def status_events(self) -> tuple[QueueStatusEvent, ...]:
        with self._lock:
            return tuple(self._events)

    @property
    def caller_handlers(self) -> Mapping[str, Callable[[BridgeRequest], Mapping[str, object]]]:
        """Fixed caller operations for ``MacSayBridge``; never operator controls."""
        return {
            "host_draft": self._host_draft,
            "instrument_gesture": self._instrument_gesture,
            "stop": self._caller_stop,
        }

    def bridge_readiness(self) -> bool:
        """Readiness callback for ``MacSayBridge``; false without all proof."""
        return self.is_mode_ready("host") or self.is_mode_ready("instrument")

    def bridge_session_changed(self, session_id: str | None) -> None:
        """Fence work and scope idempotency keys to one bridge session.

        This queue cannot reject a stale key replayed after a session boundary.
        The caller adapter/protocol must bind retries to the bridge session if
        cross-session replay protection is required.
        """
        if session_id is not None and (
            type(session_id) is not str
            or re.fullmatch(r"[0-9a-f]{32}", session_id) is None
        ):
            raise QueueError("invalid_bridge_session")
        cancellations: list[RenderHandle] = []
        with self._lock:
            if session_id == self._bridge_session_id:
                return
            self._bridge_session_id = session_id
            cancellations.extend(self._reset_locked())
            self._seen_keys.clear()
        self._cancel_handles(cancellations)

    def is_mode_ready(self, mode: str) -> bool:
        if mode not in _MODES:
            return False
        self.expire_due()
        with self._lock:
            return self._is_mode_ready_locked(mode)

    def current_route(self, mode: str) -> SpeechRoute | None:
        with self._lock:
            selected = self._mode_config_locked(mode)
            return selected[1] if selected is not None else None

    def current_host_review(self) -> HostReview | None:
        self.expire_due()
        with self._lock:
            entry = self._waiting
            if (
                entry is None
                or entry.request.mode != "host"
                or entry.status is not QueueStatus.AWAITING_APPROVAL
                or entry.request.host_review is None
                or not self._entry_is_current_locked(entry)
            ):
                return None
            return entry.request.host_review

    def consume_host_approval(self, review: HostReview) -> bool:
        if type(review) is not HostReview:
            return False
        self.expire_due()
        should_start = False
        with self._lock:
            entry = self._waiting
            stored = entry.request.host_review if entry is not None else None
            stored_digest = entry.review_digest if entry is not None else None
            if (
                entry is None
                or stored is None
                or stored_digest is None
                or entry.status is not QueueStatus.AWAITING_APPROVAL
                or stored != review
                or not hmac.compare_digest(
                    stored_digest, _host_review_digest(review)
                )
                or not self._entry_is_current_locked(entry)
            ):
                return False
            entry.approved = True
            self._transition_locked(entry, QueueStatus.APPROVED)
            if self._active is None:
                should_start = self._promote_waiting_locked()
        if should_start:
            self._dispatch_active()
        return True

    def deny_host_review(self, review: HostReview) -> bool:
        if type(review) is not HostReview:
            return False
        self.expire_due()
        cancellations: list[RenderHandle] = []
        with self._lock:
            entry = self._waiting
            stored = entry.request.host_review if entry is not None else None
            stored_digest = entry.review_digest if entry is not None else None
            if (
                entry is None
                or stored is None
                or stored_digest is None
                or stored != review
                or not hmac.compare_digest(
                    stored_digest, _host_review_digest(review)
                )
            ):
                return False
            self._waiting = None
            cancellations.extend(
                self._finish_entry_locked(entry, QueueStatus.CANCELED)
            )
            should_start = self._promote_waiting_locked()
        self._cancel_handles(cancellations)
        if should_start:
            self._dispatch_active()
        return True

    def configure_route(self, mode: str, route: SpeechRoute) -> bool:
        if mode not in _MODES or type(route) is not SpeechRoute:
            return False
        cancellations: list[RenderHandle] = []
        with self._lock:
            config = self._config
            if config is None:
                return False
            try:
                new_config = (
                    replace(config, host_route=route)
                    if mode == "host"
                    else replace(config, instrument_route=route)
                )
            except ContractError:
                return False
            old = self._mode_config_locked(mode)
            if old is None:
                return False
            if old[1] == route:
                return True
            self._config = new_config
            self._armed_contexts.pop(mode, None)
            if self._active is not None and self._active.request.mode == mode:
                cancellations.extend(
                    self._finish_entry_locked(
                        self._active, QueueStatus.CANCELED
                    )
                )
                self._active = None
            if self._waiting is not None and self._waiting.request.mode == mode:
                cancellations.extend(
                    self._finish_entry_locked(
                        self._waiting, QueueStatus.CANCELED
                    )
                )
                self._waiting = None
            should_start = self._promote_waiting_locked()
        self._cancel_handles(cancellations)
        if should_start:
            self._dispatch_active()
        return True

    def arm_mode(
        self,
        mode: str,
        route: SpeechRoute,
        context: PerformanceContextSnapshot,
    ) -> bool:
        if (
            mode not in _MODES
            or type(route) is not SpeechRoute
            or type(context) is not PerformanceContextSnapshot
            or self._context_source is None
        ):
            return False
        with self._lock:
            selected = self._mode_config_locked(mode)
            if (
                self._closed
                or selected is None
                or selected[1] != route
                or not self._verify_route(mode, route)
            ):
                return False
            try:
                current = require_current_context(self._context_source, context)
            except Exception:
                return False
            other_modes = set(self._armed_contexts) - {mode}
            for other in other_modes:
                other_config = self._mode_config_locked(other)
                if (
                    other_config is None
                    or self._routes_separated is None
                    or not self._verify_separation(route, other_config[1])
                ):
                    return False
            self._armed_contexts[mode] = current
            return True

    def disarm_mode(self, mode: str) -> bool:
        if mode not in _MODES:
            return False
        cancellations: list[RenderHandle] = []
        with self._lock:
            self._armed_contexts.pop(mode, None)
            if self._active is not None and self._active.request.mode == mode:
                cancellations.extend(
                    self._finish_entry_locked(
                        self._active, QueueStatus.CANCELED
                    )
                )
                self._active = None
            if self._waiting is not None and self._waiting.request.mode == mode:
                cancellations.extend(
                    self._finish_entry_locked(
                        self._waiting, QueueStatus.CANCELED
                    )
                )
                self._waiting = None
            should_start = self._promote_waiting_locked()
        self._cancel_handles(cancellations)
        if should_start:
            self._dispatch_active()
        return True

    def stop(self) -> bool:
        """Clear active and waiting speech without claiming audible completion."""
        cancellations: list[RenderHandle] = []
        with self._lock:
            if self._active is not None:
                cancellations.extend(
                    self._finish_entry_locked(
                        self._active, QueueStatus.CANCELED
                    )
                )
                self._active = None
            if self._waiting is not None:
                cancellations.extend(
                    self._finish_entry_locked(
                        self._waiting, QueueStatus.CANCELED
                    )
                )
                self._waiting = None
        self._cancel_handles(cancellations)
        return True

    def reset(self) -> None:
        """Invalidate queue generation and discard work; never replay on reset."""
        with self._lock:
            cancellations = self._reset_locked()
        self._cancel_handles(cancellations)

    def close(self) -> None:
        """Invalidate work and detach the trusted context notification listener."""
        with self._lock:
            if self._closed:
                return
            self._closed = True
            cancellations = self._reset_locked()
            unsubscribe = self._unsubscribe
            self._unsubscribe = None
        self._cancel_handles(cancellations)
        if unsubscribe is not None:
            try:
                unsubscribe()
            except Exception:
                pass

    def submit(
        self,
        mode: str,
        content: HostDraft | InstrumentScore,
        idempotency_key: str,
    ) -> Mapping[str, object]:
        """Admit one complete model request using only trusted local bindings."""
        self.expire_due()
        if (
            mode not in _MODES
            or (mode == "host" and type(content) is not HostDraft)
            or (mode == "instrument" and not _is_instrument_score(content))
            or type(idempotency_key) is not str
            or not idempotency_key.isascii()
            or _IDEMPOTENCY_KEY.fullmatch(idempotency_key) is None
        ):
            return {"status": "rejected", "code": "invalid_request"}
        now = self._now()
        if now is None:
            return {"status": "unready", "code": "queue_clock_unavailable"}

        should_start = False
        with self._lock:
            if self._closed:
                return {"status": "unready", "code": "queue_closed"}
            if idempotency_key in self._seen_keys:
                return {"status": "rejected", "code": "duplicate_request"}
            selected = self._mode_config_locked(mode)
            context = self._current_context_locked()
            if (
                selected is None
                or context is None
                or not self._is_mode_ready_locked(mode, context=context)
            ):
                return {"status": "unready", "code": "mode_not_ready"}
            if self._waiting is not None:
                return {"status": "busy", "code": "queue_full"}
            if len(self._seen_keys) >= self._deduplication_capacity:
                return {"status": "busy", "code": "deduplication_capacity"}

            preset: CompiledPreset | None = None
            compiled_text: str
            if mode == "host":
                assert type(content) is HostDraft
                compiled_text = content.text
            else:
                try:
                    preset = compile_instrument_preset(content)
                except ContractError as exc:
                    return {"status": "rejected", "code": exc.code}
                if not self._preset_is_verified(
                    selected[0], content.articulation, preset
                ):
                    return {"status": "rejected", "code": "preset_unverified"}
                compiled_text = preset.text

            deadline = now + REQUEST_TIMEOUT_SECONDS
            if mode == "host" and self._active is None:
                # A Host request always occupies the waiting slot until exact
                # one-use operator approval; it is never dispatched directly.
                pass
            elif self._active is not None:
                # The waiting slot is empty here. A later request cannot replace
                # this entry, and an occupied slot makes subsequent requests busy.
                pass

            request_id = secrets.token_hex(16)
            review = (
                HostReview(
                    request_id=request_id,
                    text=content.text,
                    voice=selected[0],
                    route=selected[1],
                    context=context,
                    expires_at=deadline,
                )
                if mode == "host"
                else None
            )
            request = RenderRequest(
                request_id=request_id,
                mode=mode,
                text=compiled_text,
                voice=selected[0],
                route=selected[1],
                context=context,
                expires_at=deadline,
                generation=self._generation,
                articulation=content.articulation if mode == "instrument" else None,
                preset_version=preset.version if preset is not None else None,
                host_review=review,
            )
            entry = _Entry(
                request=request,
                idempotency_key=idempotency_key,
                status=QueueStatus.SUBMITTED,
                review_digest=_host_review_digest(review) if review else None,
            )
            self._record_event_locked(entry, QueueStatus.SUBMITTED)

            if mode == "host":
                self._waiting = entry
                self._transition_locked(entry, QueueStatus.ACCEPTED)
                self._transition_locked(entry, QueueStatus.AWAITING_APPROVAL)
            elif self._active is None:
                self._active = entry
                self._transition_locked(entry, QueueStatus.ACCEPTED)
                should_start = True
            else:
                self._waiting = entry
                self._transition_locked(entry, QueueStatus.ACCEPTED)
                self._transition_locked(entry, QueueStatus.QUEUED)

            try:
                self._schedule_entry_deadline_locked(entry)
            except Exception:
                if self._active is entry:
                    self._active = None
                if self._waiting is entry:
                    self._waiting = None
                self._finish_entry_locked(entry, QueueStatus.FAILED)
                return {"status": "unready", "code": "deadline_scheduler_unavailable"}

            # Admission consumes the key for the remainder of this bridge
            # session, even if the request later expires or is canceled.
            self._seen_keys.add(idempotency_key)
            response_status = entry.status.value
            request_id = request.request_id
        if should_start:
            self._dispatch_active()
            status = self.get_status(request_id) or response_status
            if status == QueueStatus.STARTED.value:
                response_status = status
            elif status in {
                QueueStatus.EXPIRED.value,
                QueueStatus.CANCELED.value,
                QueueStatus.FAILED.value,
            }:
                response_status = status
        return {"status": response_status, "requestId": request_id}

    def complete(
        self,
        request_id: str,
        generation: int,
        outcome: str,
    ) -> bool:
        """Accept a fenced renderer completion; late or stale events are ignored."""
        if outcome not in {
            QueueStatus.PROCESS_FINISHED.value,
            QueueStatus.FAILED.value,
            QueueStatus.CANCELED.value,
        }:
            outcome = QueueStatus.FAILED.value
        self.expire_due()
        should_start = False
        with self._lock:
            entry = self._active
            if (
                entry is None
                or entry.request.request_id != request_id
                or entry.request.generation != generation
                or (
                    entry.status is not QueueStatus.STARTED
                    and not (
                        entry.start_reserved
                        and outcome in {
                            QueueStatus.FAILED.value,
                            QueueStatus.CANCELED.value,
                        }
                    )
                )
            ):
                return False
            if not self._entry_is_current_locked(entry):
                cancellations = self._finish_entry_locked(
                    entry, QueueStatus.CANCELED
                )
                self._active = None
            else:
                cancellations = self._finish_entry_locked(
                    entry,
                    QueueStatus(outcome),
                    cancel_handle=False,
                )
                self._active = None
            should_start = self._promote_waiting_locked()
        self._cancel_handles(cancellations)
        if should_start:
            self._dispatch_active()
        return True

    def expire_due(self) -> None:
        """Recheck the shared absolute deadline and promote only fresh work."""
        cancellations: list[RenderHandle] = []
        should_start = False
        now = self._now()
        with self._lock:
            if now is None:
                if self._active is not None:
                    cancellations.extend(
                        self._finish_entry_locked(
                            self._active, QueueStatus.FAILED
                        )
                    )
                    self._active = None
                if self._waiting is not None:
                    cancellations.extend(
                        self._finish_entry_locked(
                            self._waiting, QueueStatus.FAILED
                        )
                    )
                    self._waiting = None
                self._armed_contexts.clear()
            else:
                for attribute in ("_active", "_waiting"):
                    entry = getattr(self, attribute)
                    if entry is not None and now >= entry.request.expires_at:
                        cancellations.extend(
                            self._finish_entry_locked(
                                entry, QueueStatus.EXPIRED
                            )
                        )
                        setattr(self, attribute, None)
                    elif entry is not None and not self._entry_is_current_locked(
                        entry
                    ):
                        cancellations.extend(
                            self._finish_entry_locked(
                                entry, QueueStatus.CANCELED
                            )
                        )
                        setattr(self, attribute, None)
                if self._active is None:
                    should_start = self._promote_waiting_locked(now=now)
        self._cancel_handles(cancellations)
        if should_start:
            self._dispatch_active()

    def _host_draft(self, request: BridgeRequest) -> Mapping[str, object]:
        if type(request.content) is not HostDraft:
            return {"status": "rejected", "code": "invalid_request"}
        return self.submit("host", request.content, request.idempotency_key or "")

    def _instrument_gesture(self, request: BridgeRequest) -> Mapping[str, object]:
        if not _is_instrument_score(request.content):
            return {"status": "rejected", "code": "invalid_request"}
        return self.submit(
            "instrument", request.content, request.idempotency_key or ""
        )

    def _caller_stop(self, _request: BridgeRequest) -> Mapping[str, object]:
        return {"status": "stopped"} if self.stop() else {
            "status": "unavailable",
            "code": "stop_not_available",
        }

    def _now(self) -> float | None:
        try:
            value = self._clock()
        except Exception:
            return None
        if type(value) not in (int, float):
            return None
        result = float(value)
        return result if math.isfinite(result) else None

    def _current_context_locked(self) -> PerformanceContextSnapshot | None:
        source = self._context_source
        if source is None:
            return None
        try:
            current = source.current_snapshot()
        except Exception:
            return None
        return current if type(current) is PerformanceContextSnapshot else None

    def _mode_config_locked(
        self, mode: str
    ) -> tuple[InstalledVoice, SpeechRoute] | None:
        config = self._config
        if config is None or mode not in _MODES:
            return None
        voice_id = (
            config.host_voice_id if mode == "host" else config.instrument_voice_id
        )
        route = config.host_route if mode == "host" else config.instrument_route
        if voice_id is None or type(route) is not SpeechRoute:
            return None
        voice = next(
            (candidate for candidate in config.installed_voices if candidate.voice_id == voice_id),
            None,
        )
        if type(voice) is not InstalledVoice:
            return None
        return voice, route

    def _verify_route(self, mode: str, route: SpeechRoute) -> bool:
        if self._route_verified is None:
            return False
        try:
            return self._route_verified(mode, route) is True
        except Exception:
            return False

    def _verify_separation(
        self, first: SpeechRoute, second: SpeechRoute
    ) -> bool:
        if self._routes_separated is None:
            return False
        try:
            return self._routes_separated(first, second) is True
        except Exception:
            return False

    def _preset_is_verified(
        self,
        voice: InstalledVoice,
        articulation: Articulation,
        preset: CompiledPreset,
    ) -> bool:
        # Plain recital is not an expressive preset. All other candidates stay
        # unplayable unless trusted local code verifies the exact configured
        # voice, articulation, and preset version. Model fields cannot waive this.
        if type(articulation) is not Articulation:
            return False
        if preset.dispatchable:
            return articulation is Articulation.PLAIN_RECITAL
        verifier = self._preset_voice_verified
        if verifier is None:
            return False
        try:
            return verifier(voice, articulation, preset.version) is True
        except Exception:
            return False

    def _is_mode_ready_locked(
        self,
        mode: str,
        *,
        context: PerformanceContextSnapshot | None = None,
    ) -> bool:
        if self._closed or mode not in _MODES:
            return False
        current = context or self._current_context_locked()
        armed = self._armed_contexts.get(mode)
        selected = self._mode_config_locked(mode)
        return (
            current is not None
            and armed is not None
            and armed.identity == current.identity
            and selected is not None
            and self._verify_route(mode, selected[1])
        )

    def _entry_is_current_locked(self, entry: _Entry) -> bool:
        now = self._now()
        request = entry.request
        if (
            now is None
            or now >= request.expires_at
            or request.generation != self._generation
            or self._context_source is None
        ):
            return False
        selected = self._mode_config_locked(request.mode)
        current = self._current_context_locked()
        if (
            selected is None
            or selected[0] != request.voice
            or selected[1] != request.route
            or current is None
            or current.identity != request.context.identity
            or not self._is_mode_ready_locked(request.mode, context=current)
        ):
            return False
        if request.mode == "host":
            review = request.host_review
            return (
                review is not None
                and review.text == request.text
                and review.voice == request.voice
                and review.route == request.route
                and review.context.identity == request.context.identity
                and float(review.expires_at) == float(request.expires_at)
            )
        if request.preset_version is None or request.articulation is None:
            return False
        if request.preset_version != PRESET_VERSION:
            return False
        preset = CompiledPreset(
            version=request.preset_version,
            text=request.text,
            support_status=(
                SupportStatus.PLAIN_TEXT
                if request.articulation is Articulation.PLAIN_RECITAL
                else SupportStatus.CANDIDATE_UNVERIFIED
            ),
            dispatchable=request.articulation is Articulation.PLAIN_RECITAL,
        )
        return self._preset_is_verified(
            request.voice, request.articulation, preset
        )

    def _schedule_entry_deadline_locked(self, entry: _Entry) -> None:
        now = self._now()
        if now is None:
            raise QueueError("queue_clock_unavailable")
        callback = lambda rid=entry.request.request_id, generation=entry.request.generation: self._deadline_wakeup(
            rid, generation
        )
        if self._deadline_scheduler is None:
            cancel = _thread_deadline_scheduler(
                entry.request.expires_at, callback, now=now
            )
        else:
            cancel = self._deadline_scheduler(
                entry.request.expires_at, callback, now
            )
        if not callable(cancel):
            raise QueueError("deadline_scheduler_unavailable")
        entry.cancel_deadline = cancel

    def _deadline_wakeup(self, request_id: str, generation: int) -> None:
        with self._lock:
            live = any(
                entry is not None
                and entry.request.request_id == request_id
                and entry.request.generation == generation
                for entry in (self._active, self._waiting)
            )
        if live:
            self.expire_due()

    def _transition_locked(self, entry: _Entry, status: QueueStatus) -> None:
        if entry.status is status:
            return
        entry.status = status
        self._record_event_locked(entry, status)

    def _record_event_locked(
        self, entry: _Entry, status: QueueStatus
    ) -> None:
        now = self._now()
        self._events.append(
            QueueStatusEvent(
                request_id=entry.request.request_id,
                status=status,
                at=now if now is not None else 0.0,
                generation=entry.request.generation,
            )
        )

    def _finish_entry_locked(
        self,
        entry: _Entry,
        status: QueueStatus,
        *,
        cancel_handle: bool = True,
    ) -> list[RenderHandle]:
        self._transition_locked(entry, status)
        entry.start_reserved = False
        if entry.cancel_deadline is not None:
            try:
                entry.cancel_deadline()
            except Exception:
                pass
            entry.cancel_deadline = None
        handle = entry.handle
        entry.handle = None
        return [handle] if cancel_handle and handle is not None else []

    @staticmethod
    def _cancel_handles(handles: list[RenderHandle]) -> None:
        for handle in handles:
            try:
                handle.cancel()
            except Exception:
                # State is already fenced and canceled. Renderer task 2.4 owns
                # bounded process escalation and resource reaping.
                pass

    def _promote_waiting_locked(self, *, now: float | None = None) -> bool:
        if self._active is not None or self._waiting is None:
            return False
        entry = self._waiting
        if entry.request.mode == "host" and not entry.approved:
            return False
        now = self._now() if now is None else now
        if now is None:
            self._waiting = None
            self._finish_entry_locked(entry, QueueStatus.FAILED)
            return False
        if now >= entry.request.expires_at:
            self._waiting = None
            self._finish_entry_locked(entry, QueueStatus.EXPIRED)
            return False
        if not self._entry_is_current_locked(entry):
            self._waiting = None
            self._finish_entry_locked(entry, QueueStatus.CANCELED)
            return False
        self._waiting = None
        self._active = entry
        return True

    def _dispatch_active(self) -> None:
        cancellations: list[RenderHandle] = []
        should_retry = False
        worker: SpeechWorker | None = None
        request: RenderRequest | None = None
        request_id: str | None = None
        generation: int | None = None
        completion: RenderCompletion | None = None
        with self._lock:
            now = self._now()
            if now is None:
                if self._active is not None:
                    cancellations.extend(
                        self._finish_entry_locked(
                            self._active, QueueStatus.FAILED
                        )
                    )
                    self._active = None
                if self._waiting is not None:
                    cancellations.extend(
                        self._finish_entry_locked(
                            self._waiting, QueueStatus.FAILED
                        )
                    )
                    self._waiting = None
            else:
                if self._active is None:
                    should_retry = self._promote_waiting_locked(now=now)
                entry = self._active
                if (
                    entry is not None
                    and self._worker is not None
                    and not entry.start_reserved
                    and entry.status
                    in {
                        QueueStatus.ACCEPTED,
                        QueueStatus.QUEUED,
                        QueueStatus.APPROVED,
                    }
                ):
                    if now >= entry.request.expires_at:
                        cancellations.extend(
                            self._finish_entry_locked(
                                entry, QueueStatus.EXPIRED
                            )
                        )
                        self._active = None
                        should_retry = self._promote_waiting_locked(now=now)
                    elif not self._entry_is_current_locked(entry):
                        cancellations.extend(
                            self._finish_entry_locked(
                                entry, QueueStatus.CANCELED
                            )
                        )
                        self._active = None
                        should_retry = self._promote_waiting_locked(now=now)
                    else:
                        # Reserve dispatch without reporting a process start.
                        # The injected worker must pass its real spawn through
                        # start_gate, which rechecks freshness and atomically
                        # installs the cancellable process handle.
                        entry.start_reserved = True
                        worker = self._worker
                        request = entry.request
                        request_id = request.request_id
                        generation = request.generation
                        completion = lambda outcome, rid=request_id, gen=generation: self.complete(
                            rid, gen, outcome
                        )
                else:
                    worker = None
                    request = None
                    request_id = None
                    generation = None
                    completion = None
        self._cancel_handles(cancellations)
        if should_retry:
            self._dispatch_active()
            return
        if (
            worker is None
            or request is None
            or request_id is None
            or generation is None
            or completion is None
        ):
            return

        def start_gate(
            factory: RenderStartFactory,
            activate: RenderStartActivation,
        ) -> RenderHandle | None:
            handle: RenderHandle | None = None
            cancellations: list[RenderHandle] = []
            should_start = False
            allowed = False
            with self._lock:
                entry = self._active
                if (
                    entry is None
                    or entry.request.request_id != request_id
                    or entry.request.generation != generation
                    or not entry.start_reserved
                    or entry.status
                    not in {
                        QueueStatus.ACCEPTED,
                        QueueStatus.QUEUED,
                        QueueStatus.APPROVED,
                    }
                    or not self._entry_is_current_locked(entry)
                ):
                    return None

                # The factory is deliberately the tiny process-spawn operation.
                # Stop cannot slip between this queue-state check and Popen, and
                # the handle is registered before the queue lock is released.
                handle = factory()
                if not callable(getattr(handle, "cancel", None)):
                    raise QueueError("invalid_renderer_handle")
                entry.handle = handle

                # Trusted context can advance independently of the queue lock
                # while Popen runs. Recheck before sending any speech bytes.
                if (
                    self._active is not entry
                    or not self._entry_is_current_locked(entry)
                ):
                    cancellations.extend(
                        self._finish_entry_locked(entry, QueueStatus.CANCELED)
                    )
                    if self._active is entry:
                        self._active = None
                    should_start = self._promote_waiting_locked()
                else:
                    entry.start_reserved = False
                    self._transition_locked(entry, QueueStatus.STARTED)
                    try:
                        # The payload remains bounded and this callback only
                        # starts the worker's monitor and writes its bounded
                        # stdin. Holding the queue lock ensures Stop can either
                        # prevent launch or cancel the installed handle.
                        activate(handle)
                    except Exception:
                        cancellations.extend(
                            self._finish_entry_locked(entry, QueueStatus.FAILED)
                        )
                        if self._active is entry:
                            self._active = None
                        should_start = self._promote_waiting_locked()
                    else:
                        allowed = True

            self._cancel_handles(cancellations)
            if should_start:
                self._dispatch_active()
            return handle if allowed else None

        try:
            returned_handle = worker.start(request, completion, start_gate)
            if not callable(getattr(returned_handle, "cancel", None)):
                raise QueueError("invalid_renderer_handle")
        except Exception:
            self.complete(request_id, generation, QueueStatus.FAILED.value)
            return

        cancel_new_handle = False
        cancel_returned_handle = True
        cancellations: list[RenderHandle] = []
        should_start = False
        with self._lock:
            entry = self._active
            if (
                entry is None
                or entry.request.request_id != request_id
                or entry.request.generation != generation
                or entry.status is not QueueStatus.STARTED
                or not self._entry_is_current_locked(entry)
            ):
                cancel_new_handle = True
                if (
                    entry is not None
                    and entry.request.request_id == request_id
                    and entry.request.generation == generation
                    and entry.start_reserved
                ):
                    cancellations.extend(
                        self._finish_entry_locked(entry, QueueStatus.FAILED)
                    )
                    self._active = None
                    should_start = self._promote_waiting_locked()
                if entry is None or entry.request.request_id != request_id:
                    for event in reversed(self._events):
                        if event.request_id == request_id:
                            if event.status in {
                                QueueStatus.PROCESS_FINISHED,
                                QueueStatus.FAILED,
                            }:
                                cancel_returned_handle = False
                            break
                if (
                    entry is not None
                    and entry.request.request_id == request_id
                    and entry.request.generation == generation
                    and entry.status is QueueStatus.STARTED
                ):
                    cancellations.extend(
                        self._finish_entry_locked(
                            entry, QueueStatus.CANCELED
                        )
                    )
                    self._active = None
                    should_start = self._promote_waiting_locked()
            elif entry.handle is not returned_handle:
                cancel_new_handle = True
                cancellations.extend(
                    self._finish_entry_locked(entry, QueueStatus.FAILED)
                )
                self._active = None
                should_start = self._promote_waiting_locked()
        if cancel_new_handle:
            self._cancel_handles(cancellations)
            if cancel_returned_handle:
                self._cancel_handles([returned_handle])
            if should_start:
                self._dispatch_active()

    def _reset_locked(self) -> list[RenderHandle]:
        self._generation += 1
        self._armed_contexts.clear()
        cancellations: list[RenderHandle] = []
        if self._active is not None:
            cancellations.extend(
                self._finish_entry_locked(
                    self._active, QueueStatus.CANCELED
                )
            )
            self._active = None
        if self._waiting is not None:
            cancellations.extend(
                self._finish_entry_locked(
                    self._waiting, QueueStatus.CANCELED
                )
            )
            self._waiting = None
        return cancellations

    def _context_invalidated(self, change: ContextInvalidation) -> None:
        cancellations: list[RenderHandle] = []
        with self._lock:
            # Read under the queue lock immediately before mutation. A context
            # can advance again between notification delivery and this handler;
            # a stale late event must never cancel work bound to that newer
            # trusted snapshot.
            current = self._current_context_locked()
            if change.kind is ContextInvalidationKind.RESET:
                if current is not None:
                    return
            elif (
                change.current is None
                or current is None
                or change.current.identity != current.identity
            ):
                return
            if change.kind is ContextInvalidationKind.RESET:
                self._generation += 1
            self._armed_contexts = {
                mode: binding
                for mode, binding in self._armed_contexts.items()
                if current is not None and binding.identity == current.identity
            }
            for attribute in ("_active", "_waiting"):
                entry = getattr(self, attribute)
                if entry is not None and (
                    current is None
                    or entry.request.context.identity != current.identity
                    or not self._is_mode_ready_locked(
                        entry.request.mode, context=current
                    )
                ):
                    cancellations.extend(
                        self._finish_entry_locked(entry, QueueStatus.CANCELED)
                    )
                    setattr(self, attribute, None)
            should_start = self._promote_waiting_locked()
        self._cancel_handles(cancellations)
        if should_start:
            self._dispatch_active()


def _is_instrument_score(value: object) -> bool:
    return type(value) in {
        # Use an exact type check: no caller-defined score object gets to add
        # renderer fields or a forged dispatchability flag.
        InstrumentTextScore,
        InstrumentPhonemeScore,
    }


__all__ = [
    "MAX_DEDUPLICATION_KEYS",
    "MAX_STATUS_EVENTS",
    "REQUEST_TIMEOUT_SECONDS",
    "QueueError",
    "QueueStatus",
    "QueueStatusEvent",
    "RenderHandle",
    "RenderStartActivation",
    "RenderStartFactory",
    "RenderStartGate",
    "RenderRequest",
    "SharedSpeechQueue",
    "SpeechWorker",
    "next_task_renderer",
]
