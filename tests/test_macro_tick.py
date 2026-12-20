import ast
import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import uuid
import wave
from unittest.mock import patch

import euterpe.macro_tick as macro_tick_module
from euterpe.chance_ledger import AuguryDecision, Lot, RUPTURES, cast_lot
from euterpe.macro_tick import (
    ALLOWLIST_SCHEMA,
    BRIEF_MAX_BYTES,
    FRAGMENT_INVENTORY_MAX,
    MODE_SCHEMA,
    MOVES_SCHEMA,
    SNAPSHOT_MAX_BYTES,
    MacroTickError,
    build_brief,
    load_allowlist,
    parse_allowlist_json,
    run_commit,
    run_lot,
    validate_moves,
)
from euterpe.meso_protocol import parse_macro_inbox
from euterpe.rotations import CEDRA
from euterpe.set_check import SetCheck
from euterpe.score_osc import MAP_VERSION


SOURCE_REPO_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SOURCE_REPO_ROOT
TMP_ROOT = REPO_ROOT / "tmp"
FRAGMENT_ROOT = TMP_ROOT / "dissolution" / "fragments"
CUTUP_ROOT = TMP_ROOT / "dissolution" / "cutups"
SET_IDENTITY = "EUT SET · dissolution-studio"
_USE_FIXTURE_ROUTING = object()


def allowlist_document():
    roles = {
        "drone": "Drone",
        "choir": "Choir",
        "slices_a": "Slices A",
        "slices_b": "Slices B",
        "slices_audio": "Dissolve · Slices",
        "voice": "Voice",
        "mnemosyne_ring": "Mnemosyne ring",
        "lottery_in": "Lottery In",
        "auguries_choir": "Auguries · Choir",
        "auguries_mnemosyne": "Auguries · Mnemosyne",
        "auguries_voice": "Auguries · Voice",
        "karen": "Euterpe · Karen",
        "auguries_cues": "Auguries · Cues",
        "grain": "Dissolve · Grain",
        "gate_mod": "Gate/modulation",
        "resonator_midi": "Resonator MIDI",
        "program_bus": "Program Bus",
        "output_tap": "Output tap",
        "auguries_choir": "Auguries · Choir",
        "return_reverb": "A-Reverb",
        "return_delay": "B-Delay",
        "choir_rhythm": "Choir Rhythm",
    }
    return {
        "schema": ALLOWLIST_SCHEMA,
        "set_identity": SET_IDENTITY,
        "roles": roles,
        "device_params": [
            {
                "role": "voice",
                "device": "Grain Delay",
                "param": "Feedback",
                "min": 0.0,
                "max": 0.7,
                "max_step": 0.05,
            },
            {
                "role": "voice",
                "device": "Grain Delay",
                "param": "Unobserved",
                "min": 0.0,
                "max": 1.0,
                "max_step": 0.1,
            },
            {
                "role": "return_reverb",
                "device": "Reverb",
                "param": "Decay Time",
                "min": 0.0,
                "max": 0.5,
                "max_step": 0.1,
            },
            {
                "role": "return_reverb",
                "device": "Reverb",
                "param": "Room Size",
                "min": 0.0,
                "max": 0.8,
                "max_step": 0.1,
            },
            {
                "role": "return_reverb",
                "device": "Reverb",
                "param": "Dry/Wet",
                "min": 0.0,
                "max": 0.8,
                "max_step": 0.15,
            },
            {
                "role": "return_delay",
                "device": "Delay",
                "param": "Feedback",
                "min": 0.0,
                "max": 0.5,
                "max_step": 0.1,
            },
            {
                "role": "return_delay",
                "device": "Delay",
                "param": "Dry/Wet",
                "min": 0.0,
                "max": 0.7,
                "max_step": 0.15,
            },
            {
                "role": "drone",
                "device": "Fat Heavy Drone Pad",
                "param": "Filter Freq",
                "min": 0.0,
                "max": 1.0,
                "max_step": 0.1,
            },
            {
                "role": "drone",
                "device": "Fat Heavy Drone Pad",
                "param": "Filter Morph",
                "min": 0.0,
                "max": 1.0,
                "max_step": 0.25,
            },
            {
                "role": "drone",
                "device": "Fat Heavy Drone Pad",
                "param": "Filt < LFO",
                "min": 0.0,
                "max": 20.0,
                "max_step": 5.0,
            },
            {
                "role": "drone",
                "device": "Fat Heavy Drone Pad",
                "param": "L 1 Rate",
                "min": 0.05,
                "max": 0.6,
                "max_step": 0.15,
            },
            {
                "role": "drone",
                "device": "Fat Heavy Drone Pad",
                "param": "Shaper Amt",
                "min": 0.0,
                "max": 60.0,
                "max_step": 15.0,
            },
            {
                "role": "drone",
                "device": "Fat Heavy Drone Pad",
                "param": "Pitch < LFO",
                "min": 0.0,
                "max": 0.25,
                "max_step": 0.08,
            },
            {
                "role": "drone",
                "device": "Fat Heavy Drone Pad",
                "param": "Sample Selector",
                "min": 0.0,
                "max": 127.0,
                "max_step": 127.0,
            },
            {
                "role": "drone",
                "device": "EQ Eight",
                "param": "4 Frequency A",
                "min": 0.53,
                "max": 0.78,
                "max_step": 0.08,
            },
            {
                "role": "drone",
                "device": "EQ Eight",
                "param": "4 Gain A",
                "min": -15.0,
                "max": 0.0,
                "max_step": 5.0,
            },
            {
                "role": "choir",
                "device": "Sampler",
                "param": "Filter Freq",
                "min": 0.2,
                "max": 1.0,
                "max_step": 0.1,
            },
            {
                "role": "choir_rhythm",
                "device": "Sampler",
                "param": "Sample Selector",
                "min": 0.0,
                "max": 127.0,
                "max_step": 127.0,
            },
            {
                "role": "choir_rhythm",
                "device": "Sampler",
                "param": "Filter Freq",
                "min": 0.2,
                "max": 1.0,
                "max_step": 0.1,
            },
            {
                "role": "choir_rhythm",
                "device": "Sampler",
                "param": "Ve Attack",
                "min": 0.0,
                "max": 0.8,
                "max_step": 0.15,
            },
            {
                "role": "choir_rhythm",
                "device": "Sampler",
                "param": "Ve Release",
                "min": 0.0,
                "max": 0.9,
                "max_step": 0.15,
            },
            {
                "role": "grain",
                "device": "Simpler",
                "param": "Filter Freq",
                "min": 0.2,
                "max": 1.0,
                "max_step": 0.1,
            },
            {
                "role": "grain",
                "device": "Simpler",
                "param": "S Start",
                "min": 0.0,
                "max": 0.9,
                "max_step": 0.3,
            },
            {
                "role": "grain",
                "device": "Simpler",
                "param": "S Length",
                "min": 0.1,
                "max": 1.0,
                "max_step": 0.3,
            },
            {
                "role": "grain",
                "device": "Simpler",
                "param": "Transpose",
                "min": -12.0,
                "max": 12.0,
                "max_step": 7.0,
            },
        ],
        "sends": [
            {
                "role": "voice",
                "send": "A",
                "min": 0.0,
                "max": 0.6,
                "max_step": 0.05,
            },
            {
                "role": "voice",
                "send": "B",
                "min": 0.0,
                "max": 0.6,
                "max_step": 0.05,
            },
            {
                "role": "choir",
                "send": "A",
                "min": 0.0,
                "max": 0.8,
                "max_step": 0.15,
            },
            {
                "role": "choir_rhythm",
                "send": "A",
                "min": 0.0,
                "max": 0.8,
                "max_step": 0.15,
            },
            {
                "role": "choir_rhythm",
                "send": "B",
                "min": 0.0,
                "max": 0.8,
                "max_step": 0.15,
            },
        ],
        "faders": [
            {"role": "drone", "ceiling": 0.8, "max_up_step": 0.1},
            {"role": "choir", "ceiling": 0.8, "max_up_step": 0.1},
            {"role": "choir_rhythm", "ceiling": 0.8, "max_up_step": 0.1},
            {"role": "voice", "ceiling": 0.65, "max_up_step": 0.05},
        ],
        "clip_roles": [
            "drone", "voice", "mnemosyne_ring", "grain", "choir_rhythm"
        ],
        "rhythm_roles": [
            "choir_rhythm", "slices_a", "gate_mod", "resonator_midi", "grain"
        ],
        "gestures": {
            "roles": ["drone", "choir"],
            "scene_name": "EUT gestures",
            "min_beats": 8,
            "max_beats": 128,
        },
        "ring": {"role": "mnemosyne_ring", "slots": [0, 1, 2, 3, 4, 5]},
        "tempo_range": [60.0, 180.0],
        "fragment_dir": "tmp/dissolution/fragments",
        "nudge_max": 0.1,
    }


def track(name, index, *, devices=None, clips=None):
    return {
        "name": name,
        "track_index": index,
        "volume": 0.5,
        "sends": {"A": 0.2, "B": 0.2, "C": 0.2, "D": 0.2},
        "devices": devices or [],
        "clip_slots": clips if clips is not None else [None] * 8,
    }


def snapshot(*, omit_voice=False, large=False):
    tracks = [
        track("Drone", 0, clips=[{"has_clip": True}] * 8),
        track("Choir", 1, clips=[{"has_clip": True}] * 8),
        track("Slices A", 2, devices=[{"name": "Simpler", "device_index": 0}]),
        track("Slices B", 3, devices=[{"name": "Simpler", "device_index": 1}]),
        track(
            "Voice",
            4,
            devices=[
                {
                    "name": "Vocoder",
                    "class_name": "Vocoder",
                    "device_index": 0,
                    "parameters": [
                        {"name": "Device On", "value": 1.0, "min": 0.0, "max": 1.0},
                        {"name": "Dry/Wet", "value": 0.75, "min": 0.0, "max": 1.0},
                    ],
                },
                {
                    "name": "Spectral Resonator",
                    "class_name": "Transmute",
                    "device_index": 1,
                    "parameters": [
                        {"name": "Device On", "value": 1.0, "min": 0.0, "max": 1.0},
                        {"name": "Dry Wet", "value": 0.5, "min": 0.0, "max": 1.0},
                    ],
                },
                {
                    "name": "Grain Delay",
                    "class_name": "GrainDelay",
                    "device_index": 2,
                    "parameters": {"Feedback": 0.4},
                }
            ],
            clips=[{"has_clip": True}] * 8,
        ),
        track(
            "Mnemosyne ring",
            5,
            clips=[{"has_clip": True}] + [None] * 7,
        ),
        track("Lottery In", 6),
        track("Gate/modulation", 7, clips=[{"has_clip": True}] * 8),
        track("Resonator MIDI", 8, clips=[{"has_clip": True}] * 8),
        track(
            "Program Bus",
            9,
            devices=[
                {
                    "name": "Limiter",
                    "class_name": "Limiter",
                    "device_index": 0,
                    "parameters": [
                        {"name": "Device On", "value": 1.0, "min": 0.0, "max": 1.0}
                    ],
                }
            ],
        ),
        track("Output tap", 10),
        track("Dissolve · Slices", 11),
        track("Auguries · Choir", 12, clips=[{"has_clip": True}] * 8),
        track("Auguries · Mnemosyne", 13, clips=[{"has_clip": True}] * 8),
        track("Auguries · Voice", 14, clips=[{"has_clip": True}] * 8),
        track("Euterpe · Karen", 15, clips=[{"has_clip": True}] * 8),
        track("Auguries · Cues", 16, clips=[{"has_clip": True}] * 8),
        track("Dissolve · Grain", 17),
        track(
            "Choir Rhythm",
            18,
            devices=[
                {
                    "name": "Sampler",
                    "class_name": "MultiSampler",
                    "device_index": 0,
                    "parameters": [
                        {"index": 3, "name": "Sample Selector", "value": 0, "min": 0, "max": 127},
                        {"index": 21, "name": "Ve Attack", "value": 0.3, "min": 0, "max": 1},
                        {"index": 28, "name": "Ve Release", "value": 0.5, "min": 0, "max": 1},
                        {"index": 42, "name": "Filter Freq", "value": 0.5, "min": 0, "max": 1},
                    ],
                }
            ],
            clips=[{"has_clip": True}] * 8,
        ),
    ]
    lottery = next(item for item in tracks if item["name"] == "Lottery In")
    lottery["sends"] = {"A": 0.0, "B": 0.0, "C": 0.0, "D": 0.0}
    if omit_voice:
        tracks = [item for item in tracks if item["name"] != "Voice"]
    result = {
        "tempo_bpm": 100.0,
        "tracks": tracks,
        "return_tracks": [
            {
                "index": 0,
                "name": "A-Reverb",
                "devices": [
                    {
                        "name": "Reverb",
                        "device_index": 0,
                        "parameters": [
                            {"name": "Decay Time", "value": 0.4428164064884186},
                            {"name": "Room Size", "value": 0.7915151119232178},
                            {"name": "Dry/Wet", "value": 0.5317460298538208},
                            {"name": "Freeze On", "value": 0.0},
                        ],
                    }
                ],
            },
            {
                "index": 1,
                "name": "B-Delay",
                "devices": [
                    {
                        "name": "Delay",
                        "device_index": 0,
                        "parameters": [
                            {"name": "Feedback", "value": 0.15079365670681},
                            {"name": "Dry/Wet", "value": 0.5476190447807312},
                            {"name": "Freeze", "value": 0.0},
                        ],
                    }
                ],
            },
        ],
        "scenes": [{"index": 0, "name": SET_IDENTITY}],
    }
    if large:
        result["unrelated_snapshot_payload"] = "x" * 200_000
    return result


def gesture_snapshot():
    """A gesture-ready fixture independent of the current saved Live snapshot."""
    result = snapshot()
    result["scenes"].append({"index": 7, "name": "EUT gestures"})
    for role, device_name, value in (
        ("drone", "Fat Heavy Drone Pad", 0.25),
        ("choir", "Sampler", 0.6),
    ):
        name = allowlist_document()["roles"][role]
        row = next(item for item in result["tracks"] if item["name"] == name)
        row["is_midi_track"] = True
        row["clip_slots"] = [
            {"index": index, "has_clip": False, "clip": None}
            for index in range(8)
        ]
        parameters = (
            [
                {
                    "index": 42,
                    "name": "Filter Freq",
                    "value": 0.25,
                    "min": 0.0,
                    "max": 1.0,
                },
                {
                    "index": 43,
                    "name": "Filter Morph",
                    "value": 0.25,
                    "min": 0.0,
                    "max": 1.0,
                },
                {
                    "index": 44,
                    "name": "Filt < LFO",
                    "value": 5.0,
                    "min": 0.0,
                    "max": 20.0,
                },
                {
                    "index": 45,
                    "name": "L 1 Rate",
                    "value": 0.2,
                    "min": 0.05,
                    "max": 0.6,
                },
                {
                    "index": 46,
                    "name": "Shaper Amt",
                    "value": 15.0,
                    "min": 0.0,
                    "max": 60.0,
                },
                {
                    "index": 47,
                    "name": "Pitch < LFO",
                    "value": 0.08,
                    "min": 0.0,
                    "max": 0.25,
                },
                {
                    "index": 48,
                    "name": "Sample Selector",
                    "value": 0.0,
                    "min": 0.0,
                    "max": 127.0,
                },
            ]
            if role == "drone"
            else [
                {
                    "index": 42,
                    "name": "Filter Freq",
                    "value": value,
                    "min": 0.0,
                    "max": 1.0,
                }
            ]
        )
        row["devices"] = [
            {
                "name": device_name,
                "class_name": (
                    "Instrument" if role == "drone" else "MultiSampler"
                ),
                "device_index": 0,
                "parameters": parameters,
            }
        ]
        if role == "drone":
            row["devices"].append(
                {
                    "name": "EQ Eight",
                    "class_name": "EQEight",
                    "device_index": 1,
                    "parameters": [
                        {
                            "index": 0,
                            "name": "4 Frequency A",
                            "value": 0.598,
                            "min": 0.0,
                            "max": 1.0,
                        },
                        {
                            "index": 1,
                            "name": "4 Gain A",
                            "value": -10.0,
                            "min": -15.0,
                            "max": 15.0,
                        },
                    ],
                }
            )
    return result


def routing_document(snapshot_value):
    tracks = {}
    for track_row in snapshot_value["tracks"]:
        index = track_row.get("index", track_row.get("track_index"))
        name = track_row.get("name", track_row.get("track_name"))
        route = {
            "name": name,
            "input": {"type": "No Input", "channel": "No Input"},
            "output": {"type": "Main", "channel": "Track In"},
            "monitoring": "off",
        }
        if name == "Lottery In":
            route["input"] = {"type": "Ext. In", "channel": "1/2"}
            route["output"] = {"type": "Sends Only", "channel": "Sends"}
        elif name == "Dissolve · Slices":
            route["input"] = {"type": "Ext. In", "channel": "17/18"}
            route["output"] = {"type": "Bus · Memory", "channel": "Track In"}
            route["monitoring"] = "in"
        elif name == "Output tap":
            route["output"] = {"type": "Ext. Out", "channel": "13/14"}
        tracks[str(index)] = route
    return {"schema": "euterpe.track-routing/1", "tracks": tracks}


def raw_mcp_snapshot(*, include_identity=True):
    """In-test projection of the real Ableton MCP snapshot JSON shape."""
    roles = allowlist_document()["roles"]
    tracks = []
    for index, (role, name) in enumerate(roles.items()):
        if role in {"return_reverb", "return_delay"}:
            continue
        devices = []
        if role == "voice":
            devices = [
                {
                    "index": 0,
                    "name": "Vocoder",
                    "class_name": "Vocoder",
                    "parameters": [
                        {
                            "index": 0,
                            "name": "Device On",
                            "value": 1.0,
                            "min": 0.0,
                            "max": 1.0,
                        },
                        {
                            "index": 1,
                            "name": "Dry/Wet",
                            "value": 0.75,
                            "min": 0.0,
                            "max": 1.0,
                        },
                    ],
                },
                {
                    "index": 1,
                    "name": "Spectral Resonator",
                    "class_name": "Transmute",
                    "parameters": [
                        {
                            "index": 0,
                            "name": "Device On",
                            "value": 1.0,
                            "min": 0.0,
                            "max": 1.0,
                        },
                        {
                            "index": 1,
                            "name": "Dry Wet",
                            "value": 0.5,
                            "min": 0.0,
                            "max": 1.0,
                        },
                    ],
                },
                {
                    "index": 2,
                    "name": "Grain Delay",
                    "class_name": "GrainDelay",
                    "parameters": [
                        {
                            "index": 0,
                            "name": "Feedback",
                            "value": 0.4,
                            "min": 0.0,
                            "max": 0.7,
                            "display": "40%",
                        }
                    ],
                }
            ]
        elif role == "slices_a":
            devices = [
                {
                    "index": 0,
                    "name": "Simpler",
                    "class_name": "Simpler",
                    "parameters": [],
                }
            ]
        elif role == "program_bus":
            devices = [
                {
                    "index": 0,
                    "name": "Limiter",
                    "class_name": "Limiter",
                    "parameters": [
                        {
                            "index": 0,
                            "name": "Device On",
                            "value": 1.0,
                            "min": 0.0,
                            "max": 1.0,
                        }
                    ],
                }
            ]
        elif role == "slices_b":
            devices = [
                {
                    "index": 1,
                    "name": "Simpler",
                    "class_name": "Simpler",
                    "parameters": [],
                }
            ]
        elif role == "choir_rhythm":
            devices = [
                {
                    "index": 0,
                    "name": "Sampler",
                    "class_name": "MultiSampler",
                    "parameters": [
                        {"index": 3, "name": "Sample Selector", "value": 0.0, "min": 0.0, "max": 127.0},
                        {"index": 21, "name": "Ve Attack", "value": 0.3, "min": 0.0, "max": 1.0},
                        {"index": 28, "name": "Ve Release", "value": 0.5, "min": 0.0, "max": 1.0},
                        {"index": 42, "name": "Filter Freq", "value": 0.5, "min": 0.0, "max": 1.0},
                    ],
                }
            ]
        tracks.append(
            {
                "index": index,
                "name": name,
                "is_audio_track": role in {
                    "voice", "mnemosyne_ring", "lottery_in", "slices_audio"
                },
                "is_midi_track": role not in {
                    "voice", "mnemosyne_ring", "lottery_in", "slices_audio"
                },
                "mute": False,
                "arm": False,
                "volume": 0.5,
                "sends": [
                    {"index": 0, "value": 0.2, "name": "A-Reverb"},
                    {"index": 1, "value": 0.3, "name": "B-Delay"},
                ],
                "clip_slots": [
                    {
                        "index": slot,
                        "has_clip": role == "mnemosyne_ring" and slot == 0,
                        "clip": {"name": "occupied"} if role == "mnemosyne_ring" and slot == 0 else None,
                    }
                    for slot in range(8)
                ],
                "devices": devices,
            }
        )
        if role == "lottery_in":
            tracks[-1]["sends"] = [
                {"index": 0, "value": 0.0, "name": "A-Reverb"},
                {"index": 1, "value": 0.0, "name": "B-Delay"},
                {"index": 2, "value": 0.0, "name": "C"},
                {"index": 3, "value": 0.0, "name": "D"},
            ]
    scenes = (
        [{"index": 0, "name": SET_IDENTITY, "tempo": None, "is_triggered": False}]
        if include_identity
        else [{"index": 0, "name": "AON 1 · Kleros", "tempo": None, "is_triggered": False}]
    )
    return {
        "schema": "ableton_studio_mcp.snapshot/1",
        "session": {
            "tempo": 100.0,
            "signature_numerator": 4,
            "signature_denominator": 4,
            "track_count": len(tracks),
            "return_track_count": 2,
            "master_track": {"name": "Main", "volume": 0.85, "panning": 0.0},
            "is_playing": False,
        },
        "tracks": tracks,
        "return_tracks": [
            {
                "index": 0,
                "name": "A-Reverb",
                "volume": 0.5,
                "devices": [
                    {
                        "index": 0,
                        "name": "Reverb",
                        "parameters": [
                            {"name": "Decay Time", "value": 0.4428164064884186, "min": 0.0, "max": 1.0, "display": "2.50 s"},
                            {"name": "Room Size", "value": 0.7915151119232178, "min": 0.0, "max": 1.0, "display": "100.00 "},
                            {"name": "Dry/Wet", "value": 0.5317460298538208, "min": 0.0, "max": 1.0, "display": "53 %"},
                            {"name": "Freeze On", "value": 0.0, "min": 0.0, "max": 1.0, "display": "Off"},
                        ],
                    }
                ],
            },
            {
                "index": 1,
                "name": "B-Delay",
                "volume": 0.5,
                "devices": [
                    {
                        "index": 0,
                        "name": "Delay",
                        "parameters": [
                            {"name": "Feedback", "value": 0.15079365670681, "min": 0.0, "max": 1.0, "display": "14 %"},
                            {"name": "Dry/Wet", "value": 0.5476190447807312, "min": 0.0, "max": 1.0, "display": "55 %"},
                            {"name": "Freeze", "value": 0.0, "min": 0.0, "max": 1.0, "display": "Off"},
                        ],
                    }
                ],
            },
        ],
        "master_track": {"volume": 0.85, "panning": 0.0, "devices": []},
        "scenes": scenes,
    }


def state(**updates):
    result = {
        "schema": "euterpe.dissolution-state/1",
        "seed": "fixture-seed",
        "index": 0.5,
        "region": "mnemosyne",
        "density_bias": 0.1,
        "flags": {
            "frozen": False,
            "silenced": False,
            "ending": False,
            "macro_stale": False,
            "capture_active": False,
        },
        "status": ["ready"],
        "rotations": {
            "choir": {"theta": CEDRA, "level": 1, "phase": 0.2},
            "slices": {"theta": 0.618, "level": 2, "phase": 0.4},
        },
        "runaway": {"factor": 1.0, "alert": False, "reason": ""},
    }
    result.update(updates)
    return result


def summary():
    return {
        "schema": "euterpe.feature-summary/4",
        "fresh": True,
        "observed_at_unix": 999.0,
        "expires_at_unix": 10_000.0,
        "accepted": {
            "tempo": {"value": 110.0, "confidence": 0.9},
            "pitch_class": {"value": 4, "confidence": 0.9},
            "loudness": {"value": -20.0, "confidence": 0.8},
            "brightness": {"value": 9000.0, "confidence": 0.8},
            "density": {"value": 4.0, "confidence": 0.7},
        },
        "tempo_source": {"verified_bpm": 110.0},
        "output": {
            "fresh": True,
            "loudness_db": -24.0,
            "brightness_hz": 7200.0,
            "observed_at_unix": 998.0,
        },
        "room": {
            "fresh": True,
            "loudness_ratio_db": -4.0,
            "damping": 0.625,
            "confidence": 0.8,
        },
    }


def moves_document(moves, *, tick=7):
    return {"schema": MOVES_SCHEMA, "tick": tick, "moves": moves}


class MacroTickTests(unittest.TestCase):
    def setUp(self):
        self.repo_root = (
            Path.cwd() / "tmp" / f"m-{uuid.uuid4().hex}"
        )
        self.repo_root.mkdir(parents=True)
        isolated_tmp_root = self.repo_root / "tmp"
        isolated_tmp_root.mkdir()
        (self.repo_root / "docs").mkdir()
        shutil.copyfile(
            SOURCE_REPO_ROOT / "docs/dissolution-allowlist.example.json",
            self.repo_root / "docs/dissolution-allowlist.example.json",
        )
        self.addCleanup(shutil.rmtree, self.repo_root, ignore_errors=True)

        module_globals = {
            "REPO_ROOT": self.repo_root,
            "TMP_ROOT": isolated_tmp_root,
            "FRAGMENT_ROOT": isolated_tmp_root / "dissolution" / "fragments",
            "CUTUP_ROOT": isolated_tmp_root / "dissolution" / "cutups",
        }
        globals_patcher = patch.dict(globals(), module_globals)
        globals_patcher.start()
        self.addCleanup(globals_patcher.stop)
        module_patcher = patch.multiple(
            macro_tick_module,
            REPO_ROOT=self.repo_root,
            TMP_ROOT=isolated_tmp_root,
        )
        module_patcher.start()
        self.addCleanup(module_patcher.stop)

        self.tmp = tempfile.TemporaryDirectory(prefix="t-", dir=TMP_ROOT)
        self.root = Path(self.tmp.name)
        self.allowlist_path = self.root / "allowlist.json"
        self.snapshot_path = self.root / "snapshot.json"
        self.routing_path = self.root / "routing.json"
        self.state_path = self.root / "state.json"
        self.summary_path = self.root / "summary.json"
        self.operator_path = self.root / "operator.json"
        self.config_path = self.root / "config.json"
        self.mode_path = self.root / "mode.json"
        self.ledger_path = self.root / "ledger.jsonl"
        self.moves_path = self.root / "moves.json"
        self.results_path = self.root / "results.json"
        self.macro_path = self.root / "macro.json"
        self.text_queue_path = self.root / "text-queue.json"

        self.allowlist_data = allowlist_document()
        self.allowlist_path.write_text(json.dumps(self.allowlist_data), encoding="utf-8")
        self.snapshot_data = snapshot()
        self.snapshot_path.write_text(json.dumps(self.snapshot_data), encoding="utf-8")
        self.routing_data = routing_document(self.snapshot_data)
        self.routing_path.write_text(json.dumps(self.routing_data), encoding="utf-8")
        self.state_data = state()
        self.state_path.write_text(json.dumps(self.state_data), encoding="utf-8")
        self.summary_data = summary()
        self.summary_path.write_text(json.dumps(self.summary_data), encoding="utf-8")
        self.operator_path.write_text(
            json.dumps(
                {
                    "schema": "euterpe.operator/1",
                    "tempo_source": "manual",
                    "manual_bpm": 110.0,
                }
            ),
            encoding="utf-8",
        )
        self.config_path.write_text(
            json.dumps({"schema": "euterpe.dissolution-config/1", "seed": "fixture-seed"}),
            encoding="utf-8",
        )
        self.mode_path.write_text(json.dumps(self.performance_mode()), encoding="utf-8")
        map_version_patch = patch(
            "euterpe.macro_tick._recorded_map_version",
            return_value=MAP_VERSION,
        )
        map_version_patch.start()
        self.addCleanup(map_version_patch.stop)

    def tearDown(self):
        self.tmp.cleanup()

    def performance_mode(self):
        actions = ["play_rehearsed_clip", "set_musical_parameter"]
        return {
            "schema": MODE_SCHEMA,
            "mode": "performance",
            "set_name": SET_IDENTITY,
            "scratch_authorized": False,
            "isolated": False,
            "verified": True,
            "owner_armed": True,
            "armed_set_name": SET_IDENTITY,
            "current_state": "active",
            "allowlisted_actions": actions,
            "rehearsed_actions": actions,
            "kill_latched": False,
        }

    def write_moves(self, document):
        self.moves_path.write_text(json.dumps(document), encoding="utf-8")

    def gesture_move(
        self,
        *,
        role="drone",
        target=None,
        to=0.7,
        beats=32,
        shape="ramp",
    ):
        return {
            "kind": "gesture",
            "mode": "considered",
            "reason": "sweep the layer",
            "role": role,
            "target": (
                {"device": "Fat Heavy Drone Pad", "param": "Filter Freq"}
                if target is None
                else target
            ),
            "to": to,
            "beats": beats,
            "shape": shape,
        }

    def validate(
        self,
        document,
        *,
        snap=None,
        mode_path=None,
        ledger_path=None,
        allowlist_data=None,
        routing=_USE_FIXTURE_ROUTING,
    ):
        return validate_moves(
            moves_document=document,
            snapshot=snapshot() if snap is None else snap,
            state=self.state_data,
            summary=self.summary_data,
            allowlist=parse_allowlist_json(
                json.dumps(
                    self.allowlist_data
                    if allowlist_data is None
                    else allowlist_data
                )
            ),
            mode_path=self.mode_path if mode_path is None else mode_path,
            operator_config_path=self.operator_path,
            ledger_path=self.ledger_path if ledger_path is None else ledger_path,
            now_unix=1000.0,
            routing=self.routing_data if routing is _USE_FIXTURE_ROUTING else routing,
        )

    def create_fragment(self):
        FRAGMENT_ROOT.mkdir(parents=True, exist_ok=True)
        directory = tempfile.TemporaryDirectory(
            prefix="macro-tick-fragment-", dir=FRAGMENT_ROOT
        )
        path = Path(directory.name) / "room.wav"
        path.write_bytes(b"fixture-audio")
        return directory, path

    def create_checked_fragment(self, *, sequence=1, created_at=100.0):
        FRAGMENT_ROOT.mkdir(parents=True, exist_ok=True)
        path = FRAGMENT_ROOT / f"frag-1234567890-{sequence}.wav"
        with wave.open(str(path), "wb") as audio:
            audio.setnchannels(2)
            audio.setsampwidth(2)
            audio.setframerate(8_000)
            audio.writeframes(b"\0" * (8_000 * 2 * 2))
        self.addCleanup(path.unlink, missing_ok=True)
        return {
            "id": path.stem,
            "path": path.relative_to(self.repo_root).as_posix(),
            "created_at": created_at,
            "seconds": 1.0,
            "bytes": path.stat().st_size,
            "generation": 0,
            "lineage": [],
            "playing": False,
        }

    def build_augury_brief(
        self,
        rupture,
        *,
        tick=7,
        state_value=None,
        snapshot_value=None,
        lot_value=0.01,
        now_unix=1000.0,
    ):
        decision = AuguryDecision(
            "augury",
            rupture,
            Lot(lot_value, False, "fixture-frame", tick),
        )
        raw_snapshot = snapshot() if snapshot_value is None else snapshot_value
        with patch("euterpe.macro_tick.cast_augury", return_value=decision):
            return build_brief(
                snapshot=raw_snapshot,
                state=(
                    state(
                        age_seconds=0.0,
                        drone_pitch_class=2,
                        drone_allowed_pitch_classes=[2, 5, 9],
                    )
                    if state_value is None
                    else state_value
                ),
                summary=summary(),
                allowlist=parse_allowlist_json(json.dumps(self.allowlist_data)),
                operator_config=None,
                tick=tick,
                config_path=self.config_path,
                ledger_path=self.ledger_path,
                now_unix=now_unix,
                routing=self.routing_data,
            )

    def test_fragment_resolver_accepts_brief_paths_and_rejects_unsafe_paths(self):
        FRAGMENT_ROOT.mkdir(parents=True, exist_ok=True)
        fragment = FRAGMENT_ROOT / f"{uuid.uuid4().hex}.wav"
        fragment.write_bytes(b"fixture-audio")
        self.addCleanup(fragment.unlink, missing_ok=True)
        allowlist = parse_allowlist_json(json.dumps(self.allowlist_data))
        relative = fragment.relative_to(REPO_ROOT).as_posix()

        self.assertEqual(macro_tick_module._fragment_file(allowlist, fragment.name)[0], fragment.resolve())
        self.assertEqual(macro_tick_module._fragment_file(allowlist, relative)[0], fragment.resolve())
        self.assertEqual(
            macro_tick_module._fragment_file(allowlist, str(fragment.resolve()))[0],
            fragment.resolve(),
        )
        for invalid in ("../escape.wav", "tmp/other-fragments/escape.wav"):
            with self.subTest(invalid=invalid), self.assertRaises(MacroTickError):
                macro_tick_module._fragment_file(allowlist, invalid)

        symlink = fragment.parent / "linked.wav"
        symlink.symlink_to(fragment)
        self.addCleanup(symlink.unlink, missing_ok=True)
        with self.assertRaises(MacroTickError):
            macro_tick_module._fragment_file(
                allowlist, symlink.relative_to(REPO_ROOT).as_posix()
            )

    def test_brief_fragment_path_round_trips_through_validation(self):
        FRAGMENT_ROOT.mkdir(parents=True, exist_ok=True)
        fragment = FRAGMENT_ROOT / f"{uuid.uuid4().hex}.wav"
        fragment.write_bytes(b"fixture-audio")
        self.addCleanup(fragment.unlink, missing_ok=True)
        allowlist = parse_allowlist_json(json.dumps(self.allowlist_data))
        brief = build_brief(
            snapshot=snapshot(),
            state=self.state_data,
            summary=self.summary_data,
            allowlist=allowlist,
            operator_config=None,
            tick=1,
            now_unix=1000.0,
            routing=self.routing_data,
        )
        ready = brief["fragments_ready"]
        fragment_entry = next(
            item for item in ready if item["file"] == fragment.name
        )
        self.assertEqual(
            macro_tick_module._fragment_file(
                allowlist, f"{allowlist.fragment_dir}/{fragment_entry['file']}"
            )[0],
            fragment.resolve(),
        )

    def create_cutup(self, *, frames=16_000, rate=8_000, payload=None):
        CUTUP_ROOT.mkdir(parents=True, exist_ok=True)
        path = CUTUP_ROOT / f"{uuid.uuid4().hex}.wav"
        with wave.open(str(path), "wb") as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(rate)
            audio.writeframes(
                b"\0" * (frames * 2) if payload is None else payload
            )
        self.addCleanup(path.unlink, missing_ok=True)
        return path

    def test_valid_moves_map_to_exact_mcp_call_specs(self):
        temporary_fragment, fragment = self.create_fragment()
        self.addCleanup(temporary_fragment.cleanup)
        document = moves_document(
            [
                {
                    "kind": "device_param",
                    "mode": "considered",
                    "reason": "lower feedback",
                    "role": "voice",
                    "device": "Grain Delay",
                    "param": "Feedback",
                    "value": 0.45,
                },
                {
                    "kind": "send",
                    "mode": "cast",
                    "lot_tick": 7,
                    "reason": "modest room return",
                    "role": "voice",
                    "send": "A",
                    "value": 0.25,
                },
                {
                    "kind": "fader",
                    "mode": "considered",
                    "reason": "small source lift",
                    "role": "voice",
                    "value": 0.54,
                },
                {
                    "kind": "clip_fire",
                    "mode": "considered",
                    "reason": "enter the drone clip",
                    "role": "drone",
                    "clip_index": 2,
                },
                {
                    "kind": "clip_stop",
                    "mode": "considered",
                    "reason": "stop the voice phrase",
                    "role": "voice",
                    "clip_index": 1,
                },
                {
                    "kind": "rhythm",
                    "mode": "cast",
                    "reason": "Cedra slice pulse",
                    "role": "slices_a",
                    "clip_index": 3,
                    "rotation": "cedra",
                    "density": 0.4,
                    "phase": 0.25,
                    "length_steps": 13,
                    "steps_per_bar": 16,
                },
                {
                    "kind": "humanize",
                    "mode": "considered",
                    "reason": "gentle structural drift",
                    "role": "choir_rhythm",
                    "clip_index": 0,
                    "phase": 0.5,
                    "drift_bars": 12,
                },
                {
                    "kind": "fragment_ring",
                    "mode": "considered",
                    "reason": "replace the oldest ring slot",
                    "slot": 0,
                    "file": fragment.relative_to(FRAGMENT_ROOT).as_posix(),
                    "warp_mode": "Texture",
                    "pitch_coarse": -12,
                    "gain": 0.7,
                },
                {
                    "kind": "tempo_follow",
                    "mode": "considered",
                    "reason": "follow the operator tempo",
                },
            ]
        )
        result = self.validate(document)

        self.assertEqual(result["rejected"], [])
        ledger_records = [
            json.loads(line) for line in self.ledger_path.read_text(encoding="utf-8").splitlines()
        ]
        self.assertEqual(len(ledger_records), len(document["moves"]))
        self.assertEqual(ledger_records[0]["kind"], "considered")
        self.assertEqual(ledger_records[0]["proposal"], document["moves"][0])
        self.assertIsNotNone(ledger_records[0]["analysis_frame"])
        self.assertEqual(ledger_records[1]["kind"], "lot")
        calls = [item["calls"] for item in result["accepted"]]
        expected_fragment_path = str(fragment.resolve())
        self.assertEqual(
            calls,
            [
                [
                    {
                        "tool": "set_device_parameters",
                        "args": {
                            "track_index": 4,
                            "device_index": 2,
                            "values": {"Feedback": 0.45},
                        },
                    }
                ],
                [
                    {
                        "tool": "set_track_send",
                        "args": {"track_index": 4, "send_index": 0, "value": 0.25},
                    }
                ],
                [
                    {
                        "tool": "set_track_volume",
                        "args": {"track_index": 4, "volume": 0.54},
                    }
                ],
                [{"tool": "fire_clip", "args": {"track_index": 0, "clip_index": 2}}],
                [{"tool": "stop_clip", "args": {"track_index": 4, "clip_index": 1}}],
                [
                    {
                        "tool": "quasiperiodic_rhythm",
                        "args": {
                            "track_index": 2,
                            "clip_index": 3,
                            "role": "60",
                            "steps_per_bar": 16,
                            "density": 0.4,
                            "rotation": "cedra",
                            "phase": 0.25,
                            "velocity_low": 50,
                            "velocity_high": 95,
                            "replace": True,
                            "length_steps": 13,
                        },
                    },
                    {"tool": "fire_clip", "args": {"track_index": 2, "clip_index": 3}},
                ],
                [
                    {
                        "tool": "transform_clip",
                        "args": {
                            "track_index": 18,
                            "clip_index": 0,
                            "operations": [
                                {
                                    "op": "humanize_structured",
                                    "timing": 0.01,
                                    "velocity": 8,
                                    "duration": 0.1,
                                    "drift": 0.3,
                                    "drift_bars": 12,
                                    "phase": 0.5,
                                }
                            ],
                        },
                    }
                ],
                [
                    {"tool": "delete_clip", "args": {"track_index": 5, "clip_index": 0}},
                    {
                        "tool": "create_audio_clip",
                        "args": {
                            "track_index": 5,
                            "clip_index": 0,
                            "path": expected_fragment_path,
                        },
                    },
                    {
                        "tool": "set_clip_warp",
                        "args": {
                            "track_index": 5,
                            "clip_index": 0,
                            "warping": True,
                            "warp_mode": "texture",
                            "pitch_coarse": -12,
                            "gain": 0.7,
                        },
                    },
                ],
                [{"tool": "set_tempo", "args": {"tempo": 102.0}}],
            ],
        )
        self.assertEqual(
            result["accepted"][7]["calls"][0]["tool"],
            "delete_clip",
        )
        self.assertEqual(
            result["accepted"][7]["calls"][2]["args"]["warp_mode"],
            "texture",
        )
        self.assertEqual(result["accepted"][8]["calls"][0]["args"]["tempo"], 102.0)

    def test_choir_sample_selector_move_maps_to_device_parameters(self):
        allowlist = copy.deepcopy(self.allowlist_data)
        allowlist["device_params"].append(
            {
                "role": "choir",
                "device": "Sampler",
                "param": "Sample Selector",
                "min": 0,
                "max": 127,
                "max_step": 127,
            }
        )
        snap = snapshot()
        choir = next(row for row in snap["tracks"] if row["name"] == "Choir")
        choir["devices"] = [
            {
                "name": "Owner preset name",
                "class_name": "MultiSampler",
                "device_index": 3,
                "parameters": [{"name": "Sample Selector", "value": 0}],
            }
        ]
        result = self.validate(
            moves_document(
                [{
                    "kind": "device_param",
                    "mode": "considered",
                    "reason": "switch choir layer",
                    "role": "choir",
                    "device": "Sampler",
                    "param": "Sample Selector",
                    "value": 96,
                }]
            ),
            snap=snap,
            allowlist_data=allowlist,
        )
        self.assertEqual(result["rejected"], [])
        self.assertEqual(
            result["accepted"][0]["calls"],
            [{
                "tool": "set_device_parameters",
                "args": {
                    "track_index": 1,
                    "device_index": 3,
                    "values": {"Sample Selector": 96},
                },
            }],
        )
    def test_gesture_ramp_and_swell_emit_exact_call_sequences(self):
        ramp_snapshot = gesture_snapshot()
        drone = next(item for item in ramp_snapshot["tracks"] if item["name"] == "Drone")
        drone["clip_slots"][7] = {
            "index": 7,
            "has_clip": True,
            "clip": {"name": "EUT gesture", "is_playing": True},
        }
        ramp = self.validate(
            moves_document([self.gesture_move(to=0.7, beats=32, shape="ramp")]),
            snap=ramp_snapshot,
        )
        self.assertEqual(ramp["rejected"], [])
        self.assertEqual(
            ramp["accepted"][0]["calls"],
            [
                {"tool": "delete_clip", "args": {"track_index": 0, "clip_index": 7}},
                {
                    "tool": "create_clip",
                    "args": {"track_index": 0, "clip_index": 7, "length": 32},
                },
                {
                    "tool": "set_clip_name",
                    "args": {
                        "track_index": 0,
                        "clip_index": 7,
                        "name": "EUT gesture",
                    },
                },
                {
                    "tool": "set_clip_loop",
                    "args": {
                        "track_index": 0,
                        "clip_index": 7,
                        "looping": False,
                    },
                },
                {
                    "tool": "set_clip_automation",
                    "args": {
                        "track_index": 0,
                        "clip_index": 7,
                        "points": [
                            {"time": 0, "value": 0.25},
                            {"time": 32, "value": 0.7},
                        ],
                        "interpolation": "linear",
                        "resolution": 0.25,
                        "clear_first": True,
                        "device_index": 0,
                        "parameter_index": 42,
                    },
                },
                {"tool": "fire_clip", "args": {"track_index": 0, "clip_index": 7}},
            ],
        )

        swell = self.validate(
            moves_document(
                [
                    self.gesture_move(
                        role="choir",
                        target="volume",
                        to=0.2,
                        beats=16,
                        shape="swell",
                    )
                ]
            ),
            snap=gesture_snapshot(),
        )
        self.assertEqual(swell["rejected"], [])
        self.assertEqual(
            swell["accepted"][0]["calls"],
            [
                {
                    "tool": "create_clip",
                    "args": {"track_index": 1, "clip_index": 7, "length": 16},
                },
                {
                    "tool": "set_clip_name",
                    "args": {
                        "track_index": 1,
                        "clip_index": 7,
                        "name": "EUT gesture",
                    },
                },
                {
                    "tool": "set_clip_loop",
                    "args": {
                        "track_index": 1,
                        "clip_index": 7,
                        "looping": False,
                    },
                },
                {
                    "tool": "set_clip_automation",
                    "args": {
                        "track_index": 1,
                        "clip_index": 7,
                        "points": [
                            {"time": 0, "value": 0.5},
                            {"time": 8.0, "value": 0.2},
                            {"time": 16, "value": 0.5},
                        ],
                        "interpolation": "linear",
                        "resolution": 0.25,
                        "clear_first": True,
                        "mixer_parameter": "volume",
                    },
                },
                {"tool": "fire_clip", "args": {"track_index": 1, "clip_index": 7}},
            ],
        )

    def test_gesture_rejects_missing_scene_foreign_slot_and_busy_track(self):
        missing_scene = gesture_snapshot()
        missing_scene["scenes"] = [
            scene for scene in missing_scene["scenes"]
            if scene["name"] != "EUT gestures"
        ]
        missing = self.validate(
            moves_document([self.gesture_move()]), snap=missing_scene
        )
        self.assertEqual(missing["rejected"][0]["code"], "gesture_scene_missing")

        foreign_slot = gesture_snapshot()
        drone = next(item for item in foreign_slot["tracks"] if item["name"] == "Drone")
        drone["clip_slots"][7] = {
            "index": 7,
            "has_clip": True,
            "clip": {"name": "not an EUT gesture", "is_playing": False},
        }
        occupied = self.validate(
            moves_document([self.gesture_move()]), snap=foreign_slot
        )
        self.assertEqual(occupied["rejected"][0]["code"], "gesture_slot_occupied")

        busy_track = gesture_snapshot()
        drone = next(item for item in busy_track["tracks"] if item["name"] == "Drone")
        drone["clip_slots"][0] = {
            "index": 0,
            "has_clip": True,
            "clip": {"name": "an unrelated clip", "is_playing": True},
        }
        busy = self.validate(
            moves_document([self.gesture_move()]), snap=busy_track
        )
        self.assertEqual(busy["rejected"][0]["code"], "gesture_track_busy")

    def test_gesture_rejects_bad_bounds_duplicate_conflicts_and_roles(self):
        outside = self.validate(
            moves_document([self.gesture_move(to=1.01)]), snap=gesture_snapshot()
        )
        self.assertEqual(
            outside["rejected"][0]["code"], "gesture_value_out_of_bounds"
        )
        volume_outside = self.validate(
            moves_document(
                [
                    self.gesture_move(
                        target="volume", to=0.81, shape="swell"
                    )
                ]
            ),
            snap=gesture_snapshot(),
        )
        self.assertEqual(
            volume_outside["rejected"][0]["code"],
            "gesture_value_out_of_bounds",
        )

        for beats in (7, 129, True):
            with self.subTest(beats=beats):
                out_of_range = self.validate(
                    moves_document([self.gesture_move(beats=beats)]),
                    snap=gesture_snapshot(),
                )
                self.assertEqual(
                    out_of_range["rejected"][0]["code"],
                    "gesture_beats_out_of_bounds",
                )

        duplicate = self.validate(
            moves_document(
                [
                    self.gesture_move(),
                    self.gesture_move(target="volume", shape="swell"),
                ]
            ),
            snap=gesture_snapshot(),
        )
        self.assertEqual(
            duplicate["rejected"],
            [{"move_index": 1, "code": "duplicate_gesture"}],
        )

        device_move = {
            "kind": "device_param",
            "mode": "considered",
            "reason": "small filter move",
            "role": "drone",
            "device": "Fat Heavy Drone Pad",
            "param": "Filter Freq",
            "value": 0.3,
        }
        for moves in (
            [self.gesture_move(), device_move],
            [device_move, self.gesture_move()],
        ):
            with self.subTest(first_kind=moves[0]["kind"]):
                conflict = self.validate(
                    moves_document(moves), snap=gesture_snapshot()
                )
                self.assertEqual(
                    conflict["rejected"],
                    [{"move_index": 1, "code": "gesture_conflict"}],
                )

        fader_move = {
            "kind": "fader",
            "mode": "considered",
            "reason": "lower the drone",
            "role": "drone",
            "value": 0.3,
        }
        for moves in (
            [self.gesture_move(target="volume"), fader_move],
            [fader_move, self.gesture_move(target="volume")],
        ):
            with self.subTest(first_kind=moves[0]["kind"], target="volume"):
                conflict = self.validate(
                    moves_document(moves), snap=gesture_snapshot()
                )
                self.assertEqual(
                    conflict["rejected"],
                    [{"move_index": 1, "code": "gesture_conflict"}],
                )

        disallowed = self.validate(
            moves_document(
                [self.gesture_move(role="mnemosyne_ring", target="volume")]
            ),
            snap=gesture_snapshot(),
        )
        self.assertEqual(
            disallowed["rejected"][0]["code"], "gesture_role_not_allowlisted"
        )

    def test_gesture_requires_midi_track_and_brief_describes_bounds_and_bpm(self):
        not_midi = gesture_snapshot()
        choir = next(item for item in not_midi["tracks"] if item["name"] == "Choir")
        choir["is_midi_track"] = False
        rejected = self.validate(
            moves_document(
                [
                    self.gesture_move(
                        role="choir", target="volume", shape="swell"
                    )
                ]
            ),
            snap=not_midi,
        )
        self.assertEqual(
            rejected["rejected"][0]["code"], "gesture_track_not_midi"
        )

        snap = gesture_snapshot()
        brief = build_brief(
            snapshot=snap,
            state=self.state_data,
            summary=self.summary_data,
            allowlist=parse_allowlist_json(json.dumps(self.allowlist_data)),
            operator_config=None,
            tick=7,
            config_path=self.config_path,
            ledger_path=self.ledger_path,
            now_unix=1000.0,
            routing=routing_document(snap),
        )
        gestures = brief["move_vocabulary"]["gestures"]
        self.assertEqual(gestures["roles"], ["drone", "choir"])
        self.assertEqual(gestures["scene_name"], "EUT gestures")
        self.assertEqual((gestures["min_beats"], gestures["max_beats"]), (8, 128))
        self.assertEqual(gestures["live_bpm"], 100.0)
        self.assertEqual(gestures["seconds_to_beats"], "seconds * live_bpm / 60")
        self.assertIn(
            {
                "role": "drone",
                "target": {"device": "Fat Heavy Drone Pad", "param": "Filter Freq"},
                "min": 0.0,
                "max": 1.0,
                "current": 0.25,
                "enabled": True,
            },
            gestures["targets"],
        )
        self.assertLessEqual(len(json.dumps(brief, separators=(",", ":")).encode()), BRIEF_MAX_BYTES)

    def test_commit_records_executed_gesture_calls(self):
        snap = gesture_snapshot()
        self.snapshot_path.write_text(json.dumps(snap), encoding="utf-8")
        self.routing_path.write_text(
            json.dumps(routing_document(snap)), encoding="utf-8"
        )
        self.write_moves(moves_document([self.gesture_move()]))
        self.results_path.write_text(
            json.dumps([{"move_index": 0, "ok": True, "detail": "gesture fired"}]),
            encoding="utf-8",
        )
        run_commit(
            moves_path=self.moves_path,
            results_path=self.results_path,
            snapshot_path=self.snapshot_path,
            state_path=self.state_path,
            summary_path=self.summary_path,
            allowlist_path=self.allowlist_path,
            mode_path=self.mode_path,
            operator_config_path=self.operator_path,
            ledger_path=self.ledger_path,
            macro_path=self.macro_path,
            text_queue_path=self.text_queue_path,
            now_unix=1000.0,
            routing_path=self.routing_path,
        )
        actions = [
            json.loads(line)
            for line in self.ledger_path.read_text(encoding="utf-8").splitlines()
            if json.loads(line).get("kind") == "action"
        ]
        self.assertEqual(len(actions), 5)
        self.assertTrue(all(action["ok"] is True for action in actions))
        self.assertEqual(
            [action["tool"] for action in actions],
            [
                "create_clip",
                "set_clip_name",
                "set_clip_loop",
                "set_clip_automation",
                "fire_clip",
            ],
        )

    def test_unsupported_simpler_moves_are_rejected_and_logged(self):
        result = self.validate(
            moves_document(
                [
                    {
                        "kind": "fragment_slices",
                        "mode": "considered",
                        "reason": "return a checked fragment",
                        "role": "slices_a",
                        "file": "missing.wav",
                    },
                    {
                        "kind": "cutup_slices",
                        "mode": "considered",
                        "reason": "load a Blake cut-up",
                        "file": "tmp/dissolution/cutups/missing.wav",
                    },
                ]
            )
        )
        self.assertEqual(
            result["rejected"],
            [
                {"move_index": 0, "code": "unsupported_live_action"},
                {"move_index": 1, "code": "unsupported_live_action"},
            ],
        )
        records = [
            json.loads(line)
            for line in self.ledger_path.read_text(encoding="utf-8").splitlines()
        ]
        self.assertEqual([record["code"] for record in records], ["unsupported_live_action"] * 2)

    def test_rhythm_free_rotation_is_string_and_note_override_is_validated(self):
        move = {
            "kind": "rhythm", "mode": "considered", "reason": "free pulse",
            "role": "gate_mod", "clip_index": 0, "rotation": 0.617006224671369,
            "density": 0.4, "phase": 0.2, "length_steps": 13, "steps_per_bar": 16,
            "note": 67,
        }
        result = self.validate(moves_document([move]))
        self.assertEqual(result["rejected"], [])
        args = result["accepted"][0]["calls"][0]["args"]
        self.assertEqual(args["track_index"], 7)
        self.assertEqual(args["role"], "67")
        self.assertEqual(args["rotation"], str(move["rotation"]))
        self.assertEqual(
            result["accepted"][0]["calls"][1],
            {"tool": "fire_clip", "args": {"track_index": 7, "clip_index": 0}},
        )
        invalid = self.validate(moves_document([{**move, "note": 128}]))
        self.assertEqual(invalid["rejected"][0]["code"], "invalid_note")

    def test_rehearsal_allowlist_has_new_drone_grain_and_choir_controls(self):
        document = json.loads(
            (SOURCE_REPO_ROOT / "docs/dissolution-allowlist.json").read_text(
                encoding="utf-8"
            )
        )
        parsed = parse_allowlist_json(json.dumps(document))
        example = parse_allowlist_json(
            (SOURCE_REPO_ROOT / "docs/dissolution-allowlist.example.json").read_text(
                encoding="utf-8"
            )
        )
        params = {
            (item["role"], item["device"], item["param"]): (
                item["min"],
                item["max"],
                item["max_step"],
            )
            for item in document["device_params"]
        }
        expected = {
            ("drone", "EQ Eight", "4 Frequency A"): (0.53, 0.78, 0.08),
            ("drone", "EQ Eight", "4 Gain A"): (-15, 0, 5),
            ("drone", "Fat Heavy Drone Pad", "Filt < LFO"): (0, 20, 5),
            ("drone", "Fat Heavy Drone Pad", "L 1 Rate"): (0.05, 0.6, 0.15),
            ("drone", "Fat Heavy Drone Pad", "Shaper Amt"): (0, 20, 5),
            ("drone", "Fat Heavy Drone Pad", "Filter Res"): (0, 0.5, 0.1),
            ("drone", "Fat Heavy Drone Pad", "Pitch < LFO"): (0, 0.25, 0.08),
            ("choir_rhythm", "Sampler", "Sample Selector"): (0, 127, 127),
            ("choir_rhythm", "Sampler", "Filter Freq"): (0.2, 1, 0.1),
            ("choir_rhythm", "Sampler", "Ve Attack"): (0, 0.8, 0.15),
            ("choir_rhythm", "Sampler", "Ve Release"): (0, 0.9, 0.15),
            ("grain", "Simpler", "S Start"): (0, 0.9, 0.3),
            ("grain", "Simpler", "S Length"): (0.1, 1, 0.3),
            ("grain", "Simpler", "Transpose"): (-12, 12, 7),
        }
        for key, bounds in expected.items():
            with self.subTest(control=key):
                self.assertEqual(params[key], bounds)
        self.assertIn("grain", document["clip_roles"])
        self.assertIn("grain", document["rhythm_roles"])
        self.assertIn("grain", parsed.clip_roles)
        self.assertIn("grain", parsed.rhythm_roles)
        self.assertIn("choir_rhythm", parsed.clip_roles)
        self.assertIn("choir_rhythm", parsed.rhythm_roles)
        self.assertNotIn("choir", parsed.rhythm_roles)
        self.assertIn("choir", parsed.gestures["roles"])
        self.assertEqual(set(parsed.roles), set(example.roles))
        example_params = {
            (item["role"], item["device"], item["param"]): (
                item["min"],
                item["max"],
                item["max_step"],
            )
            for item in json.loads(
                (SOURCE_REPO_ROOT / "docs/dissolution-allowlist.example.json").read_text(
                    encoding="utf-8"
                )
            )["device_params"]
        }
        self.assertEqual(
            example_params[("drone", "EQ Eight", "4 Frequency A")],
            (0.53, 0.78, 0.08),
        )
        self.assertEqual(
            example_params[("drone", "EQ Eight", "4 Gain A")],
            (-15, 0, 5),
        )
        self.assertIn("choir_rhythm", example.clip_roles)
        self.assertIn("choir_rhythm", example.rhythm_roles)
        self.assertNotIn("choir", example.rhythm_roles)
        with self.assertRaisesRegex(MacroTickError, "invalid_rhythm_roles"):
            invalid_rhythm = copy.deepcopy(document)
            invalid_rhythm["rhythm_roles"].append("choir")
            parse_allowlist_json(json.dumps(invalid_rhythm))
        self.assertEqual(
            next(item for item in document["faders"] if item["role"] == "choir_rhythm"),
            {"role": "choir_rhythm", "ceiling": 0.8, "max_up_step": 0.1},
        )
        self.assertIn(
            ("grain", "Simpler", "Filter Freq"),
            params,
        )
        choir_sends = {
            item["send"]: (item["min"], item["max"], item["max_step"])
            for item in document["sends"]
            if item["role"] == "choir"
        }
        self.assertEqual(choir_sends["A"], (0, 0.8, 0.15))
        choir_rhythm_sends = {
            item["send"]: (item["min"], item["max"], item["max_step"])
            for item in document["sends"]
            if item["role"] == "choir_rhythm"
        }
        self.assertEqual(
            choir_rhythm_sends,
            {"A": (0, 0.8, 0.15), "B": (0, 0.8, 0.15)},
        )

    def test_choir_rhythm_uses_its_own_clip_role_and_sampler_controls(self):
        snap = snapshot()
        rhythm = self.validate(
            moves_document(
                [
                    {
                        "kind": "rhythm",
                        "mode": "considered",
                        "reason": "give the choir syllables a separate rhythm",
                        "role": "choir_rhythm",
                        "clip_index": 0,
                        "rotation": "cedra",
                        "density": 0.45,
                        "phase": 0.2,
                        "length_steps": 13,
                        "steps_per_bar": 16,
                    }
                ]
            ),
            snap=snap,
        )
        self.assertEqual(rhythm["rejected"], [])
        self.assertEqual(
            rhythm["accepted"][0]["calls"][0]["args"]["track_index"], 18
        )
        self.assertEqual(rhythm["accepted"][0]["calls"][0]["args"]["role"], "60")

        clip = self.validate(
            moves_document(
                [
                    {
                        "kind": "clip_fire",
                        "mode": "considered",
                        "reason": "fire the choir rhythm layer",
                        "role": "choir_rhythm",
                        "clip_index": 0,
                    }
                ]
            ),
            snap=snap,
        )
        self.assertEqual(clip["rejected"], [])

        selector = self.validate(
            moves_document(
                [
                    {
                        "kind": "device_param",
                        "mode": "considered",
                        "reason": "switch the choir rhythm sample layer",
                        "role": "choir_rhythm",
                        "device": "Sampler",
                        "param": "Sample Selector",
                        "value": 127,
                    }
                ]
            ),
            snap=snap,
        )
        self.assertEqual(selector["rejected"], [])
        self.assertEqual(
            selector["accepted"][0]["calls"],
            [
                {
                    "tool": "set_device_parameters",
                    "args": {
                        "track_index": 18,
                        "device_index": 0,
                        "values": {"Sample Selector": 127},
                    },
                }
            ],
        )

        old_choir_rhythm = self.validate(
            moves_document(
                [
                    {
                        "kind": "rhythm",
                        "mode": "considered",
                        "reason": "the pitch-following choir is not the rhythm track",
                        "role": "choir",
                        "clip_index": 0,
                        "rotation": "cedra",
                        "density": 0.45,
                        "phase": 0.2,
                        "length_steps": 13,
                        "steps_per_bar": 16,
                    }
                ]
            ),
            snap=snap,
        )
        self.assertEqual(
            old_choir_rhythm["rejected"][0]["code"],
            "rhythm_role_not_allowlisted",
        )

    def test_drone_timbre_controls_validate_directly_and_as_gestures(self):
        snap = gesture_snapshot()
        brief = self.build_augury_brief("reveal_line", snapshot_value=snap)
        gesture_targets = {
            target["target"]["param"]
            for target in brief["move_vocabulary"]["gestures"]["targets"]
            if target["role"] == "drone"
            and isinstance(target["target"], dict)
        }
        controls = {
            "Filt < LFO": 10,
            "L 1 Rate": 0.35,
            "Shaper Amt": 15,
            "Pitch < LFO": 0.16,
            "Sample Selector": 127,
        }
        self.assertTrue(set(controls) <= gesture_targets)
        for param, value in controls.items():
            with self.subTest(param=param):
                direct = self.validate(
                    moves_document(
                        [
                            {
                                "kind": "device_param",
                                "mode": "considered",
                                "reason": "change drone timbre",
                                "role": "drone",
                                "device": "Fat Heavy Drone Pad",
                                "param": param,
                                "value": value,
                            }
                        ]
                    ),
                    snap=snap,
                )
                self.assertEqual(direct["rejected"], [])
                gesture = self.validate(
                    moves_document(
                        [
                            self.gesture_move(
                                target={
                                    "device": "Fat Heavy Drone Pad",
                                    "param": param,
                                },
                                to=value,
                            )
                        ]
                    ),
                    snap=snap,
                )
                self.assertEqual(gesture["rejected"], [])

    def test_drone_eq_eight_controls_validate_and_enforce_bounds_and_steps(self):
        snap = gesture_snapshot()
        for param, value in (("4 Frequency A", 0.67), ("4 Gain A", -5)):
            with self.subTest(param=param):
                direct = self.validate(
                    moves_document(
                        [
                            {
                                "kind": "device_param",
                                "mode": "considered",
                                "reason": "shade the drone",
                                "role": "drone",
                                "device": "EQ Eight",
                                "param": param,
                                "value": value,
                            }
                        ]
                    ),
                    snap=snap,
                )
                self.assertEqual(direct["rejected"], [])

                gesture = self.validate(
                    moves_document(
                        [
                            self.gesture_move(
                                target={"device": "EQ Eight", "param": param},
                                to=value,
                            )
                        ]
                    ),
                    snap=snap,
                )
                self.assertEqual(gesture["rejected"], [])

        for param, value in (
            ("4 Frequency A", 0.8),
            ("4 Gain A", 5),
        ):
            with self.subTest(param=param, invalid_value=value):
                invalid = self.validate(
                    moves_document(
                        [
                            {
                                "kind": "device_param",
                                "mode": "considered",
                                "reason": "exceed drone EQ bounds",
                                "role": "drone",
                                "device": "EQ Eight",
                                "param": param,
                                "value": value,
                            }
                        ]
                    ),
                    snap=snap,
                )
                self.assertEqual(len(invalid["rejected"]), 1)
                self.assertEqual(invalid["rejected"][0]["code"], "value_out_of_bounds")

        for param, value in (("4 Frequency A", 0.7), ("4 Gain A", 0)):
            with self.subTest(param=param, excessive_step=value):
                invalid = self.validate(
                    moves_document(
                        [
                            {
                                "kind": "device_param",
                                "mode": "considered",
                                "reason": "exceed drone EQ step",
                                "role": "drone",
                                "device": "EQ Eight",
                                "param": param,
                                "value": value,
                            }
                        ]
                    ),
                    snap=snap,
                )
                self.assertEqual(len(invalid["rejected"]), 1)
                self.assertEqual(invalid["rejected"][0]["code"], "step_out_of_bounds")

        unsafe_gain = self.validate(
            moves_document(
                [
                    {
                        "kind": "device_param",
                        "mode": "considered",
                        "reason": "attempt non-EQ gain control",
                        "role": "drone",
                        "device": "Fat Heavy Drone Pad",
                        "param": "4 Gain A",
                        "value": -5,
                    }
                ]
            ),
            snap=snap,
        )
        self.assertEqual(
            unsafe_gain["rejected"][0]["code"], "forbidden_target"
        )

    def test_choir_reverb_send_a_is_allowlisted(self):
        result = self.validate(
            moves_document(
                [
                    {
                        "kind": "send",
                        "mode": "considered",
                        "reason": "open Dissolve Choir into reverb",
                        "role": "choir",
                        "send": "A",
                        "value": 0.35,
                    }
                ]
            )
        )
        self.assertEqual(result["rejected"], [])
        self.assertEqual(
            result["accepted"][0]["calls"],
            [
                {
                    "tool": "set_track_send",
                    "args": {"track_index": 1, "send_index": 0, "value": 0.35},
                }
            ],
        )

    def test_grain_is_a_clip_and_rhythm_role_with_default_note_60(self):
        snap = snapshot()
        grain = next(
            item for item in snap["tracks"] if item["name"] == "Dissolve · Grain"
        )
        grain["devices"] = [
            {
                "name": "Simpler",
                "class_name": "OriginalSimpler",
                "device_index": 0,
                "parameters": [
                    {"index": 0, "name": "Filter Freq", "value": 0.5},
                    {"index": 1, "name": "S Start", "value": 0.3},
                    {"index": 2, "name": "S Length", "value": 0.4},
                    {"index": 3, "name": "Transpose", "value": 0},
                ],
            }
        ]
        rhythm = self.validate(
            moves_document(
                [
                    {
                        "kind": "rhythm",
                        "mode": "considered",
                        "reason": "rewrite the Grain room rhythm",
                        "role": "grain",
                        "clip_index": 0,
                        "rotation": "cedra",
                        "density": 0.4,
                        "phase": 0.25,
                        "length_steps": 13,
                        "steps_per_bar": 16,
                    }
                ]
            ),
            snap=snap,
        )
        self.assertEqual(rhythm["rejected"], [])
        self.assertEqual(rhythm["accepted"][0]["calls"][0]["args"]["role"], "60")

        clip = self.validate(
            moves_document(
                [
                    {
                        "kind": "clip_fire",
                        "mode": "considered",
                        "reason": "fire Grain room capture",
                        "role": "grain",
                        "clip_index": 0,
                    }
                ]
            ),
            snap=snap,
        )
        self.assertEqual(clip["rejected"], [])

        controls = {
            "Filter Freq": 0.6,
            "S Start": 0.6,
            "S Length": 0.7,
            "Transpose": 7,
        }
        for param, value in controls.items():
            with self.subTest(param=param):
                result = self.validate(
                    moves_document(
                        [
                            {
                                "kind": "device_param",
                                "mode": "considered",
                                "reason": "vary the Grain sample",
                                "role": "grain",
                                "device": "Simpler",
                                "param": param,
                                "value": value,
                            }
                        ]
                    ),
                    snap=snap,
                )
                self.assertEqual(result["rejected"], [])

    def test_natural_text_voice_bypasses_level_band_but_robotic_voice_does_not(self):
        self.state_data = state(index=0.9)
        natural_entry = {
            "id": "natural-whole-line-high",
            "level": "whole_line",
            "passage": "the-tyger",
            "line": 0,
            "mode": "considered",
            "voice": "Fiona",
        }
        natural_result = self.validate(
            moves_document([{
                "kind": "text",
                "mode": "considered",
                "reason": "queue natural reading",
                "entries": [natural_entry],
            }])
        )
        self.assertEqual(natural_result["rejected"], [])
        self.assertEqual(natural_result["accepted"], [{"move_index": 0, "calls": []}])

        unassigned_result = self.validate(
            moves_document([{
                "kind": "text",
                "mode": "considered",
                "reason": "defer palette voice selection",
                "entries": [{**natural_entry, "id": "unassigned-whole-line-high"}],
            }])
        )
        self.assertEqual(unassigned_result["rejected"], [])
        self.assertEqual(
            unassigned_result["accepted"], [{"move_index": 0, "calls": []}]
        )

        robotic_entry = {**natural_entry, "id": "robotic-whole-line-high", "voice": "Fred"}
        robotic_result = self.validate(
            moves_document([{
                "kind": "text",
                "mode": "considered",
                "reason": "queue instrument text",
                "entries": [robotic_entry],
            }])
        )
        self.assertEqual(
            robotic_result["rejected"],
            [{"move_index": 0, "code": "text_level_outside_band"}],
        )

    def test_karen_capabilities_are_not_allowlisted(self):
        for filename in (
            "dissolution-allowlist.json",
            "dissolution-allowlist.example.json",
        ):
            document = json.loads(
                (SOURCE_REPO_ROOT / "docs" / filename).read_text(encoding="utf-8")
            )
            self.assertEqual(document["roles"]["karen"], "Euterpe · Karen")
            self.assertNotIn("karen", document["clip_roles"])
            for key in ("faders", "sends"):
                self.assertNotIn(
                    "karen", [item["role"] for item in document[key]]
                )

        allowlist_data = json.loads(
            (SOURCE_REPO_ROOT / "docs/dissolution-allowlist.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(allowlist_data["roles"]["karen"], "Euterpe · Karen")

        cases = (
            (
                {
                    "kind": "clip_fire", "mode": "considered",
                    "reason": "Karen dialogue is not a clip action",
                    "role": "karen", "clip_index": 0,
                },
                "clip_role_not_allowlisted",
            ),
            (
                {
                    "kind": "fader", "mode": "considered",
                    "reason": "Karen dialogue has no fader control",
                    "role": "karen", "value": 0.5,
                },
                "fader_not_allowlisted",
            ),
            (
                {
                    "kind": "send", "mode": "considered",
                    "reason": "Karen dialogue has no send control",
                    "role": "karen", "send": "A", "value": 0.2,
                },
                "send_not_allowlisted",
            ),
        )
        for move, code in cases:
            with self.subTest(kind=move["kind"]):
                with (
                    patch(
                        "euterpe.macro_tick.check_set",
                        return_value=SetCheck([], set(), True),
                    ),
                    patch("euterpe.macro_tick.routing_is_valid", return_value=True),
                ):
                    result = self.validate(
                        moves_document([move]), allowlist_data=allowlist_data
                    )
                self.assertEqual(
                    result["rejected"], [{"move_index": 0, "code": code}]
                )

    def test_macro_brief_lists_valid_cutups_ready(self):
        cutup = self.create_cutup()
        voice_state_path = self.root / "voice-state.json"
        cutup_relative = cutup.relative_to(REPO_ROOT).as_posix()
        voice_state_path.write_text(
            json.dumps(
                {
                    "schema": "euterpe.voice-state/1",
                    "status": "ready",
                    "cutups_ready": [cutup_relative],
                }
            ),
            encoding="utf-8",
        )

        brief = build_brief(
            snapshot=self.snapshot_data,
            state=self.state_data,
            summary=self.summary_data,
            allowlist=parse_allowlist_json(json.dumps(self.allowlist_data)),
            operator_config=None,
            tick=7,
            config_path=self.config_path,
            ledger_path=self.ledger_path,
            voice_state_path=voice_state_path,
            now_unix=1000.0,
            routing=self.routing_data,
        )

        self.assertEqual(brief["cutups_ready"], [cutup_relative])

    def test_macro_brief_includes_latest_mira_cue_status(self):
        cue_status = "cue:next:7:accepted:accepted"
        state_with_cue = {**self.state_data, "status": [cue_status]}

        brief = build_brief(
            snapshot=self.snapshot_data,
            state=state_with_cue,
            summary=self.summary_data,
            allowlist=parse_allowlist_json(json.dumps(self.allowlist_data)),
            operator_config=None,
            tick=8,
            config_path=self.config_path,
            ledger_path=self.ledger_path,
            voice_state_path=self.root / "voice-state.json",
            now_unix=1000.0,
            routing=self.routing_data,
        )

        self.assertIn(cue_status, brief["state"]["status"])
        cue_names = brief["move_vocabulary"]["cue_names"]
        self.assertNotIn("next", cue_names)
        self.assertNotIn("prev", cue_names)
        self.assertNotIn("end", cue_names)
        self.assertIn("speak", cue_names)

    def test_forbidden_out_of_bounds_and_missing_targets_are_rejected_and_logged(self):
        invalid = moves_document(
            [
                {
                    "kind": "device_param", "mode": "considered", "reason": "mic gain",
                    "role": "lottery_in", "device": "Grain Delay", "param": "Feedback", "value": 0.4,
                },
                {
                    "kind": "device_param", "mode": "considered", "reason": "limiter",
                    "role": "voice", "device": "Limiter", "param": "Threshold", "value": 0.4,
                },
                {
                    "kind": "device_param", "mode": "considered", "reason": "input gain",
                    "role": "voice", "device": "Grain Delay", "param": "Input Gain", "value": 0.4,
                },
                {
                    "kind": "send", "mode": "considered", "reason": "program route",
                    "role": "program_bus", "send": "A", "value": 0.3,
                },
                {
                    "kind": "fader", "mode": "considered", "reason": "output tap level",
                    "role": "output_tap", "value": 0.3,
                },
                {
                    "kind": "clip_fire", "mode": "considered", "reason": "program clip",
                    "role": "program_bus", "clip_index": 0,
                },
                {
                    "kind": "device_param", "mode": "considered", "reason": "outside bound",
                    "role": "voice", "device": "Grain Delay", "param": "Feedback", "value": 0.8,
                },
                {
                    "kind": "device_param", "mode": "considered", "reason": "large step",
                    "role": "voice", "device": "Grain Delay", "param": "Feedback", "value": 0.5,
                },
                {
                    "kind": "device_param", "mode": "considered", "reason": "unknown current",
                    "role": "voice", "device": "Grain Delay", "param": "Unobserved", "value": 0.2,
                },
                {
                    "kind": "rhythm", "mode": "considered", "reason": "not a Cedra near period",
                    "role": "slices_a", "clip_index": 0, "rotation": "cedra",
                    "density": 0.5, "phase": 0.1, "length_steps": 4, "steps_per_bar": 16,
                },
            ]
        )
        result = self.validate(invalid)
        self.assertEqual(
            [entry["code"] for entry in result["rejected"]],
            [
                "forbidden_target",
                "forbidden_target",
                "forbidden_target",
                "forbidden_target",
                "forbidden_target",
                "forbidden_target",
                "value_out_of_bounds",
                "step_out_of_bounds",
                "current_value_unknown",
                "invalid_near_period",
            ],
        )
        missing_role = self.validate(
            moves_document(
                [
                    {
                        "kind": "device_param", "mode": "considered", "reason": "missing voice",
                        "role": "voice", "device": "Grain Delay", "param": "Feedback", "value": 0.45,
                    }
                ]
            ),
            snap=snapshot(omit_voice=True),
        )
        self.assertEqual(missing_role["rejected"][0]["code"], "role_missing")
        ledger_lines = self.ledger_path.read_text(encoding="utf-8").splitlines()
        records = [json.loads(line) for line in ledger_lines]
        self.assertEqual(len(records), 11)
        self.assertTrue(all(record["kind"] == "rejected" for record in records))
        self.assertEqual([record["code"] for record in records[:-1]], [entry["code"] for entry in result["rejected"]])
        self.assertEqual(records[-1]["code"], "role_missing")

    def test_allowlist_parse_rejects_forbidden_targets_and_duplicate_keys(self):
        bad = allowlist_document()
        bad["device_params"][0]["role"] = "program_bus"
        with self.assertRaisesRegex(MacroTickError, "forbidden_target"):
            parse_allowlist_json(json.dumps(bad))

        bad = allowlist_document()
        bad["device_params"][0]["device"] = "Glue Limiter"
        with self.assertRaisesRegex(MacroTickError, "forbidden_target"):
            parse_allowlist_json(json.dumps(bad))

        bad = allowlist_document()
        bad["device_params"][0]["param"] = "Input Trim"
        with self.assertRaisesRegex(MacroTickError, "forbidden_target"):
            parse_allowlist_json(json.dumps(bad))

        for target_field, replacement in (
            ("role", "voice"),
            ("device", "Fat Heavy Drone Pad"),
        ):
            bad = allowlist_document()
            eq_gain = next(
                item
                for item in bad["device_params"]
                if item["device"] == "EQ Eight" and item["param"] == "4 Gain A"
            )
            eq_gain[target_field] = replacement
            with self.subTest(target_field=target_field):
                with self.assertRaisesRegex(MacroTickError, "forbidden_target"):
                    parse_allowlist_json(json.dumps(bad))

        duplicate_key = json.dumps(allowlist_document()).replace(
            '"schema":', '"schema":"euterpe.macro-allowlist/2","schema":', 1
        )
        with self.assertRaises(MacroTickError):
            parse_allowlist_json(duplicate_key)

        bad_gestures = allowlist_document()
        bad_gestures["gestures"]["roles"] = ["mnemosyne_ring"]
        with self.assertRaisesRegex(MacroTickError, "invalid_gesture_roles"):
            parse_allowlist_json(json.dumps(bad_gestures))

        bad_gestures = allowlist_document()
        bad_gestures["gestures"]["max_beats"] = 129
        with self.assertRaisesRegex(MacroTickError, "invalid_gesture_beats"):
            parse_allowlist_json(json.dumps(bad_gestures))

    def test_legacy_slices_allowlist_section_is_ignored_by_parse_brief_and_validate(self):
        self.allowlist_data["slices"] = {
            "roles": ["not-a-role"],
            "device": "Simpler",
            "unexpected": "ignored",
        }
        allowlist = parse_allowlist_json(json.dumps(self.allowlist_data))
        self.assertFalse(hasattr(allowlist, "slices"))

        state_with_sampler = state(
            sampler={
                "blake-a": {"path": "tmp/dissolution/renders/a.aiff", "ready": True, "generation": 3},
                "unknown-slot": {"ready": True, "generation": 4},
                "counters": {
                    "triggered": {"2": 1, "4": 2, "6": 3, "9": 999},
                    "suppressed": {"4": 5},
                },
            }
        )
        brief = build_brief(
            snapshot=self.snapshot_data,
            state=state_with_sampler,
            summary=self.summary_data,
            allowlist=allowlist,
            operator_config=None,
            tick=7,
            config_path=self.config_path,
            ledger_path=self.ledger_path,
            now_unix=1000.0,
            routing=self.routing_data,
        )
        vocabulary = brief["move_vocabulary"]
        self.assertNotIn("fragment_slices", vocabulary)
        self.assertNotIn("cutup_slices", vocabulary)
        self.assertNotIn("slices", vocabulary)
        self.assertEqual(
            brief["state"]["sampler"],
            {
                "slots": {"blake-a": {"ready": True, "generation": 3}},
                "counters": {
                    "triggered": {"2": 1, "4": 2, "6": 3},
                    "suppressed": {"4": 5},
                },
            },
        )

        result = self.validate(
            moves_document(
                [
                    {
                        "kind": "clip_fire",
                        "mode": "considered",
                        "reason": "fire a supported Live clip",
                        "role": "drone",
                        "clip_index": 0,
                    }
                ]
            )
        )
        self.assertEqual(result["rejected"], [])
        self.assertEqual(result["accepted"][0]["calls"][0]["tool"], "fire_clip")

    def test_missing_mode_file_rejects_live_writes_but_not_inbox_moves(self):
        absent_mode = self.root / "missing-mode.json"
        document = moves_document(
            [
                {
                    "kind": "device_param", "mode": "considered", "reason": "feedback",
                    "role": "voice", "device": "Grain Delay", "param": "Feedback", "value": 0.45,
                },
                {
                    "kind": "index_nudge", "mode": "considered", "reason": "small nudge",
                    "value": 0.05,
                },
            ]
        )
        result = self.validate(document, mode_path=absent_mode)
        self.assertEqual(result["rejected"], [{"move_index": 0, "code": "mode_file_missing"}])
        self.assertEqual(result["accepted"], [{"move_index": 1, "calls": []}])
        record = json.loads(self.ledger_path.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(record["kind"], "rejected")
        self.assertEqual(record["code"], "mode_file_missing")

    def test_fragment_ring_is_rejected_when_capture_layer_is_disabled(self):
        temporary_fragment, fragment = self.create_fragment()
        self.addCleanup(temporary_fragment.cleanup)
        routing = copy.deepcopy(self.routing_data)
        routing["tracks"]["6"]["output"]["type"] = "Program Bus"
        result = self.validate(
            moves_document(
                [
                    {
                        "kind": "fragment_ring",
                        "mode": "considered",
                        "reason": "return a checked fragment to the ring",
                        "slot": 0,
                        "file": fragment.relative_to(FRAGMENT_ROOT).as_posix(),
                        "warp_mode": "Texture",
                        "pitch_coarse": 0,
                        "gain": 0.7,
                    }
                ]
            ),
            routing=routing,
        )
        self.assertEqual(
            result["rejected"],
            [{"move_index": 0, "code": "layer_disabled:capture"}],
        )
        record = json.loads(self.ledger_path.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(record["code"], "layer_disabled:capture")

    def test_text_move_is_rejected_when_voice_layer_is_disabled(self):
        broken = copy.deepcopy(self.snapshot_data)
        voice = next(track for track in broken["tracks"] if track["name"] == "Voice")
        vocoder = next(device for device in voice["devices"] if device["name"] == "Vocoder")
        next(param for param in vocoder["parameters"] if param["name"] == "Dry/Wet")[
            "value"
        ] = 0.3
        result = self.validate(
            moves_document(
                [
                    {
                        "kind": "text",
                        "mode": "considered",
                        "reason": "queue Blake text",
                        "entries": [
                            {
                                "id": "disabled-voice-text",
                                "level": "syllable",
                                "passage": "the-tyger",
                                "line": 0,
                                "tokens": ["Tyger"],
                                "mode": "considered",
                            }
                        ],
                    }
                ]
            ),
            snap=broken,
        )
        self.assertEqual(
            result["rejected"],
            [{"move_index": 0, "code": "layer_disabled:voice"}],
        )

    def test_text_move_rejects_invented_tokens_and_logs_exact_code(self):
        result = self.validate(
            moves_document(
                [
                    {
                        "kind": "text",
                        "mode": "considered",
                        "reason": "queue a Blake-derived syllable",
                        "entries": [
                            {
                                "id": "invented-voice-text",
                                "level": "syllable",
                                "passage": "the-tyger",
                                "line": 0,
                                "tokens": ["unattested"],
                                "mode": "considered",
                            }
                        ],
                    }
                ]
            )
        )
        self.assertEqual(
            result["rejected"],
            [{"move_index": 0, "code": "text_not_in_corpus"}],
        )
        records = [
            json.loads(line)
            for line in self.ledger_path.read_text(encoding="utf-8").splitlines()
        ]
        self.assertEqual(records[0]["kind"], "rejected")
        self.assertEqual(records[0]["code"], "text_not_in_corpus")

    def test_text_move_accepts_only_the_spelled_texture_option(self):
        entry = {
            "id": "spelled-voice-text",
            "level": "syllable",
            "passage": "the-tyger",
            "line": 0,
            "tokens": ["Tyger"],
            "mode": "considered",
            "texture": "spelled",
        }
        accepted = self.validate(
            moves_document(
                [
                    {
                        "kind": "text",
                        "mode": "considered",
                        "reason": "select machine-reading texture",
                        "entries": [entry],
                    }
                ]
            )
        )
        self.assertEqual(accepted["rejected"], [])

        invalid = self.validate(
            moves_document(
                [
                    {
                        "kind": "text",
                        "mode": "considered",
                        "reason": "reject unsupported texture",
                        "entries": [{**entry, "id": "invalid-texture", "texture": "phonetic"}],
                    }
                ]
            )
        )
        self.assertEqual(
            invalid["rejected"],
            [{"move_index": 0, "code": "invalid_text_texture"}],
        )

    def test_text_entries_are_limited_to_eight_per_tick(self):
        entry = {
            "id": "text-entry",
            "level": "syllable",
            "passage": "the-tyger",
            "line": 0,
            "tokens": ["Tyger"],
            "mode": "considered",
        }
        result = self.validate(
            moves_document(
                [
                    {
                        "kind": "text",
                        "mode": "considered",
                        "reason": "queue a bounded batch",
                        "entries": [
                            {**entry, "id": f"text-entry-{index}"}
                            for index in range(9)
                        ],
                    }
                ]
            )
        )
        self.assertEqual(
            result["rejected"],
            [{"move_index": 0, "code": "invalid_text_entries"}],
        )

    def test_missing_or_invalid_routing_rejects_all_live_writes_only(self):
        live_moves = [
            {
                "kind": "device_param", "mode": "considered", "reason": "feedback",
                "role": "voice", "device": "Grain Delay", "param": "Feedback", "value": 0.45,
            },
            {
                "kind": "send", "mode": "considered", "reason": "room send",
                "role": "voice", "send": "A", "value": 0.25,
            },
            {
                "kind": "fader", "mode": "considered", "reason": "source level",
                "role": "voice", "value": 0.5,
            },
            {
                "kind": "clip_fire", "mode": "considered", "reason": "launch",
                "role": "drone", "clip_index": 0,
            },
            {
                "kind": "clip_stop", "mode": "considered", "reason": "stop",
                "role": "voice", "clip_index": 0,
            },
            {
                "kind": "rhythm", "mode": "considered", "reason": "pulse",
                "role": "slices_a", "clip_index": 0, "rotation": "cedra",
                "density": 0.4, "phase": 0.2, "length_steps": 13, "steps_per_bar": 16,
            },
            {
                "kind": "humanize", "mode": "considered", "reason": "drift",
                "role": "choir_rhythm", "clip_index": 0, "phase": 0.2, "drift_bars": 8,
            },
            {
                "kind": "fragment_slices", "mode": "considered", "reason": "fragment",
                "role": "slices_a", "file": "room.wav",
            },
            {
                "kind": "fragment_ring", "mode": "considered", "reason": "ring",
                "slot": 0, "file": "room.wav", "warp_mode": "Texture",
                "pitch_coarse": 0, "gain": 0.7,
            },
            {
                "kind": "tempo_follow", "mode": "considered", "reason": "tempo",
            },
        ]
        inbox_moves = [
            {
                "kind": "index_nudge", "mode": "considered", "reason": "small nudge",
                "value": 0.05,
            },
            {
                "kind": "palette", "mode": "cast", "reason": "new palette",
                "layer": "choir", "rotation": "cedra",
            },
            {
                "kind": "cue", "mode": "considered", "reason": "speak",
                "name": "speak",
            },
        ]
        for label, routing in (("missing", None), ("invalid", {"schema": "wrong", "tracks": {}})):
            with self.subTest(routing=label):
                result = self.validate(moves_document(live_moves), routing=routing)
                self.assertEqual(
                    result["rejected"],
                    [
                        {
                            "move_index": index,
                            "code": (
                                "unsupported_live_action"
                                if live_moves[index]["kind"] == "fragment_slices"
                                else "set_check_failed"
                            ),
                        }
                        for index in range(len(live_moves))
                    ],
                )
                self.assertEqual(
                    result["accepted"],
                    [],
                )
                ledger = [
                    json.loads(line)
                    for line in self.ledger_path.read_text(encoding="utf-8").splitlines()
                ]
                self.assertEqual(
                    [record["code"] for record in ledger if record["kind"] == "rejected"],
                    [
                        (
                            "unsupported_live_action"
                            if move["kind"] == "fragment_slices"
                            else "set_check_failed"
                        )
                        for move in live_moves
                    ],
                )
                self.ledger_path.unlink(missing_ok=True)
                inbox = self.validate(moves_document(inbox_moves), routing=routing)
                self.assertEqual(inbox["rejected"], [])
                self.assertEqual(
                    [item["move_index"] for item in inbox["accepted"]],
                    [0, 1, 2],
                )
                self.ledger_path.unlink(missing_ok=True)

    def test_cli_commands_accept_routing_option(self):
        for command in ("brief", "validate", "commit"):
            with self.subTest(command=command):
                args = macro_tick_module._build_parser().parse_args(
                    [
                        command,
                        "--allowlist",
                        str(self.allowlist_path),
                        "--routing",
                        str(self.routing_path),
                    ]
                )
                self.assertEqual(args.routing, str(self.routing_path))

    def test_invalid_routing_file_rejects_live_write_with_set_check_code(self):
        self.moves_path.write_text(
            json.dumps(
                moves_document(
                    [
                        {
                            "kind": "device_param",
                            "mode": "considered",
                            "reason": "feedback",
                            "role": "voice",
                            "device": "Grain Delay",
                            "param": "Feedback",
                            "value": 0.45,
                        }
                    ]
                )
            ),
            encoding="utf-8",
        )
        self.routing_path.write_text("{invalid", encoding="utf-8")
        result = macro_tick_module.run_validate(
            moves_path=self.moves_path,
            snapshot_path=self.snapshot_path,
            state_path=self.state_path,
            summary_path=self.summary_path,
            allowlist_path=self.allowlist_path,
            mode_path=self.mode_path,
            operator_config_path=self.operator_path,
            ledger_path=self.ledger_path,
            now_unix=1000.0,
            routing_path=self.routing_path,
        )
        self.assertEqual(
            result["rejected"],
            [{"move_index": 0, "code": "set_check_failed"}],
        )

    def test_unhashable_enum_values_are_rejected_per_move(self):
        temporary_fragment, fragment = self.create_fragment()
        self.addCleanup(temporary_fragment.cleanup)
        result = self.validate(
            moves_document(
                [
                    {
                        "kind": "cue", "mode": "considered", "reason": "invalid cue",
                        "name": [],
                    },
                    {
                        "kind": "fragment_ring", "mode": "considered", "reason": "invalid warp",
                        "slot": 0,
                        "file": fragment.relative_to(FRAGMENT_ROOT).as_posix(),
                        "warp_mode": [],
                        "pitch_coarse": 0,
                        "gain": 0.7,
                    },
                    {
                        "kind": "index_nudge", "mode": "considered", "reason": "small nudge",
                        "value": 0.05,
                    },
                ]
            )
        )
        self.assertEqual(
            [entry["code"] for entry in result["rejected"]],
            ["invalid_cue", "invalid_warp_mode"],
        )
        self.assertEqual([item["move_index"] for item in result["accepted"]], [2])

    def test_write_gate_allows_only_isolated_scratch_in_development(self):
        development = {
            "schema": MODE_SCHEMA,
            "mode": "development",
            "set_name": SET_IDENTITY,
            "scratch_authorized": True,
            "isolated": True,
            "verified": False,
            "owner_armed": False,
            "armed_set_name": None,
            "current_state": "active",
            "allowlisted_actions": [],
            "rehearsed_actions": [],
            "kill_latched": False,
        }
        self.mode_path.write_text(json.dumps(development), encoding="utf-8")
        document = moves_document(
            [
                {
                    "kind": "device_param", "mode": "considered", "reason": "scratch feedback",
                    "role": "voice", "device": "Grain Delay", "param": "Feedback", "value": 0.45,
                }
            ]
        )
        allowed = self.validate(document)
        self.assertEqual(allowed["rejected"], [])
        self.assertEqual(
            allowed["accepted"][0]["calls"][0]["tool"],
            "set_device_parameters",
        )

        development["scratch_authorized"] = False
        self.mode_path.write_text(json.dumps(development), encoding="utf-8")
        blocked = self.validate(document)
        self.assertEqual(blocked["rejected"][0]["code"], "scratch_not_owner_authorized")

    def test_fader_can_drop_without_step_but_upward_moves_stay_bounded(self):
        document = moves_document(
            [
                {
                    "kind": "fader", "mode": "considered", "reason": "emergency fade",
                    "role": "voice", "value": 0.0,
                },
                {
                    "kind": "fader", "mode": "considered", "reason": "too large a rise",
                    "role": "voice", "value": 0.56,
                },
                {
                    "kind": "fader", "mode": "considered", "reason": "above ceiling",
                    "role": "voice", "value": 0.66,
                },
            ]
        )
        result = self.validate(document)
        self.assertEqual(
            result["accepted"][0]["calls"],
            [{"tool": "set_track_volume", "args": {"track_index": 4, "volume": 0.0}}],
        )
        self.assertEqual(
            [item["code"] for item in result["rejected"]],
            ["fader_up_step_out_of_bounds", "fader_value_out_of_bounds"],
        )

    def test_allowlist_is_size_bounded_and_confined_to_docs_or_tmp(self):
        too_large = json.dumps(allowlist_document()) + (" " * 17_000)
        with self.assertRaisesRegex(MacroTickError, "document_too_large"):
            parse_allowlist_json(too_large)
        with self.assertRaisesRegex(MacroTickError, "path_outside_allowed_roots"):
            load_allowlist(REPO_ROOT / "README.md")
        example = load_allowlist("docs/dissolution-allowlist.example.json")
        self.assertEqual(example.set_identity, SET_IDENTITY)
        self.assertGreaterEqual(SNAPSHOT_MAX_BYTES, 1024 * 1024)

    def test_macro_tick_has_no_live_or_network_client_imports(self):
        source = Path(macro_tick_module.__file__)
        module = ast.parse(source.read_text(encoding="utf-8"))
        imported = []
        called = []
        for node in ast.walk(module):
            if isinstance(node, ast.Import):
                imported.extend(alias.name.split(".")[0].lower() for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imported.append((node.module or "").split(".")[0].lower())
            elif isinstance(node, ast.Call):
                function = node.func
                called.append(
                    function.id
                    if isinstance(function, ast.Name)
                    else function.attr
                    if isinstance(function, ast.Attribute)
                    else ""
                )
        forbidden = {"ableton", "mcp", "http", "urllib", "requests", "socket"}
        self.assertFalse(forbidden.intersection(imported))
        self.assertFalse(
            {
                "dispatch_live_action",
                "record_arrangement",
                "send_midi",
            }.intersection(called)
        )

    def test_invalid_snapshot_indexes_and_unknown_clip_slots_fail_closed(self):
        broken_index = snapshot()
        broken_index["tracks"][4]["track_index"] = -1
        with self.assertRaisesRegex(MacroTickError, "invalid_snapshot_track_index"):
            self.validate(
                moves_document(
                    [
                        {
                            "kind": "clip_fire", "mode": "considered", "reason": "launch",
                            "role": "drone", "clip_index": 0,
                        }
                    ]
                ),
                snap=broken_index,
            )

        missing_slots = snapshot()
        missing_slots["tracks"][0].pop("clip_slots")
        result = self.validate(
            moves_document(
                [
                    {
                        "kind": "clip_fire", "mode": "considered", "reason": "launch",
                        "role": "drone", "clip_index": 0,
                    }
                ]
            ),
            snap=missing_slots,
        )
        self.assertEqual(result["rejected"][0]["code"], "clip_state_unknown")

    def test_raw_mcp_snapshot_drives_brief_and_exact_live_call_specs(self):
        raw = raw_mcp_snapshot()
        raw_brief = build_brief(
            snapshot=raw,
            state=state(),
            summary=summary(),
            allowlist=parse_allowlist_json(json.dumps(self.allowlist_data)),
            operator_config=None,
            tick=7,
            config_path=self.config_path,
            ledger_path=self.ledger_path,
            now_unix=1000.0,
            routing=routing_document(raw),
        )
        encoded = json.dumps(raw_brief, separators=(",", ":"), allow_nan=False).encode()
        self.assertLessEqual(len(encoded), BRIEF_MAX_BYTES)
        self.assertTrue(raw_brief["set_identity_ok"])
        self.assertEqual(
            set(raw_brief["resolved_roles"]),
            set(self.allowlist_data["roles"]),
        )
        current_sends = raw_brief["current_values"]["sends"]
        self.assertEqual(
            {(item["send"], item["value"]) for item in current_sends if item["role"] == "voice"},
            {("A", 0.2), ("B", 0.3)},
        )
        current_feedback = raw_brief["current_values"]["device_params"][0]
        self.assertEqual(current_feedback["value"], 0.4)

        result = self.validate(
            moves_document(
                [
                    {
                        "kind": "device_param", "mode": "considered", "reason": "feedback",
                        "role": "voice", "device": "Grain Delay", "param": "Feedback", "value": 0.45,
                    },
                    {
                        "kind": "send", "mode": "considered", "reason": "first send",
                        "role": "voice", "send": "A", "value": 0.25,
                    },
                    {
                        "kind": "send", "mode": "considered", "reason": "second send",
                        "role": "voice", "send": "B", "value": 0.35,
                    },
                    {
                        "kind": "clip_fire", "mode": "considered", "reason": "launch",
                        "role": "drone", "clip_index": 2,
                    },
                    {
                        "kind": "tempo_follow", "mode": "considered", "reason": "computed tempo",
                    },
                ]
            ),
            snap=raw,
            routing=routing_document(raw),
        )
        role_index = {item["name"]: item["index"] for item in raw["tracks"]}
        self.assertEqual(result["rejected"], [])
        self.assertEqual(
            [item["calls"] for item in result["accepted"]],
            [
                [
                    {
                        "tool": "set_device_parameters",
                        "args": {
                            "track_index": role_index["Voice"],
                            "device_index": 2,
                            "values": {"Feedback": 0.45},
                        },
                    }
                ],
                [
                    {
                        "tool": "set_track_send",
                        "args": {
                            "track_index": role_index["Voice"],
                            "send_index": 0,
                            "value": 0.25,
                        },
                    }
                ],
                [
                    {
                        "tool": "set_track_send",
                        "args": {
                            "track_index": role_index["Voice"],
                            "send_index": 1,
                            "value": 0.35,
                        },
                    }
                ],
                [{"tool": "fire_clip", "args": {"track_index": role_index["Drone"], "clip_index": 2}}],
                [{"tool": "set_tempo", "args": {"tempo": 102.0}}],
            ],
        )

    def test_return_roles_resolve_emit_return_calls_and_appear_in_brief(self):
        allowlist = parse_allowlist_json(json.dumps(self.allowlist_data))
        resolved, missing = macro_tick_module.resolve_roles(
            self.snapshot_data, allowlist
        )
        self.assertEqual(missing, [])
        self.assertEqual(resolved["return_reverb"], 0)
        self.assertEqual(resolved["return_delay"], 1)

        result = self.validate(
            moves_document(
                [
                    {
                        "kind": "device_param",
                        "mode": "considered",
                        "reason": "shorten the reverb tail slightly",
                        "role": "return_reverb",
                        "device": "Reverb",
                        "param": "Decay Time",
                        "value": 0.45,
                    },
                    {
                        "kind": "device_param",
                        "mode": "considered",
                        "reason": "raise delay feedback modestly",
                        "role": "return_delay",
                        "device": "Delay",
                        "param": "Feedback",
                        "value": 0.2,
                    },
                ]
            ),
            snap=self.snapshot_data,
        )
        self.assertEqual(result["rejected"], [])
        self.assertEqual(
            [item["calls"][0]["args"] for item in result["accepted"]],
            [
                {
                    "track_index": 0,
                    "device_index": 0,
                    "values": {"Decay Time": 0.45},
                    "track_type": "return",
                },
                {
                    "track_index": 1,
                    "device_index": 0,
                    "values": {"Feedback": 0.2},
                    "track_type": "return",
                },
            ],
        )

        brief = build_brief(
            snapshot=self.snapshot_data,
            state=self.state_data,
            summary=self.summary_data,
            allowlist=allowlist,
            operator_config=None,
            tick=7,
            config_path=self.config_path,
            ledger_path=self.ledger_path,
            now_unix=1000.0,
            routing=self.routing_data,
        )
        current_returns = [
            item
            for item in brief["current_values"]["device_params"]
            if item["role"] in {"return_reverb", "return_delay"}
        ]
        self.assertTrue(all(item["track_type"] == "return" for item in current_returns))
        vocabulary_returns = [
            item
            for item in brief["move_vocabulary"]["device_params"]
            if item["role"] in {"return_reverb", "return_delay"}
        ]
        self.assertEqual(len(vocabulary_returns), 5)
        self.assertTrue(all(item["enabled"] for item in vocabulary_returns))
        self.assertTrue(all(item["track_type"] == "return" for item in vocabulary_returns))

    def test_return_roles_reject_non_parameter_moves(self):
        result = self.validate(
            moves_document(
                [
                    {
                        "kind": "fader",
                        "mode": "considered",
                        "reason": "return fader not allowed",
                        "role": "return_reverb",
                        "value": 0.55,
                    },
                    {
                        "kind": "send",
                        "mode": "considered",
                        "reason": "return send not allowed",
                        "role": "return_reverb",
                        "send": "A",
                        "value": 0.25,
                    },
                    {
                        "kind": "clip_fire",
                        "mode": "considered",
                        "reason": "return clip not allowed",
                        "role": "return_reverb",
                        "clip_index": 0,
                    },
                    {
                        "kind": "clip_stop",
                        "mode": "considered",
                        "reason": "return clip stop not allowed",
                        "role": "return_delay",
                        "clip_index": 0,
                    },
                    {
                        "kind": "rhythm",
                        "mode": "considered",
                        "reason": "return rhythm not allowed",
                        "role": "return_delay",
                        "clip_index": 0,
                        "rotation": "cedra",
                        "density": 0.4,
                        "phase": 0.2,
                        "length_steps": 13,
                        "steps_per_bar": 16,
                    },
                    {
                        "kind": "humanize",
                        "mode": "considered",
                        "reason": "return humanize not allowed",
                        "role": "return_delay",
                        "clip_index": 0,
                        "phase": 0.2,
                        "drift_bars": 12,
                    },
                ]
            ),
            snap=self.snapshot_data,
        )
        self.assertEqual(
            [item["code"] for item in result["rejected"]],
            ["return_track_device_params_only"] * 6,
        )

    def test_return_freeze_params_and_values_above_caps_are_rejected(self):
        freeze = self.validate(
            moves_document(
                [
                    {
                        "kind": "device_param",
                        "mode": "considered",
                        "reason": "freeze is not allowlisted",
                        "role": "return_reverb",
                        "device": "Reverb",
                        "param": "Freeze On",
                        "value": 1.0,
                    },
                    {
                        "kind": "device_param",
                        "mode": "considered",
                        "reason": "freeze is not allowlisted",
                        "role": "return_delay",
                        "device": "Delay",
                        "param": "Freeze",
                        "value": 1.0,
                    },
                ]
            ),
            snap=self.snapshot_data,
        )
        self.assertEqual(
            [item["code"] for item in freeze["rejected"]],
            ["parameter_not_allowlisted", "parameter_not_allowlisted"],
        )

        over_caps = self.validate(
            moves_document(
                [
                    {
                        "kind": "device_param",
                        "mode": "considered",
                        "reason": "above return cap",
                        "role": "return_reverb",
                        "device": "Reverb",
                        "param": "Decay Time",
                        "value": 0.51,
                    },
                    {
                        "kind": "device_param",
                        "mode": "considered",
                        "reason": "above return cap",
                        "role": "return_reverb",
                        "device": "Reverb",
                        "param": "Room Size",
                        "value": 0.81,
                    },
                    {
                        "kind": "device_param",
                        "mode": "considered",
                        "reason": "above return cap",
                        "role": "return_reverb",
                        "device": "Reverb",
                        "param": "Dry/Wet",
                        "value": 0.81,
                    },
                    {
                        "kind": "device_param",
                        "mode": "considered",
                        "reason": "above return cap",
                        "role": "return_delay",
                        "device": "Delay",
                        "param": "Feedback",
                        "value": 0.51,
                    },
                    {
                        "kind": "device_param",
                        "mode": "considered",
                        "reason": "above return cap",
                        "role": "return_delay",
                        "device": "Delay",
                        "param": "Dry/Wet",
                        "value": 0.71,
                    },
                ]
            ),
            snap=self.snapshot_data,
        )
        self.assertEqual(
            [item["code"] for item in over_caps["rejected"]],
            ["value_out_of_bounds"] * 5,
        )

    def test_missing_scene_identity_rejects_every_live_move(self):
        raw = raw_mcp_snapshot(include_identity=False)
        result = self.validate(
            moves_document(
                [
                    {
                        "kind": "device_param", "mode": "considered", "reason": "feedback",
                        "role": "voice", "device": "Grain Delay", "param": "Feedback", "value": 0.45,
                    },
                    {
                        "kind": "clip_fire", "mode": "considered", "reason": "launch",
                        "role": "drone", "clip_index": 2,
                    },
                    {
                        "kind": "index_nudge", "mode": "considered", "reason": "small nudge",
                        "value": 0.05,
                    },
                ]
            ),
            snap=raw,
            routing=routing_document(raw),
        )
        brief = build_brief(
            snapshot=raw,
            state=state(),
            summary=summary(),
            allowlist=parse_allowlist_json(json.dumps(self.allowlist_data)),
            operator_config=None,
            tick=7,
            config_path=self.config_path,
            ledger_path=self.ledger_path,
            now_unix=1000.0,
            routing=routing_document(raw),
        )
        self.assertFalse(brief["set_identity_ok"])
        self.assertEqual(
            result["rejected"],
            [
                {"move_index": 0, "code": "set_identity_mismatch"},
                {"move_index": 1, "code": "set_identity_mismatch"},
            ],
        )
        self.assertEqual(result["accepted"], [{"move_index": 2, "calls": []}])

    def test_brief_reports_room_echo_mode_and_recent_lock_escape(self):
        self.state_data["last_macro_tick_monotonic"] = 10.0
        self.state_data["self_echo"] = {
            "active": True,
            "seconds": 20.1,
            "confidence": 0.9,
        }
        self.ledger_path.write_text(
            json.dumps(
                {
                    "kind": "status",
                    "t": 12.0,
                    "event": "lock-escape",
                    "pitch_class": 4,
                    "seconds": 20.1,
                }
            )
            + "\n",
            encoding="utf-8",
        )
        brief = build_brief(
            snapshot=snapshot(),
            state=self.state_data,
            summary=summary(),
            allowlist=parse_allowlist_json(json.dumps(self.allowlist_data)),
            operator_config=None,
            tick=8,
            config_path=self.config_path,
            ledger_path=self.ledger_path,
            now_unix=1000.0,
            routing=self.routing_data,
        )
        self.assertEqual(
            brief["room"],
            {"fresh": True, "damping": 0.625, "loudness_ratio": -4.0},
        )
        self.assertEqual(
            brief["self_echo"],
            {"active": True, "seconds": 20.1, "confidence": 0.9},
        )
        self.assertEqual(brief["suggest"], "recast_pitch_set")
        self.assertEqual(brief["damping_mode"], "compensate")
        records = [
            json.loads(line)
            for line in self.ledger_path.read_text(encoding="utf-8").splitlines()
        ]
        self.assertTrue(
            any(
                record.get("event") == "damping-mode"
                and record.get("region") == "mnemosyne"
                and record.get("mode") == "compensate"
                for record in records
            )
        )

        self.state_data["last_macro_tick_monotonic"] = 13.0
        after_tick = build_brief(
            snapshot=snapshot(),
            state=self.state_data,
            summary=summary(),
            allowlist=parse_allowlist_json(json.dumps(self.allowlist_data)),
            operator_config=None,
            tick=9,
            config_path=self.config_path,
            ledger_path=self.ledger_path,
            now_unix=1001.0,
            routing=self.routing_data,
        )
        self.assertNotIn("suggest", after_tick)

    def test_pitch_recast_move_validates_class_bounds_and_creates_inbox_data(self):
        valid_move = {
            "kind": "pitch_recast",
            "mode": "considered",
            "reason": "recast the drone set",
            "pitch_classes": [1, 5, 8],
        }
        valid = self.validate(moves_document([valid_move]))
        self.assertEqual(valid["rejected"], [])
        self.assertEqual(
            valid["inbox"]["pitch_recast"],
            {"pitch_classes": [1, 5, 8]},
        )
        for pitch_classes in ([], [12], [-1], [True], [1, 1], [0, 1, 2, 3, 4, 5, 6]):
            invalid_move = dict(valid_move, pitch_classes=pitch_classes)
            result = self.validate(moves_document([invalid_move]))
            with self.subTest(pitch_classes=pitch_classes):
                self.assertEqual(
                    result["rejected"],
                    [{"move_index": 0, "code": "invalid_pitch_recast"}],
                )

    def test_end_coda_rejects_macro_writes_returns_and_automatic_silence(self):
        ended_flags = dict(self.state_data["flags"])
        ended_flags["ending"] = True
        self.state_data = state(flags=ended_flags)
        moves = moves_document(
            [
                {
                    "kind": "device_param", "mode": "considered", "reason": "feedback",
                    "role": "voice", "device": "Grain Delay", "param": "Feedback",
                    "value": 0.45,
                },
                {
                    "kind": "fragment_ring", "mode": "considered", "reason": "return",
                    "slot": 0, "file": "room.wav", "warp_mode": "Texture",
                    "pitch_coarse": 0, "gain": 0.5,
                },
                {
                    "kind": "tempo_follow", "mode": "considered", "reason": "tempo",
                },
                {
                    "kind": "text", "mode": "considered", "reason": "queue speech",
                    "entries": [{"id": "after-end", "level": "whole_line"}],
                },
                {
                    "kind": "cue", "mode": "considered", "reason": "automatic silence",
                    "name": "silence",
                },
                {
                    "kind": "index_nudge", "mode": "considered", "reason": "nudge",
                    "value": 0.05,
                },
                {
                    "kind": "palette", "mode": "cast", "reason": "rotation",
                    "layer": "choir", "rotation": "cedra",
                },
                {
                    "kind": "pitch_recast", "mode": "cast", "reason": "pitch",
                    "pitch_classes": [2, 5],
                },
            ]
        )

        result = self.validate(moves)

        self.assertEqual(result["accepted"], [])
        self.assertEqual(
            result["rejected"],
            [{"move_index": index, "code": "state_ending"} for index in range(8)],
        )
        self.assertNotIn("cue", result["inbox"])
        self.assertNotIn("text_entries", result["inbox"])
        self.assertNotIn("palettes", result["inbox"])
        self.assertNotIn("considered_nudge", result["inbox"])

    def test_macro_end_cue_requires_operator(self):
        result = self.validate(
            moves_document(
                [
                    {
                        "kind": "cue", "mode": "considered",
                        "reason": "operator-owned ending", "name": "end",
                    }
                ]
            )
        )
        self.assertEqual(
            result["rejected"],
            [{"move_index": 0, "code": "operator_cue_required"}],
        )
        self.assertNotIn("cue", result["inbox"])

    def test_macro_transition_cues_require_operator_confirmation(self):
        result = self.validate(
            moves_document(
                [
                    {
                        "kind": "cue", "mode": "considered",
                        "reason": "suggest a forward transition", "name": "next",
                    },
                    {
                        "kind": "cue", "mode": "considered",
                        "reason": "suggest a backward transition", "name": "prev",
                    },
                    {
                        "kind": "cue", "mode": "considered",
                        "reason": "queue an operator-requested line", "name": "speak",
                    },
                ]
            )
        )

        self.assertEqual(
            result["rejected"],
            [
                {"move_index": 0, "code": "operator_cue_required"},
                {"move_index": 1, "code": "operator_cue_required"},
            ],
        )
        self.assertEqual(
            result["accepted"],
            [{"move_index": 2, "calls": []}],
        )
        self.assertEqual(result["inbox"]["cue"], "speak")

    def test_raw_clip_slot_indexes_select_occupied_ring_slot(self):
        temporary_fragment, fragment = self.create_fragment()
        self.addCleanup(temporary_fragment.cleanup)
        raw = raw_mcp_snapshot()
        ring = next(track for track in raw["tracks"] if track["name"] == "Mnemosyne ring")
        ring["clip_slots"].reverse()
        result = self.validate(
            moves_document(
                [
                    {
                        "kind": "fragment_ring", "mode": "considered", "reason": "replace ring slot",
                        "slot": 0,
                        "file": fragment.relative_to(FRAGMENT_ROOT).as_posix(),
                        "warp_mode": "Texture",
                        "pitch_coarse": 0,
                        "gain": 0.7,
                    }
                ]
            ),
            snap=raw,
            routing=routing_document(raw),
        )
        calls = result["accepted"][0]["calls"]
        self.assertEqual(calls[0]["tool"], "delete_clip")
        self.assertEqual(calls[0]["args"]["clip_index"], 0)
        outside_ring = self.validate(
            moves_document(
                [
                    {
                        "kind": "fragment_ring",
                        "mode": "considered",
                        "reason": "out of ring bounds",
                        "slot": 6,
                        "file": fragment.relative_to(FRAGMENT_ROOT).as_posix(),
                        "warp_mode": "Texture",
                        "pitch_coarse": 0,
                        "gain": 0.7,
                    }
                ]
            ),
            snap=raw,
            routing=routing_document(raw),
        )
        self.assertEqual(
            outside_ring["rejected"],
            [{"move_index": 0, "code": "ring_slot_not_allowlisted"}],
        )
        outside_clip_targets = self.validate(
            moves_document(
                [
                    {
                        "kind": "clip_fire",
                        "mode": "considered",
                        "reason": "fire outside the ring",
                        "role": "mnemosyne_ring",
                        "clip_index": 6,
                    },
                    {
                        "kind": "clip_stop",
                        "mode": "considered",
                        "reason": "stop outside the ring",
                        "role": "mnemosyne_ring",
                        "clip_index": 7,
                    },
                ]
            ),
            snap=raw,
            routing=routing_document(raw),
        )
        self.assertEqual(
            outside_clip_targets["rejected"],
            [
                {"move_index": 0, "code": "ring_slot_not_allowlisted"},
                {"move_index": 1, "code": "ring_slot_not_allowlisted"},
            ],
        )

    def test_brief_without_persisted_meso_seed_does_not_block(self):
        state_without_seed = state()
        state_without_seed.pop("seed")
        raw = raw_mcp_snapshot()
        result = build_brief(
            snapshot=raw,
            state=state_without_seed,
            summary=summary(),
            allowlist=parse_allowlist_json(json.dumps(self.allowlist_data)),
            operator_config=None,
            tick=7,
            config_path=self.root / "missing-config.json",
            ledger_path=self.ledger_path,
            now_unix=1000.0,
            routing=routing_document(raw),
        )
        self.assertEqual(
            result["augury"],
            {"outcome": "unavailable", "reason": "seed_missing"},
        )

    def test_register_leap_excludes_held_pitch_class_and_falls_back_when_needed(self):
        raw_snapshot = snapshot()
        for allowed, held, expected in (
            ([4, 9], 4, [11]),
            ([4], 4, [11]),
            ([0], 4, [7]),
        ):
            with self.subTest(allowed=allowed, held=held):
                self.ledger_path.write_text("", encoding="utf-8")
                current_state = state(
                    region="auguries",
                    drone_pitch_class=held,
                    drone_allowed_pitch_classes=allowed,
                )
                brief = self.build_augury_brief(
                    "register_leap",
                    state_value=current_state,
                    lot_value=0.99,
                )
                move = brief["augury"]["prescribed_moves"][0]
                self.assertEqual(move["pitch_classes"], expected)

    def test_each_augury_rupture_prescribes_a_validatable_move(self):
        older = self.create_checked_fragment(sequence=1, created_at=10.0)
        newest = self.create_checked_fragment(sequence=2, created_at=20.0)
        raw_snapshot = snapshot()
        ring = next(
            track
            for track in raw_snapshot["tracks"]
            if track["name"] == "Mnemosyne ring"
        )
        ring["clip_slots"][0] = {"has_clip": True, "clip": {"name": "old"}}
        common_state = state(
            region="auguries",
            age_seconds=1.0,
            drone_pitch_class=2,
            drone_allowed_pitch_classes=[2, 5, 9],
        )
        fragment_state = state(
            region="auguries",
            age_seconds=1.0,
            drone_pitch_class=2,
            drone_allowed_pitch_classes=[2, 5, 9],
            fragments_ready=[older, newest],
        )

        for rupture in RUPTURES:
            with self.subTest(rupture=rupture):
                self.ledger_path.write_text("", encoding="utf-8")
                current_state = fragment_state if rupture == "lone_fragment" else common_state
                self.state_data = current_state
                brief = self.build_augury_brief(
                    rupture,
                    state_value=current_state,
                    snapshot_value=raw_snapshot,
                )
                moves = brief["augury"]["prescribed_moves"]
                self.assertEqual(len(moves), 1)
                self.assertEqual(moves[0]["mode"], "cast")
                self.assertEqual(moves[0]["augury_tick"], 7)
                if rupture == "silence":
                    self.assertEqual(moves[0]["name"], "silence")
                    self.assertIn("10 s", brief["augury"]["resume_hint"])
                elif rupture == "reveal_line":
                    self.assertEqual(moves[0]["name"], "speak")
                elif rupture == "reverse_index":
                    self.assertEqual(moves[0]["value"], -0.1)
                elif rupture == "lone_fragment":
                    self.assertEqual(moves[0]["slot"], 1)
                    self.assertEqual(moves[0]["file"], newest["path"])
                elif rupture == "register_leap":
                    self.assertEqual(moves[0]["pitch_classes"], [7, 10])

                result = self.validate(
                    moves_document(moves),
                    snap=raw_snapshot,
                )
                self.assertEqual(result["rejected"], [])
                self.assertEqual(len(result["accepted"]), 1)

        self.ledger_path.write_text("", encoding="utf-8")
        self.state_data = common_state
        wrong_tick = self.build_augury_brief(
            "reveal_line",
            state_value=common_state,
        )["augury"]["prescribed_moves"][0]
        wrong_tick["augury_tick"] = 8
        rejected = self.validate(moves_document([wrong_tick], tick=7))
        self.assertEqual(
            rejected["rejected"],
            [{"move_index": 0, "code": "augury_tick_mismatch"}],
        )

        self.ledger_path.write_text("", encoding="utf-8")
        seven_semitone = self.build_augury_brief(
            "register_leap",
            state_value=common_state,
            lot_value=0.04,
        )
        self.assertEqual(
            seven_semitone["augury"]["prescribed_moves"][0]["pitch_classes"],
            [7, 10],
        )
        self.state_data = common_state
        validated = self.validate(
            moves_document(seven_semitone["augury"]["prescribed_moves"])
        )
        self.assertEqual(validated["rejected"], [])

    def test_lone_fragment_augury_is_unavailable_without_a_checked_fragment(self):
        self.ledger_path.write_text("", encoding="utf-8")
        brief = self.build_augury_brief(
            "lone_fragment",
            state_value=state(region="auguries", fragments_ready=[]),
        )
        self.assertEqual(brief["augury"]["prescribed_moves"], [])
        self.assertEqual(brief["augury"]["unavailable_reason"], "no_ready_fragment")

    def test_lone_fragment_augury_replaces_oldest_nonplaying_ring_fragment(self):
        fragment = self.create_checked_fragment(sequence=3, created_at=20.0)
        raw_snapshot = snapshot()
        ring = next(
            track
            for track in raw_snapshot["tracks"]
            if track["name"] == "Mnemosyne ring"
        )
        ring["clip_slots"][:6] = [
            {
                "has_clip": True,
                "clip": {"name": "frag-100-1", "is_playing": True},
            },
            {
                "has_clip": True,
                "clip": {"name": "frag-200-2", "is_playing": False},
            },
            {
                "has_clip": True,
                "clip": {"name": "frag-300-3", "is_playing": False},
            },
            {
                "has_clip": True,
                "clip": {"name": "frag-400-4", "is_playing": False},
            },
            {
                "has_clip": True,
                "clip": {"name": "frag-500-5", "is_playing": False},
            },
            {
                "has_clip": True,
                "clip": {"name": "frag-600-6", "is_playing": False},
            },
        ]
        fragment_state = state(region="auguries", fragments_ready=[fragment])
        self.state_data = fragment_state
        brief = self.build_augury_brief(
            "lone_fragment",
            state_value=fragment_state,
            snapshot_value=raw_snapshot,
        )
        move = brief["augury"]["prescribed_moves"][0]
        self.assertEqual(move["slot"], 1)
        self.assertIn("replace oldest non-playing fragment", move["reason"])

        result = self.validate(moves_document([move]), snap=raw_snapshot)
        self.assertEqual(result["rejected"], [])
        calls = result["accepted"][0]["calls"]
        self.assertEqual(
            calls[0],
            {"tool": "delete_clip", "args": {"track_index": 5, "clip_index": 1}},
        )
        self.assertEqual(calls[1]["tool"], "create_audio_clip")
        self.assertEqual(calls[1]["args"]["clip_index"], 1)
        self.assertEqual(calls[2]["tool"], "set_clip_warp")

    def test_lone_fragment_augury_does_not_evict_playing_or_unknown_ring_slots(self):
        fragment = self.create_checked_fragment(sequence=4, created_at=21.0)
        raw_snapshot = snapshot()
        ring = next(
            track
            for track in raw_snapshot["tracks"]
            if track["name"] == "Mnemosyne ring"
        )
        ring["clip_slots"][:6] = [
            {
                "has_clip": True,
                "clip": {"name": "frag-100-1", "is_playing": True},
            },
            {
                "has_clip": True,
                # Missing playback state must not be treated as safe to delete.
                "clip": {"name": "frag-200-2"},
            },
            {
                "has_clip": True,
                "clip": {"name": "occupied", "is_playing": False},
            },
            {
                "has_clip": True,
                "clip": {"name": "frag-400-4", "is_playing": True},
            },
            {
                "has_clip": True,
                "clip": {"name": "frag-500-5", "is_playing": True},
            },
            {
                "has_clip": True,
                "clip": {"name": "frag-600-6", "is_playing": True},
            },
        ]
        fragment_state = state(region="auguries", fragments_ready=[fragment])
        brief = self.build_augury_brief(
            "lone_fragment",
            state_value=fragment_state,
            snapshot_value=raw_snapshot,
        )
        self.assertEqual(brief["augury"]["prescribed_moves"], [])
        self.assertEqual(
            brief["augury"]["unavailable_reason"],
            "ring_full_or_unavailable",
        )

    def test_augury_prescriptions_are_withheld_when_score_cannot_initiate(self):
        for flag, expected_reason in (
            ("ending", "ending"),
            ("frozen", "frozen"),
            ("silenced", "silenced"),
        ):
            with self.subTest(flag=flag):
                self.ledger_path.write_text("", encoding="utf-8")
                flags = dict(state()["flags"])
                flags[flag] = True
                brief = self.build_augury_brief(
                    "reveal_line",
                    state_value=state(region="auguries", flags=flags),
                )
                self.assertEqual(brief["augury"]["prescribed_moves"], [])
                self.assertEqual(
                    brief["augury"]["unavailable_reason"],
                    expected_reason,
                )

    def test_commit_records_augury_execution_or_skip_once(self):
        self.state_data = state(region="auguries")
        self.state_path.write_text(json.dumps(self.state_data), encoding="utf-8")
        brief = self.build_augury_brief(
            "reveal_line",
            tick=7,
            state_value=self.state_data,
        )
        raw_snapshot = snapshot()
        self.snapshot_path.write_text(json.dumps(raw_snapshot), encoding="utf-8")
        self.routing_path.write_text(
            json.dumps(routing_document(raw_snapshot)),
            encoding="utf-8",
        )
        self.results_path.write_text("[]", encoding="utf-8")

        self.write_moves(
            moves_document(brief["augury"]["prescribed_moves"], tick=7)
        )
        for _ in range(2):
            run_commit(
                moves_path=self.moves_path,
                results_path=self.results_path,
                snapshot_path=self.snapshot_path,
                state_path=self.state_path,
                summary_path=self.summary_path,
                allowlist_path=self.allowlist_path,
                mode_path=self.mode_path,
                operator_config_path=self.operator_path,
                ledger_path=self.ledger_path,
                macro_path=self.macro_path,
                text_queue_path=self.text_queue_path,
                now_unix=1000.0,
                routing_path=self.routing_path,
            )

        self.state_data = state(region="auguries")
        self.state_path.write_text(json.dumps(self.state_data), encoding="utf-8")
        skipped_brief = self.build_augury_brief(
            "reveal_line",
            tick=8,
            state_value=self.state_data,
        )
        self.write_moves(moves_document([], tick=8))
        for _ in range(2):
            run_commit(
                moves_path=self.moves_path,
                results_path=self.results_path,
                snapshot_path=self.snapshot_path,
                state_path=self.state_path,
                summary_path=self.summary_path,
                allowlist_path=self.allowlist_path,
                mode_path=self.mode_path,
                operator_config_path=self.operator_path,
                ledger_path=self.ledger_path,
                macro_path=self.macro_path,
                text_queue_path=self.text_queue_path,
                now_unix=1000.0,
                routing_path=self.routing_path,
            )

        records = [
            json.loads(line)
            for line in self.ledger_path.read_text(encoding="utf-8").splitlines()
        ]
        committed = [
            record
            for record in records
            if record.get("kind") == "augury"
            and record.get("outcome") in {"executed", "skipped"}
        ]
        self.assertEqual(
            [
                (record["tick"], record["outcome"], record.get("reason"))
                for record in committed
            ],
            [
                (7, "executed", None),
                (8, "skipped", "prescribed_move_not_committed"),
            ],
        )
        self.assertEqual(skipped_brief["augury"]["rupture"], "reveal_line")

    def test_tempo_follow_uses_only_computed_tempo_and_freezes_during_capture(self):
        document = moves_document(
            [{"kind": "tempo_follow", "mode": "considered", "reason": "computed step"}]
        )
        accepted = self.validate(document)
        self.assertEqual(accepted["accepted"][0]["calls"], [{"tool": "set_tempo", "args": {"tempo": 102.0}}])

        capture_flags = dict(self.state_data["flags"])
        capture_flags["capture_active"] = True
        capture_state = state(capture_active=False, flags=capture_flags)
        frozen = validate_moves(
            moves_document=document,
            snapshot=snapshot(),
            state=capture_state,
            summary=summary(),
            allowlist=parse_allowlist_json(json.dumps(self.allowlist_data)),
            mode_path=self.mode_path,
            operator_config_path=self.operator_path,
            ledger_path=self.ledger_path,
            now_unix=1000.0,
            routing=self.routing_data,
        )
        self.assertEqual(frozen["accepted"][0]["calls"], [])
        self.assertFalse(
            any(
                call["tool"] == "set_tempo"
                for accepted_move in frozen["accepted"]
                for call in accepted_move["calls"]
            )
        )

        extra_bpm = moves_document(
            [
                {
                    "kind": "tempo_follow",
                    "mode": "considered",
                    "reason": "cannot supply a BPM",
                    "bpm": 140,
                }
            ]
        )
        rejected = self.validate(extra_bpm)
        self.assertEqual(rejected["rejected"][0]["code"], "invalid_move_schema")

    def test_commit_revalidates_ending_before_tempo_text_and_silence_writes(self):
        ended_flags = dict(self.state_data["flags"])
        ended_flags["ending"] = True
        self.state_data = state(flags=ended_flags)
        self.state_path.write_text(json.dumps(self.state_data), encoding="utf-8")
        self.write_moves(
            moves_document(
                [
                    {
                        "kind": "tempo_follow", "mode": "considered", "reason": "tempo",
                    },
                    {
                        "kind": "text", "mode": "considered", "reason": "queue line",
                        "entries": [
                            {
                                "id": "coda-text",
                                "level": "whole_line",
                                "passage": "the-tyger",
                                "line": 0,
                                "mode": "considered",
                            }
                        ],
                    },
                    {
                        "kind": "cue", "mode": "considered", "reason": "silence",
                        "name": "silence",
                    },
                ]
            )
        )
        raw_snapshot = raw_mcp_snapshot()
        self.snapshot_path.write_text(json.dumps(raw_snapshot), encoding="utf-8")
        self.routing_path.write_text(
            json.dumps(routing_document(raw_snapshot)),
            encoding="utf-8",
        )
        self.results_path.write_text("[]", encoding="utf-8")

        macro = run_commit(
            moves_path=self.moves_path,
            results_path=self.results_path,
            snapshot_path=self.snapshot_path,
            state_path=self.state_path,
            summary_path=self.summary_path,
            allowlist_path=self.allowlist_path,
            mode_path=self.mode_path,
            operator_config_path=self.operator_path,
            ledger_path=self.ledger_path,
            macro_path=self.macro_path,
            text_queue_path=self.text_queue_path,
            now_unix=1000.0,
            routing_path=self.routing_path,
        )

        self.assertEqual(macro["live_bpm"], raw_snapshot["session"]["tempo"])
        self.assertNotIn("cue", macro)
        if self.text_queue_path.exists():
            queue = json.loads(self.text_queue_path.read_text(encoding="utf-8"))
            self.assertEqual(queue["entries"], [])
        ledger = [
            json.loads(line)
            for line in self.ledger_path.read_text(encoding="utf-8").splitlines()
        ]
        self.assertFalse(
            any(
                row.get("tool") == "set_tempo"
                or (row.get("proposal") or {}).get("id") == "coda-text"
                for row in ledger
            )
        )

    def test_commit_never_publishes_macro_next_or_prev_cues(self):
        self.write_moves(
            moves_document(
                [
                    {
                        "kind": "cue", "mode": "considered",
                        "reason": "suggest a forward transition", "name": "next",
                    },
                    {
                        "kind": "cue", "mode": "considered",
                        "reason": "suggest a backward transition", "name": "prev",
                    },
                ]
            )
        )
        raw_snapshot = raw_mcp_snapshot()
        self.snapshot_path.write_text(json.dumps(raw_snapshot), encoding="utf-8")
        self.routing_path.write_text(
            json.dumps(routing_document(raw_snapshot)),
            encoding="utf-8",
        )
        self.results_path.write_text("[]", encoding="utf-8")

        macro = run_commit(
            moves_path=self.moves_path,
            results_path=self.results_path,
            snapshot_path=self.snapshot_path,
            state_path=self.state_path,
            summary_path=self.summary_path,
            allowlist_path=self.allowlist_path,
            mode_path=self.mode_path,
            operator_config_path=self.operator_path,
            ledger_path=self.ledger_path,
            macro_path=self.macro_path,
            text_queue_path=self.text_queue_path,
            now_unix=1000.0,
            routing_path=self.routing_path,
        )

        self.assertNotIn("cue", macro)
        ledger = [
            json.loads(line)
            for line in self.ledger_path.read_text(encoding="utf-8").splitlines()
        ]
        self.assertEqual(
            [
                (row["code"], row.get("phase"))
                for row in ledger
                if row.get("kind") == "rejected"
            ],
            [
                ("operator_cue_required", "commit_revalidation"),
                ("operator_cue_required", "commit_revalidation"),
            ],
        )

    def test_lot_records_deterministic_quantised_fresh_frame(self):
        first = run_lot(
            tick=9,
            state_path=self.state_path,
            summary_path=self.summary_path,
            config_path=self.config_path,
            ledger_path=self.ledger_path,
            now_unix=1000.0,
        )
        expected = cast_lot(
            "fixture-seed",
            9,
            {
                "tempo": 110.0,
                "tempo_confidence": 0.9,
                "pitch_class": 4.0,
                "pitch_class_confidence": 0.9,
                "loudness": -20.0,
                "loudness_confidence": 0.8,
                "brightness": 9000.0,
                "brightness_confidence": 0.8,
                "density": 4.0,
                "density_confidence": 0.7,
                "verified_tempo_bpm": 110.0,
            },
        )
        self.assertEqual(first["value"], expected.value)
        self.assertFalse(first["seed_only"])
        record = json.loads(self.ledger_path.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(record["kind"], "lot")
        self.assertEqual(record["tick"], 9)

    def test_lot_falls_back_to_seed_only_for_stale_or_inconsistent_summary(self):
        inconsistent = summary()
        inconsistent["observed_at_unix"] = 1001.0
        self.summary_path.write_text(json.dumps(inconsistent), encoding="utf-8")
        result = run_lot(
            tick=10,
            state_path=self.state_path,
            summary_path=self.summary_path,
            config_path=self.config_path,
            ledger_path=self.ledger_path,
            now_unix=1000.0,
        )
        self.assertTrue(result["seed_only"])

    def test_brief_exposes_stalled_mic_and_withholds_stale_features(self):
        stalled_summary = summary()
        stalled_summary["fresh"] = False
        stalled_summary["sources"] = {
            "lottery_in": {
                "fresh": False,
                "stalled": True,
                "raw": {},
            }
        }
        result = build_brief(
            snapshot=snapshot(),
            state=state(),
            summary=stalled_summary,
            allowlist=parse_allowlist_json(json.dumps(self.allowlist_data)),
            operator_config=None,
            tick=7,
            config_path=self.config_path,
            ledger_path=self.ledger_path,
            now_unix=1000.0,
            routing=routing_document(snapshot()),
        )
        self.assertTrue(result["mic_stalled"])
        self.assertTrue(result["summary"]["mic_stalled"])
        self.assertFalse(result["summary"]["fresh"])
        self.assertFalse(result["summary"]["frame_available"])
        self.assertEqual(result["summary"]["accepted"], {})
        self.assertIsNone(result["room"]["damping"])

    def test_brief_is_compact_even_when_snapshot_contains_large_unrelated_payload(self):
        large_snapshot = snapshot(large=True)
        result = build_brief(
            snapshot=large_snapshot,
            state=state(),
            summary=summary(),
            allowlist=parse_allowlist_json(json.dumps(self.allowlist_data)),
            operator_config=None,
            tick=7,
            config_path=self.config_path,
            ledger_path=self.ledger_path,
            now_unix=1000.0,
            routing=routing_document(large_snapshot),
        )
        encoded = json.dumps(result, separators=(",", ":"), allow_nan=False).encode()
        self.assertLessEqual(len(encoded), BRIEF_MAX_BYTES)
        self.assertEqual(result["set_identity_ok"], True)
        self.assertEqual(result["resolved_roles"]["voice"], 4)
        self.assertTrue(result["summary"]["fresh"])
        self.assertIn("set_check", result)
        self.assertTrue(result["set_check"]["performance_ok"])
        self.assertEqual(result["set_check"]["disabled_layers"], [])
        self.assertEqual(result["set_check"]["failing_codes"], [])

    def test_brief_trims_oldest_fragment_inventory_to_remain_under_size_cap(self):
        FRAGMENT_ROOT.mkdir(parents=True, exist_ok=True)
        files = []
        for index in range(600):
            path = FRAGMENT_ROOT / f"brief-fragment-{index:03}.wav"
            path.write_bytes(b"x")
            files.append(path)
        self.addCleanup(lambda: [path.unlink(missing_ok=True) for path in files])
        brief_snapshot = snapshot()
        result = build_brief(
            snapshot=brief_snapshot,
            state=state(),
            summary=summary(),
            allowlist=parse_allowlist_json(json.dumps(self.allowlist_data)),
            operator_config=None,
            tick=7,
            config_path=self.config_path,
            ledger_path=self.ledger_path,
            now_unix=1000.0,
            routing=routing_document(brief_snapshot),
        )
        encoded = json.dumps(result, separators=(",", ":"), allow_nan=False).encode()
        self.assertLessEqual(len(encoded), BRIEF_MAX_BYTES)
        # The inventory is capped to the newest fragments before the size cap.
        self.assertLessEqual(len(result["fragments_ready"]), FRAGMENT_INVENTORY_MAX)
        self.assertLess(len(result["fragments_ready"]), len(files))

    def test_commit_writes_parser_accepted_inbox_and_increments_sequence(self):
        document = moves_document(
            [
                {
                    "kind": "index_nudge", "mode": "considered", "reason": "small turn",
                    "value": 0.05,
                },
                {
                    "kind": "palette", "mode": "cast", "reason": "new choir rotation",
                    "layer": "choir", "rotation": "cedra",
                },
                {
                    "kind": "cue", "mode": "considered", "reason": "speak now",
                    "name": "speak",
                },
                {
                    "kind": "text", "mode": "considered", "reason": "queue a line",
                    "entries": [
                        {
                            "id": "commit-text-1",
                            "tokens": ["Tyger"],
                            "level": "syllable",
                            "passage": "the-tyger",
                            "line": 0,
                            "mode": "considered",
                        }
                    ],
                },
                {
                    "kind": "tempo_follow", "mode": "considered", "reason": "computed tempo",
                },
                {
                    "kind": "pitch_recast", "mode": "cast",
                    "reason": "choose a new drone set", "pitch_classes": [2, 5, 9],
                },
            ],
            tick=8,
        )
        self.write_moves(document)
        previous = {
            "schema": "euterpe.macro-inbox/1",
            "seq": 4,
            "t_unix": 900.0,
            "live_bpm": 100.0,
            "palettes": {},
        }
        self.macro_path.write_text(json.dumps(previous), encoding="utf-8")
        raw_snapshot = raw_mcp_snapshot()
        self.snapshot_path.write_text(json.dumps(raw_snapshot), encoding="utf-8")
        self.routing_path.write_text(
            json.dumps(routing_document(raw_snapshot)),
            encoding="utf-8",
        )
        self.results_path.write_text(
            json.dumps([{"move_index": 4, "ok": True, "detail": "tempo set"}]),
            encoding="utf-8",
        )
        macro = run_commit(
            moves_path=self.moves_path,
            results_path=self.results_path,
            snapshot_path=self.snapshot_path,
            state_path=self.state_path,
            summary_path=self.summary_path,
            allowlist_path=self.allowlist_path,
            mode_path=self.mode_path,
            operator_config_path=self.operator_path,
            ledger_path=self.ledger_path,
            macro_path=self.macro_path,
            text_queue_path=self.text_queue_path,
            now_unix=1000.0,
            routing_path=self.routing_path,
        )
        parsed = parse_macro_inbox(json.dumps(macro))
        self.assertEqual(parsed.seq, 5)
        self.assertEqual(parsed.live_bpm, 102.0)
        self.assertEqual(parsed.considered_nudge, 0.05)
        self.assertEqual(parsed.rotations["choir"], "cedra")
        self.assertEqual(parsed.cue.name, "speak")
        self.assertEqual(parsed.cue.identifier, "macro-5")
        self.assertEqual(parsed.pitch_recast, (2, 5, 9))
        queue = json.loads(self.text_queue_path.read_text(encoding="utf-8"))
        self.assertEqual(queue["schema"], "euterpe.text-queue/1")
        self.assertEqual(len(queue["entries"]), 1)
        self.assertEqual(queue["entries"][0]["tokens"], ["Tyger"])
        self.assertEqual(queue["entries"][0]["id"], "commit-text-1")

    def test_commit_requires_results_for_each_live_call(self):
        self.write_moves(
            moves_document(
                [
                    {
                        "kind": "device_param", "mode": "considered", "reason": "feedback",
                        "role": "voice", "device": "Grain Delay", "param": "Feedback", "value": 0.45,
                    }
                ]
            )
        )
        self.results_path.write_text("[]", encoding="utf-8")
        with self.assertRaisesRegex(MacroTickError, "result_missing"):
            run_commit(
                moves_path=self.moves_path,
                results_path=self.results_path,
                snapshot_path=self.snapshot_path,
                state_path=self.state_path,
                summary_path=self.summary_path,
                allowlist_path=self.allowlist_path,
                mode_path=self.mode_path,
                operator_config_path=self.operator_path,
                ledger_path=self.ledger_path,
                macro_path=self.macro_path,
                text_queue_path=self.text_queue_path,
                now_unix=1000.0,
                routing_path=self.routing_path,
            )


if __name__ == "__main__":
    unittest.main()
