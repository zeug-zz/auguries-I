"""Pure safety checks for a raw Ableton snapshot and saved routing rows."""

from __future__ import annotations

from dataclasses import dataclass
import math
import re
from typing import Any, Mapping

from euterpe.score_osc import MAP_VERSION


@dataclass(frozen=True)
class SetCheck:
    checks: list[dict[str, object]]
    disabled_layers: set[str]
    performance_ok: bool


ROLE_LAYERS = {
    "drone": "drone",
    "choir": "choir",
    "slices_a": "slices",
    "slices_b": "slices",
    "voice": "voice",
    "mnemosyne_ring": "room_response",
    "lottery_in": "capture",
    "gate_mod": "rhythm",
    "resonator_midi": "voice",
    "program_bus": "performance",
    "output_tap": "room_response",
    "slices_audio": "sampler",
}

ROUTING_SCHEMA = "euterpe.track-routing/1"
MIC_INPUT_CHANNELS = frozenset({"1/2", "1", "2"})
TAP_INPUT_CHANNELS = frozenset({"15/16", "15", "16"})
BLACKHOLE_1_2_OUTPUT_CHANNELS = frozenset({"11/12", "11", "12"})
MAIN_OUTPUT_CHANNELS = frozenset({"1/2", "1", "2"})
SAMPLER_INPUT_CHANNELS = frozenset({"17/18", "17", "18"})
BLACKHOLE_5_6_OUTPUT_CHANNELS = frozenset({"15/16", "15", "16"})


def _tracks(snapshot: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    value = snapshot.get("tracks")
    return (
        [row for row in value if isinstance(row, Mapping)]
        if isinstance(value, list)
        else []
    )


def _track_name(track: Mapping[str, Any]) -> object:
    return track.get("name", track.get("track_name"))


def _track_index(track: Mapping[str, Any]) -> object:
    return track.get("index", track.get("track_index"))


def _route(routing: object, index: object) -> Mapping[str, Any] | None:
    if not isinstance(routing, Mapping) or routing.get("schema") != ROUTING_SCHEMA:
        return None
    tracks = routing.get("tracks")
    result = tracks.get(str(index)) if isinstance(tracks, Mapping) else None
    return result if isinstance(result, Mapping) else None


def routing_is_valid(snapshot: Mapping[str, Any], routing: object) -> bool:
    """Require a current, complete routing projection for the snapshot tracks."""
    if (
        not isinstance(routing, Mapping)
        or routing.get("schema") != ROUTING_SCHEMA
        or not isinstance(routing.get("tracks"), Mapping)
        or not isinstance(snapshot.get("tracks"), list)
        or any(not isinstance(track, Mapping) for track in snapshot["tracks"])
    ):
        return False

    routing_tracks = routing["tracks"]
    for key, route in routing_tracks.items():
        if (
            type(key) is not str
            or not key.isdigit()
            or str(int(key)) != key
            or not isinstance(route, Mapping)
            or not isinstance(route.get("input"), Mapping)
            or not isinstance(route.get("output"), Mapping)
            or type(route.get("monitoring")) is not str
        ):
            return False
        if type(route["input"].get("type")) is not str:
            return False
        if type(route["output"].get("type")) is not str:
            return False

    seen: set[int] = set()
    for track in snapshot["tracks"]:
        index = _track_index(track)
        name = _track_name(track)
        if type(index) is not int or index < 0 or type(name) is not str:
            return False
        if index in seen:
            return False
        seen.add(index)
        route = routing_tracks.get(str(index))
        if route is None or route.get("name") != name:
            return False
    return True


def _number(value: object) -> float | None:
    if type(value) not in (int, float):
        return None
    try:
        result = float(value)
    except (OverflowError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _norm_param(device: Mapping[str, Any], contains: str) -> float | None:
    params = device.get("parameters", [])
    if not isinstance(params, list):
        return None
    rows = [
        p
        for p in params
        if isinstance(p, Mapping)
        and contains.casefold() in str(p.get("name", "")).casefold()
    ]
    if len(rows) != 1:
        return None
    param = rows[0]
    low = _number(param.get("min"))
    high = _number(param.get("max"))
    value = _number(param.get("value"))
    if low is None or high is None or value is None or high <= low:
        return None
    if not low <= value <= high:
        return None
    return (value - low) / (high - low)


def _on(device: Mapping[str, Any]) -> bool:
    params = device.get("parameters", [])
    if not isinstance(params, list):
        return False
    rows = [
        p
        for p in params
        if isinstance(p, Mapping) and p.get("name") == "Device On"
    ]
    return len(rows) == 1 and _number(rows[0].get("value")) == 1.0


def _class_tokens(device: Mapping[str, Any]) -> set[str]:
    return {
        re.sub(r"[^a-z0-9]", "", str(device.get("class_name", "")).casefold())
    }


def _is_device(device: Mapping[str, Any], tokens: set[str]) -> bool:
    return bool(_class_tokens(device) & tokens)


def _is_channel(value: object, channels: frozenset[str]) -> bool:
    if type(value) is str:
        return value in channels
    if type(value) is int:
        return str(value) in channels
    return False


def _sends_are_zero(value: object) -> bool:
    if isinstance(value, Mapping):
        values = list(value.values())
    elif isinstance(value, list):
        values = []
        for item in value:
            if isinstance(item, Mapping):
                if "value" not in item:
                    return False
                values.append(item["value"])
            else:
                values.append(item)
    else:
        return False
    numbers = [_number(item) for item in values]
    return bool(numbers) and all(number == 0.0 for number in numbers)


def check_set(
    snapshot: Mapping[str, Any],
    routing: object,
    allowlist_roles: Mapping[str, str],
    recorded_map_version: object,
) -> SetCheck:
    """Return stable check results; unknown routing and parameter state fails closed."""
    checks: list[dict[str, object]] = []
    disabled: set[str] = set()
    performance_ok = True

    def add(
        ident: str,
        ok: bool,
        code: str,
        layer: str,
        *,
        performance: bool = False,
    ) -> None:
        nonlocal performance_ok
        checks.append(
            {"id": ident, "ok": bool(ok), "code": "" if ok else code, "layer": layer}
        )
        if not ok:
            if performance:
                performance_ok = False
            else:
                disabled.add(layer)

    rows = _tracks(snapshot)
    by_role: dict[str, Mapping[str, Any]] = {}
    for role, name in allowlist_roles.items():
        found = [track for track in rows if _track_name(track) == name]
        ok = len(found) == 1
        problem = "missing" if not found else "ambiguous"
        add(
            f"role:{role}",
            ok,
            f"role_{role}_{problem}",
            ROLE_LAYERS.get(role, role),
            performance=role == "program_bus",
        )
        if ok:
            by_role[role] = found[0]

    routing_valid = routing_is_valid(snapshot, routing)
    route_rows = routing.get("tracks", {}) if isinstance(routing, Mapping) else {}
    lottery = by_role.get("lottery_in")
    lottery_name = _track_name(lottery) if lottery else None
    lottery_route = (
        _route(routing, _track_index(lottery)) if lottery is not None else None
    )
    mic_ok = routing_valid and lottery_route is not None
    if mic_ok:
        output = lottery_route.get("output")
        output_type = output.get("type") if isinstance(output, Mapping) else None
        mic_ok = (
            lottery_route.get("monitoring") == "off"
            and output_type in {"Sends Only", "No Output"}
        )
        if mic_ok and output_type == "Sends Only":
            mic_ok = _sends_are_zero(lottery.get("sends"))

        other_tracks = [track for track in rows if track is not lottery]
        for track in other_tracks:
            route = _route(routing, _track_index(track))
            input_route = route.get("input") if route is not None else None
            if not isinstance(input_route, Mapping):
                mic_ok = False
                continue
            if (
                input_route.get("type") == lottery_name
                or input_route.get("channel") == lottery_name
                or (
                    input_route.get("type") == "Ext. In"
                    and _is_channel(input_route.get("channel"), MIC_INPUT_CHANNELS)
                )
            ):
                mic_ok = False
    add("mic_isolation", mic_ok, "mic_path_or_monitoring", "capture")

    slices_track = by_role.get("slices_audio")
    slices_route = (
        _route(routing, _track_index(slices_track))
        if slices_track is not None
        else None
    )
    sampler_ok = routing_valid and slices_track is not None and slices_route is not None
    if sampler_ok:
        input_route = slices_route.get("input")
        output_route = slices_route.get("output")
        sampler_ok = (
            isinstance(input_route, Mapping)
            and input_route.get("type") == "Ext. In"
            and _is_channel(input_route.get("channel"), SAMPLER_INPUT_CHANNELS)
            and slices_route.get("monitoring") == "in"
            and isinstance(output_route, Mapping)
            and output_route.get("type") in {"Bus · Memory", "Program Bus"}
        )
        for track in rows:
            route = _route(routing, _track_index(track))
            input_route = route.get("input") if route is not None else None
            output_route = route.get("output") if route is not None else None
            if track is not slices_track and isinstance(input_route, Mapping) and (
                input_route.get("type") == "Ext. In"
                and _is_channel(input_route.get("channel"), SAMPLER_INPUT_CHANNELS)
            ):
                sampler_ok = False
            if isinstance(output_route, Mapping) and (
                output_route.get("type") == "Ext. Out"
                and _is_channel(output_route.get("channel"), BLACKHOLE_5_6_OUTPUT_CHANNELS)
            ):
                sampler_ok = False
    add("sampler_routing", sampler_ok, "sampler_routing", "sampler")

    tap_ok = routing_valid and isinstance(route_rows, Mapping)
    if tap_ok:
        for raw in route_rows.values():
            if not isinstance(raw, Mapping):
                tap_ok = False
                continue
            input_route = raw.get("input")
            output_route = raw.get("output")
            if isinstance(input_route, Mapping) and (
                input_route.get("type") == "Ext. In"
                and _is_channel(input_route.get("channel"), TAP_INPUT_CHANNELS)
            ):
                tap_ok = False
            if isinstance(output_route, Mapping) and (
                output_route.get("type") == "Ext. Out"
                and _is_channel(
                    output_route.get("channel"), BLACKHOLE_1_2_OUTPUT_CHANNELS
                )
            ):
                tap_ok = False
    tap = by_role.get("output_tap")
    tap_route = _route(routing, _track_index(tap)) if tap is not None else None
    output = tap_route.get("output") if tap_route is not None else None
    tap_ok = (
        tap_ok
        and isinstance(output, Mapping)
        and output.get("type") == "Ext. Out"
        and output.get("channel") == "13/14"
    )
    add("tap_isolation", tap_ok, "tap_routing", "room_response")

    output_limiters_ok = routing_valid and isinstance(route_rows, Mapping)
    if output_limiters_ok:
        tap_name = _track_name(by_role.get("output_tap", {}))
        sampler_name = _track_name(by_role.get("slices_audio", {}))
        for track in rows:
            route = _route(routing, _track_index(track))
            output = route.get("output") if route is not None else None
            if not isinstance(output, Mapping) or output.get("type") != "Ext. Out":
                continue
            if (
                _track_name(track) in {tap_name, sampler_name}
                or _is_channel(output.get("channel"), BLACKHOLE_5_6_OUTPUT_CHANNELS)
            ):
                continue
            if _is_channel(output.get("channel"), MAIN_OUTPUT_CHANNELS):
                output_limiters_ok = False
                continue
            devices = track.get("devices", [])
            if not isinstance(devices, list) or not any(
                isinstance(device, Mapping)
                and device.get("class_name") == "Limiter"
                and _on(device)
                for device in devices
            ):
                output_limiters_ok = False
    add(
        "output_limiters",
        output_limiters_ok,
        "output_limiter_or_channel",
        "performance",
        performance=True,
    )

    bus = by_role.get("program_bus")
    devices = bus.get("devices", []) if bus else []
    limiter_ok = isinstance(devices, list) and any(
        isinstance(device, Mapping)
        and device.get("class_name") == "Limiter"
        and _on(device)
        for device in devices
    )
    add("limiter", limiter_ok, "limiter_missing_or_off", "performance", performance=True)

    voice = by_role.get("voice")
    devices = voice.get("devices", []) if voice else []
    vocoder_ok = isinstance(devices, list) and any(
        isinstance(device, Mapping)
        and _is_device(device, {"vocoder"})
        and _on(device)
        and (_norm_param(device, "wet") or 0.0) >= 0.6
        for device in devices
    )
    extra_ok = False
    if isinstance(devices, list):
        for device in devices:
            if not isinstance(device, Mapping) or not _on(device):
                continue
            if (
                _is_device(device, {"spectralresonator", "transmute"})
                or _is_device(device, {"spectraltime"})
                or (
                    _is_device(device, {"spectral"})
                    and isinstance(device.get("name"), str)
                    and " ".join(device["name"].split()).casefold()
                    == "spectral time"
                )
            ) and (_norm_param(device, "wet") or 0.0) >= 0.4:
                extra_ok = True
    add("voice_chain", vocoder_ok and extra_ok, "voice_chain_wet", "voice")

    iac_ok = routing_valid and isinstance(route_rows, Mapping)
    if iac_ok:
        for raw in route_rows.values():
            output_route = raw.get("output") if isinstance(raw, Mapping) else None
            if (
                not isinstance(output_route, Mapping)
                or "IAC" in str(output_route.get("type", "")).upper()
            ):
                iac_ok = False
    add("iac", iac_ok, "iac_output_enabled", "midi_stream")

    map_ok = (
        type(recorded_map_version) is int
        and recorded_map_version == MAP_VERSION
    )
    add("map_version", map_ok, "map_version_mismatch", "midi_stream")
    return SetCheck(checks, disabled, performance_ok)
