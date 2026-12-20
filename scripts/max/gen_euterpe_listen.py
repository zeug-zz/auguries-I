#!/usr/bin/env python3
"""Generate the deterministic Max patch for Euterpe's local feature listener."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from euterpe.score_osc import (  # noqa: E402
    CONTROL_CCS,
    CONTROL_CHANNEL,
    CUE_PORT,
    MAP_VERSION,
    MAX_FEATURE_CCS,
    NOTE_CHANNELS,
    SAMPLER_SLOT_IDS,
    SCORE_PORT,
    SLEW_SECONDS,
)


IAC_PORT_NAME = "IAC Driver Euterpe"
ALLOWED_OSC_CCS = tuple(cc for cc in CONTROL_CCS if cc not in MAX_FEATURE_CCS)
FEATURE_CC_BOUNDS = {
    102: (-120.0, 6.0),
    103: (0.0, 24000.0),
    104: (0.0, 20.0),
    105: (0.0, 1.0),
    106: (0.0, 1.0),
}
MIC_ANALYSIS_SAMPLE_RATE_HZ = 48_000.0
MIC_DC_BLOCK_CUTOFF_HZ = 20.0
# Cycling '74 documents onepole~'s low-pass coefficient as
# sin(fc * (pi / nyquist)); subtracting that low-pass from the input gives a
# complementary first-order high-pass. The patch requests 48 kHz on load.
MIC_DC_BLOCK_ONEPOLE_COEFFICIENT = math.sin(
    MIC_DC_BLOCK_CUTOFF_HZ
    * (math.pi / (MIC_ANALYSIS_SAMPLE_RATE_HZ / 2.0))
)


def _max_literal(value: float) -> str:
    formatted = f"{value:g}"
    return formatted if "." in formatted else f"{formatted}."


def _box(
    patcher: dict,
    object_id: str,
    maxclass: str,
    text: str | None,
    rect: tuple[int, int, int, int],
    *,
    inlets: int = 1,
    outlets: int = 0,
    outlettype: list[str] | None = None,
    **attributes: object,
) -> dict:
    if maxclass == "newobj" and text in {"inlet", "outlet", "meter~"}:
        maxclass = text
        text = None
    if maxclass == "newobj" and text is not None and text.startswith("line "):
        inlets, outlets, outlettype = 3, 2, ["", "bang"]
    if maxclass == "newobj" and text is not None:
        name, *arguments = text.split()
        if name in {"loadmess", "udpreceive"}:
            outlettype = [""] * outlets
        elif name == "t":
            outlettype = [
                "int" if arg.replace(".", "", 1).isdigit() else
                {"b": "bang", "i": "int", "f": "float"}.get(arg, "")
                for arg in arguments
            ]
    if maxclass == "inlet":
        attributes.setdefault(
            "index",
            1
            + sum(
                item["box"].get("maxclass") == "inlet"
                for item in patcher["boxes"]
            ),
        )
        attributes.setdefault("comment", "")
        inlets, outlets = 0, 1
    elif maxclass == "outlet":
        attributes.setdefault(
            "index",
            1
            + sum(
                item["box"].get("maxclass") == "outlet"
                for item in patcher["boxes"]
            ),
        )
        attributes.setdefault("comment", "")
        inlets, outlets = 1, 0
        outlettype = None
    if maxclass in {"flonum", "toggle"}:
        attributes.pop("value", None)
    if maxclass == "toggle" and attributes.get("parameter_enable"):
        varname = attributes.get("varname")
        if isinstance(varname, str) and "saved_attribute_attributes" not in attributes:
            attributes["saved_attribute_attributes"] = {
                "valueof": {
                    "parameter_enum": ["off", "on"],
                    "parameter_longname": varname,
                    "parameter_mmax": 1,
                    "parameter_modmode": 0,
                    "parameter_shortname": varname,
                    "parameter_type": 2,
                }
            }
    if maxclass == "button" and attributes.get("parameter_enable"):
        varname = attributes.get("varname")
        if isinstance(varname, str) and "saved_attribute_attributes" not in attributes:
            attributes["saved_attribute_attributes"] = {
                "valueof": {
                    "parameter_enum": ["off", "on"],
                    "parameter_longname": varname,
                    "parameter_mmax": 1,
                    "parameter_modmode": 0,
                    "parameter_shortname": varname,
                    "parameter_type": 2,
                }
            }
    body: dict[str, object] = {
        "id": object_id,
        "maxclass": maxclass,
        "patching_rect": list(rect),
        "numinlets": inlets,
        "numoutlets": outlets,
    }
    if outlettype is not None and outlets:
        body["outlettype"] = outlettype
    elif maxclass not in {"comment", "outlet", "mira.frame"} and outlets:
        body["outlettype"] = [""] * outlets
    if text is not None:
        body["text"] = text
    body.update(attributes)
    item = {"box": body}
    patcher["boxes"].append(item)
    return body


def _comment(
    patcher: dict,
    object_id: str,
    text: str,
    rect: tuple[int, int, int, int],
    *,
    linecount: int = 1,
) -> dict:
    attributes = {"linecount": linecount} if linecount > 1 else {}
    return _box(
        patcher,
        object_id,
        "comment",
        text,
        rect,
        inlets=1,
        outlets=0,
        **attributes,
    )


def _obj(
    patcher: dict,
    object_id: str,
    text: str,
    rect: tuple[int, int, int, int],
    *,
    inlets: int = 1,
    outlets: int = 1,
    outlettype: list[str] | None = None,
    **attributes: object,
) -> dict:
    parts = text.split()
    object_name, arguments = (parts[0], parts[1:]) if parts else ("", [])
    if object_name == "route":
        inlets = len(arguments) + 1
    elif object_name == "sel":
        inlets = len(arguments) + 1
    if object_name == "delay":
        inlets = 2
    if object_name in {"clip", "expr", "loadmess", "pack", "pak", "prepend", "route", "udpreceive"}:
        outlettype = [""] * outlets
    elif object_name == "counter":
        outlettype = ["int", "", "", "int"]
    elif object_name == "sel":
        outlettype = ["bang"] * len(arguments) + [""]
    elif object_name == "t":
        outlettype = [
            {"b": "bang", "i": "int", "f": "float"}.get(arg, "")
            for arg in arguments
        ]
    elif object_name == "delay":
        outlettype = ["bang"] * outlets
    elif object_name == "i":
        inlets, outlettype = 2, ["int"] * outlets
    elif object_name == "f":
        inlets, outlettype = 2, ["float"] * outlets
    elif object_name == "-":
        outlettype = ["int"] * outlets
    elif object_name == "+":
        outlettype = ["float"] * outlets
    if object_name in {"loadmess", "udpreceive"}:
        outlettype = [""] * outlets
    elif object_name == "t":
        outlettype = [
                "int" if arg.replace(".", "", 1).isdigit() else
                {"b": "bang", "i": "int", "f": "float"}.get(arg, "")
            for arg in arguments
        ]

    return _box(
        patcher,
        object_id,
        "newobj",
        text,
        rect,
        inlets=inlets,
        outlets=outlets,
        outlettype=outlettype if outlettype is not None else [""],
        **attributes,
    )


def _flonum(
    patcher: dict,
    object_id: str,
    rect: tuple[int, int, int, int],
    *,
    value: float,
    varname: str,
) -> dict:
    return _box(
        patcher,
        object_id,
        "flonum",
        None,
        rect,
        inlets=1,
        outlets=2,
        outlettype=["", "bang"],
        format=6,
        parameter_enable=1,
        saved_attribute_attributes={
            "valueof": {
                "parameter_invisible": 1,
                "parameter_longname": varname,
                "parameter_modmode": 0,
                "parameter_shortname": varname,
                "parameter_type": 3,
            }
        },
        varname=varname,
    )


def _wire(
    patcher: dict,
    source: str,
    outlet: int,
    destination: str,
    inlet: int = 0,
) -> None:
    patcher["lines"].append(
        {
            "patchline": {
                "source": [source, outlet],
                "destination": [destination, inlet],
            }
        }
    )


def _new_patcher(rect: tuple[int, int, int, int]) -> dict:
    return {
        "fileversion": 1,
        "appversion": {
            "major": 9,
            "minor": 2,
            "revision": 0,
            "architecture": "x64",
            "modernui": 1,
        },
        "classnamespace": "box",
        "rect": list(rect),
        "boxes": [],
        "lines": [],
    }


def _presentation_comment(
    patcher: dict,
    object_id: str,
    text: str,
    rect: tuple[int, int, int, int],
    presentation_rect: tuple[float, float, float, float],
    *,
    fontface: int | None = None,
    fontsize: float | None = None,
) -> dict:
    box = _comment(patcher, object_id, text, rect)
    box["presentation"] = 1
    box["presentation_rect"] = list(presentation_rect)
    if fontface is not None:
        box["fontface"] = fontface
    if fontsize is not None:
        box["fontsize"] = fontsize
    return box


def _mira_subpatcher() -> dict:
    patcher = _new_patcher((0, 0, 1000, 780))
    cue_controls = (
        ("prev", "obj-5", (147, 42, 30, 30), "Prev", "Prev", "Prev\n"),
        ("next", "obj-6", (200, 42, 30, 30), "Next", "Next", "Next"),
        ("denser", "obj-7", (247, 41, 30, 30), "Denser", "Denser", "Denser"),
        ("sparser", "obj-8", (289, 38, 30, 30), "Sparser", "Sparser", "Sparser"),
        ("speak", "obj-9", (332, 40, 30, 30), "Speak", "Speak\n", "Speak"),
        ("capture", "obj-10", (374, 40, 30, 30), "Capture", "Capture\n", "Capture"),
        ("silence", "obj-12", (431, 40, 30, 30), "Silence", "Silence", "Silence"),
        ("freeze", "obj-11", (481, 40, 30, 30), "Freeze", "Freeze", "Freeze"),
        ("end", "obj-4", (528, 40, 30, 30), "End", "End\n", "End"),
    )
    cue_messages = []
    for index, (cue, object_id, rect, comment, annotation, hint) in enumerate(
        cue_controls, start=1
    ):
        _box(
            patcher,
            object_id,
            "inlet",
            None,
            rect,
            inlets=0,
            outlets=1,
            outlettype=[""],
            index=index,
            comment=comment,
            annotation=annotation,
            hint=hint,
        )
        gate_id = f"mira-{cue}-press"
        _obj(
            patcher,
            gate_id,
            "sel 1",
            (20 + index * 90, 100, 50, 22),
            inlets=1,
            outlets=2,
            outlettype=["bang", ""],
        )
        _wire(patcher, object_id, 0, gate_id, 0)
        event_source = gate_id
        event_outlet = 0
        message_id = f"mira-{cue}-message"
        _box(
            patcher,
            message_id,
            "message",
            cue,
            (20 + index * 90, 135, 65, 22),
            inlets=2,
            outlets=1,
            outlettype=[""],
        )
        _wire(patcher, event_source, event_outlet, message_id, 0)
        cue_messages.append(message_id)

    _obj(
        patcher,
        "mira-cue-order",
        "t s b",
        (30, 190, 50, 22),
        inlets=1,
        outlets=2,
        outlettype=["", "bang"],
    )
    _obj(
        patcher,
        "mira-cue-sequence",
        "counter 1 2147483647",
        (120, 190, 150, 22),
        inlets=5,
        outlets=4,
        outlettype=["int", "int", "int", "int"],
    )
    _obj(
        patcher,
        "mira-cue-pack",
        "pack s i",
        (300, 190, 65, 22),
        inlets=2,
        outlets=1,
        outlettype=["list"],
    )
    _obj(
        patcher,
        "mira-cue-address",
        "prepend /euterpe/cue",
        (390, 190, 150, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    _comment(
        patcher,
        "mira-cue-osc-note",
        "pack s i → prepend /euterpe/cue sends OSC /euterpe/cue with ,si arguments.",
        (390, 225, 520, 22),
    )
    _obj(
        patcher,
        "mira-cue-sender",
        f"udpsend 127.0.0.1 {CUE_PORT}",
        (570, 190, 190, 22),
        inlets=1,
        outlets=0,
        outlettype=[],
        varname=f"mira_loopback_cue_sender_{CUE_PORT}",
    )
    for message_id in cue_messages:
        _wire(patcher, message_id, 0, "mira-cue-order", 0)
    _wire(patcher, "mira-cue-order", 1, "mira-cue-sequence", 0)
    _wire(patcher, "mira-cue-sequence", 0, "mira-cue-pack", 1)
    _wire(patcher, "mira-cue-order", 0, "mira-cue-pack", 0)
    _wire(patcher, "mira-cue-pack", 0, "mira-cue-address", 0)
    _wire(patcher, "mira-cue-address", 0, "mira-cue-sender", 0)
    return patcher


def _mira_ui(patcher: dict) -> None:
    green = [0.0, 0.8549019607843137, 0.2823529411764706, 1.0]
    live_toggle_names = (
        ("obj-12", "live.toggle", "master", (872, 37, 29, 26),
         (152.5, 168.5, 49.0, 48.0), None, None),
        ("obj-23", "live.toggle[1]", "freeze", (1372, 32.5, 29, 26),
         (312.5027539730072, 169.0, 45.5, 47.0), "Freeze", "Freeze"),
        ("obj-33", "live.toggle[2]", "silence", (1372, 73, 29, 26),
         (446.75, 169.0, 45.5, 47.0), "Silence", "Silence"),
    )
    for object_id, varname, label, rect, presentation_rect, annotation, hint in live_toggle_names:
        valueof = {
            "parameter_enum": ["off", "on"],
            "parameter_initial": [0.0],
            "parameter_longname": varname,
            "parameter_mmax": 1,
            "parameter_modmode": 0,
            "parameter_shortname": "live.toggle",
            "parameter_type": 2,
        }
        saved = {
            "activebgoncolor": {"expression": "themecolor.live_macro_assignment"},
            "valueof": valueof,
        }
        attrs: dict[str, object] = {
            "activebgoncolor": green,
            "parameter_enable": 1,
            "presentation": 1,
            "presentation_rect": list(presentation_rect),
            "saved_attribute_attributes": saved,
            "varname": varname,
        }
        if annotation is not None:
            attrs["annotation"] = annotation
            attrs["hint"] = hint
        if object_id == "obj-33":
            attrs["valuepopuplabel"] = 1
        _box(
            patcher,
            object_id,
            "live.toggle",
            None,
            rect,
            inlets=1,
            outlets=1,
            outlettype=[""],
            **attrs,
        )

    text_controls = (
        ("obj-18", "< PREV", "live.text", (987.75, 76, 56.5, 24),
         (284.7527539730072, 252, 101, 51), "live.text", True),
        ("obj-20", "NEXT >", "live.text[1]", (1047.75, 76, 56.5, 24),
         (419, 252, 101, 51), "live.text[1]", False),
        ("obj-21", "< SPARSER", "live.text[2]", (1047.75, 109, 56.5, 24),
         (284.7527539730072, 343, 101, 51), "live.text[2]", False),
        ("obj-22", "DENSER >", "live.text[3]", (987.75, 109, 56.5, 24),
         (419, 343, 101, 51), "live.text[3]", False),
    )
    for object_id, text, varname, rect, presentation_rect, parameter_name, has_inactive in text_controls:
        saved: dict[str, object] = {
            "lcdcolor": {"expression": "themecolor.live_macro_assignment"},
            "valueof": {
                "parameter_enum": ["val1", "val2"],
                "parameter_longname": varname,
                "parameter_mmax": 1,
                "parameter_modmode": 0,
                "parameter_shortname": "live.text",
                "parameter_type": 2,
            },
        }
        if has_inactive:
            saved["inactivelcdcolor"] = {"expression": "themecolor.live_play"}
        attrs = {
            "annotation": "",
            "appearance": 2,
            "lcdcolor": green,
            "maxclass": "live.text",
            "mode": 0,
            "parameter_enable": 1,
            "presentation": 1,
            "presentation_rect": list(presentation_rect),
            "saved_attribute_attributes": saved,
            "text": text,
            "varname": varname,
        }
        if has_inactive:
            attrs["inactivelcdcolor"] = [0.0, 0.8274509803921568, 0.5529411764705883, 1.0]
        _box(
            patcher,
            object_id,
            "live.text",
            text,
            rect,
            inlets=1,
            outlets=2,
            outlettype=["", ""],
            **{key: value for key, value in attrs.items() if key not in {"maxclass", "text"}},
        )

    button_controls = (
        ("obj-24", "live.button", "Speak", (1162.5, 29, 32, 33),
         (151.5, 251, 51, 52)),
        ("obj-28", "live.button[1]", "Capture", (1162.5, 69, 32, 33),
         (151.5, 342.5, 51, 52)),
        ("obj-30", "live.button[2]", "End", (1162.5, 109, 32, 33),
         (527, 415, 51, 52)),
    )
    for object_id, varname, label, rect, presentation_rect in button_controls:
        saved = {
            "activebgoncolor": {"expression": "themecolor.live_macro_assignment"},
            "bgcolor": {"expression": "themecolor.live_macro_assignment"},
            "valueof": {
                "parameter_enum": ["off", "on"],
                "parameter_longname": varname,
                "parameter_mmax": 1,
                "parameter_modmode": 0,
                "parameter_shortname": "live.button",
                "parameter_type": 2,
            },
        }
        _box(
            patcher,
            object_id,
            "live.button",
            None,
            rect,
            inlets=1,
            outlets=1,
            outlettype=[""],
            activebgoncolor=green,
            annotation=label,
            bgcolor=green,
            hint=label,
            parameter_enable=1,
            presentation=1,
            presentation_rect=list(presentation_rect),
            saved_attribute_attributes=saved,
            varname=varname,
        )

    _presentation_comment(
        patcher, "obj-11", "ON/OFF", (130, 180, 150, 20), (98, 185.5, 56, 20)
    )
    _presentation_comment(
        patcher, "obj-16", "Kleromancy Control", (919.5, 38, 213, 24),
        (144, 125, 213, 24), fontface=1, fontsize=16.0,
    )
    for object_id, label, rect, presentation_rect in (
        ("obj-6", "Chn 1/2", (135, 291, 53, 20), (103, 431, 53, 20)),
        ("obj-26", "SPEAK", (1206, 35.5, 150, 20), (105, 267, 49, 20)),
        ("obj-27", "CAPTURE", (1205.5, 76, 150, 20), (87.5, 358.5, 66, 20)),
        ("obj-29", "END", (1205.5, 116, 150, 20), (495, 436, 34, 20)),
        ("obj-31", "FREEZE", (1416, 35.5, 150, 20), (359.5027539730072, 182, 58, 20)),
        ("obj-32", "SILENCE", (1416, 76, 150, 20), (496, 183, 67, 20)),
    ):
        _presentation_comment(patcher, object_id, label, rect, presentation_rect)
    _box(
        patcher,
        "obj-4",
        "mira.frame",
        None,
        (1778, 133, 256.00000643730164, 182),
        inlets=0,
        outlets=0,
        background=1,
        color=[0.0, 0.0, 0.0, 1.0],
        ignoreclick=1,
        presentation=1,
        presentation_rect=[68.0, 103.0, 534.5055079460144, 380.0],
    )


def _parameter_metadata(patcher: dict) -> dict:
    parameters: dict[str, object] = {}
    for item in patcher["boxes"]:
        box = item["box"]
        saved = box.get("saved_attribute_attributes")
        valueof = saved.get("valueof") if isinstance(saved, dict) else None
        if box.get("parameter_enable") != 1 or not isinstance(valueof, dict):
            continue
        longname = valueof.get("parameter_longname")
        shortname = valueof.get("parameter_shortname")
        if isinstance(longname, str) and isinstance(shortname, str):
            parameters[box["id"]] = [longname, shortname, 0]
    parameters["parameterbanks"] = {
        "0": {
            "index": 0,
            "name": "",
            "parameters": ["-"] * 8,
            "buttons": ["-"] * 8,
        }
    }
    parameters["inherited_shortname"] = 1
    return parameters


def _iac_subpatcher() -> dict:
    patcher = _new_patcher((50, 50, 1840, 1360))
    _comment(
        patcher,
        "iac-note",
        f"IAC MIDI map v{MAP_VERSION} — output OFF until owner enables the Euterpe bus and MIDI-learn.",
        (20, 15, 1050, 24),
    )
    _comment(
        patcher,
        "iac-owner-check",
        f"OWNER CHECK: rename the IAC Driver bus to “Euterpe” in macOS Audio MIDI Setup; expected Max output port: {IAC_PORT_NAME}.",
        (20, 45, 1320, 24),
    )
    _comment(
        patcher,
        "score-loopback-owner-check",
        f"udpreceive {SCORE_PORT} has no documented interface-binding option and listens on all interfaces. Only the 127.0.0.1 score sender is used; OWNER CHECK: restrict access with the macOS firewall.",
        (20, 75, 1600, 38),
        linecount=2,
    )
    _comment(
        patcher,
        "mira-cue-loopback-note",
        f"Mira sends OSC /euterpe/cue ,si to 127.0.0.1:{CUE_PORT}; meso returns /eu/status ,ifiiiiiii (drone pitch class -1 = none) on {SCORE_PORT}.",
        (20, 98, 1600, 24),
    )
    _comment(
        patcher,
        "feature-cc-contract",
        "Lottery In feature CCs: loudness −120..6 dBFS, brightness 0..24000 Hz, density 0..20 onsets/s (local 1 s count), onset 0..1, salience 0..1; each scales to 0..127.",
        (20, 118, 1600, 38),
        linecount=2,
    )

    _box(
        patcher,
        "iac-toggle",
        "toggle",
        None,
        (125, 120, 24, 24),
        inlets=1,
        outlets=1,
        outlettype=["int"],
        value=0,
        parameter_enable=0,
        varname="iac_enable_toggle",
    )
    _obj(
        patcher,
        "iac-toggle-order",
        "t i i",
        (70, 155, 50, 22),
        inlets=1,
        outlets=2,
        outlettype=["int", "int"],
    )
    _obj(
        patcher,
        "iac-close-select",
        "sel 0",
        (135, 155, 50, 22),
        inlets=1,
        outlets=2,
        outlettype=["bang", ""],
    )
    _comment(
        patcher,
        "iac-toggle-label",
        "Toggle opens the one master IAC gate; closing it releases notes first.",
        (105, 123, 660, 22),
    )
    _obj(
        patcher,
        "iac-close-on-load",
        "loadmess 0",
        (200, 155, 85, 22),
        inlets=1,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        "iac-master-gate",
        "gate 1",
        (325, 155, 50, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
        varname="iac_master_gate",
    )
    _wire(patcher, "iac-toggle", 0, "iac-toggle-order", 0)
    # trigger is right-to-left: release before the master gate closes.
    _wire(patcher, "iac-toggle-order", 1, "iac-close-select", 0)
    _wire(patcher, "iac-toggle-order", 0, "iac-master-gate", 0)
    _wire(patcher, "iac-close-select", 0, "release-all", 0)
    _wire(patcher, "iac-close-on-load", 0, "iac-master-gate", 0)

    _obj(
        patcher,
        "obj-7",
        "inlet",
        (1690, 190, 45, 22),
        inlets=0,
        outlets=1,
        outlettype=["float"],
        index=len(MAX_FEATURE_CCS) + 1,
        comment="Master enable control only; never audio",
    )
    _wire(patcher, "obj-7", 0, "iac-toggle", 0)

    feature_names = {
        cc: CONTROL_CCS[cc]
        for cc in sorted(MAX_FEATURE_CCS)
    }
    feature_clips = {
        cc: f"clip {_max_literal(low)} {_max_literal(high)}"
        for cc, (low, high) in FEATURE_CC_BOUNDS.items()
    }
    feature_expressions = {}
    for cc, (low, high) in FEATURE_CC_BOUNDS.items():
        if low < 0:
            numerator = f"($f1 + {_max_literal(-low)})"
            expression = f"expr int(127. * {numerator} / {_max_literal(high - low)})"
        elif high == 1.0:
            expression = "expr int(127. * $f1)"
        else:
            expression = f"expr int(127. * $f1 / {_max_literal(high)})"
        feature_expressions[cc] = expression
    for index, cc in enumerate(sorted(MAX_FEATURE_CCS)):
        name = feature_names[cc]
        x = 20 + index * 330
        inlet_type = {
            102: "",
            103: "int",
            104: "int",
            105: "",
            106: "int",
        }[cc]
        _obj(
            patcher,
            f"feature-{name}-in",
            "inlet",
            (x, 230, 45, 22),
            inlets=0,
            outlets=1,
            outlettype=[inlet_type],
            index=index + 1,
        )
        _obj(
            patcher,
            f"feature-{name}-clip",
            feature_clips[cc],
            (x, 270, 105, 22),
            inlets=3,
            outlets=1,
            outlettype=["float"],
        )
        _obj(
            patcher,
            f"feature-{name}-scale",
            feature_expressions[cc],
            (x, 305, 210, 22),
            inlets=1,
            outlets=1,
            outlettype=["int"],
        )
        _obj(
            patcher,
            f"feature-{name}-target-order",
            "t i b",
            (x, 340, 50, 22),
            inlets=1,
            outlets=2,
            outlettype=["int", "bang"],
        )
        _obj(
            patcher,
            f"feature-{name}-slew-ms",
            "i 2000",
            (x + 75, 340, 55, 22),
            inlets=2,
            outlets=1,
            outlettype=["int"],
            varname=f"feature_{name}_slew_ms",
        )
        _obj(
            patcher,
            f"feature-{name}-target-time",
            "pack i i",
            (x, 375, 65, 22),
            inlets=2,
            outlets=1,
            outlettype=["list"],
        )
        _obj(
            patcher,
            f"feature-{name}-line",
            "line 0.",
            (x, 410, 55, 22),
            inlets=2,
            outlets=1,
            outlettype=["float"],
        )
        _obj(
            patcher,
            f"feature-{name}-int",
            "i",
            (x, 445, 35, 22),
            inlets=2,
            outlets=1,
            outlettype=["int"],
        )
        _obj(
            patcher,
            f"feature-{name}-change",
            "change",
            (x, 475, 55, 22),
            inlets=1,
            outlets=3,
            outlettype=["", "int", "int"],
        )
        _obj(
            patcher,
            f"feature-{name}-speedlim",
            "speedlim 100",
            (x, 505, 85, 22),
            inlets=2,
            outlets=1,
            outlettype=[""],
        )
        _obj(
            patcher,
            f"feature-{name}-cc-prepend",
            f"prepend {cc}",
            (x, 540, 90, 22),
            inlets=1,
            outlets=1,
            outlettype=[""],
        )
        _obj(
            patcher,
            f"feature-{name}-type-prepend",
            "prepend cc",
            (x, 575, 90, 22),
            inlets=1,
            outlets=1,
            outlettype=[""],
        )
        for source, outlet, destination, inlet in (
            (f"feature-{name}-in", 0, f"feature-{name}-clip", 0),
            (f"feature-{name}-clip", 0, f"feature-{name}-scale", 0),
            (f"feature-{name}-scale", 0, f"feature-{name}-target-order", 0),
            (f"feature-{name}-target-order", 1, f"feature-{name}-slew-ms", 0),
            (f"feature-{name}-slew-ms", 0, f"feature-{name}-target-time", 1),
            (f"feature-{name}-target-order", 0, f"feature-{name}-target-time", 0),
            (f"feature-{name}-target-time", 0, f"feature-{name}-line", 0),
            (f"feature-{name}-line", 0, f"feature-{name}-int", 0),
            (f"feature-{name}-int", 0, f"feature-{name}-change", 0),
            (f"feature-{name}-change", 0, f"feature-{name}-speedlim", 0),
            (f"feature-{name}-speedlim", 0, f"feature-{name}-cc-prepend", 0),
            (f"feature-{name}-cc-prepend", 0, f"feature-{name}-type-prepend", 0),
            (f"feature-{name}-type-prepend", 0, "normal-cc-output-gate", 1),
        ):
            _wire(patcher, source, outlet, destination, inlet)

    _obj(
        patcher,
        "normal-cc-output-gate",
        "gate 1",
        (1260, 155, 55, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
        varname="normal_cc_output_gate",
    )
    _obj(
        patcher,
        "normal-cc-open-on-load",
        "loadmess 1",
        (1260, 185, 85, 22),
        inlets=1,
        outlets=1,
        outlettype=["float"],
    )
    _wire(patcher, "normal-cc-open-on-load", 0, "normal-cc-output-gate", 0)
    _wire(patcher, "normal-cc-output-gate", 0, "iac-master-gate", 1)

    _obj(
        patcher,
        "score-receiver",
        f"udpreceive {SCORE_PORT}",
        (20, 600, 190, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
        varname="score_receiver_9002",
    )
    score_addresses = (
        "/eu/note",
        "/eu/cc",
        "/eu/slew",
        "/eu/heartbeat",
        "/eu/alloff",
        "/eu/capture",
        "/eu/status",
        "/eu/learn",
        "/eu/learn_note",
        "/eu/sampler/load",
        "/eu/sampler/slice",
    )
    _obj(
        patcher,
        "score-address-route",
        "route " + " ".join(score_addresses),
        (190, 600, 640, 22),
        inlets=1,
        outlets=len(score_addresses) + 1,
        outlettype=[""] * (len(score_addresses) + 1),
    )
    _wire(patcher, "score-receiver", 0, "score-address-route", 0)

    note_channels = tuple(NOTE_CHANNELS)
    _obj(
        patcher,
        "score-note-channel-route",
        "route " + " ".join(str(channel) for channel in note_channels),
        (190, 650, 260, 22),
        inlets=1,
        outlets=len(note_channels) + 1,
        outlettype=[""] * (len(note_channels) + 1),
    )
    _wire(patcher, "score-address-route", 0, "score-note-channel-route", 0)
    for index, channel in enumerate(note_channels):
        x = 20 + index * 275
        _obj(
            patcher,
            f"note-{channel}-unpack",
            "unpack i i",
            (x, 695, 75, 22),
            inlets=1,
            outlets=2,
            outlettype=["int", "int"],
        )
        _obj(
            patcher,
            f"note-{channel}-range-expr",
            "expr ($i1 >= 0 && $i1 <= 127 && $i2 >= 0 && $i2 <= 127)",
            (x, 730, 390, 22),
            inlets=2,
            outlets=1,
            outlettype=["int"],
        )
        _obj(
            patcher,
            f"note-{channel}-validation-order",
            "t i i",
            (x, 765, 50, 22),
            inlets=1,
            outlets=2,
            outlettype=["int", "int"],
        )
        _obj(
            patcher,
            f"note-{channel}-pack",
            "pack i i",
            (x, 800, 65, 22),
            inlets=2,
            outlets=1,
            outlettype=["list"],
        )
        _obj(
            patcher,
            f"note-{channel}-validation-gate",
            "gate 1",
            (x, 835, 55, 22),
            inlets=2,
            outlets=1,
            outlettype=[""],
        )
        _obj(
            patcher,
            f"note-{channel}-channel-prepend",
            f"prepend {channel}",
            (x, 870, 95, 22),
            inlets=1,
            outlets=1,
            outlettype=[""],
        )
        _obj(
            patcher,
            f"note-{channel}-type-prepend",
            "prepend note",
            (x, 905, 100, 22),
            inlets=1,
            outlets=1,
            outlettype=[""],
        )
        for source, outlet, destination, inlet in (
            ("score-note-channel-route", index, f"note-{channel}-unpack", 0),
            (f"note-{channel}-unpack", 1, f"note-{channel}-range-expr", 1),
            (f"note-{channel}-unpack", 1, f"note-{channel}-pack", 1),
            (f"note-{channel}-unpack", 0, f"note-{channel}-validation-order", 0),
            (f"note-{channel}-validation-order", 1, f"note-{channel}-range-expr", 0),
            (f"note-{channel}-range-expr", 0, f"note-{channel}-validation-gate", 0),
            (f"note-{channel}-validation-order", 0, f"note-{channel}-pack", 0),
            (f"note-{channel}-pack", 0, f"note-{channel}-validation-gate", 1),
            (f"note-{channel}-validation-gate", 0, f"note-{channel}-channel-prepend", 0),
            (f"note-{channel}-channel-prepend", 0, f"note-{channel}-type-prepend", 0),
            (f"note-{channel}-type-prepend", 0, "iac-master-gate", 1),
        ):
            _wire(patcher, source, outlet, destination, inlet)

    allowed_ccs = tuple(ALLOWED_OSC_CCS)
    _obj(
        patcher,
        "score-cc-map-route",
        "route " + " ".join(str(cc) for cc in allowed_ccs),
        (500, 650, 700, 22),
        inlets=1,
        outlets=len(allowed_ccs) + 1,
        outlettype=[""] * (len(allowed_ccs) + 1),
    )
    _wire(patcher, "score-address-route", 1, "score-cc-map-route", 0)
    for index, cc in enumerate(allowed_ccs):
        x = 500 + (index % 7) * 180
        y = 695 + (index // 7) * 110
        _obj(
            patcher,
            f"score-cc-{cc}-range",
            "split 0 127",
            (x, y, 75, 22),
            inlets=3,
            outlets=2,
            outlettype=["int", "int"],
        )
        _obj(
            patcher,
            f"score-cc-{cc}-prepend",
            f"prepend {cc}",
            (x, y + 35, 90, 22),
            inlets=1,
            outlets=1,
            outlettype=[""],
        )
        _obj(
            patcher,
            f"score-cc-{cc}-type-prepend",
            "prepend cc",
            (x, y + 70, 90, 22),
            inlets=1,
            outlets=1,
            outlettype=[""],
        )
        for source, outlet, destination, inlet in (
            ("score-cc-map-route", index, f"score-cc-{cc}-range", 0),
            (f"score-cc-{cc}-range", 0, f"score-cc-{cc}-prepend", 0),
            (f"score-cc-{cc}-prepend", 0, f"score-cc-{cc}-type-prepend", 0),
            (f"score-cc-{cc}-type-prepend", 0, "normal-cc-output-gate", 1),
        ):
            _wire(patcher, source, outlet, destination, inlet)

    _obj(
        patcher,
        "score-slew-map-route",
        "route " + " ".join(str(cc) for cc in CONTROL_CCS),
        (20, 980, 900, 22),
        inlets=1,
        outlets=len(CONTROL_CCS) + 1,
        outlettype=[""] * (len(CONTROL_CCS) + 1),
    )
    _wire(patcher, "score-address-route", 2, "score-slew-map-route", 0)
    for cc in sorted(MAX_FEATURE_CCS):
        name = feature_names[cc]
        index = tuple(CONTROL_CCS).index(cc)
        x = 20 + (cc - min(MAX_FEATURE_CCS)) * 330
        _obj(
            patcher,
            f"feature-{name}-slew-select",
            "sel " + " ".join(f"{seconds:g}." for seconds in SLEW_SECONDS),
            (x, 1020, 240, 22),
            inlets=1,
            outlets=len(SLEW_SECONDS) + 1,
            outlettype=["bang"] * len(SLEW_SECONDS) + [""],
        )
        _wire(patcher, "score-slew-map-route", index, f"feature-{name}-slew-select", 0)
        for slew_index, seconds in enumerate(SLEW_SECONDS):
            milliseconds = int(seconds * 1000)
            _box(
                patcher,
                f"feature-{name}-slew-ms-message-{milliseconds}",
                "message",
                str(milliseconds),
                (x + slew_index * 55, 1055, 45, 22),
                inlets=2,
                outlets=1,
                outlettype=[""],
            )
            _wire(
                patcher,
                f"feature-{name}-slew-select",
                slew_index,
                f"feature-{name}-slew-ms-message-{milliseconds}",
                0,
            )
            _wire(
                patcher,
                f"feature-{name}-slew-ms-message-{milliseconds}",
                0,
                f"feature-{name}-slew-ms",
                1,
            )

    _obj(
        patcher,
        "learn-request-unpack",
        "unpack i i",
        (20, 1090, 75, 22),
        inlets=1,
        outlets=2,
        outlettype=["int", "int"],
    )
    _obj(
        patcher,
        "learn-request-order",
        "t l l",
        (110, 1090, 45, 22),
        inlets=1,
        outlets=2,
    )
    _obj(
        patcher,
        "learn-request-store-unpack",
        "unpack i i",
        (170, 1090, 75, 22),
        inlets=1,
        outlets=2,
        outlettype=["int", "int"],
    )
    _obj(
        patcher,
        "learn-request-check-unpack",
        "unpack i i",
        (260, 1090, 75, 22),
        inlets=1,
        outlets=2,
        outlettype=["int", "int"],
    )
    allowed_cc_test = " || ".join(
        f"$i1 == {cc}" for cc in CONTROL_CCS
    )
    _obj(
        patcher,
        "learn-request-range",
        f"expr (({allowed_cc_test}) && $i2 >= 1 && $i2 <= 20)",
        (350, 1090, 700, 22),
        inlets=2,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        "learn-request-valid",
        "sel 1",
        (1070, 1090, 45, 22),
        inlets=2,
        outlets=2,
        outlettype=["bang", ""],
    )
    _obj(
        patcher,
        "learn-current-cc",
        "i 0",
        (170, 1125, 45, 22),
        inlets=2,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        "learn-current-seconds",
        "i 0",
        (230, 1125, 45, 22),
        inlets=2,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        "learn-request-start",
        "t b b b",
        (1130, 1090, 55, 22),
        inlets=1,
        outlets=3,
        outlettype=["bang", "bang", "bang"],
    )
    _obj(
        patcher,
        "learn-duration-ms",
        "expr int($i1 * 1000)",
        (230, 1160, 150, 22),
        inlets=1,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        "learn-duration-delay",
        "delay 10000",
        (390, 1160, 85, 22),
        inlets=2,
        outlets=1,
        outlettype=["bang"],
    )
    _obj(
        patcher,
        "learn-run",
        "t b b b b",
        (1220, 1090, 65, 22),
        inlets=1,
        outlets=4,
        outlettype=["bang", "bang", "bang", "bang"],
    )
    _box(
        patcher,
        "learn-timers-stop",
        "message",
        "stop",
        (1290, 1090, 45, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _box(
        patcher,
        "learn-normal-cc-close",
        "message",
        "0",
        (1345, 1090, 35, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _box(
        patcher,
        "learn-sweep-message",
        "message",
        "0, 127 1000, 0 1000",
        (1390, 1090, 150, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "learn-timers-start",
        "t b b",
        (1550, 1090, 45, 22),
        inlets=1,
        outlets=2,
        outlettype=["bang", "bang"],
    )
    _box(
        patcher,
        "learn-metro-on",
        "message",
        "1",
        (1605, 1090, 35, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "learn-sweep-metro",
        "metro 2000",
        (1650, 1090, 90, 22),
        inlets=2,
        outlets=1,
        outlettype=["bang"],
    )
    _obj(
        patcher,
        "learn-sweep-line",
        "line 0.",
        (1390, 1130, 55, 22),
        inlets=3,
        outlets=2,
        outlettype=["", "bang"],
    )
    _obj(
        patcher,
        "learn-sweep-value-order",
        "t b i",
        (1550, 1130, 45, 22),
        inlets=1,
        outlets=2,
        outlettype=["bang", "int"],
    )
    _obj(
        patcher,
        "learn-sweep-cc-store",
        "i 0",
        (1610, 1130, 45, 22),
        inlets=2,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        "learn-sweep-pack",
        "pack i i",
        (1670, 1130, 60, 22),
        inlets=2,
        outlets=1,
        outlettype=["list"],
    )
    _obj(
        patcher,
        "learn-sweep-type-prepend",
        "prepend cc",
        (1740, 1130, 90, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "learn-sweep-rate-limit",
        "speedlim 50",
        (1450, 1130, 85, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "learn-finish",
        "t b b b",
        (1220, 1170, 55, 22),
        inlets=1,
        outlets=3,
        outlettype=["bang", "bang", "bang"],
    )
    _box(
        patcher,
        "learn-normal-cc-open",
        "message",
        "1",
        (1345, 1170, 35, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _box(
        patcher,
        "learn-sweep-zero",
        "message",
        "0",
        (1390, 1170, 35, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )

    _wire(patcher, "score-address-route", 7, "learn-request-unpack", 0)
    _obj(
        patcher,
        "learn-request-pack",
        "pack i i",
        (20, 1055, 60, 22),
        inlets=2,
        outlets=1,
        outlettype=["list"],
    )
    # Keep a validated copy of the command and a separate copy for its ranges.
    _wire(patcher, "learn-request-unpack", 1, "learn-request-pack", 1)
    _wire(patcher, "learn-request-unpack", 0, "learn-request-pack", 0)
    _wire(patcher, "learn-request-pack", 0, "learn-request-order", 0)
    _wire(patcher, "learn-request-order", 1, "learn-request-store-unpack", 0)
    _wire(patcher, "learn-request-order", 0, "learn-request-check-unpack", 0)
    _wire(patcher, "learn-request-store-unpack", 0, "learn-current-cc", 1)
    _wire(patcher, "learn-request-store-unpack", 1, "learn-current-seconds", 1)
    _wire(patcher, "learn-request-check-unpack", 0, "learn-request-range", 0)
    _wire(patcher, "learn-request-check-unpack", 1, "learn-request-range", 1)
    _wire(patcher, "learn-request-range", 0, "learn-request-valid", 0)
    _wire(patcher, "learn-request-valid", 0, "learn-request-start", 0)
    _wire(patcher, "learn-request-start", 2, "learn-current-cc", 0)
    _wire(patcher, "learn-current-cc", 0, "learn-sweep-cc-store", 1)
    _wire(patcher, "learn-request-start", 1, "learn-current-seconds", 0)
    _wire(patcher, "learn-current-seconds", 0, "learn-duration-ms", 0)
    _wire(patcher, "learn-duration-ms", 0, "learn-duration-delay", 1)
    _wire(patcher, "learn-request-start", 0, "learn-run", 0)
    _wire(patcher, "learn-run", 3, "learn-timers-stop", 0)
    _wire(patcher, "learn-timers-stop", 0, "learn-sweep-metro", 0)
    _wire(patcher, "learn-timers-stop", 0, "learn-duration-delay", 0)
    _wire(patcher, "learn-timers-stop", 0, "learn-sweep-line", 0)
    _wire(patcher, "learn-run", 2, "learn-normal-cc-close", 0)
    _wire(patcher, "learn-normal-cc-close", 0, "normal-cc-output-gate", 0)
    _wire(patcher, "learn-run", 1, "learn-sweep-message", 0)
    _wire(patcher, "learn-sweep-message", 0, "learn-sweep-line", 0)
    _wire(patcher, "learn-run", 0, "learn-timers-start", 0)
    _wire(patcher, "learn-timers-start", 1, "learn-metro-on", 0)
    _wire(patcher, "learn-metro-on", 0, "learn-sweep-metro", 0)
    _wire(patcher, "learn-sweep-metro", 0, "learn-sweep-message", 0)
    _wire(patcher, "learn-timers-start", 0, "learn-duration-delay", 0)
    _wire(patcher, "learn-sweep-line", 0, "learn-sweep-rate-limit", 0)
    _wire(patcher, "learn-sweep-rate-limit", 0, "learn-sweep-value-order", 0)
    _wire(patcher, "learn-sweep-value-order", 1, "learn-sweep-pack", 1)
    _wire(patcher, "learn-sweep-value-order", 0, "learn-sweep-cc-store", 0)
    _wire(patcher, "learn-sweep-cc-store", 0, "learn-sweep-pack", 0)
    _wire(patcher, "learn-sweep-pack", 0, "learn-sweep-type-prepend", 0)
    _wire(patcher, "learn-sweep-type-prepend", 0, "iac-master-gate", 1)
    _wire(patcher, "learn-duration-delay", 0, "learn-finish", 0)
    _wire(patcher, "learn-finish", 2, "learn-timers-stop", 0)
    _wire(patcher, "learn-finish", 1, "learn-sweep-zero", 0)
    _wire(patcher, "learn-sweep-zero", 0, "learn-sweep-line", 0)
    _wire(patcher, "learn-finish", 0, "learn-normal-cc-open", 0)
    _wire(patcher, "learn-normal-cc-open", 0, "normal-cc-output-gate", 0)

    _obj(
        patcher,
        "learn-note-unpack",
        "unpack i i",
        (20, 1210, 75, 22),
        inlets=1,
        outlets=2,
        outlettype=["int", "int"],
    )
    _obj(
        patcher,
        "learn-note-channel-order",
        "t i i i",
        (70, 1245, 55, 22),
        inlets=1,
        outlets=3,
        outlettype=["int", "int", "int"],
    )
    _obj(
        patcher,
        "learn-note-range",
        "expr (($i1 == 1 || $i1 == 2 || $i1 == 3 || $i1 == 4 || $i1 == 5 || $i1 == 6) && $i2 >= 0 && $i2 <= 127)",
        (110, 1210, 650, 22),
        inlets=2,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        "learn-note-valid",
        "sel 1",
        (780, 1210, 45, 22),
        inlets=2,
        outlets=2,
        outlettype=["bang", ""],
    )
    _obj(
        patcher,
        "learn-note-on-channel",
        "i 0",
        (840, 1245, 45, 22),
        inlets=2,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        "learn-note-off-channel",
        "i 0",
        (900, 1245, 45, 22),
        inlets=2,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        "learn-note-on-pack",
        "pack i i i",
        (960, 1245, 75, 22),
        inlets=3,
        outlets=1,
        outlettype=["list"],
    )
    _obj(
        patcher,
        "learn-note-off-pack",
        "pack i i i",
        (1050, 1245, 75, 22),
        inlets=3,
        outlets=1,
        outlettype=["list"],
    )
    _obj(
        patcher,
        "learn-note-on-velocity",
        "loadmess 100",
        (960, 1280, 90, 22),
        inlets=1,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        "learn-note-off-velocity",
        "loadmess 0",
        (1050, 1280, 85, 22),
        inlets=1,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        "learn-note-on-order",
        "t l b",
        (1140, 1245, 45, 22),
        inlets=1,
        outlets=2,
    )
    _obj(
        patcher,
        "learn-note-delay",
        "delay 1000",
        (1200, 1245, 80, 22),
        inlets=2,
        outlets=1,
        outlettype=["bang"],
    )
    _obj(
        patcher,
        "learn-note-on-type-prepend",
        "prepend note",
        (1290, 1245, 95, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "learn-note-off-type-prepend",
        "prepend note",
        (1390, 1245, 95, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    _wire(patcher, "score-address-route", 8, "learn-note-unpack", 0)
    _wire(patcher, "learn-note-unpack", 0, "learn-note-channel-order", 0)
    _wire(patcher, "learn-note-unpack", 1, "learn-note-range", 1)
    _wire(patcher, "learn-note-range", 0, "learn-note-valid", 0)
    _wire(patcher, "learn-note-channel-order", 2, "learn-note-off-channel", 1)
    _wire(patcher, "learn-note-channel-order", 1, "learn-note-on-channel", 1)
    _wire(patcher, "learn-note-channel-order", 0, "learn-note-range", 0)
    _wire(patcher, "learn-note-unpack", 1, "learn-note-on-pack", 1)
    _wire(patcher, "learn-note-unpack", 1, "learn-note-off-pack", 1)
    _wire(patcher, "learn-note-on-velocity", 0, "learn-note-on-pack", 2)
    _wire(patcher, "learn-note-off-velocity", 0, "learn-note-off-pack", 2)
    _wire(patcher, "learn-note-valid", 0, "learn-note-on-channel", 0)
    _wire(patcher, "learn-note-on-channel", 0, "learn-note-on-pack", 0)
    _wire(patcher, "learn-note-on-pack", 0, "learn-note-on-order", 0)
    _wire(patcher, "learn-note-on-order", 1, "learn-note-delay", 0)
    _wire(patcher, "learn-note-on-order", 0, "learn-note-on-type-prepend", 0)
    _wire(patcher, "learn-note-delay", 0, "learn-note-off-channel", 0)
    _wire(patcher, "learn-note-off-channel", 0, "learn-note-off-pack", 0)
    _wire(patcher, "learn-note-off-pack", 0, "learn-note-off-type-prepend", 0)
    _wire(patcher, "learn-note-on-type-prepend", 0, "iac-master-gate", 1)
    _wire(patcher, "learn-note-off-type-prepend", 0, "iac-master-gate", 1)

    _obj(
        patcher,
        "score-output-route",
        "route note cc",
        (390, 1140, 100, 22),
        inlets=1,
        outlets=3,
        outlettype=["", "", ""],
    )
    _wire(patcher, "iac-master-gate", 0, "score-output-route", 0)
    _obj(
        patcher,
        "score-note-output-channel-route",
        "route " + " ".join(str(channel) for channel in note_channels),
        (20, 1190, 260, 22),
        inlets=1,
        outlets=len(note_channels) + 1,
        outlettype=[""] * (len(note_channels) + 1),
    )
    _wire(patcher, "score-output-route", 0, "score-note-output-channel-route", 0)
    for index, channel in enumerate(note_channels):
        x = 20 + index * 275
        _obj(
            patcher,
            f"note-output-{channel}-unpack",
            "unpack i i",
            (x, 1230, 75, 22),
            inlets=1,
            outlets=2,
            outlettype=["int", "int"],
        )
        _obj(
            patcher,
            f"note-output-{channel}-flush",
            "flush",
            (x, 1270, 50, 22),
            inlets=2,
            outlets=2,
            outlettype=["int", "int"],
            varname=f"held_notes_channel_{channel}",
        )
        _obj(
            patcher,
            f"note-output-{channel}-noteout",
            f'noteout "{IAC_PORT_NAME}" {channel}',
            (x + 75, 1270, 210, 22),
            inlets=3,
            outlets=0,
            outlettype=[],
        )
        _wire(patcher, "score-note-output-channel-route", index, f"note-output-{channel}-unpack", 0)
        _wire(patcher, f"note-output-{channel}-unpack", 1, f"note-output-{channel}-flush", 1)
        _wire(patcher, f"note-output-{channel}-unpack", 0, f"note-output-{channel}-flush", 0)
        _wire(patcher, f"note-output-{channel}-flush", 0, f"note-output-{channel}-noteout", 0)
        _wire(patcher, f"note-output-{channel}-flush", 1, f"note-output-{channel}-noteout", 1)

    _obj(
        patcher,
        "score-cc-unpack",
        "unpack i i",
        (500, 1190, 75, 22),
        inlets=1,
        outlets=2,
        outlettype=["int", "int"],
    )
    _obj(
        patcher,
        "score-cc-value-store",
        "i 0",
        (600, 1230, 45, 22),
        inlets=2,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        "score-cc-controller-order",
        "t b i",
        (660, 1230, 50, 22),
        inlets=1,
        outlets=2,
        outlettype=["bang", "int"],
    )
    _obj(
        patcher,
        "score-cc-channel-load",
        f"loadmess {CONTROL_CHANNEL}",
        (720, 1230, 115, 22),
        inlets=1,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        "score-cc-ctlout",
        f'ctlout "{IAC_PORT_NAME}"',
        (850, 1230, 230, 22),
        inlets=3,
        outlets=0,
        outlettype=[],
    )
    _wire(patcher, "score-output-route", 1, "score-cc-unpack", 0)
    _wire(patcher, "score-cc-unpack", 1, "score-cc-value-store", 1)
    _wire(patcher, "score-cc-unpack", 0, "score-cc-controller-order", 0)
    _wire(patcher, "score-cc-controller-order", 1, "score-cc-ctlout", 1)
    _wire(patcher, "score-cc-controller-order", 0, "score-cc-value-store", 0)
    _wire(patcher, "score-cc-value-store", 0, "score-cc-ctlout", 0)
    _wire(patcher, "score-cc-channel-load", 0, "score-cc-ctlout", 2)

    _obj(
        patcher,
        "heartbeat-order",
        "t b b",
        (950, 650, 50, 22),
        inlets=1,
        outlets=2,
        outlettype=["bang", "bang"],
    )
    _box(
        patcher,
        "heartbeat-stop",
        "message",
        "stop",
        (1020, 685, 45, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "heartbeat-delay",
        "delay 3000",
        (1090, 685, 80, 22),
        inlets=1,
        outlets=1,
        outlettype=["bang"],
        varname="meso_heartbeat_watchdog",
    )
    _wire(patcher, "score-address-route", 3, "heartbeat-order", 0)
    _wire(patcher, "heartbeat-order", 1, "heartbeat-stop", 0)
    _wire(patcher, "heartbeat-stop", 0, "heartbeat-delay", 0)
    _wire(patcher, "heartbeat-order", 0, "heartbeat-delay", 0)
    _wire(patcher, "heartbeat-delay", 0, "release-all", 0)

    _obj(
        patcher,
        "release-all",
        "t " + " ".join(["b"] * (len(note_channels) * 2 + 2)),
        (1200, 650, 300, 22),
        inlets=1,
        outlets=len(note_channels) * 2 + 2,
        outlettype=["bang"] * (len(note_channels) * 2 + 2),
        varname="release_all_notes_and_cc123",
    )
    _wire(patcher, "score-address-route", 4, "release-all", 0)
    release_targets = []
    for channel in note_channels:
        release_targets.append(f"note-output-{channel}-flush")
    for channel in note_channels:
        release_targets.append(f"alloff-{channel}-message")
    release_targets.extend(("learn-finish", "learn-note-stop"))
    for outlet, target in enumerate(release_targets):
        _wire(patcher, "release-all", outlet, target, 0)
    _box(
        patcher,
        "learn-note-stop",
        "message",
        "stop",
        (1510, 650, 45, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _wire(patcher, "learn-note-stop", 0, "learn-note-delay", 0)
    for index, channel in enumerate(note_channels):
        _box(
            patcher,
            f"alloff-{channel}-message",
            "message",
            "0",
            (1200 + index * 110, 730, 35, 22),
            inlets=2,
            outlets=1,
            outlettype=[""],
        )
        _obj(
            patcher,
            f"alloff-{channel}-ctlout",
            f'ctlout "{IAC_PORT_NAME}" 123 {channel}',
            (1200 + index * 110, 765, 230, 22),
            inlets=3,
            outlets=0,
            outlettype=[],
        )
        _wire(patcher, f"alloff-{channel}-message", 0, f"alloff-{channel}-ctlout", 0)

    _comment(
        patcher,
        "capture-task-7-stub-note",
        "Lottery In capture: 12 s rolling stereo pre-roll; /eu/capture exports at most 9 s as local 24-bit WAV (≤4 MiB) at the running DSP sample rate. Max never changes Live transport/playhead. Owner approved local writing. Requires Max 9 for v8.",
        (20, 1550, 1790, 35),
        linecount=2,
    )
    _obj(
        patcher,
        "capture-preroll-buffer",
        "buffer~ euterpe_capture_preroll 12000 2",
        (20, 1595, 285, 22),
        inlets=1,
        outlets=2,
        outlettype=["float", "bang"],
    )
    _obj(
        patcher,
        "capture-preroll-record",
        "record~ euterpe_capture_preroll 2 @loop 1 @append 1",
        (330, 1595, 270, 22),
        inlets=4,
        outlets=1,
        outlettype=["signal"],
    )
    _obj(
        patcher,
        "capture-record-on-load",
        "loadmess 1",
        (20, 1630, 80, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "capture-phase-snapshot",
        "snapshot~ 100",
        (610, 1595, 70, 22),
        inlets=2,
        outlets=1,
        outlettype=["float"],
    )
    _obj(
        patcher,
        "capture-export-buffer",
        "buffer~ euterpe_capture_export 9000 2 @filetype wave @format int24",
        (700, 1595, 430, 22),
        inlets=1,
        outlets=2,
        outlettype=["float", "bang"],
    )
    _obj(
        patcher,
        "capture-sample-rate-order",
        "t f f",
        (270, 1710, 50, 22),
        inlets=1,
        outlets=2,
        outlettype=["float", "float"],
    )
    _obj(
        patcher,
        "capture-sample-rate-valid",
        "> 0",
        (330, 1710, 35, 22),
        inlets=2,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        "capture-sample-rate-gate",
        "gate 1",
        (380, 1710, 55, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "capture-sample-rate-dispatch",
        "t f f",
        (450, 1710, 50, 22),
        inlets=1,
        outlets=2,
        outlettype=["float", "float"],
    )
    _obj(
        patcher,
        "capture-buffer-sr-prepend",
        "prepend sr",
        (510, 1710, 90, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "capture-buffer-config-order",
        "t b f",
        (610, 1740, 50, 22),
        inlets=1,
        outlets=2,
        outlettype=["bang", "float"],
    )
    _box(
        patcher,
        "capture-preroll-resize-message",
        "message",
        "setsize 12000 2",
        (680, 1740, 115, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _box(
        patcher,
        "capture-export-resize-message",
        "message",
        "setsize 9000 2",
        (810, 1740, 110, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "capture-script-samplerate-prepend",
        "prepend samplerate",
        (610, 1710, 145, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "capture-duration-prepend",
        "prepend duration",
        (700, 1310, 120, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "capture-script",
        "v8 euterpe_capture.js",
        (1150, 1595, 180, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
        varname="euterpe_capture_script",
    )
    _obj(
        patcher,
        "capture-script-route",
        "route capture resume ack busy",
        (1350, 1595, 155, 22),
        inlets=1,
        outlets=5,
        outlettype=["", "", "", "", ""],
    )
    _obj(
        patcher,
        "capture-control-defer",
        "deferlow",
        (1350, 1630, 75, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "capture-control-order",
        "t b b b",
        (1440, 1630, 55, 22),
        inlets=1,
        outlets=3,
        outlettype=["bang", "bang", "bang"],
    )
    _box(
        patcher,
        "capture-stop-record-message",
        "message",
        "0",
        (1520, 1630, 35, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _box(
        patcher,
        "capture-start-record-message",
        "message",
        "1",
        (1570, 1630, 35, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _box(
        patcher,
        "capture-begin-message",
        "message",
        "begin",
        (1620, 1630, 55, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _box(
        patcher,
        "capture-busy-message",
        "message",
        "busy",
        (1690, 1630, 45, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "capture-ack-success-unpack",
        "unpack s f",
        (1370, 1515, 80, 22),
        inlets=1,
        outlets=2,
        outlettype=["symbol", "float"],
    )
    _obj(
        patcher,
        "capture-ack-success-pack",
        "pack s f",
        (1460, 1515, 75, 22),
        inlets=2,
        outlets=1,
        outlettype=["list"],
    )
    _obj(
        patcher,
        "capture-phase-prepend",
        "prepend phase",
        (610, 1630, 110, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "capture-recording-prepend",
        "prepend recording",
        (20, 1710, 130, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    _box(
        patcher,
        "capture-written-message",
        "message",
        "written",
        (800, 1630, 60, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "capture-patch-path-request",
        "loadmess path",
        (900, 1630, 95, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "capture-thispatcher",
        "thispatcher",
        (1010, 1630, 90, 22),
        inlets=1,
        outlets=2,
        outlettype=["", "symbol"],
    )
    _obj(
        patcher,
        "capture-path-prepend",
        "prepend patchdir",
        (900, 1670, 120, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "capture-ack-address-prepend",
        "prepend /eu/captured",
        (1520, 1555, 180, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "capture-ack-sender",
        "udpsend 127.0.0.1 9004",
        (1520, 1595, 205, 22),
        inlets=1,
        outlets=0,
        outlettype=[],
        varname="capture_ack_sender_9004",
    )
    _wire(patcher, "score-address-route", 5, "capture-duration-prepend", 0)
    _wire(patcher, "capture-duration-prepend", 0, "capture-task-7-stub-outlet", 0)
    _wire(patcher, "capture-script", 0, "capture-script-route", 0)
    _wire(patcher, "capture-script-route", 0, "capture-control-defer", 0)
    _wire(patcher, "capture-control-defer", 0, "capture-control-order", 0)
    _wire(patcher, "capture-control-order", 2, "capture-phase-snapshot", 0)
    _wire(patcher, "capture-phase-snapshot", 0, "capture-phase-prepend", 0)
    _wire(patcher, "capture-phase-prepend", 0, "capture-script", 0)
    _wire(patcher, "capture-control-order", 1, "capture-stop-record-message", 0)
    _wire(patcher, "capture-stop-record-message", 0, "capture-preroll-record", 0)
    _wire(patcher, "capture-stop-record-message", 0, "capture-recording-prepend", 0)
    _wire(patcher, "capture-recording-prepend", 0, "capture-script", 0)
    _wire(patcher, "capture-control-order", 0, "capture-begin-message", 0)
    _wire(patcher, "capture-begin-message", 0, "capture-script", 0)
    _wire(patcher, "capture-script-route", 1, "capture-start-record-message", 0)
    _wire(patcher, "capture-start-record-message", 0, "capture-preroll-record", 0)
    _wire(patcher, "capture-start-record-message", 0, "capture-recording-prepend", 0)
    _wire(patcher, "capture-script-route", 2, "capture-ack-success-unpack", 0)
    _wire(patcher, "capture-ack-success-unpack", 0, "capture-ack-success-pack", 0)
    _wire(patcher, "capture-ack-success-unpack", 1, "capture-ack-success-pack", 1)
    _wire(patcher, "capture-ack-success-pack", 0, "capture-ack-address-prepend", 0)
    _wire(patcher, "capture-script-route", 3, "capture-busy-message", 0)
    _wire(patcher, "capture-busy-message", 0, "capture-ack-address-prepend", 0)
    _wire(patcher, "capture-ack-address-prepend", 0, "capture-ack-sender", 0)
    _wire(patcher, "capture-sample-rate-order", 1, "capture-sample-rate-valid", 0)
    _wire(patcher, "capture-sample-rate-valid", 0, "capture-sample-rate-gate", 0)
    _wire(patcher, "capture-sample-rate-order", 0, "capture-sample-rate-gate", 1)
    _wire(patcher, "capture-sample-rate-gate", 0, "capture-sample-rate-dispatch", 0)
    _wire(
        patcher,
        "capture-sample-rate-dispatch",
        1,
        "capture-buffer-config-order",
        0,
    )
    _wire(patcher, "capture-buffer-config-order", 1, "capture-buffer-sr-prepend", 0)
    _wire(
        patcher,
        "capture-buffer-config-order",
        0,
        "capture-preroll-resize-message",
        0,
    )
    _wire(
        patcher,
        "capture-buffer-config-order",
        0,
        "capture-export-resize-message",
        0,
    )
    _wire(patcher, "capture-buffer-sr-prepend", 0, "capture-preroll-buffer", 0)
    _wire(patcher, "capture-buffer-sr-prepend", 0, "capture-export-buffer", 0)
    _wire(
        patcher,
        "capture-preroll-resize-message",
        0,
        "capture-preroll-buffer",
        0,
    )
    _wire(
        patcher,
        "capture-export-resize-message",
        0,
        "capture-export-buffer",
        0,
    )
    _wire(
        patcher,
        "capture-sample-rate-dispatch",
        0,
        "capture-script-samplerate-prepend",
        0,
    )
    _wire(
        patcher,
        "capture-script-samplerate-prepend",
        0,
        "capture-script",
        0,
    )
    _wire(patcher, "capture-export-buffer", 1, "capture-written-message", 0)
    _wire(patcher, "capture-written-message", 0, "capture-script", 0)
    _wire(patcher, "capture-record-on-load", 0, "capture-preroll-record", 0)
    _wire(patcher, "capture-record-on-load", 0, "capture-recording-prepend", 0)
    _wire(patcher, "capture-patch-path-request", 0, "capture-thispatcher", 0)
    _wire(patcher, "capture-thispatcher", 1, "capture-path-prepend", 0)
    _wire(patcher, "capture-path-prepend", 0, "capture-script", 0)
    _wire(patcher, "capture-preroll-record", 0, "capture-phase-snapshot", 0)
    _box(
        patcher,
        "capture-task-7-stub-outlet",
        "outlet",
        None,
        (20, 1340, 45, 22),
        inlets=1,
        outlets=0,
        outlettype=[],
        comment="",
    )
    _box(
        patcher,
        "meso-status-outlet",
        "outlet",
        None,
        (20, 1380, 35, 22),
        inlets=1,
        outlets=0,
        outlettype=[],
        comment="Meso /eu/status OSC summary",
    )
    _wire(patcher, "score-address-route", 6, "meso-status-outlet", 0)

    sampler_patcher = _sampler_subpatcher()
    patcher["boxes"].append(
        {
            "box": {
                "id": "sampler-subpatch",
                "maxclass": "newobj",
                "patching_rect": [1520, 1740, 195, 22],
                "numinlets": 5,
                "numoutlets": 2,
                "outlettype": ["signal", "signal"],
                "text": "p euterpe-slice-sampler",
                "patcher": sampler_patcher,
            }
        }
    )
    _wire(patcher, "score-address-route", 9, "sampler-subpatch", 0)
    _wire(patcher, "score-address-route", 10, "sampler-subpatch", 1)
    _wire(patcher, "obj-7", 0, "sampler-subpatch", 2)
    _wire(patcher, "release-all", 0, "sampler-subpatch", 3)
    _wire(patcher, "score-address-route", 6, "sampler-subpatch", 4)
    for outlet_id, x, sampler_outlet in (
        ("sampler-left-outlet", 1620, 0),
        ("sampler-right-outlet", 1690, 1),
    ):
        _box(
            patcher,
            outlet_id,
            "outlet",
            None,
            (x, 1790, 45, 22),
            inlets=1,
            outlets=0,
            outlettype=[],
            comment="",
        )
        _wire(patcher, "sampler-subpatch", sampler_outlet, outlet_id, 0)

    return patcher


def _capture_subpatcher(iac_patcher: dict) -> dict:
    """Move the recorder into its own signal/control subpatch."""
    kept_ids = {"capture-duration-prepend", "capture-task-7-stub-outlet"}
    capture_ids = {
        item["box"]["id"]
        for item in iac_patcher["boxes"]
        if item["box"]["id"].startswith("capture-")
        and item["box"]["id"] not in kept_ids
    }
    capture_boxes = [
        item
        for item in iac_patcher["boxes"]
        if item["box"]["id"] in capture_ids
    ]
    capture_lines = []
    kept_lines = []
    for item in iac_patcher["lines"]:
        line = item["patchline"]
        source, destination = line["source"][0], line["destination"][0]
        if source in capture_ids and destination in capture_ids:
            capture_lines.append(item)
        else:
            kept_lines.append(item)
    iac_patcher["boxes"] = [
        item for item in iac_patcher["boxes"]
        if item["box"]["id"] not in capture_ids
    ]
    iac_patcher["lines"] = kept_lines

    patcher = _new_patcher((50, 50, 1840, 1840))
    patcher["boxes"].extend(capture_boxes)
    patcher["lines"].extend(capture_lines)
    for object_id, index, text, rect, outlet_type in (
        ("capture-lottery-left", 1, "inlet", (20, 1750, 55, 22), "signal"),
        ("capture-lottery-right", 2, "inlet", (90, 1750, 55, 22), "signal"),
        ("capture-control-input", 3, "inlet", (170, 1750, 45, 22), ""),
        ("capture-sample-rate", 4, "inlet", (240, 1750, 55, 22), ""),
    ):
        _obj(
            patcher,
            object_id,
            text,
            rect,
            inlets=0,
            outlets=1,
            outlettype=[outlet_type],
            index=index,
        )
    _wire(patcher, "capture-lottery-left", 0, "capture-preroll-record", 0)
    _wire(patcher, "capture-lottery-right", 0, "capture-preroll-record", 1)
    _wire(patcher, "capture-control-input", 0, "capture-script", 0)
    _wire(patcher, "capture-sample-rate", 0, "capture-sample-rate-order", 0)
    return patcher


def _sampler_subpatcher() -> dict:
    """Build the fixed-slot Max sampler and its bounded audio output graph."""
    patcher = _new_patcher((50, 50, 1900, 1600))

    inlet_specs = (
        ("sampler-load-inlet", "prepend load", ""),
        ("sampler-slice-inlet", "prepend slice", ""),
        ("sampler-master-inlet", "prepend master", "float"),
        ("sampler-alloff-inlet", "prepend alloff", ""),
        ("sampler-status-inlet", "prepend status", ""),
    )
    for index, (inlet_id, prepend_text, outlet_type) in enumerate(
        inlet_specs, start=1
    ):
        _obj(
            patcher,
            inlet_id.replace("-inlet", "-input"),
            "inlet",
            (20 + (index - 1) * 100, 20, 45, 22),
            inlets=0,
            outlets=1,
            outlettype=[outlet_type],
            **(
                {"comment": "Master enable control only; routes to the gain ramp"}
                if inlet_id == "sampler-master-inlet"
                else {}
            ),
        )
        _obj(
            patcher,
            f"{inlet_id}-prepend",
            prepend_text,
            (20 + (index - 1) * 100, 55, 105, 22),
            inlets=1,
            outlets=1,
            outlettype=[""],
        )
        _wire(
            patcher,
            inlet_id.replace("-inlet", "-input"),
            0,
            f"{inlet_id}-prepend",
            0,
        )

    _obj(
        patcher,
        "sampler-control",
        "v8 euterpe_sampler.js",
        (20, 110, 190, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
        varname="euterpe_sampler_control",
    )
    for _, inlet_id in enumerate((
        "sampler-load-inlet",
        "sampler-slice-inlet",
        "sampler-master-inlet",
        "sampler-alloff-inlet",
        "sampler-status-inlet",
    )):
        _wire(
            patcher,
            f"{inlet_id}-prepend",
            0,
            "sampler-control",
            0,
        )

    _obj(
        patcher,
        "sampler-load-patch-path",
        "loadmess path",
        (20, 150, 95, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "sampler-thispatcher",
        "thispatcher",
        (125, 150, 90, 22),
        inlets=1,
        outlets=2,
        outlettype=["", "symbol"],
    )
    _obj(
        patcher,
        "sampler-path-prepend",
        "prepend patchdir",
        (220, 150, 125, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    _wire(patcher, "sampler-load-patch-path", 0, "sampler-thispatcher", 0)
    _wire(patcher, "sampler-thispatcher", 1, "sampler-path-prepend", 0)
    _wire(patcher, "sampler-path-prepend", 0, "sampler-control", 0)

    _obj(
        patcher,
        "sampler-ack-address",
        "prepend /eu/sampler/loaded",
        (20, 190, 190, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "sampler-ack-sender",
        "udpsend 127.0.0.1 9004",
        (225, 190, 205, 22),
        inlets=1,
        outlets=0,
        outlettype=[],
        varname="sampler_ack_sender_9004",
    )
    _wire(patcher, "sampler-control", 0, "sampler-ack-address", 0)
    _wire(patcher, "sampler-ack-address", 0, "sampler-ack-sender", 0)

    slot_outputs: list[tuple[str, str, str]] = []
    for index, slot in enumerate(SAMPLER_SLOT_IDS):
        slot_slug = slot.replace("-", "_")
        buffer_name = f"euterpe_sampler_{slot_slug}"
        x = 20 + (index % 3) * 590
        y = 250 + (index // 3) * 250
        _comment(
            patcher,
            f"sampler-slot-{slot_slug}-label",
            f"{slot}: fixed buffer; one voice; trigger fade {5} ms",
            (x, y, 450, 22),
        )
        _obj(
            patcher,
            f"sampler-buffer-{slot_slug}",
            f"buffer~ {buffer_name} 1000 2",
            (x, y + 30, 265, 22),
            inlets=1,
            outlets=2,
            outlettype=["float", "bang"],
            varname=f"{slot_slug}_bounded_buffer",
        )
        _box(
            patcher,
            f"sampler-buffer-done-{slot_slug}",
            "message",
            f"bufferdone {slot}",
            (x + 280, y + 30, 190, 22),
            inlets=2,
            outlets=1,
            outlettype=[""],
        )
        _wire(
            patcher,
            f"sampler-buffer-{slot_slug}",
            1,
            f"sampler-buffer-done-{slot_slug}",
            0,
        )
        _wire(
            patcher,
            f"sampler-buffer-done-{slot_slug}",
            0,
            "sampler-control",
            0,
        )
        _obj(
            patcher,
            f"sampler-groove-{slot_slug}",
            f"groove~ {buffer_name} 2 @loop 0",
            (x, y + 65, 245, 22),
            inlets=3,
            outlets=2,
            outlettype=["signal", "signal"],
            varname=f"{slot_slug}_sampler_voice",
        )
        _obj(
            patcher,
            f"sampler-position-{slot_slug}",
            f"r {buffer_name}_position",
            (x, y + 100, 205, 22),
            inlets=1,
            outlets=1,
            outlettype=[""],
        )
        _obj(
            patcher,
            f"sampler-rate-{slot_slug}",
            f"r {buffer_name}_rate",
            (x + 220, y + 100, 170, 22),
            inlets=1,
            outlets=1,
            outlettype=[""],
        )
        _obj(
            patcher,
            f"sampler-rate-signal-{slot_slug}",
            "sig~ 0.",
            (x + 400, y + 100, 65, 22),
            inlets=1,
            outlets=1,
            outlettype=["signal"],
        )
        _obj(
            patcher,
            f"sampler-gain-{slot_slug}",
            f"r {buffer_name}_gain",
            (x, y + 135, 205, 22),
            inlets=1,
            outlets=1,
            outlettype=[""],
        )
        _obj(
            patcher,
            f"sampler-gain-line-{slot_slug}",
            "line~ 0.",
            (x + 220, y + 135, 70, 22),
            inlets=2,
            outlets=1,
            outlettype=["signal"],
        )
        _obj(
            patcher,
            f"sampler-left-multiply-{slot_slug}",
            "*~",
            (x, y + 170, 45, 22),
            inlets=2,
            outlets=1,
            outlettype=["signal"],
        )
        _obj(
            patcher,
            f"sampler-right-multiply-{slot_slug}",
            "*~",
            (x + 65, y + 170, 45, 22),
            inlets=2,
            outlets=1,
            outlettype=["signal"],
        )
        for source, outlet, destination, inlet in (
            (
                f"sampler-position-{slot_slug}",
                0,
                f"sampler-groove-{slot_slug}",
                0,
            ),
            (
                f"sampler-rate-{slot_slug}",
                0,
                f"sampler-rate-signal-{slot_slug}",
                0,
            ),
            (
                f"sampler-rate-signal-{slot_slug}",
                0,
                f"sampler-groove-{slot_slug}",
                0,
            ),
            (
                f"sampler-gain-{slot_slug}",
                0,
                f"sampler-gain-line-{slot_slug}",
                0,
            ),
            (
                f"sampler-groove-{slot_slug}",
                0,
                f"sampler-left-multiply-{slot_slug}",
                0,
            ),
            (
                f"sampler-groove-{slot_slug}",
                1,
                f"sampler-right-multiply-{slot_slug}",
                0,
            ),
            (
                f"sampler-gain-line-{slot_slug}",
                0,
                f"sampler-left-multiply-{slot_slug}",
                1,
            ),
            (
                f"sampler-gain-line-{slot_slug}",
                0,
                f"sampler-right-multiply-{slot_slug}",
                1,
            ),
        ):
            _wire(patcher, source, outlet, destination, inlet)
        slot_outputs.append(
            (
                f"sampler-left-multiply-{slot_slug}",
                f"sampler-right-multiply-{slot_slug}",
                slot,
            )
        )

    left_mix = slot_outputs[0][0]
    right_mix = slot_outputs[0][1]
    for index, (left_source, right_source, slot) in enumerate(slot_outputs[1:], start=1):
        slot_slug = slot.replace("-", "_")
        left_sum = f"sampler-left-sum-{index}"
        right_sum = f"sampler-right-sum-{index}"
        _obj(
            patcher,
            left_sum,
            "+~",
            (520 + (index % 2) * 90, 250 + (index // 2) * 75, 45, 22),
            inlets=2,
            outlets=1,
            outlettype=["signal"],
        )
        _obj(
            patcher,
            right_sum,
            "+~",
            (520 + (index % 2) * 90, 285 + (index // 2) * 75, 45, 22),
            inlets=2,
            outlets=1,
            outlettype=["signal"],
        )
        _wire(patcher, left_mix, 0, left_sum, 0)
        _wire(patcher, left_source, 0, left_sum, 1)
        _wire(patcher, right_mix, 0, right_sum, 0)
        _wire(patcher, right_source, 0, right_sum, 1)
        left_mix = left_sum
        right_mix = right_sum

    _obj(
        patcher,
        "sampler-master-gate-receive",
        "r euterpe_sampler_master_gain",
        (20, 1180, 230, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "sampler-master-gate-line",
        "line~ 0.",
        (260, 1180, 70, 22),
        inlets=2,
        outlets=1,
        outlettype=["signal"],
    )
    _obj(
        patcher,
        "sampler-master-left-multiply",
        "*~",
        (20, 1220, 45, 22),
        inlets=2,
        outlets=1,
        outlettype=["signal"],
    )
    _obj(
        patcher,
        "sampler-master-right-multiply",
        "*~",
        (90, 1220, 45, 22),
        inlets=2,
        outlets=1,
        outlettype=["signal"],
    )
    _wire(patcher, "sampler-master-gate-receive", 0, "sampler-master-gate-line", 0)
    _wire(patcher, left_mix, 0, "sampler-master-left-multiply", 0)
    _wire(patcher, right_mix, 0, "sampler-master-right-multiply", 0)
    _wire(
        patcher,
        "sampler-master-gate-line",
        0,
        "sampler-master-left-multiply",
        1,
    )
    _wire(
        patcher,
        "sampler-master-gate-line",
        0,
        "sampler-master-right-multiply",
        1,
    )
    for object_id, text, x in (
        ("sampler-output-scale-left", "*~ 0.090909", 20),
        ("sampler-output-scale-right", "*~ 0.090909", 90),
        ("sampler-output-limit-left", "clip~ -1. 1.", 20),
        ("sampler-output-limit-right", "clip~ -1. 1.", 90),
    ):
        _obj(
            patcher,
            object_id,
            text,
            (x, 1245 if "scale" in object_id else 1280, 85, 22),
            inlets=2 if object_id.startswith("sampler-output-scale") else 3,
            outlets=1,
            outlettype=["signal"],
        )
    for source, outlet, destination, inlet in (
        ("sampler-master-left-multiply", 0, "sampler-output-scale-left", 0),
        ("sampler-master-right-multiply", 0, "sampler-output-scale-right", 0),
        ("sampler-output-scale-left", 0, "sampler-output-limit-left", 0),
        ("sampler-output-scale-right", 0, "sampler-output-limit-right", 0),
    ):
        _wire(patcher, source, outlet, destination, inlet)
    for outlet_id, x, source in (
        ("sampler-audio-left-outlet", 20, "sampler-output-limit-left"),
        ("sampler-audio-right-outlet", 90, "sampler-output-limit-right"),
    ):
        _box(
            patcher,
            outlet_id,
            "outlet",
            None,
            (x, 1320, 45, 22),
            inlets=1,
            outlets=0,
            outlettype=[],
            comment="signal",
        )
        _wire(patcher, source, 0, outlet_id, 0)
    for meter_id, label, x, source in (
        ("sampler-output-left-meter", "SLICES LEFT (post-limit)", 250, "sampler-output-limit-left"),
        ("sampler-output-right-meter", "SLICES RIGHT (post-limit)", 430, "sampler-output-limit-right"),
    ):
        _obj(
            patcher,
            meter_id,
            "meter~",
            (x, 1280, 65, 22),
            inlets=1,
            outlets=1,
            outlettype=["float"],
        )
        _comment(
            patcher,
            f"{meter_id}-label",
            label,
            (x, 1304, 170, 20),
        )
        _wire(patcher, source, 0, meter_id, 0)

    _box(
        patcher,
        "sampler-peak-read-reset",
        "button",
        None,
        (620, 1280, 24, 24),
        inlets=1,
        outlets=1,
        outlettype=["bang"],
    )
    _comment(
        patcher,
        "sampler-peak-read-reset-label",
        "READ / RESET SLICES PEAK (L/R)",
        (650, 1280, 250, 22),
    )
    for channel, source, x in (
        ("left", "sampler-output-limit-left", 920),
        ("right", "sampler-output-limit-right", 1110),
    ):
        peak_id = f"sampler-output-peak-{channel}"
        print_id = f"sampler-output-peak-print-{channel}"
        _obj(
            patcher,
            peak_id,
            "peakamp~ 0",
            (x, 1280, 90, 22),
            inlets=2,
            outlets=1,
            outlettype=["float"],
        )
        _obj(
            patcher,
            print_id,
            f"print euterpe-slices-peak-{channel}",
            (x, 1320, 230, 22),
            inlets=1,
            outlets=0,
            outlettype=[],
        )
        _wire(patcher, source, 0, peak_id, 0)
        _wire(patcher, "sampler-peak-read-reset", 0, peak_id, 0)
        _wire(patcher, peak_id, 0, print_id, 0)

    _comment(
        patcher,
        "sampler-contract",
        "Fixed 11-slot sampler; bounded file bytes/duration, one voice per slot, 5 ms slice fades. Output is master/alloff gated, normalized for 11 simultaneous slots, then hard-limited before BlackHole 5–6.",
        (20, 1360, 1680, 35),
        linecount=2,
    )
    return patcher


def _add_source(patcher: dict, *, name: str, x: int, adc_text: str, adc_outlets: int,
                source_number: int, voice: bool) -> None:
    label = (
        "OUTPUT TAP (analysis only; source 1)"
        if voice
        else "LOTTERY IN MIC (source 0)"
    )
    _comment(
        patcher,
        f"{name}-heading",
        label,
        (x, 215, 520, 24),
    )
    adc_y = 250
    _obj(
        patcher,
        f"{name}-adc",
        adc_text,
        (x, adc_y, 100, 22),
        inlets=1,
        outlets=adc_outlets,
        outlettype=["signal"] * adc_outlets,
        varname=f"{name}_adc",
    )

    if voice:
        _obj(
            patcher,
            f"{name}-sum",
            "+~",
            (x, 282, 40, 22),
            inlets=2,
            outlets=1,
            outlettype=["signal"],
        )
        _obj(
            patcher,
            f"{name}-half",
            "*~ 0.5",
            (x, 312, 55, 22),
            inlets=2,
            outlets=1,
            outlettype=["signal"],
        )
        _wire(patcher, f"{name}-adc", 0, f"{name}-sum", 0)
        _wire(patcher, f"{name}-adc", 1, f"{name}-sum", 1)
        _wire(patcher, f"{name}-sum", 0, f"{name}-half", 0)
        _obj(
            patcher,
            f"{name}-input-meter",
            "meter~",
            (x + 75, 312, 65, 22),
            inlets=1,
            outlets=1,
            outlettype=["float"],
        )
        _wire(patcher, f"{name}-half", 0, f"{name}-input-meter", 0)
        signal_source = f"{name}-half"
        signal_y = 350
    else:
        _obj(
            patcher,
            f"{name}-channel-1-meter",
            "meter~",
            (x + 115, 250, 65, 22),
            inlets=1,
            outlets=1,
            outlettype=["float"],
            **(
                {"presentation": 1, "presentation_rect": [162, 430, 65, 22]}
                if name == "lottery"
                else {}
            ),
        )
        _obj(
            patcher,
            f"{name}-channel-2-meter",
            "meter~",
            (x + 190, 250, 65, 22),
            inlets=1,
            outlets=1,
            outlettype=["float"],
            **(
                {"presentation": 1, "presentation_rect": [237, 430, 65, 22]}
                if name == "lottery"
                else {}
            ),
        )
        _wire(patcher, f"{name}-adc", 0, f"{name}-channel-1-meter", 0)
        _wire(patcher, f"{name}-adc", 1, f"{name}-channel-2-meter", 0)
        _obj(
            patcher,
            f"{name}-sum",
            "+~",
            (x, 282, 40, 22),
            inlets=2,
            outlets=1,
            outlettype=["signal"],
        )
        _obj(
            patcher,
            f"{name}-half",
            "*~ 0.5",
            (x, 312, 55, 22),
            inlets=2,
            outlets=1,
            outlettype=["signal"],
        )
        _obj(
            patcher,
            f"{name}-selector",
            "selector~ 3 3",
            (x, 350, 95, 22),
            inlets=4,
            outlets=1,
            outlettype=["signal"],
            varname=f"{name}_channel_select",
        )
        _obj(
            patcher,
            f"{name}-selected-meter",
            "meter~",
            (x + 115, 350, 65, 22),
            inlets=1,
            outlets=1,
            outlettype=["float"],
        )
        for mode, label, xoffset in (
            (1, "Select channel 1", 0),
            (2, "Select channel 2", 155),
            (3, "Select sum / 2 (default)", 310),
        ):
            _box(
                patcher,
                f"{name}-select-{mode}",
                "message",
                str(mode),
                (x + xoffset, 385, 35, 22),
                inlets=2,
                outlets=1,
                outlettype=[""],
            )
            _comment(
                patcher,
                f"{name}-select-{mode}-label",
                label,
                (x + xoffset + 40, 385, 150, 22),
            )
            _wire(
                patcher,
                f"{name}-select-{mode}",
                0,
                f"{name}-selector",
                0,
            )
        _comment(
            patcher,
            f"{name}-meter-labels",
            "Ch 1 / Ch 2 / selected signal meters (display only)",
            (x + 265, 250, 300, 22),
        )
        _comment(
            patcher,
            f"{name}-selector-note",
            "selector~ 3 3 opens input 3 at load: phase-safe mono average (ch 1 + ch 2) / 2.",
            (x + 265, 282, 360, 22),
        )
        _wire(patcher, f"{name}-adc", 0, f"{name}-sum", 0)
        _wire(patcher, f"{name}-adc", 1, f"{name}-sum", 1)
        _wire(patcher, f"{name}-sum", 0, f"{name}-half", 0)
        _wire(patcher, f"{name}-adc", 0, f"{name}-selector", 1)
        _wire(patcher, f"{name}-adc", 1, f"{name}-selector", 2)
        _wire(patcher, f"{name}-half", 0, f"{name}-selector", 3)
        _wire(patcher, f"{name}-selector", 0, f"{name}-selected-meter", 0)
        signal_source = f"{name}-selector"
        signal_y = 430

    if not voice:
        _obj(
            patcher,
            f"{name}-dc-lowpass",
            f"onepole~ {MIC_DC_BLOCK_ONEPOLE_COEFFICIENT:.8g}",
            (x + 140, signal_y, 115, 22),
            inlets=1,
            outlets=1,
            outlettype=["signal"],
        )
        _obj(
            patcher,
            f"{name}-dc-highpass",
            "-~",
            (x + 265, signal_y, 40, 22),
            inlets=2,
            outlets=1,
            outlettype=["signal"],
        )
        _comment(
            patcher,
            f"{name}-dc-block-note",
            "Analysis only: selected mic minus onepole~ 20 Hz low-pass; a0 = sin(20π/24000) at 48 kHz. Blocks DC and attenuates subsonic content before pitch, brightness and RMS.",
            (x + 390, signal_y, 560, 38),
            linecount=2,
        )
        _wire(patcher, signal_source, 0, f"{name}-dc-lowpass", 0)
        _wire(patcher, signal_source, 0, f"{name}-dc-highpass", 0)
        _wire(patcher, f"{name}-dc-lowpass", 0, f"{name}-dc-highpass", 1)
        signal_source = f"{name}-dc-highpass"

    if not voice:
        _obj(
            patcher,
            f"{name}-pitch-selector",
            "selector~ 2",
            (x, signal_y, 95, 22),
            inlets=3,
            outlets=1,
            outlettype=["signal"],
            varname=f"{name}_pitch_source_select",
        )
        _wire(patcher, signal_source, 0, f"{name}-pitch-selector", 2)
        sigmund_source = f"{name}-pitch-selector"
        sigmund_x = x + 130
    else:
        sigmund_source = signal_source
        sigmund_x = x

    _obj(
        patcher,
        f"{name}-sigmund",
        "sigmund~ @npts 4096 @hop 1024 pitch env" if not voice else "sigmund~ pitch env",
        (sigmund_x, signal_y, 130, 22),
        inlets=1,
        outlets=2,
        outlettype=["float", "float"],
        varname=f"{name}_sigmund",
    )
    _obj(
        patcher,
        f"{name}-zerox",
        "zerox~",
        (x + 325, signal_y, 60, 22),
        inlets=1,
        outlets=2,
        outlettype=["signal", "signal"],
    )
    _wire(patcher, sigmund_source, 0, f"{name}-sigmund", 0)
    _wire(patcher, signal_source, 0, f"{name}-zerox", 0)

    feature_y = signal_y + 40
    _obj(
        patcher,
        f"{name}-pitch-normalize",
        r"expr ($f1 < 0.) * -1. + ($f1 >= 0.) * min(127.\, max(0.\, $f1))",
        (x, feature_y, 285, 22),
        inlets=1,
        outlets=1,
        outlettype=["float"],
    )
    _obj(
        patcher,
        f"{name}-pitch-store",
        "f -1.",
        (x, feature_y + 30, 45, 22),
        inlets=2,
        outlets=1,
        outlettype=["float"],
    )
    env_offset_default = -100.0 if voice else 0.0
    _obj(
        patcher,
        f"{name}-env-offset-add",
        f"+ {_max_literal(env_offset_default)}",
        (x + 155, feature_y, 65, 22),
        inlets=2,
        outlets=1,
        outlettype=["float"],
    )
    _obj(
        patcher,
        f"{name}-env-offset-load",
        f"loadmess {_max_literal(env_offset_default)}",
        (x + 155, feature_y + 30, 100, 22),
        inlets=1,
        outlets=1,
        outlettype=["float"],
    )
    _flonum(
        patcher,
        f"{name}-env-offset-number",
        (x + 265, feature_y + 30, 60, 22),
        value=env_offset_default,
        varname=f"{name}_env_offset",
    )
    _comment(
        patcher,
        f"{name}-env-offset-label",
        (
            "Editable env dBFS offset"
            if voice
            else "Editable RMS dBFS correction"
        ),
        (x + 330, feature_y + 30, 190, 22),
    )
    _obj(
        patcher,
        f"{name}-loudness-clip",
        "clip -120. 6.",
        (x + 155, feature_y + 60, 95, 22),
        inlets=3,
        outlets=1,
        outlettype=["float"],
    )
    _obj(
        patcher,
        f"{name}-loudness-store",
        "f -120.",
        (x + 155, feature_y + 90, 55, 22),
        inlets=2,
        outlets=1,
        outlettype=["float"],
    )
    rms_y = feature_y + 400
    _obj(
        patcher,
        f"{name}-rms-average",
        "average~ 192000 @mode rms",
        (x + 760, rms_y, 150, 22),
        inlets=1,
        outlets=1,
        outlettype=["signal"],
    )
    _obj(
        patcher,
        f"{name}-rms-snapshot",
        "snapshot~",
        (x + 760, rms_y + 30, 75, 22),
        inlets=2,
        outlets=1,
        outlettype=["float"],
    )
    _obj(
        patcher,
        f"{name}-rms-dbfs",
        r"expr 20. * log10(max($f1\, 0.000001))",
        (x + 760, rms_y + 60, 280, 22),
        inlets=1,
        outlets=1,
        outlettype=["float"],
    )
    _comment(
        patcher,
        f"{name}-rms-loudness-note",
        (
            "Output-tap loudness"
            if voice
            else "Lottery In loudness and onset reference"
        )
        + ": 125 ms RMS amplitude → 20·log10(max(RMS, 1e-6)) dBFS, clipped to -120..6.",
        (x + 760, rms_y + 90, 520, 38),
        linecount=2,
    )
    _obj(
        patcher,
        f"{name}-env-dbfs-store",
        "f -120.",
        (x + 265, feature_y + 90, 55, 22),
        inlets=2,
        outlets=1,
        outlettype=["float"],
    )
    _flonum(
        patcher,
        f"{name}-env-dbfs-display",
        (x + 265, feature_y + 120, 60, 22),
        value=-120.0,
        varname=f"{name}_env_dbfs_display",
    )
    _obj(
        patcher,
        f"{name}-env-dbfs-display-load",
        "loadmess -120.",
        (x + 330, feature_y + 150, 105, 22),
        inlets=1,
        outlets=1,
        outlettype=["float"],
    )
    _comment(
        patcher,
        f"{name}-env-dbfs-display-label",
        "dBFS (display only)",
        (x + 330, feature_y + 120, 190, 22),
    )
    _wire(patcher, f"{name}-sigmund", 0, f"{name}-pitch-normalize", 0)
    _wire(patcher, f"{name}-pitch-normalize", 0, f"{name}-pitch-store", 1)
    if voice:
        _wire(patcher, f"{name}-sigmund", 1, f"{name}-env-offset-add", 0)
    else:
        _wire(patcher, f"{name}-rms-dbfs", 0, f"{name}-env-offset-add", 0)
    _wire(patcher, f"{name}-env-offset-load", 0, f"{name}-env-offset-number", 0)
    _wire(patcher, f"{name}-env-offset-number", 0, f"{name}-env-offset-add", 1)
    if not voice:
        _wire(patcher, f"{name}-env-offset-add", 0, f"{name}-loudness-clip", 0)
    _wire(patcher, f"{name}-env-offset-add", 0, f"{name}-env-dbfs-store", 1)
    _wire(
        patcher,
        f"{name}-env-dbfs-display-load",
        0,
        f"{name}-env-dbfs-display",
        0,
    )
    _wire(patcher, f"{name}-loudness-clip", 0, f"{name}-loudness-store", 1)

    onset_y = feature_y + 135
    _obj(
        patcher,
        f"{name}-onset-frame-order",
        "t f b",
        (x + 155, onset_y, 55, 22),
        inlets=1,
        outlets=2,
        outlettype=["float", "bang"],
    )
    _obj(
        patcher,
        f"{name}-onset-floor",
        "f -120.",
        (x + 155, onset_y + 30, 45, 22),
        inlets=2,
        outlets=1,
        outlettype=["float"],
    )
    _flonum(
        patcher,
        f"{name}-onset-threshold-number",
        (x + 260, onset_y, 60, 22),
        value=6.0,
        varname=f"{name}_onset_rise_db",
    )
    _obj(
        patcher,
        f"{name}-onset-threshold-load",
        "loadmess 6.",
        (x + 260, onset_y + 30, 90, 22),
        inlets=1,
        outlets=1,
        outlettype=["float"],
    )
    _comment(
        patcher,
        f"{name}-onset-threshold-label",
        "Editable rise dB (default 6)",
        (x + 325, onset_y, 210, 22),
    )
    _obj(
        patcher,
        f"{name}-onset-env-order",
        "t f f",
        (x + 155, onset_y + 60, 50, 22),
        inlets=1,
        outlets=2,
        outlettype=["float", "float"],
    )
    _obj(
        patcher,
        f"{name}-onset-current",
        "f -120.",
        (x + 155, onset_y + 90, 55, 22),
        inlets=2,
        outlets=1,
        outlettype=["float"],
    )
    _obj(
        patcher,
        f"{name}-onset-detect-order",
        "t f b",
        (x + 225, onset_y + 60, 50, 22),
        inlets=1,
        outlets=2,
        outlettype=["float", "bang"],
    )
    _obj(
        patcher,
        f"{name}-onset-detect-inputs",
        "pack f f f",
        (x + 225, onset_y + 90, 100, 22),
        inlets=3,
        outlets=1,
        outlettype=["list"],
    )
    _obj(
        patcher,
        f"{name}-onset-rise-test",
        "expr ($f1 - $f2) > $f3",
        (x + 225, onset_y + 120, 180, 22),
        inlets=3,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        f"{name}-onset-floor-inputs",
        "pack f f",
        (x + 445, onset_y + 60, 75, 22),
        inlets=2,
        outlets=1,
        outlettype=["list"],
    )
    _obj(
        patcher,
        f"{name}-onset-floor-next",
        r"expr min($f1\, $f2 + 1.)",
        (x + 445, onset_y + 90, 180, 22),
        inlets=2,
        outlets=1,
        outlettype=["float"],
    )
    _comment(
        patcher,
        f"{name}-onset-floor-label",
        "Floor follows falls immediately and rises 1 dB per 125 ms frame; onset resets it to the current envelope.",
        (x + 645, onset_y + 90, 430, 38),
        linecount=2,
    )
    _obj(
        patcher,
        f"{name}-onset-select",
        "sel 1",
        (x + 225, onset_y + 150, 50, 22),
        inlets=1,
        outlets=2,
        outlettype=["bang", ""],
    )
    _box(
        patcher,
        f"{name}-onset-one",
        "message",
        "1",
        (x + 225, onset_y + 180, 35, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        f"{name}-onset-hold",
        "speedlim 80",
        (x + 225, onset_y + 210, 80, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        f"{name}-onset-latch",
        "i 0",
        (x + 225, onset_y + 240, 45, 22),
        inlets=2,
        outlets=1,
        outlettype=["int"],
        varname=f"{name}_onset_latch",
    )
    _wire(patcher, f"{name}-env-offset-add", 0, f"{name}-onset-env-order", 0)
    _wire(patcher, f"{name}-onset-env-order", 1, f"{name}-onset-current", 1)
    _wire(patcher, f"{name}-onset-env-order", 0, f"{name}-onset-detect-order", 0)
    _wire(patcher, f"{name}-onset-detect-order", 1, f"{name}-onset-floor", 0)
    _wire(patcher, f"{name}-onset-floor", 0, f"{name}-onset-detect-inputs", 1)
    _wire(patcher, f"{name}-onset-detect-order", 0, f"{name}-onset-detect-inputs", 0)
    _wire(patcher, f"{name}-onset-threshold-load", 0, f"{name}-onset-threshold-number", 0)
    _wire(patcher, f"{name}-onset-threshold-number", 0, f"{name}-onset-detect-inputs", 2)
    _wire(patcher, f"{name}-onset-detect-inputs", 0, f"{name}-onset-rise-test", 0)
    _wire(patcher, f"{name}-onset-frame-order", 1, f"{name}-onset-floor", 0)
    _wire(patcher, f"{name}-onset-frame-order", 0, f"{name}-onset-floor-inputs", 0)
    _wire(patcher, f"{name}-onset-floor", 0, f"{name}-onset-floor-inputs", 1)
    _wire(patcher, f"{name}-onset-floor-inputs", 0, f"{name}-onset-floor-next", 0)
    _wire(patcher, f"{name}-onset-floor-next", 0, f"{name}-onset-floor", 1)
    _wire(patcher, f"{name}-onset-select", 0, f"{name}-onset-current", 0)
    _wire(patcher, f"{name}-onset-current", 0, f"{name}-onset-floor", 1)
    _wire(
        patcher,
        f"{name}-onset-rise-test",
        0,
        f"{name}-onset-select",
        0,
    )
    _wire(patcher, f"{name}-onset-select", 0, f"{name}-onset-one", 0)
    _wire(patcher, f"{name}-onset-one", 0, f"{name}-onset-hold", 0)
    _wire(patcher, f"{name}-onset-hold", 0, f"{name}-onset-latch", 1)

    brightness_y = signal_y + 40
    _obj(
        patcher,
        f"{name}-crossings-average",
        "average~ 192000",
        (x + 325, brightness_y, 120, 22),
        inlets=1,
        outlets=1,
        outlettype=["signal"],
        varname=f"{name}_crossings_frame_average",
    )
    _obj(
        patcher,
        f"{name}-snapshot",
        "snapshot~",
        (x + 325, brightness_y + 30, 75, 22),
        inlets=2,
        outlets=1,
        outlettype=["float"],
    )
    _obj(
        patcher,
        f"{name}-brightness-inputs",
        "pak f f",
        (x + 325, brightness_y + 60, 75, 22),
        inlets=2,
        outlets=1,
        outlettype=["list"],
    )
    _obj(
        patcher,
        f"{name}-brightness-rate",
        "expr $f1 * $f2 / 2.",
        (x + 325, brightness_y + 90, 180, 22),
        inlets=2,
        outlets=1,
        outlettype=["float"],
    )
    _obj(
        patcher,
        f"{name}-brightness-clip",
        "clip 0. 24000.",
        (x + 325, brightness_y + 120, 100, 22),
        inlets=3,
        outlets=1,
        outlettype=["float"],
    )
    _obj(
        patcher,
        f"{name}-brightness-window-samples",
        "expr int($f1 * 0.125)",
        (x + 760, brightness_y, 150, 22),
        inlets=1,
        outlets=1,
        outlettype=["int"],
    )
    _comment(
        patcher,
        f"{name}-brightness-accumulation-label",
        "zerox~ right outlet emits positive unit impulses; average~'s default bipolar mode averages crossings over 0.125 × sample-rate samples. Frequency = mean/sample × sample rate / 2.",
        (x + 760, brightness_y + 60, 520, 38),
        linecount=2,
    )
    _wire(patcher, f"{name}-zerox", 1, f"{name}-crossings-average", 0)
    _wire(
        patcher,
        f"{name}-crossings-average",
        0,
        f"{name}-snapshot",
        0,
    )
    _wire(patcher, f"{name}-snapshot", 0, f"{name}-brightness-inputs", 0)
    _wire(
        patcher,
        f"{name}-brightness-window-samples",
        0,
        f"{name}-crossings-average",
        0,
    )
    _wire(
        patcher,
        f"dspstate",
        1,
        f"{name}-brightness-inputs",
        1,
    )
    _wire(
        patcher,
        f"dspstate",
        1,
        f"{name}-brightness-window-samples",
        0,
    )
    _wire(
        patcher,
        f"{name}-brightness-inputs",
        0,
        f"{name}-brightness-rate",
        0,
    )
    _wire(
        patcher,
        f"{name}-brightness-rate",
        0,
        f"{name}-brightness-clip",
        0,
    )

    sample_y = 950
    sample_x = x + 500
    _obj(
        patcher,
        f"{name}-metro",
        "metro 125",
        (sample_x, sample_y, 80, 22),
        inlets=2,
        outlets=1,
        outlettype=["bang"],
        varname=f"{name}_metro",
    )
    _obj(
        patcher,
        f"{name}-sample-order",
        "t b b b b b",
        (sample_x, sample_y + 30, 100, 22),
        inlets=1,
        outlets=5,
        outlettype=["bang"] * 5,
    )
    _obj(
        patcher,
        f"{name}-rms-sample-order",
        "t b b",
        (sample_x + 110, sample_y + 30, 50, 22),
        inlets=1,
        outlets=2,
        outlettype=["bang", "bang"],
    )
    _obj(
        patcher,
        f"{name}-pitch-env-order",
        "t b b" if voice else "t b b b",
        (sample_x, sample_y + 60, 50, 22),
        inlets=1,
        outlets=2 if voice else 3,
        outlettype=["bang"] * (2 if voice else 3),
    )
    _obj(
        patcher,
        f"{name}-counter",
        "counter 1 2147483647",
        (sample_x, sample_y + 90, 150, 22),
        inlets=5,
        outlets=4,
        outlettype=["int", "int", "int", "int"],
        varname=f"{name}_sequence",
    )
    _box(
        patcher,
        f"{name}-source-constant",
        "newobj",
        f"loadmess {source_number}",
        (sample_x + 160, sample_y + 90, 95, 22),
        inlets=1,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        f"{name}-feature-pack",
        "pack i i f f i f f",
        (sample_x, sample_y + 120, 165, 22),
        inlets=7,
        outlets=1,
        outlettype=["list"],
        varname=f"{name}_feature_pack",
    )
    _obj(
        patcher,
        f"{name}-send-order",
        "t b l",
        (sample_x, sample_y + 150, 45, 22),
        inlets=1,
        outlets=2,
        outlettype=["bang", "list"],
    )
    _obj(
        patcher,
        f"{name}-prepend",
        "prepend /euterpe/features",
        (sample_x, sample_y + 180, 190, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
        varname=f"{name}_osc_prepend",
    )
    _obj(
        patcher,
        f"{name}-monitor-gate",
        "gate 1",
        (sample_x, sample_y + 210, 55, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        f"{name}-monitor-close-on-load",
        "loadmess 0",
        (sample_x + 220, sample_y + 210, 85, 22),
        inlets=1,
        outlets=1,
        outlettype=["int"],
    )
    _box(
        patcher,
        f"{name}-onset-reset",
        "message",
        "0",
        (sample_x + 220, sample_y + 150, 35, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        f"{name}-onset-read-reset-order",
        "t b b",
        (sample_x + 270, sample_y + 150, 50, 22),
        inlets=1,
        outlets=2,
        outlettype=["bang", "bang"],
    )
    _obj(
        patcher,
        f"{name}-salience-pair",
        "pack f f f f",
        (x + 155, sample_y - 75, 110, 22),
        inlets=4,
        outlets=1,
        outlettype=["list"],
    )
    _flonum(
        patcher,
        f"{name}-salience-gate-number",
        (x + 480, sample_y - 75, 60, 22),
        value=-60.0,
        varname=f"{name}_salience_gate_dbfs",
    )
    _obj(
        patcher,
        f"{name}-salience-gate-load",
        "loadmess -60.",
        (x + 480, sample_y - 45, 100, 22),
        inlets=1,
        outlets=1,
        outlettype=["float"],
    )
    _comment(
        patcher,
        f"{name}-salience-gate-label",
        "Editable salience floor (default -60 dBFS)",
        (x + 545, sample_y - 75, 300, 22),
    )
    _obj(
        patcher,
        f"{name}-pitch-stability-order",
        "t f f",
        (x + 155, sample_y - 145, 90, 22),
        inlets=1,
        outlets=2,
        outlettype=["float", "float"],
    )
    _obj(
        patcher,
        f"{name}-pitch-change",
        "-",
        (x + 155, sample_y - 45, 45, 22),
        inlets=2,
        outlets=1,
        outlettype=["float"],
    )
    _obj(
        patcher,
        f"{name}-pitch-change-initial",
        "loadmess -1.",
        (x + 210, sample_y - 45, 95, 22),
        inlets=1,
        outlets=1,
        outlettype=["float"],
    )
    _obj(
        patcher,
        f"{name}-salience",
        r"expr ($f1 >= 0. && $f2 >= $f3) * max(0.\, 1. - (abs($f4) / 0.5))",
        (x + 155, sample_y - 15, 430, 22),
        inlets=4,
        outlets=1,
        outlettype=["float"],
    )
    _wire(patcher, f"{name}-metro", 0, f"{name}-sample-order", 0)
    _wire(
        patcher,
        f"{name}-sample-order",
        4,
        f"{name}-onset-read-reset-order",
        0,
    )
    _wire(
        patcher,
        f"{name}-onset-read-reset-order",
        1,
        f"{name}-onset-latch",
        0,
    )
    _wire(
        patcher,
        f"{name}-onset-read-reset-order",
        0,
        f"{name}-onset-reset",
        0,
    )
    _wire(patcher, f"{name}-onset-latch", 0, f"{name}-feature-pack", 4)
    _wire(patcher, f"{name}-sample-order", 3, f"{name}-pitch-env-order", 0)
    if voice:
        _wire(patcher, f"{name}-pitch-env-order", 1, f"{name}-env-dbfs-store", 0)
        _wire(patcher, f"{name}-pitch-env-order", 0, f"{name}-pitch-store", 0)
    else:
        _wire(patcher, f"{name}-pitch-env-order", 2, f"{name}-pitch-store", 0)
        _wire(patcher, f"{name}-pitch-env-order", 1, f"{name}-env-dbfs-store", 0)
        _box(
            patcher,
            f"{name}-pitch-reset",
            "message",
            "-1.",
            (sample_x + 165, sample_y + 60, 45, 22),
            inlets=2,
            outlets=1,
            outlettype=[""],
        )
        _wire(patcher, f"{name}-pitch-env-order", 0, f"{name}-pitch-reset", 0)
        _wire(patcher, f"{name}-pitch-reset", 0, f"{name}-pitch-store", 1)
    _wire(patcher, f"{name}-env-dbfs-store", 0, f"{name}-salience-pair", 1)
    _wire(
        patcher,
        f"{name}-env-dbfs-store",
        0,
        f"{name}-env-dbfs-display",
        0,
    )
    _wire(
        patcher,
        f"{name}-env-dbfs-store",
        0,
        f"{name}-onset-frame-order",
        0,
    )
    _wire(
        patcher,
        f"{name}-pitch-store",
        0,
        f"{name}-pitch-stability-order",
        0,
    )
    _wire(
        patcher,
        f"{name}-pitch-stability-order",
        1,
        f"{name}-pitch-change",
        0,
    )
    _wire(
        patcher,
        f"{name}-pitch-stability-order",
        0,
        f"{name}-pitch-change",
        1,
    )
    _wire(
        patcher,
        f"{name}-pitch-change-initial",
        0,
        f"{name}-pitch-change",
        1,
    )
    _wire(
        patcher,
        f"{name}-pitch-change",
        0,
        f"{name}-salience-pair",
        3,
    )
    _wire(
        patcher,
        f"{name}-pitch-stability-order",
        0,
        f"{name}-salience-pair",
        0,
    )
    _wire(
        patcher,
        f"{name}-salience-gate-load",
        0,
        f"{name}-salience-gate-number",
        0,
    )
    _wire(
        patcher,
        f"{name}-salience-gate-number",
        0,
        f"{name}-salience-pair",
        2,
    )
    _wire(patcher, f"{name}-pitch-store", 0, f"{name}-feature-pack", 5)
    _wire(patcher, f"{name}-salience-pair", 0, f"{name}-salience", 0)
    _wire(patcher, f"{name}-salience", 0, f"{name}-feature-pack", 6)
    _wire(patcher, f"{name}-sample-order", 2, f"{name}-snapshot", 1)
    _wire(
        patcher,
        f"{name}-brightness-clip",
        0,
        f"{name}-feature-pack",
        3,
    )
    _wire(patcher, signal_source, 0, f"{name}-rms-average", 0)
    _wire(
        patcher,
        f"{name}-brightness-window-samples",
        0,
        f"{name}-rms-average",
        0,
    )
    _wire(
        patcher,
        f"{name}-rms-average",
        0,
        f"{name}-rms-snapshot",
        0,
    )
    _wire(
        patcher,
        f"{name}-sample-order",
        1,
        f"{name}-rms-sample-order",
        0,
    )
    _wire(
        patcher,
        f"{name}-rms-sample-order",
        1,
        f"{name}-rms-snapshot",
        1,
    )
    _wire(
        patcher,
        f"{name}-rms-sample-order",
        0,
        f"{name}-loudness-store",
        0,
    )
    _wire(
        patcher,
        f"{name}-rms-snapshot",
        0,
        f"{name}-rms-dbfs",
        0,
    )
    if voice:
        _wire(
            patcher,
            f"{name}-rms-dbfs",
            0,
            f"{name}-loudness-clip",
            0,
        )
    _wire(patcher, f"{name}-loudness-store", 0, f"{name}-feature-pack", 2)
    _wire(patcher, f"{name}-sample-order", 0, f"{name}-counter", 0)
    _wire(patcher, f"{name}-counter", 0, f"{name}-feature-pack", 0)
    _wire(
        patcher,
        f"{name}-source-constant",
        0,
        f"{name}-feature-pack",
        1,
    )
    _wire(patcher, f"{name}-feature-pack", 0, f"{name}-send-order", 0)
    _wire(patcher, f"{name}-send-order", 1, f"{name}-prepend", 0)
    _wire(patcher, f"{name}-onset-reset", 0, f"{name}-onset-latch", 1)

    if not voice:
        _obj(
            patcher,
            f"{name}-density-counter",
            "counter 0 20",
            (x + 600, 1250, 110, 22),
            inlets=5,
            outlets=4,
            outlettype=["int", "int", "int", "int"],
        )
        _obj(
            patcher,
            f"{name}-density-value",
            "i 0",
            (x + 730, 1250, 45, 22),
            inlets=2,
            outlets=1,
            outlettype=["int"],
            varname=f"{name}_onsets_per_second",
        )
        _obj(
            patcher,
            f"{name}-density-clock",
            "metro 1000",
            (x + 600, 1290, 80, 22),
            inlets=2,
            outlets=1,
            outlettype=["bang"],
        )
        _obj(
            patcher,
            f"{name}-density-clock-start",
            "loadmess 1",
            (x + 690, 1290, 85, 22),
            inlets=1,
            outlets=1,
            outlettype=["int"],
        )
        _obj(
            patcher,
            f"{name}-density-clock-order",
            "t b b",
            (x + 600, 1325, 50, 22),
            inlets=1,
            outlets=2,
            outlettype=["bang", "bang"],
        )
        _box(
            patcher,
            f"{name}-density-reset",
            "message",
            "0",
            (x + 690, 1325, 35, 22),
            inlets=2,
            outlets=1,
            outlettype=[""],
        )
        _comment(
            patcher,
            f"{name}-density-note",
            "Density is the local Lottery In accepted onset count in a one-second bucket (0–20 onsets/s).",
            (x + 780, 1250, 500, 38),
            linecount=2,
        )
        _wire(patcher, f"{name}-onset-select", 0, f"{name}-density-counter", 0)
        _wire(patcher, f"{name}-density-counter", 0, f"{name}-density-value", 1)
        _wire(patcher, f"{name}-density-clock-start", 0, f"{name}-density-clock", 0)
        _wire(patcher, f"{name}-density-clock", 0, f"{name}-density-clock-order", 0)
        _wire(patcher, f"{name}-density-clock-order", 1, f"{name}-density-value", 0)
        _wire(patcher, f"{name}-density-clock-order", 0, f"{name}-density-reset", 0)
        _wire(patcher, f"{name}-density-reset", 0, f"{name}-density-counter", 2)
        _wire(patcher, f"{name}-density-reset", 0, f"{name}-density-value", 1)


def _add_lottery_clean_pitch_path(patcher: dict) -> None:
    """Add a pitch-only ORTF cleaner branch; all other mic paths stay raw."""
    _obj(
        patcher,
        "lottery-ortf-clean",
        "euterpe_ortf_clean",
        (20, 1540, 170, 22),
        inlets=6,
        outlets=3,
        outlettype=["signal", "signal", "signal"],
        varname="lottery_pitch_ortf_clean",
    )
    _obj(
        patcher,
        "lottery-clean-mono-sum",
        "+~",
        (210, 1540, 40, 22),
        inlets=2,
        outlets=1,
        outlettype=["signal"],
    )
    _obj(
        patcher,
        "lottery-clean-mono-half",
        "*~ 0.5",
        (260, 1570, 55, 22),
        inlets=2,
        outlets=1,
        outlettype=["signal"],
    )
    _obj(
        patcher,
        "lottery-clean-pitch-lowpass",
        f"onepole~ {MIC_DC_BLOCK_ONEPOLE_COEFFICIENT:.8g}",
        (330, 1570, 115, 22),
        inlets=1,
        outlets=1,
        outlettype=["signal"],
    )
    _obj(
        patcher,
        "lottery-clean-pitch-highpass",
        "-~",
        (455, 1570, 40, 22),
        inlets=2,
        outlets=1,
        outlettype=["signal"],
    )

    # At 48 kHz, this 24,000-sample RMS window is 500 ms. Measure L/R
    # independently so an anti-phase stereo reference cannot appear absent.
    for channel, outlet, x in (("left", 0, 20), ("right", 1, 440)):
        _obj(
            patcher,
            f"lottery-clean-reference-rms-{channel}",
            "average~ 24000 @mode rms",
            (x, 1610, 180, 22),
            inlets=1,
            outlets=1,
            outlettype=["signal"],
        )
        _obj(
            patcher,
            f"lottery-clean-reference-snapshot-{channel}",
            "snapshot~",
            (x + 190, 1610, 70, 22),
            inlets=2,
            outlets=1,
            outlettype=["float"],
        )
        _obj(
            patcher,
            f"lottery-clean-reference-threshold-{channel}",
            "> 0.000316227766",
            (x + 270, 1610, 125, 22),
            inlets=2,
            outlets=1,
            outlettype=["int"],
        )
        _wire(
            patcher,
            "voice-adc",
            outlet,
            f"lottery-clean-reference-rms-{channel}",
            0,
        )
        _wire(
            patcher,
            f"lottery-clean-reference-rms-{channel}",
            0,
            f"lottery-clean-reference-snapshot-{channel}",
            0,
        )
        _wire(
            patcher,
            "lottery-clean-health-poll",
            0,
            f"lottery-clean-reference-snapshot-{channel}",
            1,
        )
        _wire(
            patcher,
            f"lottery-clean-reference-snapshot-{channel}",
            0,
            f"lottery-clean-reference-threshold-{channel}",
            0,
        )

    _obj(
        patcher,
        "lottery-clean-reference-healthy",
        "expr $i1 || $i2",
        (850, 1610, 105, 22),
        inlets=2,
        outlets=1,
        outlettype=["int"],
    )
    _wire(
        patcher,
        "lottery-clean-reference-threshold-left",
        0,
        "lottery-clean-reference-healthy",
        0,
    )
    _wire(
        patcher,
        "lottery-clean-reference-threshold-right",
        0,
        "lottery-clean-reference-healthy",
        1,
    )
    _wire(
        patcher,
        "lottery-clean-reference-healthy",
        0,
        "lottery-ortf-clean",
        4,
    )

    _obj(
        patcher,
        "lottery-clean-health-poll",
        "metro 100",
        (20, 1650, 75, 22),
        inlets=2,
        outlets=1,
        outlettype=["bang"],
    )

    # The existing dspstate~ contract reports DSP state on outlet 0 and
    # sample rate on outlet 1. Only a running 48 kHz engine starts readiness;
    # any stop/rate change closes readiness and cancels the pending delay.
    _obj(
        patcher,
        "lottery-clean-dspstate",
        "dspstate~",
        (20, 1690, 75, 22),
        inlets=1,
        outlets=4,
        outlettype=["int", "float", "int", "int"],
    )
    _obj(
        patcher,
        "lottery-clean-dsp-rate-valid",
        "== 48000",
        (110, 1690, 65, 22),
        inlets=2,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        "lottery-clean-dsp-ready-condition",
        "expr $i1 && $i2",
        (190, 1690, 110, 22),
        inlets=2,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        "lottery-clean-dsp-ready-change",
        "change",
        (310, 1690, 55, 22),
        inlets=1,
        outlets=3,
        outlettype=["int", "bang", "bang"],
    )
    _obj(
        patcher,
        "lottery-clean-dsp-ready-select",
        "sel 0 1",
        (380, 1690, 55, 22),
        inlets=1,
        outlets=3,
        outlettype=["bang", "bang", ""],
    )
    _obj(
        patcher,
        "lottery-clean-dsp-stop-order",
        "t b b",
        (450, 1720, 45, 22),
        inlets=1,
        outlets=2,
        outlettype=["bang", "bang"],
    )
    _box(
        patcher,
        "lottery-clean-dsp-stop-delay",
        "message",
        "stop",
        (510, 1720, 40, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _box(
        patcher,
        "lottery-clean-dsp-not-ready",
        "message",
        "0",
        (560, 1740, 30, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _obj(
        patcher,
        "lottery-clean-dsp-ready-delay",
        "delay 2000",
        (620, 1690, 70, 22),
        inlets=2,
        outlets=1,
        outlettype=["bang"],
    )
    _box(
        patcher,
        "lottery-clean-dsp-ready",
        "message",
        "1",
        (700, 1690, 30, 22),
        inlets=2,
        outlets=1,
        outlettype=[""],
    )
    _wire(
        patcher,
        "lottery-clean-health-poll",
        0,
        "lottery-clean-dspstate",
        0,
    )
    _wire(
        patcher,
        "lottery-clean-dspstate",
        0,
        "lottery-clean-dsp-ready-condition",
        0,
    )
    _wire(
        patcher,
        "lottery-clean-dspstate",
        1,
        "lottery-clean-dsp-rate-valid",
        0,
    )
    _wire(
        patcher,
        "lottery-clean-dsp-rate-valid",
        0,
        "lottery-clean-dsp-ready-condition",
        1,
    )
    _wire(
        patcher,
        "lottery-clean-dsp-ready-condition",
        0,
        "lottery-clean-dsp-ready-change",
        0,
    )
    _wire(
        patcher,
        "lottery-clean-dsp-ready-change",
        0,
        "lottery-clean-dsp-ready-select",
        0,
    )
    _wire(
        patcher,
        "lottery-clean-dsp-ready-select",
        0,
        "lottery-clean-dsp-stop-order",
        0,
    )
    _wire(
        patcher,
        "lottery-clean-dsp-ready-select",
        1,
        "lottery-clean-dsp-ready-delay",
        0,
    )
    _wire(
        patcher,
        "lottery-clean-dsp-stop-order",
        1,
        "lottery-clean-dsp-stop-delay",
        0,
    )
    _wire(
        patcher,
        "lottery-clean-dsp-stop-delay",
        0,
        "lottery-clean-dsp-ready-delay",
        0,
    )
    _wire(
        patcher,
        "lottery-clean-dsp-stop-order",
        0,
        "lottery-clean-dsp-not-ready",
        0,
    )
    _wire(
        patcher,
        "lottery-clean-dsp-not-ready",
        0,
        "lottery-ortf-clean",
        5,
    )
    _wire(
        patcher,
        "lottery-clean-dsp-ready-delay",
        0,
        "lottery-clean-dsp-ready",
        0,
    )
    _wire(
        patcher,
        "lottery-clean-dsp-ready",
        0,
        "lottery-ortf-clean",
        5,
    )

    _obj(
        patcher,
        "lottery-clean-valid-snapshot",
        "snapshot~",
        (800, 1650, 70, 22),
        inlets=2,
        outlets=1,
        outlettype=["float"],
    )
    _wire(
        patcher,
        "lottery-ortf-clean",
        2,
        "lottery-clean-valid-snapshot",
        0,
    )
    _wire(
        patcher,
        "lottery-clean-health-poll",
        0,
        "lottery-clean-valid-snapshot",
        1,
    )

    # A 0/1 toggle means cleaned/raw. The selector is cleaned only when both
    # the operator requests it and the cleaner's explicit valid outlet is 1.
    _box(
        patcher,
        "lottery-pitch-source-toggle",
        "toggle",
        None,
        (20, 1760, 24, 24),
        inlets=1,
        outlets=1,
        outlettype=["int"],
        presentation=1,
        presentation_rect=[99, 485, 24, 24],
        parameter_enable=1,
        saved_attribute_attributes={
            "valueof": {
                "parameter_enum": ["off", "on"],
                "parameter_longname": "lottery_pitch_source_cleaned",
                "parameter_mmax": 1,
                "parameter_modmode": 0,
                "parameter_shortname": "lottery_pitch_source_cleaned",
                "parameter_type": 2,
            }
        },
        varname="lottery_pitch_source_cleaned",
    )
    _presentation_comment(
        patcher,
        "lottery-pitch-source-label",
        "Pitch src",
        (55, 1760, 180, 22),
        (99, 462, 60, 20),
    )
    effective_valueof = {
        "parameter_enum": ["cleaned", "raw"],
        "parameter_longname": "lottery-pitch-effective-source",
        "parameter_mmax": 1,
        "parameter_modmode": 0,
        "parameter_shortname": "pitch effective",
        "parameter_type": 2,
        "parameter_unitstyle": 9,
    }
    _box(
        patcher,
        "lottery-pitch-effective-indicator",
        "live.tab",
        None,
        (330, 1760, 85, 22),
        inlets=1,
        outlets=3,
        outlettype=["", "", "float"],
        ignoreclick=1,
        num_lines_presentation=2,
        parameter_enable=1,
        presentation=1,
        presentation_rect=[123, 484, 86, 26],
        saved_attribute_attributes={"valueof": effective_valueof},
        varname="lottery_pitch_effective_source",
    )
    _obj(
        patcher,
        "lottery-pitch-source-map",
        "expr 2 - ($i1 && $i2)",
        (800, 1690, 155, 22),
        inlets=2,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        "lottery-pitch-source-pair",
        "pak 0 0",
        (980, 1690, 70, 22),
        inlets=2,
        outlets=1,
        outlettype=["list"],
    )
    _obj(
        patcher,
        "lottery-pitch-source-unpack",
        "unpack i i",
        (1065, 1690, 75, 22),
        inlets=1,
        outlets=2,
        outlettype=["int", "int"],
    )
    _obj(
        patcher,
        "lottery-pitch-effective-tab-value",
        "expr $i1 - 1",
        (1150, 1690, 90, 22),
        inlets=1,
        outlets=1,
        outlettype=["int"],
    )
    _obj(
        patcher,
        "lottery-pitch-loadbang",
        "loadbang",
        (20, 1720, 60, 22),
        inlets=1,
        outlets=1,
        outlettype=["bang"],
    )
    for object_id, text, rect in (
        ("lottery-pitch-clean-default", "1", (90, 1720, 30, 22)),
        ("lottery-pitch-valid-default", "0", (130, 1720, 30, 22)),
        ("lottery-clean-reference-health-default", "0", (170, 1720, 30, 22)),
        ("lottery-clean-dsp-health-default", "0", (210, 1720, 30, 22)),
        ("lottery-clean-health-poll-start", "1", (250, 1720, 30, 22)),
    ):
        _box(
            patcher,
            object_id,
            "message",
            text,
            rect,
            inlets=2,
            outlets=1,
            outlettype=[""],
        )
        _wire(patcher, "lottery-pitch-loadbang", 0, object_id, 0)

    _wire(
        patcher,
        "lottery-pitch-clean-default",
        0,
        "lottery-pitch-source-toggle",
        0,
    )
    _wire(
        patcher,
        "lottery-pitch-source-toggle",
        0,
        "lottery-pitch-source-pair",
        0,
    )
    _wire(
        patcher,
        "lottery-pitch-valid-default",
        0,
        "lottery-pitch-source-pair",
        1,
    )
    _wire(
        patcher,
        "lottery-clean-valid-snapshot",
        0,
        "lottery-pitch-source-pair",
        1,
    )
    _wire(
        patcher,
        "lottery-pitch-source-pair",
        0,
        "lottery-pitch-source-unpack",
        0,
    )
    # unpack emits the right value first, so validity reaches expr's cold
    # inlet before the toggle value triggers its hot inlet.
    _wire(
        patcher,
        "lottery-pitch-source-unpack",
        1,
        "lottery-pitch-source-map",
        1,
    )
    _wire(
        patcher,
        "lottery-pitch-source-unpack",
        0,
        "lottery-pitch-source-map",
        0,
    )
    _wire(
        patcher,
        "lottery-pitch-source-map",
        0,
        "lottery-pitch-selector",
        0,
    )
    _wire(
        patcher,
        "lottery-pitch-source-map",
        0,
        "lottery-pitch-effective-tab-value",
        0,
    )
    _wire(
        patcher,
        "lottery-pitch-effective-tab-value",
        0,
        "lottery-pitch-effective-indicator",
        0,
    )
    _wire(
        patcher,
        "lottery-clean-reference-health-default",
        0,
        "lottery-ortf-clean",
        4,
    )
    _wire(
        patcher,
        "lottery-clean-dsp-health-default",
        0,
        "lottery-ortf-clean",
        5,
    )
    _wire(
        patcher,
        "lottery-clean-health-poll-start",
        0,
        "lottery-clean-health-poll",
        0,
    )

    for source, outlet, destination, inlet in (
        ("lottery-adc", 0, "lottery-ortf-clean", 0),
        ("lottery-adc", 1, "lottery-ortf-clean", 1),
        ("voice-adc", 0, "lottery-ortf-clean", 2),
        ("voice-adc", 1, "lottery-ortf-clean", 3),
        ("lottery-ortf-clean", 0, "lottery-clean-mono-sum", 0),
        ("lottery-ortf-clean", 1, "lottery-clean-mono-sum", 1),
        ("lottery-clean-mono-sum", 0, "lottery-clean-mono-half", 0),
        ("lottery-clean-mono-half", 0, "lottery-clean-pitch-lowpass", 0),
        ("lottery-clean-mono-half", 0, "lottery-clean-pitch-highpass", 0),
        ("lottery-clean-pitch-lowpass", 0, "lottery-clean-pitch-highpass", 1),
        ("lottery-clean-pitch-highpass", 0, "lottery-pitch-selector", 1),
    ):
        _wire(patcher, source, outlet, destination, inlet)

    _comment(
        patcher,
        "lottery-pitch-clean-path-note",
        "PITCH ONLY: this euterpe_ortf_clean instance uses the existing Program Bus Output tap on 13/14 (adc~ 15 16) as its reference. The recorded/capture cleanup path's 9/10 reference contract is separate and remains untouched/disconnected. Reference health is either 500 ms L/R RMS > -70 dBFS; processor readiness requires DSP at 48 kHz for 2 s. Nominal pfft~ delay is about 4096 samples (~85 ms) and is unmeasured; 125 ms pitch frames and seconds-long evidence make it acceptable for pitch only. Cleaned audio feeds sigmund~ only.",
        (1050, 1720, 840, 58),
        linecount=3,
    )
    # This status tab is read-only but participates in Max for Live parameter
    # metadata, matching the existing status UI widgets.
    patcher["parameters"]["lottery-pitch-effective-indicator"] = [
        "lottery-pitch-effective-source",
        "pitch effective",
        0,
    ]


def build_patch() -> dict:
    patcher = _new_patcher((80, 80, 1950, 1800))
    patcher["autosave"] = 0
    _comment(
        patcher,
        "title",
        "EUTERPE LISTEN — local analysis and bounded Lottery In pre-roll capture; no audio output",
        (20, 10, 1380, 24),
    )
    _comment(
        patcher,
        "aggregate-channel-plan",
        "Max input device: “Local aggregate device” aggregate, 48 kHz; aggregate inputs 1–12 = Model 12, 13–28 = BlackHole 1–16.",
        (20, 40, 1420, 24),
    )
    _comment(
        patcher,
        "mic-channel-plan",
        "Lottery In: adc~ 1 2 = aggregate inputs 1/2, Model 12 Ext. In 1/2. Select ch 1, ch 2, or sum/2; default is phase-safe average (OWNER TO CONFIRM).",
        (20, 66, 1460, 24),
    )
    _comment(
        patcher,
        "voice-channel-plan",
        "Output tap (analysis only): Live Program Bus → Ext. Out 13/14 → BlackHole 3–4 = aggregate inputs 15–16; never a Live input (OWNER CHECK)",
        (20, 92, 1460, 24),
    )
    _comment(
        patcher,
        "channel-reservations",
        "BlackHole 1–2 are reserved for say→sox; do not analyze them. Local capture writes only under ../tmp/dissolution/fragments. Leave owner Max uses on BlackHole ≥5 untouched. No route is live-verified.",
        (20, 118, 1480, 24),
    )

    _mira_ui(patcher)

    _obj(
        patcher,
        "obj-1",
        "sel 1 0",
        (872, 77, 44, 22),
        inlets=1,
        outlets=3,
        outlettype=["bang", "bang", ""],
    )
    _obj(
        patcher,
        "obj-2",
        "t 0 0 0",
        (933, 120, 42, 22),
        inlets=1,
        outlets=3,
        outlettype=["int", "int", "int"],
    )
    _obj(
        patcher,
        "obj-3",
        "t 1 1 1",
        (863, 120, 42, 22),
        inlets=1,
        outlets=3,
        outlettype=["int", "int", "int"],
    )
    _obj(
        patcher,
        "master-toggle-on-load",
        "loadmess 0",
        (980, 77, 85, 22),
        inlets=1,
        outlets=1,
        outlettype=[""],
    )
    mira_box = _box(
        patcher,
        "obj-17",
        "newobj",
        "p mira",
        (583, 324, 186, 22),
        inlets=9,
        outlets=0,
        outlettype=[],
    )
    mira_box["patcher"] = _mira_subpatcher()
    _wire(patcher, "obj-12", 0, "obj-1", 0)
    _wire(patcher, "master-toggle-on-load", 0, "obj-12", 0)
    _wire(patcher, "obj-1", 0, "obj-3", 0)
    _wire(patcher, "obj-1", 1, "obj-2", 0)
    _wire(patcher, "obj-3", 2, "dsp-start", 0)
    _wire(patcher, "obj-3", 1, "master-toggle", 0)
    _wire(patcher, "obj-3", 1, "monitor-toggle", 0)
    _wire(patcher, "obj-3", 0, "iac-subpatch", 5)
    _wire(patcher, "obj-2", 2, "iac-subpatch", 5)
    _wire(patcher, "obj-2", 1, "master-toggle", 0)
    _wire(patcher, "obj-2", 1, "monitor-toggle", 0)
    _wire(patcher, "obj-2", 0, "dsp-stop", 0)
    momentary_controls = (
        ("obj-18", "prev", 0, (987, 140)),
        ("obj-20", "next", 1, (1048, 140)),
        ("obj-21", "sparser", 3, (1048, 173)),
        ("obj-22", "denser", 2, (988, 173)),
        ("obj-24", "speak", 4, (1163, 64)),
        ("obj-28", "capture", 5, (1163, 104)),
        ("obj-30", "end", 8, (1163, 144)),
    )
    for control_id, cue, inlet, (x, y) in momentary_controls:
        message_id = f"mira-pad-{cue}-one"
        _box(
            patcher,
            message_id,
            "message",
            "1",
            (x, y, 35, 22),
            inlets=2,
            outlets=1,
            outlettype=[""],
        )
        _wire(patcher, control_id, 0, message_id, 0)
        _wire(patcher, message_id, 0, "obj-17", inlet)
    for control_id, inlet in (
        ("obj-33", 6),
        ("obj-23", 7),
    ):
        _wire(patcher, control_id, 0, "obj-17", inlet)

    _box(
        patcher,
        "master-toggle",
        "toggle",
        None,
        (20, 160, 24, 24),
        inlets=1,
        outlets=1,
        outlettype=["int"],
        value=0,
        parameter_enable=1,
        varname="master_send_toggle",
    )
    _comment(patcher, "master-label", "MASTER SEND (OFF by default)", (50, 162, 260, 22))
    _box(
        patcher,
        "monitor-toggle",
        "toggle",
        None,
        (330, 160, 24, 24),
        inlets=1,
        outlets=1,
        outlettype=["int"],
        value=0,
        parameter_enable=1,
        varname="print_monitor_toggle",
    )
    _comment(patcher, "monitor-label", "Print numeric OSC in Max Console (OFF)", (360, 162, 360, 22))
    _obj(
        patcher,
        "dsp-rate-on-load",
        "loadbang",
        (730, 120, 60, 22),
        inlets=1,
        outlets=1,
        outlettype=["bang"],
    )
    _box(
        patcher,
        "dsp-rate-48000",
        "message",
        ";\rdsp sr 48000",
        (800, 120, 100, 35),
        inlets=2,
        outlets=1,
        outlettype=[""],
        linecount=2,
    )
    _wire(patcher, "dsp-rate-on-load", 0, "dsp-rate-48000", 0)
    _box(
        patcher,
        "dsp-start",
        "message",
        ";\rdsp start",
        (730, 158, 55, 35),
        inlets=2,
        outlets=1,
        outlettype=[""],
        linecount=2,
    )
    _comment(patcher, "dsp-start-label", "Click to start DSP manually (no loadbang)", (825, 162, 350, 22))
    _box(
        patcher,
        "dsp-stop",
        "message",
        ";\rdsp stop",
        (730, 190, 55, 35),
        inlets=2,
        outlets=1,
        outlettype=[""],
        linecount=2,
    )
    _box(
        patcher,
        "dsp-refresh-button",
        "button",
        None,
        (1180, 160, 24, 24),
        inlets=1,
        outlets=1,
        outlettype=["bang"],
        parameter_enable=1,
        varname="refresh_dsp_values",
    )
    _comment(
        patcher,
        "dsp-refresh-label",
        "After DSP start, click to refresh sample rate and the 125 ms average window",
        (1210, 162, 470, 22),
    )
    _obj(
        patcher,
        "dspstate",
        "dspstate~",
        (1180, 195, 75, 22),
        inlets=1,
        outlets=4,
        outlettype=["int", "float", "int", "int"],
    )

    iac_patcher = _iac_subpatcher()
    capture_patcher = _capture_subpatcher(iac_patcher)
    patcher["boxes"].append(
        {
            "box": {
                "id": "iac-subpatch",
                "maxclass": "newobj",
                "patching_rect": [1420, 155, 230, 22],
                "numinlets": len(MAX_FEATURE_CCS) + 1,
                "numoutlets": 4,
                "outlettype": ["", "", "signal", "signal"],
                "text": "p iac-midi-score-OFF",
                "patcher": iac_patcher,
            }
        }
    )
    patcher["boxes"].append(
        {
            "box": {
                "id": "capture-subpatch",
                "maxclass": "newobj",
                "patching_rect": [1660, 155, 110, 22],
                "numinlets": 4,
                "numoutlets": 0,
                "text": "p euterpe-capture",
                "patcher": capture_patcher,
            }
        }
    )
    _box(
        patcher,
        "meso-status-outlet",
        "outlet",
        None,
        (1790, 183, 35, 22),
        inlets=1,
        outlets=0,
        outlettype=[],
        comment="Meso /eu/status OSC summary for later Mira displays",
    )
    _wire(patcher, "iac-subpatch", 1, "meso-status-outlet", 0)
    _wire(patcher, "iac-subpatch", 0, "capture-subpatch", 2)
    _obj(
        patcher,
        "sampler-blackhole-dac",
        "dac~ 15 16",
        (1760, 230, 90, 22),
        inlets=2,
        outlets=0,
        outlettype=[],
        varname="sampler_blackhole_5_6_output",
    )
    _comment(
        patcher,
        "sampler-blackhole-route-note",
        "Max sampler only → BlackHole 5–6 (aggregate outputs 15/16); master, /eu/alloff and heartbeat-loss gated. Live must not output to these channels.",
        (1420, 215, 950, 35),
        linecount=2,
    )
    _wire(patcher, "iac-subpatch", 2, "sampler-blackhole-dac", 0)
    _wire(patcher, "iac-subpatch", 3, "sampler-blackhole-dac", 1)
    patcher["parameters"] = _parameter_metadata(patcher)
    _comment(
        patcher,
        "iac-parent-label",
        f"Map v{MAP_VERSION}; IAC MIDI output is closed until owner opens it.",
        (1420, 180, 370, 38),
        linecount=2,
    )
    _wire(patcher, "dsp-refresh-button", 0, "dspstate", 0)
    _wire(patcher, "dspstate", 1, "capture-subpatch", 3)

    _add_source(
        patcher,
        name="lottery",
        x=20,
        adc_text="adc~ 1 2",
        adc_outlets=2,
        source_number=0,
        voice=False,
    )
    _wire(patcher, "lottery-adc", 0, "capture-subpatch", 0)
    _wire(patcher, "lottery-adc", 1, "capture-subpatch", 1)
    _add_source(
        patcher,
        name="voice",
        x=820,
        adc_text="adc~ 15 16",
        adc_outlets=2,
        source_number=1,
        voice=True,
    )
    _add_lottery_clean_pitch_path(patcher)

    lottery_iac_sources = (
        "lottery-loudness-store",
        "lottery-brightness-clip",
        "lottery-density-value",
        "lottery-onset-latch",
        "lottery-salience",
    )
    for inlet, source in enumerate(lottery_iac_sources):
        _wire(patcher, source, 0, "iac-subpatch", inlet)

    _obj(
        patcher,
        "udp-sender",
        "udpsend 127.0.0.1 9001",
        (700, 1285, 190, 22),
        inlets=1,
        outlets=0,
        outlettype=[],
        varname="shared_loopback_udp_sender",
    )
    _obj(
        patcher,
        "osc-print",
        "print euterpe-features",
        (700, 1320, 190, 22),
        inlets=1,
        outlets=0,
        outlettype=[],
    )
    _comment(
        patcher,
        "osc-contract-note",
        "Each source emits /euterpe/features with seq, source, loudness dB, brightness Hz, onset 0/1, pitch MIDI (-1 unpitched), salience 0–1. 125 ms/source = 16 datagrams/s total.",
        (20, 1370, 1750, 38),
        linecount=2,
    )
    _comment(
        patcher,
        "analysis-method-note",
        "Both sources use 125 ms RMS amplitude → 20·log10(max(RMS, 1e-6)) dBFS, clipped −120..6. Lottery In RMS/onset/brightness/pitch use the selected mic after analysis-only 20 Hz DC blocking; editable mic correction defaults to 0 dB. Salience is pitch stability and remains gated below -60 dBFS.",
        (20, 1410, 1750, 38),
        linecount=2,
    )
    _comment(
        patcher,
        "brightness-onset-note",
        "zerox~ right outlet emits positive unit impulses; average~ defaults to bipolar mean over 0.125 × sample-rate samples. Brightness = mean crossings/sample × sample rate / 2, clipped 0..24000 Hz. Onset compares dBFS to a short-term floor on every envelope event, editable +6 dB default, speedlim 80 ms, then a per-frame latch.",
        (20, 1450, 1750, 38),
        linecount=2,
    )
    _comment(
        patcher,
        "sigmund-env-calibration-note",
        "Lottery In sigmund~ is used for pitch only; its pitch store resets after each 125 ms frame read, so a prior estimate cannot persist indefinitely. Source 1 env remains unchanged; both loudness paths use RMS.",
        (20, 1490, 1750, 38),
        linecount=2,
    )

    for name in ("lottery", "voice"):
        source = f"{name}-prepend"
        _wire(patcher, source, 0, "udp-sender", 0)
        _wire(patcher, source, 0, f"{name}-monitor-gate", 1)
        _wire(patcher, "monitor-toggle", 0, f"{name}-monitor-gate", 0)
        _wire(
            patcher,
            f"{name}-monitor-close-on-load",
            0,
            f"{name}-monitor-gate",
            0,
        )
        _wire(patcher, f"{name}-monitor-gate", 0, "osc-print", 0)
        _wire(patcher, "master-toggle", 0, f"{name}-metro", 0)

    # Owner-authored status display and Max presentation box metadata.
    owner_box_overrides = {'st-unpack': {'id': 'st-unpack', 'maxclass': 'newobj', 'numinlets': 1, 'numoutlets': 9, 'outlettype': ['int', 'float', 'int', 'int', 'int', 'int', 'int', 'int', 'int'], 'patching_rect': [1827.0, 173.0, 330.0, 22.0], 'text': 'unpack i f i i i i i i i'}, 'st-region': {'id': 'st-region', 'ignoreclick': 1, 'maxclass': 'live.tab', 'num_lines_patching': 2, 'num_lines_presentation': 3, 'numinlets': 1, 'numoutlets': 3, 'outlettype': ['', '', 'float'], 'parameter_enable': 1, 'patching_rect': [1827.0, 223.0, 420.0, 24.0], 'presentation': 1, 'presentation_rect': [246.0, 316.0, 443.0, 39.0], 'saved_attribute_attributes': {'valueof': {'parameter_enum': ['Kleros', 'Mnemosyne', 'Auguries', 'Fearful Symmetry', 'A Grain of Sand'], 'parameter_longname': 'eu-region', 'parameter_mmax': 4, 'parameter_modmode': 0, 'parameter_shortname': 'region', 'parameter_type': 2, 'parameter_unitstyle': 9}}, 'varname': 'eu-region'}, 'st-index': {'id': 'st-index', 'ignoreclick': 1, 'maxclass': 'live.slider', 'numinlets': 1, 'numoutlets': 2, 'orientation': 1, 'outlettype': ['', 'float'], 'parameter_enable': 1, 'patching_rect': [1827.0, 263.0, 200.0, 41.0], 'presentation': 1, 'presentation_rect': [246.0, 358.0, 443.0, 41.0], 'saved_attribute_attributes': {'valueof': {'parameter_longname': 'eu-dissolution', 'parameter_mmax': 1.0, 'parameter_modmode': 0, 'parameter_shortname': 'dissolution', 'parameter_type': 0, 'parameter_unitstyle': 1}}, 'varname': 'eu-dissolution'}, 'st-frozen': {'id': 'st-frozen', 'ignoreclick': 1, 'maxclass': 'live.toggle', 'numinlets': 1, 'numoutlets': 1, 'outlettype': [''], 'parameter_enable': 1, 'patching_rect': [1887.0, 323.0, 24.0, 24.0], 'presentation': 1, 'presentation_rect': [246.0, 407.0, 47.0, 39.0], 'saved_attribute_attributes': {'valueof': {'parameter_enum': ['off', 'on'], 'parameter_longname': 'eu-led-frozen', 'parameter_mmax': 1, 'parameter_modmode': 0, 'parameter_shortname': 'frozen', 'parameter_type': 2}}, 'varname': 'eu-led-frozen'}, 'st-silenced': {'id': 'st-silenced', 'ignoreclick': 1, 'maxclass': 'live.toggle', 'numinlets': 1, 'numoutlets': 1, 'outlettype': [''], 'parameter_enable': 1, 'patching_rect': [1927.0, 323.0, 24.0, 24.0], 'presentation': 1, 'presentation_rect': [316.0, 407.0, 47.0, 39.0], 'saved_attribute_attributes': {'valueof': {'parameter_enum': ['off', 'on'], 'parameter_longname': 'eu-led-silenced', 'parameter_mmax': 1, 'parameter_modmode': 0, 'parameter_shortname': 'silenced', 'parameter_type': 2}}, 'varname': 'eu-led-silenced'}, 'st-ending': {'id': 'st-ending', 'ignoreclick': 1, 'maxclass': 'live.toggle', 'numinlets': 1, 'numoutlets': 1, 'outlettype': [''], 'parameter_enable': 1, 'patching_rect': [1967.0, 323.0, 24.0, 24.0], 'presentation': 1, 'presentation_rect': [386.0, 407.0, 47.0, 39.0], 'saved_attribute_attributes': {'valueof': {'parameter_enum': ['off', 'on'], 'parameter_longname': 'eu-led-ending', 'parameter_mmax': 1, 'parameter_modmode': 0, 'parameter_shortname': 'ending', 'parameter_type': 2}}, 'varname': 'eu-led-ending'}, 'st-macrostale': {'id': 'st-macrostale', 'ignoreclick': 1, 'maxclass': 'live.toggle', 'numinlets': 1, 'numoutlets': 1, 'outlettype': [''], 'parameter_enable': 1, 'patching_rect': [2007.0, 323.0, 24.0, 24.0], 'presentation': 1, 'presentation_rect': [456.0, 407.0, 47.0, 39.0], 'saved_attribute_attributes': {'valueof': {'parameter_enum': ['off', 'on'], 'parameter_longname': 'eu-led-macro-stale', 'parameter_mmax': 1, 'parameter_modmode': 0, 'parameter_shortname': 'LLM stale', 'parameter_type': 2}}, 'varname': 'eu-led-macro-stale'}, 'st-runaway': {'id': 'st-runaway', 'ignoreclick': 1, 'maxclass': 'live.toggle', 'numinlets': 1, 'numoutlets': 1, 'outlettype': [''], 'parameter_enable': 1, 'patching_rect': [2047.0, 323.0, 24.0, 24.0], 'presentation': 1, 'presentation_rect': [526.0, 407.0, 47.0, 39.0], 'saved_attribute_attributes': {'valueof': {'parameter_enum': ['off', 'on'], 'parameter_longname': 'eu-led-runaway', 'parameter_mmax': 1, 'parameter_modmode': 0, 'parameter_shortname': 'runaway', 'parameter_type': 2}}, 'varname': 'eu-led-runaway'}, 'st-selfecho': {'id': 'st-selfecho', 'ignoreclick': 1, 'maxclass': 'live.toggle', 'numinlets': 1, 'numoutlets': 1, 'outlettype': [''], 'parameter_enable': 1, 'patching_rect': [2087.0, 323.0, 24.0, 24.0], 'presentation': 1, 'presentation_rect': [596.0, 407.0, 47.0, 39.0], 'saved_attribute_attributes': {'valueof': {'parameter_enum': ['off', 'on'], 'parameter_longname': 'eu-led-self-echo', 'parameter_mmax': 1, 'parameter_modmode': 0, 'parameter_shortname': 'self-echo', 'parameter_type': 2}}, 'varname': 'eu-led-self-echo'}, 'st-led-labels': {'id': 'st-led-labels', 'linecount': 2, 'maxclass': 'comment', 'numinlets': 1, 'numoutlets': 0, 'patching_rect': [1887.0, 353.0, 360.0, 33.0], 'presentation': 1, 'presentation_rect': [246.0, 451.0, 443.0, 20.0], 'text': 'frozen           silenced         ending        LLM stale      runaway       self-echo'}, 'st-pc-none': {'id': 'st-pc-none', 'maxclass': 'newobj', 'numinlets': 2, 'numoutlets': 2, 'outlettype': ['bang', ''], 'patching_rect': [2127.0, 223.0, 45.0, 22.0], 'text': 'sel -1'}, 'st-pc-dash': {'id': 'st-pc-dash', 'maxclass': 'message', 'numinlets': 2, 'numoutlets': 1, 'outlettype': [''], 'patching_rect': [2127.0, 253.0, 30.0, 22.0], 'text': '12'}, 'st-pitch': {'id': 'st-pitch', 'ignoreclick': 1, 'maxclass': 'live.tab', 'num_lines_patching': 2, 'num_lines_presentation': 1, 'numinlets': 1, 'numoutlets': 3, 'outlettype': ['', '', 'float'], 'parameter_enable': 1, 'patching_rect': [1904.0, 389.0, 300.0, 24.0], 'presentation': 1, 'presentation_rect': [246.0, 471.0, 443.0, 39.0], 'saved_attribute_attributes': {'valueof': {'parameter_enum': ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B', '–'], 'parameter_longname': 'eu-pitch', 'parameter_mmax': 12, 'parameter_modmode': 0, 'parameter_shortname': 'pitch', 'parameter_type': 2, 'parameter_unitstyle': 9}}, 'varname': 'eu-pitch'}, 'obj-9': {'id': 'obj-9', 'maxclass': 'newobj', 'numinlets': 1, 'numoutlets': 1, 'outlettype': [''], 'patching_rect': [1625.0, 65.0, 72.0, 22.0], 'text': 'prepend set'}, 'obj-8': {'id': 'obj-8', 'maxclass': 'comment', 'numinlets': 1, 'numoutlets': 0, 'patching_rect': [1618.0, 98.0, 307.0, 20.0], 'presentation': 1, 'presentation_rect': [247.0, 527.0, 307.0, 20.0], 'text': '/euterpe/features 12979 0 -39.21 460.00 0 -1.00 0.00'}, 'obj-5': {'id': 'obj-5', 'maxclass': 'newobj', 'numinlets': 1, 'numoutlets': 3, 'outlettype': ['', '', 'int'], 'patching_rect': [1630.0, 34.5, 50.0, 22.0], 'text': 'console'}, 'obj-23': {'activebgoncolor': [0.0, 0.8549019607843137, 0.2823529411764706, 1.0], 'annotation': 'Freeze', 'hint': 'Freeze', 'id': 'obj-23', 'maxclass': 'live.toggle', 'numinlets': 1, 'numoutlets': 1, 'outlettype': [''], 'parameter_enable': 1, 'patching_rect': [1372.0, 32.5, 29.0, 26.0], 'presentation': 1, 'presentation_rect': [246.0, 169.0, 45.5, 47.0], 'saved_attribute_attributes': {'activebgoncolor': {'expression': 'themecolor.live_macro_assignment'}, 'valueof': {'parameter_enum': ['off', 'on'], 'parameter_initial': [0.0], 'parameter_longname': 'live.toggle[1]', 'parameter_mmax': 1, 'parameter_modmode': 0, 'parameter_shortname': 'live.toggle', 'parameter_type': 2}}, 'varname': 'live.toggle[1]'}, 'obj-33': {'activebgoncolor': [0.0, 0.8549019607843137, 0.2823529411764706, 1.0], 'annotation': 'Silence', 'hint': 'Silence', 'id': 'obj-33', 'maxclass': 'live.toggle', 'numinlets': 1, 'numoutlets': 1, 'outlettype': [''], 'parameter_enable': 1, 'patching_rect': [1372.0, 73.0, 29.0, 26.0], 'presentation': 1, 'presentation_rect': [381.0, 169.0, 45.5, 47.0], 'saved_attribute_attributes': {'activebgoncolor': {'expression': 'themecolor.live_macro_assignment'}, 'valueof': {'parameter_enum': ['off', 'on'], 'parameter_initial': [0.0], 'parameter_longname': 'live.toggle[2]', 'parameter_mmax': 1, 'parameter_modmode': 0, 'parameter_shortname': 'live.toggle', 'parameter_type': 2}}, 'valuepopuplabel': 1, 'varname': 'live.toggle[2]'}, 'obj-18': {'annotation': '', 'appearance': 2, 'id': 'obj-18', 'inactivelcdcolor': [0.0, 0.8274509803921568, 0.5529411764705883, 1.0], 'lcdcolor': [0.0, 0.8549019607843137, 0.2823529411764706, 1.0], 'maxclass': 'live.text', 'mode': 0, 'numinlets': 1, 'numoutlets': 2, 'outlettype': ['', ''], 'parameter_enable': 1, 'patching_rect': [987.75, 76.0, 56.5, 24.0], 'presentation': 1, 'presentation_rect': [246.0, 244.0, 101.0, 51.0], 'saved_attribute_attributes': {'inactivelcdcolor': {'expression': 'themecolor.live_play'}, 'lcdcolor': {'expression': 'themecolor.live_macro_assignment'}, 'valueof': {'parameter_enum': ['val1', 'val2'], 'parameter_longname': 'live.text', 'parameter_mmax': 1, 'parameter_modmode': 0, 'parameter_shortname': 'live.text', 'parameter_type': 2}}, 'text': '< PREV', 'varname': 'live.text'}, 'obj-20': {'annotation': '', 'appearance': 2, 'id': 'obj-20', 'lcdcolor': [0.0, 0.8549019607843137, 0.2823529411764706, 1.0], 'maxclass': 'live.text', 'mode': 0, 'numinlets': 1, 'numoutlets': 2, 'outlettype': ['', ''], 'parameter_enable': 1, 'patching_rect': [1047.75, 76.0, 56.5, 24.0], 'presentation': 1, 'presentation_rect': [353.25, 244.0, 101.0, 51.0], 'saved_attribute_attributes': {'lcdcolor': {'expression': 'themecolor.live_macro_assignment'}, 'valueof': {'parameter_enum': ['val1', 'val2'], 'parameter_longname': 'live.text[1]', 'parameter_mmax': 1, 'parameter_modmode': 0, 'parameter_shortname': 'live.text', 'parameter_type': 2}}, 'text': 'NEXT >', 'varname': 'live.text[1]'}, 'obj-21': {'annotation': '', 'appearance': 2, 'id': 'obj-21', 'lcdcolor': [0.0, 0.8549019607843137, 0.2823529411764706, 1.0], 'maxclass': 'live.text', 'mode': 0, 'numinlets': 1, 'numoutlets': 2, 'outlettype': ['', ''], 'parameter_enable': 1, 'patching_rect': [1047.75, 109.0, 56.5, 24.0], 'presentation': 1, 'presentation_rect': [480.0, 244.0, 101.0, 51.0], 'saved_attribute_attributes': {'lcdcolor': {'expression': 'themecolor.live_macro_assignment'}, 'valueof': {'parameter_enum': ['val1', 'val2'], 'parameter_longname': 'live.text[2]', 'parameter_mmax': 1, 'parameter_modmode': 0, 'parameter_shortname': 'live.text', 'parameter_type': 2}}, 'text': '< SPARSER', 'varname': 'live.text[2]'}, 'obj-22': {'annotation': '', 'appearance': 2, 'id': 'obj-22', 'lcdcolor': [0.0, 0.8549019607843137, 0.2823529411764706, 1.0], 'maxclass': 'live.text', 'mode': 0, 'numinlets': 1, 'numoutlets': 2, 'outlettype': ['', ''], 'parameter_enable': 1, 'patching_rect': [987.75, 109.0, 56.5, 24.0], 'presentation': 1, 'presentation_rect': [588.0, 244.0, 101.0, 51.0], 'saved_attribute_attributes': {'lcdcolor': {'expression': 'themecolor.live_macro_assignment'}, 'valueof': {'parameter_enum': ['val1', 'val2'], 'parameter_longname': 'live.text[3]', 'parameter_mmax': 1, 'parameter_modmode': 0, 'parameter_shortname': 'live.text', 'parameter_type': 2}}, 'text': 'DENSER >', 'varname': 'live.text[3]'}, 'obj-28': {'activebgoncolor': [0.0, 0.8549019607843137, 0.2823529411764706, 1.0], 'annotation': 'Capture', 'bgcolor': [0.0, 0.8549019607843137, 0.2823529411764706, 1.0], 'hint': 'Capture', 'id': 'obj-28', 'maxclass': 'live.button', 'numinlets': 1, 'numoutlets': 1, 'outlettype': [''], 'parameter_enable': 1, 'patching_rect': [1162.5, 69.0, 32.0, 33.0], 'presentation': 1, 'presentation_rect': [151.5, 316.0, 51.0, 52.0], 'saved_attribute_attributes': {'activebgoncolor': {'expression': 'themecolor.live_macro_assignment'}, 'bgcolor': {'expression': 'themecolor.live_macro_assignment'}, 'valueof': {'parameter_enum': ['off', 'on'], 'parameter_longname': 'live.button[1]', 'parameter_mmax': 1, 'parameter_modmode': 0, 'parameter_shortname': 'live.button', 'parameter_type': 2}}, 'varname': 'live.button[1]'}, 'obj-30': {'activebgoncolor': [0.0, 0.8549019607843137, 0.2823529411764706, 1.0], 'annotation': 'End', 'bgcolor': [0.0, 0.8549019607843137, 0.2823529411764706, 1.0], 'hint': 'End', 'id': 'obj-30', 'maxclass': 'live.button', 'numinlets': 1, 'numoutlets': 1, 'outlettype': [''], 'parameter_enable': 1, 'patching_rect': [1162.5, 109.0, 32.0, 33.0], 'presentation': 1, 'presentation_rect': [151.5, 388.5, 51.0, 52.0], 'saved_attribute_attributes': {'activebgoncolor': {'expression': 'themecolor.live_macro_assignment'}, 'bgcolor': {'expression': 'themecolor.live_macro_assignment'}, 'valueof': {'parameter_enum': ['off', 'on'], 'parameter_longname': 'live.button[2]', 'parameter_mmax': 1, 'parameter_modmode': 0, 'parameter_shortname': 'live.button', 'parameter_type': 2}}, 'varname': 'live.button[2]'}, 'obj-6': {'id': 'obj-6', 'maxclass': 'comment', 'numinlets': 1, 'numoutlets': 0, 'patching_rect': [135.0, 291.0, 53.0, 20.0], 'presentation': 1, 'presentation_rect': [558.0, 125.0, 53.0, 20.0], 'text': 'Chn 1/2'}, 'obj-27': {'id': 'obj-27', 'maxclass': 'comment', 'numinlets': 1, 'numoutlets': 0, 'patching_rect': [1205.5, 76.0, 150.0, 20.0], 'presentation': 1, 'presentation_rect': [87.5, 332.0, 66.0, 20.0], 'text': 'CAPTURE'}, 'obj-29': {'id': 'obj-29', 'maxclass': 'comment', 'numinlets': 1, 'numoutlets': 0, 'patching_rect': [1205.5, 116.0, 150.0, 20.0], 'presentation': 1, 'presentation_rect': [119.5, 409.5, 34.0, 20.0], 'text': 'END'}, 'obj-31': {'id': 'obj-31', 'maxclass': 'comment', 'numinlets': 1, 'numoutlets': 0, 'patching_rect': [1416.0, 35.5, 150.0, 20.0], 'presentation': 1, 'presentation_rect': [293.0, 182.0, 58.0, 20.0], 'text': 'FREEZE'}, 'obj-32': {'id': 'obj-32', 'maxclass': 'comment', 'numinlets': 1, 'numoutlets': 0, 'patching_rect': [1416.0, 76.0, 150.0, 20.0], 'presentation': 1, 'presentation_rect': [430.0, 183.0, 67.0, 20.0], 'text': 'SILENCE'}, 'obj-4': {'background': 1, 'color': [0.0, 0.0, 0.0, 1.0], 'id': 'obj-4', 'ignoreclick': 1, 'maxclass': 'mira.frame', 'numinlets': 0, 'numoutlets': 0, 'patching_rect': [1372.0, 675.0, 256.00000643730164, 182.0], 'presentation': 1, 'presentation_rect': [84.0, 110.0, 634.3736423254013, 451.0]}, 'lottery-channel-1-meter': {'id': 'lottery-channel-1-meter', 'maxclass': 'meter~', 'numinlets': 1, 'numoutlets': 1, 'orientation': 2, 'outlettype': ['float'], 'patching_rect': [135.0, 250.0, 65.0, 22.0], 'presentation': 1, 'presentation_rect': [535.0, 143.0, 47.0, 74.0]}, 'lottery-channel-2-meter': {'id': 'lottery-channel-2-meter', 'maxclass': 'meter~', 'numinlets': 1, 'numoutlets': 1, 'orientation': 2, 'outlettype': ['float'], 'patching_rect': [210.0, 250.0, 65.0, 22.0], 'presentation': 1, 'presentation_rect': [588.0, 143.0, 45.0, 73.5]}}
    by_id = {item["box"]["id"]: item for item in patcher["boxes"]}
    for object_id, box in owner_box_overrides.items():
        by_id[object_id] = {"box": box}
    patcher["boxes"] = list(by_id.values())
    patcher["lines"].extend({"patchline": line} for line in [{'destination': ['st-unpack', 0], 'order': 0, 'source': ['iac-subpatch', 1]}, {'destination': ['obj-9', 0], 'source': ['obj-5', 1]}, {'destination': ['obj-8', 0], 'source': ['obj-9', 0]}, {'destination': ['st-pitch', 0], 'source': ['st-pc-dash', 0]}, {'destination': ['st-pc-dash', 0], 'source': ['st-pc-none', 0]}, {'destination': ['st-pitch', 0], 'source': ['st-pc-none', 1]}, {'destination': ['st-ending', 0], 'source': ['st-unpack', 4]}, {'destination': ['st-frozen', 0], 'source': ['st-unpack', 2]}, {'destination': ['st-index', 0], 'source': ['st-unpack', 1]}, {'destination': ['st-macrostale', 0], 'source': ['st-unpack', 5]}, {'destination': ['st-pc-none', 0], 'source': ['st-unpack', 8]}, {'destination': ['st-region', 0], 'source': ['st-unpack', 0]}, {'destination': ['st-runaway', 0], 'source': ['st-unpack', 6]}, {'destination': ['st-selfecho', 0], 'source': ['st-unpack', 7]}, {'destination': ['st-silenced', 0], 'source': ['st-unpack', 3]}])

    return {"patcher": patcher}


def render() -> str:
    return json.dumps(build_patch(), indent=1, ensure_ascii=False) + "\n"


def main() -> None:
    repository_root = Path(__file__).resolve().parents[2]
    output_path = repository_root / "max" / "euterpe-listen.maxpat"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(render(), encoding="utf-8")


if __name__ == "__main__":
    main()
