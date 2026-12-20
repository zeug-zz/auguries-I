#!/usr/bin/env python3
"""Build an offline-only cleaned-capture Max patch candidate.

This staging assembly deliberately does not edit or replace the canonical
listener patch. The reference, processor-health inputs, and capture cue remain
disconnected until their runtime contracts have been measured and integrated.
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from scripts.max.gen_euterpe_listen import build_patch  # noqa: E402


DEFAULT_OUTPUT = (
    REPOSITORY_ROOT
    / "tmp"
    / "tascam-wet-stem-mix"
    / "euterpe-ortf-candidate.maxpat"
)
ORTF_PROCESSOR_PATH = REPOSITORY_ROOT / "max" / "euterpe_ortf_clean.maxpat"


def _connection(line: dict) -> tuple[str, int, str, int]:
    patchline = line["patchline"]
    source, destination = patchline["source"], patchline["destination"]
    return source[0], source[1], destination[0], destination[1]


def _remove_connection(
    patcher: dict,
    source: str,
    outlet: int,
    destination: str,
    inlet: int,
) -> None:
    expected = (source, outlet, destination, inlet)
    matches = [
        line for line in patcher["lines"] if _connection(line) == expected
    ]
    if len(matches) != 1:
        raise ValueError(
            f"expected exactly one canonical patch cord {expected!r}; "
            f"found {len(matches)}"
        )
    removed = matches[0]
    patcher["lines"] = [
        line for line in patcher["lines"] if line is not removed
    ]


def _wire(
    patcher: dict,
    source: str,
    outlet: int,
    destination: str,
    inlet: int,
) -> None:
    patcher["lines"].append(
        {
            "patchline": {
                "source": [source, outlet],
                "destination": [destination, inlet],
            }
        }
    )


def build_candidate_patch() -> dict:
    """Return a canonical-derived candidate with a cleaned-only capture writer."""
    patch = copy.deepcopy(build_patch())
    root = patch["patcher"]
    object_ids = {item["box"]["id"] for item in root["boxes"]}
    if "ortf-clean-subpatch" in object_ids:
        raise ValueError("candidate processor id collides with canonical patch")

    _remove_connection(root, "lottery-adc", 0, "capture-subpatch", 0)
    _remove_connection(root, "lottery-adc", 1, "capture-subpatch", 1)
    # This is the sole cue path into the existing capture envelope. Leaving
    # the inlet physically unconnected prevents an export before runtime
    # validity, latency mapping, and export labels are integrated.
    _remove_connection(root, "iac-subpatch", 0, "capture-subpatch", 2)

    processor = json.loads(ORTF_PROCESSOR_PATH.read_text(encoding="utf-8"))
    processor_patcher = processor.get("patcher")
    if not isinstance(processor_patcher, dict):
        raise ValueError("ORTF processor sidecar has no patcher")

    root["boxes"].append(
        {
            "box": {
                "id": "ortf-clean-subpatch",
                "maxclass": "newobj",
                "patching_rect": [610, 500, 190, 22],
                "numinlets": 6,
                "numoutlets": 3,
                "outlettype": ["signal", "signal", "signal"],
                "text": "p euterpe-ortf-clean",
                "patcher": processor_patcher,
            }
        }
    )
    root["boxes"].append(
        {
            "box": {
                "id": "ortf-candidate-staging-note",
                "maxclass": "comment",
                "patching_rect": [610, 530, 1040, 86],
                "linecount": 4,
                "numinlets": 1,
                "numoutlets": 0,
                "text": (
                    "OFFLINE STAGING ONLY. Cleaned L/R feed the existing "
                    "12 s pre-roll ring. The writer is statically configured "
                    "for cleaned_ortf_residual and requires versioned, trusted "
                    "exact-window facts. Reference/health inputs, producer "
                    "request/status interface, and capture cue are "
                    "intentionally UNCONNECTED: Max processing delay, frame "
                    "coordinates, validity tails and inhibit intervals are "
                    "not runtime-verified. Do not connect the cue or enable "
                    "capture before those producer facts are verified."
                ),
            }
        }
    )

    _wire(root, "lottery-adc", 0, "ortf-clean-subpatch", 0)
    _wire(root, "lottery-adc", 1, "ortf-clean-subpatch", 1)
    _wire(root, "ortf-clean-subpatch", 0, "capture-subpatch", 0)
    _wire(root, "ortf-clean-subpatch", 1, "capture-subpatch", 1)

    capture_box = next(
        item["box"]
        for item in root["boxes"]
        if item["box"]["id"] == "capture-subpatch"
    )
    capture_patcher = capture_box["patcher"]
    capture_boxes = {
        item["box"]["id"]: item["box"]
        for item in capture_patcher["boxes"]
    }
    capture_boxes["capture-script"]["text"] = (
        "v8 euterpe_capture.js cleaned_ortf_residual"
    )
    capture_boxes["capture-script-route"]["text"] = (
        "route capture resume ack busy cleaned_request capture_rejected"
    )
    capture_boxes["capture-script-route"]["numoutlets"] = 7
    capture_boxes["capture-script-route"]["outlettype"] = [""] * 7
    capture_box["numinlets"] = 5
    capture_box["numoutlets"] = 1

    capture_patcher["boxes"].extend(
        [
            {
                "box": {
                    "id": "capture-clean-window-input",
                    "maxclass": "newobj",
                    "patching_rect": [350, 1750, 45, 22],
                    "numinlets": 0,
                    "numoutlets": 1,
                    "outlettype": [""],
                    "index": 5,
                    "text": "inlet",
                    "comment": (
                        "Trusted exact-window facts only; intentionally "
                        "UNCONNECTED until producer health, latency and "
                        "frame coordinates are verified."
                    ),
                }
            },
            {
                "box": {
                    "id": "capture-clean-window-prepend",
                    "maxclass": "newobj",
                    "patching_rect": [350, 1785, 140, 22],
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [""],
                    "text": "prepend cleanwindow",
                }
            },
            {
                "box": {
                    "id": "capture-cleaned-request-prepend",
                    "maxclass": "newobj",
                    "patching_rect": [1440, 1785, 165, 22],
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [""],
                    "text": "prepend cleaned_request",
                }
            },
            {
                "box": {
                    "id": "capture-cleaned-status-prepend",
                    "maxclass": "newobj",
                    "patching_rect": [1440, 1815, 165, 22],
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [""],
                    "text": "prepend capture_rejected",
                }
            },
            {
                "box": {
                    "id": "capture-cleaned-producer-outlet",
                    "maxclass": "newobj",
                    "patching_rect": [1620, 1785, 45, 22],
                    "numinlets": 1,
                    "numoutlets": 0,
                    "outlettype": [],
                    "index": 1,
                    "text": "outlet",
                    "comment": (
                        "Cleaned capture request/status interface; unconnected "
                        "until the trusted producer is integrated."
                    ),
                }
            },
        ]
    )
    capture_patcher["lines"].extend(
        [
            {
                "patchline": {
                    "source": ["capture-clean-window-input", 0],
                    "destination": ["capture-clean-window-prepend", 0],
                }
            },
            {
                "patchline": {
                    "source": ["capture-clean-window-prepend", 0],
                    "destination": ["capture-script", 0],
                }
            },
            {
                "patchline": {
                    "source": ["capture-script-route", 4],
                    "destination": ["capture-cleaned-request-prepend", 0],
                }
            },
            {
                "patchline": {
                    "source": ["capture-script-route", 5],
                    "destination": ["capture-cleaned-status-prepend", 0],
                }
            },
            {
                "patchline": {
                    "source": ["capture-cleaned-request-prepend", 0],
                    "destination": ["capture-cleaned-producer-outlet", 0],
                }
            },
            {
                "patchline": {
                    "source": ["capture-cleaned-status-prepend", 0],
                    "destination": ["capture-cleaned-producer-outlet", 0],
                }
            },
        ]
    )

    capture_signal_inputs = {
        (source, outlet, destination, inlet)
        for source, outlet, destination, inlet in map(
            _connection, root["lines"]
        )
        if destination == "capture-subpatch" and inlet in (0, 1)
    }
    if capture_signal_inputs != {
        ("ortf-clean-subpatch", 0, "capture-subpatch", 0),
        ("ortf-clean-subpatch", 1, "capture-subpatch", 1),
    }:
        raise ValueError("candidate capture inputs are not cleaned-only")
    if any(
        destination == "capture-subpatch" and inlet == 2
        for _, _, destination, inlet in map(_connection, root["lines"])
    ):
        raise ValueError("candidate capture cue input must remain disconnected")
    if any(
        source == "ortf-clean-subpatch"
        and destination != "capture-subpatch"
        for source, _, destination, _ in map(_connection, root["lines"])
    ):
        raise ValueError("candidate cleaned output has a non-capture route")
    return patch


def render_candidate() -> str:
    return json.dumps(
        build_candidate_patch(), indent=1, ensure_ascii=False
    ) + "\n"


def main() -> None:
    DEFAULT_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_OUTPUT.write_text(render_candidate(), encoding="utf-8")


if __name__ == "__main__":
    main()
