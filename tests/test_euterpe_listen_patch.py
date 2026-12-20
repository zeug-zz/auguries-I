import copy
import json
from collections import Counter
from math import log10
from pathlib import Path
import re
import runpy
import unittest

from euterpe.score_osc import (
    CUE_PORT,
    CONTROL_CCS,
    CONTROL_CHANNEL,
    MAP_VERSION,
    MAX_FEATURE_CCS,
    NOTE_CHANNELS,
    SAMPLER_SLOT_IDS,
    SAMPLER_SLOT_PATHS,
    SCORE_PORT,
    SLEW_SECONDS,
)


ROOT = Path(__file__).resolve().parents[1]
PATCH_PATH = ROOT / "max" / "euterpe-listen.maxpat"
GENERATOR_PATH = ROOT / "scripts" / "max" / "gen_euterpe_listen.py"
OWNER_PATCH_PATH = ROOT / "tests" / "fixtures" / "euterpe-listen.owner-latest.maxpat"

# Max patcher class values, grouped by their Max reference category.
ALLOWED_MAX_CLASSES_BY_REFERENCE_CATEGORY = {
    "Patcher boxes": frozenset({"comment", "inlet", "newobj", "outlet"}),
    "Max UI objects": frozenset(
        {"button", "flonum", "message", "meter~", "toggle"}
    ),
    "Max for Live UI objects": frozenset(
        {"live.button", "live.slider", "live.tab", "live.text", "live.toggle"}
    ),
    "External UI objects": frozenset({"mira.frame"}),
}
ALLOWED_MAX_CLASSES = frozenset().union(
    *ALLOWED_MAX_CLASSES_BY_REFERENCE_CATEGORY.values()
)

# Forbidden names in this generated patch: inlet~ was rejected by the owner's
# Max console; capture acknowledgements use prepend + udpsend instead of
# oscformat. Keep prior legacy-object exclusions here as well.
DENIED_MAX_OBJECTS = frozenset({"inlet~", "oscformat", "spigot", "delta"})

# The current sampler sends every gain change through line~. If a future
# documented control object drives a *~ right inlet directly, add its exact
# (patcher scope, object id, inlet) here and document it in the generator.
DOCUMENTED_CONTROL_GAIN_INLETS = frozenset()

# Max object names are allowlisted by their Max reference category so new
# signal outputs cannot accidentally broaden the patch's audio/network surface.
ALLOWED_OBJECTS_BY_REFERENCE_CATEGORY = {
    "Operators": frozenset(
        {"+", "-", "-~", ">", "==", "clip", "change", "expr", "*~", "+~"}
    ),
    "Signal/audio": frozenset(
        {
            "adc~",
            "average~",
            "buffer~",
            "clip~",
            "dac~",
            "dspstate~",
            "groove~",
            "line~",
            "meter~",
            "onepole~",
            "peakamp~",
            "record~",
            "selector~",
            "sig~",
            "sigmund~",
            "snapshot~",
            "zerox~",
        }
    ),
    "Control/timing": frozenset(
        {
            "counter",
            "change",
            "delay",
            "deferlow",
            "f",
            "flush",
            "gate",
            "i",
            "if",
            "line",
            "loadmess",
            "loadbang",
            "metro",
            "noteout",
            "ctlout",
            "pack",
            "pak",
            "r",
            "route",
            "sel",
            "speedlim",
            "split",
            "t",
            "unpack",
        }
    ),
    "Patcher utilities": frozenset(
        {
            "console",
            "inlet",
            "outlet",
            "p",
            "prepend",
            "print",
            "thispatcher",
            "v8",
            "euterpe_ortf_clean",
        }
    ),
    "Network/OSC": frozenset({"udpreceive", "udpsend"}),
}
ALLOWED_OBJECTS = frozenset().union(
    *ALLOWED_OBJECTS_BY_REFERENCE_CATEGORY.values()
)


def _patchers(patcher):
    yield patcher
    for item in patcher.get("boxes", []):
        box = item.get("box", {})
        nested = box.get("patcher")
        if isinstance(nested, dict):
            yield from _patchers(nested)


def _boxes(patch):
    for patcher in _patchers(patch["patcher"]):
        for item in patcher.get("boxes", []):
            yield item["box"]


def _texts(patch):
    return [box.get("text", "") for box in _boxes(patch)]


def _edges(patch):
    return {
        (
            line["source"][0],
            line["source"][1],
            line["destination"][0],
            line["destination"][1],
        )
        for patcher in _patchers(patch["patcher"])
        for item in patcher.get("lines", [])
        for line in [item["patchline"]]
    }


def _dac_signal_path_errors(patch):
    """Trace signal-producing sources through every nested patcher boundary."""
    boxes = {}
    incoming = {}
    nested_inputs = {}
    nested_outputs = {}

    def collect(patcher, scope):
        local_boxes = {
            item["box"]["id"]: item["box"]
            for item in patcher.get("boxes", [])
        }
        boxes.update({(scope, object_id): box for object_id, box in local_boxes.items()})
        for item in patcher.get("lines", []):
            line = item["patchline"]
            source_id, source_outlet = line["source"]
            destination_id, destination_inlet = line["destination"]
            incoming.setdefault(
                (scope, destination_id, destination_inlet), []
            ).append((scope, source_id, source_outlet))

        for object_id, box in local_boxes.items():
            child = box.get("patcher")
            if not isinstance(child, dict):
                continue
            child_scope = scope + (object_id,)
            collect(child, child_scope)
            child_boxes = {
                item["box"]["id"]: item["box"]
                for item in child.get("boxes", [])
            }
            for inlet_id, inlet_box in child_boxes.items():
                if inlet_box.get("maxclass") != "inlet":
                    continue
                parent_inlet = inlet_box.get("index", 1) - 1
                nested_inputs[(child_scope, inlet_id, 0)] = incoming.get(
                    (scope, object_id, parent_inlet), []
                )
            for outlet_id, outlet_box in child_boxes.items():
                if outlet_box.get("maxclass") != "outlet":
                    continue
                parent_outlet = outlet_box.get("index", 1) - 1
                nested_outputs[(scope, object_id, parent_outlet)] = incoming.get(
                    (child_scope, outlet_id, 0), []
                )

    collect(patch["patcher"], ())

    def outlet_type(endpoint):
        scope, object_id, outlet = endpoint
        types = boxes[(scope, object_id)].get("outlettype", [])
        return types[outlet] if 0 <= outlet < len(types) else None

    def describe(endpoint):
        scope, object_id, outlet = endpoint
        path = "/".join((*scope, object_id))
        return f"{path}:out{outlet}"

    errors = set()
    checked = set()

    def trace(endpoint, ancestry=frozenset()):
        scope, object_id, outlet = endpoint
        key = (scope, object_id, outlet)
        if key in ancestry or key in checked:
            return
        box = boxes[(scope, object_id)]
        source_type = outlet_type(endpoint)
        if source_type != "signal":
            errors.add(
                f"{describe(endpoint)} has {source_type!r} output on a dac~ signal path"
            )
            return

        maxclass = box.get("maxclass")
        text = box.get("text", "").strip()
        object_name = text.split(maxsplit=1)[0] if text else ""
        next_ancestry = ancestry | {key}
        if maxclass == "inlet":
            for source in nested_inputs.get(key, []):
                trace(source, next_ancestry)
            checked.add(key)
            return
        if object_name == "p" and isinstance(box.get("patcher"), dict):
            sources = nested_outputs.get(key, [])
            if not sources:
                errors.add(f"{describe(endpoint)} has no connected signal outlet source")
            for source in sources:
                trace(source, next_ancestry)
            checked.add(key)
            return
        if maxclass != "newobj" or not object_name.endswith("~"):
            errors.add(
                f"{describe(endpoint)} ({text or maxclass!r}) is not a signal-producing object"
            )
            return
        if object_name == "adc~":
            errors.add(f"{describe(endpoint)}: adc~ signal reaches dac~")
            checked.add(key)
            return

        # line~ and sig~ deliberately turn control values into signal values;
        # line~ is the documented sampler fade/master gain ramp. Their control
        # inputs are not audio inputs and must not be followed as signal paths.
        if object_name in {"line~", "sig~"}:
            checked.add(key)
            return

        incoming_edges = [
            (inlet, source)
            for (edge_scope, destination_id, inlet), sources in incoming.items()
            if edge_scope == scope and destination_id == object_id
            for source in sources
        ]
        if object_name == "*~":
            for inlet, source in incoming_edges:
                if inlet == 0:
                    if outlet_type(source) != "signal":
                        errors.add(
                            f"{describe(source)} connects control into "
                            f"{scope + (object_id,)} inlet 0"
                        )
                    else:
                        trace(source, next_ancestry)
                elif inlet == 1:
                    if outlet_type(source) == "signal":
                        trace(source, next_ancestry)
                    elif (
                        scope,
                        object_id,
                        inlet,
                    ) not in DOCUMENTED_CONTROL_GAIN_INLETS:
                        # A direct control-to-gain connection requires a
                        # deliberate test allowlist entry and a generator comment.
                        errors.add(
                            f"{describe(source)} connects undocumented control "
                            f"to {scope + (object_id,)} gain inlet 1"
                        )
                else:
                    errors.add(
                        f"{scope + (object_id,)} has unexpected gain inlet {inlet}"
                    )
            checked.add(key)
            return

        # Control inlets on signal generators (for example groove~ playback
        # position) do not carry audio into the output. Follow every signal-
        # typed connection so modulation by an ADC is still detected.
        for _, source in incoming_edges:
            if outlet_type(source) == "signal":
                trace(source, next_ancestry)
        checked.add(key)

    for (scope, object_id), box in boxes.items():
        text = box.get("text", "").strip()
        if box.get("maxclass") != "newobj" or not text.startswith("dac~"):
            continue
        for inlet in range(box.get("numinlets", 0)):
            sources = incoming.get((scope, object_id, inlet), [])
            if not sources:
                errors.add(
                    f"{'/'.join((*scope, object_id))} inlet {inlet} has no signal source"
                )
            for source in sources:
                trace(source)

    return sorted(errors)


def _is_gate_control_source(box, outlet):
    maxclass = box.get("maxclass")
    text = box.get("text", "").strip()
    if maxclass in {"toggle", "live.toggle", "button", "live.button"}:
        return True
    if maxclass == "message":
        return re.fullmatch(r"[+-]?\d+", text) is not None
    if maxclass != "newobj":
        return False

    name = text.split(maxsplit=1)[0] if text else ""
    outlet_types = box.get("outlettype", [])
    if name == "loadmess":
        arguments = text.split()[1:]
        return (
            outlet == 0
            and len(arguments) == 1
            and re.fullmatch(r"[+-]?\d+", arguments[0]) is not None
        )
    if name in {"i", "f", "expr", ">"}:
        return outlet == 0
    if outlet < 0 or outlet >= len(outlet_types):
        return False
    if name == "t":
        return outlet_types[outlet] in {"int", "float", "bang"}
    if name == "sel":
        return outlet_types[outlet] == "bang"
    if name == "delay":
        return outlet_types[outlet] == "bang"
    if name == "counter":
        return outlet_types[outlet] in {"int", "float"}
    return False


_BANG = object()


class _MessageDomainSimulator:
    """Evaluate a selected Max message graph with hot/cold inlet ordering."""

    def __init__(self, patch, object_ids):
        self.boxes = {
            box["id"]: box
            for box in _boxes(patch)
            if box["id"] in object_ids
        }
        self.outgoing = {}
        for patcher in _patchers(patch["patcher"]):
            for item in patcher.get("lines", []):
                line = item["patchline"]
                source, outlet = line["source"]
                destination, inlet = line["destination"]
                if source in self.boxes and destination in self.boxes:
                    self.outgoing.setdefault((source, outlet), []).append(
                        (destination, inlet)
                    )

        self.values = {}
        for object_id, box in self.boxes.items():
            text = box.get("text", "")
            if box.get("maxclass") == "flonum":
                self.values[object_id] = float(box.get("value", 0.0))
            elif text.startswith(("f ", "i ")):
                parts = text.split(maxsplit=1)
                initial = float(parts[1]) if len(parts) == 2 else 0.0
                self.values[object_id] = (
                    int(initial) if parts[0] == "i" else initial
                )
            elif text.startswith("+ "):
                self.values[object_id] = [float(text.split()[1])]
            elif text.startswith("-"):
                self.values[object_id] = [0.0, 0.0]
            elif text.startswith(("pack ", "pak ")):
                self.values[object_id] = [0.0] * len(text.split()[1:])
            elif text.startswith("expr "):
                expression = text[5:]
                input_count = max(
                    (int(index) for index in re.findall(r"\$[fi](\d+)", expression)),
                    default=1,
                )
                self.values[object_id] = [0.0] * input_count

        self.emissions = []

    def _emit(self, object_id, outlet, value):
        self.emissions.append((object_id, outlet, value))
        for destination, inlet in self.outgoing.get((object_id, outlet), []):
            self._receive(destination, inlet, value)

    def _evaluate_expr(self, object_id):
        expression = self.boxes[object_id]["text"][5:]
        expression = expression.replace(r"\,", ",").replace("&&", " and ").replace("||", " or ")
        values = self.values[object_id]
        expression = re.sub(
            r"\$[fi](\d+)",
            lambda match: repr(values[int(match.group(1)) - 1]),
            expression,
        )
        result = eval(
            expression,
            {"__builtins__": {}},
            {"abs": abs, "log10": log10, "max": max, "min": min},
        )
        return float(result)

    def _receive(self, object_id, inlet, value):
        box = self.boxes[object_id]
        text = box.get("text", "")
        maxclass = box.get("maxclass")

        if maxclass == "flonum":
            if value is not _BANG:
                self.values[object_id] = float(value)
            self._emit(object_id, 0, self.values[object_id])
            return

        if maxclass == "message":
            if value is _BANG:
                try:
                    value = float(text)
                    if value.is_integer():
                        value = int(value)
                except ValueError:
                    value = text
                self._emit(object_id, 0, value)
            return

        if text.startswith("t "):
            types = text.split()[1:]
            for outlet in range(len(types) - 1, -1, -1):
                kind = types[outlet]
                output = _BANG if kind == "b" else value
                self._emit(object_id, outlet, output)
            return

        if text.startswith(("f ", "i ")):
            if inlet == 1:
                self.values[object_id] = (
                    int(value) if text.startswith("i ") else float(value)
                )
            elif value is _BANG:
                self._emit(object_id, 0, self.values[object_id])
            else:
                self.values[object_id] = (
                    int(value) if text.startswith("i ") else float(value)
                )
                self._emit(object_id, 0, self.values[object_id])
            return

        if text == "-":
            if inlet == 1:
                self.values[object_id][1] = float(value)
            else:
                self.values[object_id][0] = float(value)
                self._emit(
                    object_id,
                    0,
                    self.values[object_id][0] - self.values[object_id][1],
                )
            return

        if text.startswith("pak "):
            if isinstance(value, (list, tuple)):
                self.values[object_id] = list(value)
            else:
                self.values[object_id][inlet] = value
            self._emit(object_id, 0, list(self.values[object_id]))
            return

        if text.startswith("pack "):
            if isinstance(value, (list, tuple)):
                for index, item in enumerate(value):
                    self.values[object_id][index] = item
                    self._emit(object_id, 0, list(self.values[object_id]))
            else:
                self.values[object_id][inlet] = value
                if inlet == 0:
                    self._emit(object_id, 0, list(self.values[object_id]))
            return

        if text.startswith("unpack "):
            if isinstance(value, (list, tuple)):
                for outlet in range(len(value) - 1, -1, -1):
                    self._emit(object_id, outlet, value[outlet])
            return

        if text.startswith("clip "):
            if inlet != 0:
                raise AssertionError(f"unsupported simulated clip inlet {inlet}")
            minimum, maximum = map(float, text.split()[1:3])
            self._emit(
                object_id,
                0,
                min(max(float(value), minimum), maximum),
            )
            return

        if text.startswith("+ "):
            if inlet == 1:
                self.values[object_id][0] = float(value)
            elif inlet == 0:
                self._emit(
                    object_id,
                    0,
                    float(value) + self.values[object_id][0],
                )
            else:
                raise AssertionError(f"unsupported simulated + inlet {inlet}")
            return

        if text.startswith("expr "):
            if isinstance(value, (list, tuple)):
                for index, item in enumerate(value):
                    self.values[object_id][index] = float(item)
                self._emit(object_id, 0, self._evaluate_expr(object_id))
            else:
                self.values[object_id][inlet] = float(value)
                if inlet == 0:
                    self._emit(object_id, 0, self._evaluate_expr(object_id))
            return

        if text.startswith("sel "):
            selector = float(text.split()[1])
            if value == selector:
                self._emit(object_id, 0, _BANG)
            else:
                self._emit(object_id, 1, value)
            return

        if text.startswith("speedlim "):
            self._emit(object_id, 0, value)
            return

        raise AssertionError(f"unsupported simulated object {object_id}: {text!r}")

    def load(self):
        for object_id, box in self.boxes.items():
            text = box.get("text", "")
            if text.startswith("loadmess "):
                value = float(text.split(maxsplit=1)[1])
                self._emit(object_id, 0, value)

    def send(self, object_id, inlet, value):
        self._receive(object_id, inlet, value)

    def outputs_from(self, object_id):
        return [
            value
            for source, outlet, value in self.emissions
            if source == object_id and outlet == 0
        ]


class EuterpeListenPatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = PATCH_PATH.read_text(encoding="utf-8")
        cls.patch = json.loads(cls.source)
        cls.boxes = list(_boxes(cls.patch))
        cls.texts = [box.get("text", "") for box in cls.boxes]
        cls.by_id = {box["id"]: box for box in cls.boxes}
        cls.root_by_id = {
            item["box"]["id"]: item["box"]
            for item in cls.patch["patcher"]["boxes"]
        }
        cls.edges = _edges(cls.patch)
        cls.generator = runpy.run_path(str(GENERATOR_PATH), run_name="_patch_test")

    def test_patch_is_json_and_every_line_endpoint_exists(self):
        self.assertEqual(set(self.patch), {"patcher"})
        self.assertIsInstance(self.patch["patcher"].get("boxes"), list)
        self.assertIsInstance(self.patch["patcher"].get("lines"), list)

        for patcher in _patchers(self.patch["patcher"]):
            ids = {item["box"]["id"] for item in patcher.get("boxes", [])}
            for item in patcher.get("lines", []):
                line = item["patchline"]
                self.assertIn(line["source"][0], ids)
                self.assertIn(line["destination"][0], ids)
                self.assertGreaterEqual(line["source"][1], 0)
                self.assertGreaterEqual(line["destination"][1], 0)
                boxes_by_id = {
                    box["box"]["id"]: box["box"]
                    for box in patcher.get("boxes", [])
                }
                self.assertLess(
                    line["source"][1],
                    boxes_by_id[line["source"][0]]["numoutlets"],
                )
                self.assertLess(
                    line["destination"][1],
                    boxes_by_id[line["destination"][0]]["numinlets"],
                )
            for item in patcher.get("boxes", []):
                box = item["box"]
                self.assertEqual(len(box.get("outlettype", [])), box["numoutlets"])

    def test_no_duplicate_patchline_endpoint_pairs_in_any_patcher(self):
        duplicates = []
        for patcher_index, patcher in enumerate(_patchers(self.patch["patcher"])):
            endpoint_pairs = [
                (
                    tuple(line["source"]),
                    tuple(line["destination"]),
                )
                for item in patcher.get("lines", [])
                for line in [item["patchline"]]
            ]
            duplicates.extend(
                (patcher_index, endpoints, count)
                for endpoints, count in Counter(endpoint_pairs).items()
                if count > 1
            )
        self.assertEqual(duplicates, [])

    def test_object_vocabulary_is_allowlisted_and_deprecated_objects_are_absent(self):
        self.assertTrue(
            all(box.get("maxclass") in ALLOWED_MAX_CLASSES for box in self.boxes)
        )
        self.assertEqual(
            len(ALLOWED_MAX_CLASSES),
            sum(
                len(category_classes)
                for category_classes
                in ALLOWED_MAX_CLASSES_BY_REFERENCE_CATEGORY.values()
            ),
        )
        self.assertTrue(ALLOWED_OBJECTS.isdisjoint(DENIED_MAX_OBJECTS))
        for box in self.boxes:
            if box.get("maxclass") != "newobj":
                continue
            text = box.get("text", "")
            object_name = text.split(maxsplit=1)[0]
            with self.subTest(object_name=object_name, text=text):
                self.assertNotIn(object_name, DENIED_MAX_OBJECTS)
                self.assertIn(object_name, ALLOWED_OBJECTS)
                if object_name == "expr":
                    self.assertNotRegex(text, re.compile(r"\bif\s*\(|\?", re.IGNORECASE))

    def test_audited_max_object_port_counts(self):
        expected_ports = {
            "gate 1": (2, 1),
            "snapshot~": (2, 1),
            "snapshot~ 100": (2, 1),
            "selector~ 3 3": (4, 1),
            "average~ 192000": (1, 1),
            "average~ 192000 @mode rms": (1, 1),
            "meter~": (1, 1),
            "peakamp~ 0": (2, 1),
            "speedlim 80": (2, 1),
            "speedlim 100": (2, 1),
            "counter 1 2147483647": (5, 4),
            "counter 0 20": (5, 4),
            "ctlout \"IAC Driver Euterpe\"": (3, 0),
            "split 0 127": (3, 2),
            "line 0.": (3, 2),
            "flush": (2, 2),
            "delay 3000": (2, 1),
            "> 0": (2, 1),
            f"udpreceive {SCORE_PORT}": (1, 1),
            "udpsend 127.0.0.1 9004": (1, 0),
            "dac~ 15 16": (2, 0),
            "buffer~ euterpe_capture_preroll 12000 2": (1, 2),
            "record~ euterpe_capture_preroll 2 @loop 1 @append 1": (4, 1),
            "buffer~ euterpe_capture_export 9000 2 @filetype wave @format int24": (1, 2),
            "v8 euterpe_capture.js": (1, 1),
            "v8 euterpe_sampler.js": (1, 1),
            "thispatcher": (1, 2),
            "deferlow": (1, 1),
            "prepend /eu/captured": (1, 1),
            "unpack s f": (1, 2),
            "pack s f": (2, 1),
        }
        for text, expected in expected_ports.items():
            objects = []
            for box in self.boxes:
                if text == "meter~":
                    matches = box.get("maxclass") == "meter~"
                elif text == "inlet":
                    matches = box.get("maxclass") == "inlet"
                else:
                    matches = (
                        box.get("maxclass") == "newobj"
                        and box.get("text") == text
                    )
                if matches:
                    objects.append(box)
            self.assertTrue(objects, f"missing {text}")
            for box in objects:
                with self.subTest(text=text, box=box["id"]):
                    self.assertEqual((box["numinlets"], box["numoutlets"]), expected)
        for box in self.boxes:
            if box.get("maxclass") != "newobj":
                continue
            text = box.get("text", "")
            object_name, *arguments = text.split()
            if object_name == "route":
                expected = (len(arguments) + 1, len(arguments) + 1)
            elif object_name == "unpack":
                expected = (1, len(arguments))
            elif object_name == "sel":
                expected = (len(arguments) + 1, len(arguments) + 1)
            elif object_name == "noteout":
                expected = (3, 0)
            elif object_name == "ctlout":
                expected = (3, 0)
            elif object_name == "prepend":
                expected = (1, 1)
            elif object_name == "inlet":
                expected = (0, 1)
            elif object_name == "outlet":
                expected = (1, 0)
            elif object_name in {"i", "f", "loadmess", "metro", "speedlim"}:
                expected = (2, 1) if object_name in {"i", "f", "metro", "speedlim"} else (1, 1)
            elif object_name == "change":
                expected = (1, 3)
            elif object_name == "counter":
                expected = (5, 4)
            elif object_name == "gate":
                expected = (2, 1)
            elif object_name == "split":
                expected = (3, 2)
            elif object_name == "line":
                expected = (3, 2)
            elif object_name == "flush":
                expected = (2, 2)
            elif object_name == "delay":
                expected = (2, 1)
            elif object_name == "udpsend":
                expected = (1, 0)
            elif object_name == "udpreceive":
                expected = (1, 1)
            elif object_name == "v8":
                expected = (1, 1)
            elif object_name == "dac~":
                expected = (2, 0)
            elif object_name == "groove~":
                expected = (3, 2)
            elif object_name == "buffer~":
                expected = (1, 2)
            elif object_name == "r":
                expected = (1, 1)
            elif object_name == "sig~":
                expected = (1, 1)
            elif object_name == "line~":
                expected = (2, 1)
            elif object_name == "clip~":
                expected = (3, 1)
            elif object_name in {"pack", "pak"}:
                expected = (len(arguments), 1)
            elif object_name == "t":
                expected = (1, len(arguments))
            elif object_name == "expr":
                inlet_count = max(
                    (
                        int(index)
                        for index in re.findall(r"\$[fi](\d+)", text)
                    ),
                    default=1,
                )
                expected = (inlet_count, 1)
            else:
                continue
            with self.subTest(text=text, box=box["id"]):
                self.assertEqual((box["numinlets"], box["numoutlets"]), expected)
        for box in self.boxes:
            if box.get("maxclass") == "flonum":
                with self.subTest(box=box["id"]):
                    self.assertEqual((box["numinlets"], box["numoutlets"]), (1, 2))
                    self.assertEqual(box["outlettype"], ["", "bang"])

    def test_every_gate_uses_control_inlet_zero_and_data_inlets_one_or_higher(self):
        gate_count = 0
        for patcher in _patchers(self.patch["patcher"]):
            boxes = {
                item["box"]["id"]: item["box"]
                for item in patcher.get("boxes", [])
            }
            incoming = {}
            for item in patcher.get("lines", []):
                line = item["patchline"]
                source_id, source_outlet = line["source"]
                destination_id, destination_inlet = line["destination"]
                incoming.setdefault(destination_id, []).append(
                    (source_id, source_outlet, destination_inlet)
                )

            for gate_id, gate in boxes.items():
                if not gate.get("text", "").startswith("gate "):
                    continue
                gate_count += 1
                self.assertGreaterEqual(gate["numinlets"], 2)
                gate_edges = incoming.get(gate_id, [])
                control_edges = [
                    edge for edge in gate_edges if edge[2] == 0
                ]
                data_edges = [
                    edge for edge in gate_edges if edge[2] >= 1
                ]
                self.assertTrue(control_edges, f"{gate_id} has no control source")
                self.assertTrue(data_edges, f"{gate_id} has no data source")

                for source_id, source_outlet, destination_inlet in gate_edges:
                    source = boxes[source_id]
                    self.assertLess(source_outlet, source["numoutlets"])
                    self.assertLess(destination_inlet, gate["numinlets"])
                    is_control = _is_gate_control_source(source, source_outlet)
                    with self.subTest(
                        gate=gate_id,
                        source=source_id,
                        outlet=source_outlet,
                        inlet=destination_inlet,
                    ):
                        if destination_inlet == 0:
                            self.assertTrue(
                                is_control,
                                f"gate control inlet received data from {source.get('text', source_id)!r}",
                            )
                            self.assertNotIn("feature", source_id)
                        else:
                            self.assertGreaterEqual(destination_inlet, 1)
                            if (
                                gate_id == "capture-sample-rate-gate"
                                and source_id == "capture-sample-rate-order"
                                and source_outlet == 0
                            ):
                                # This outlet carries the DSP-rate value through
                                # the message gate, rather than gate control.
                                is_control = False
                            self.assertFalse(
                                is_control,
                                f"gate data inlet received control from {source.get('text', source_id)!r}",
                            )

        self.assertGreater(gate_count, 0)

        # All wired inputs to pack/pak and expr objects must address real inlets.
        for patcher in _patchers(self.patch["patcher"]):
            boxes = {
                item["box"]["id"]: item["box"]
                for item in patcher.get("boxes", [])
            }
            for item in patcher.get("lines", []):
                line = item["patchline"]
                destination_id, destination_inlet = line["destination"]
                destination = boxes[destination_id]
                text = destination.get("text", "")
                object_name = text.split(maxsplit=1)[0] if text else ""
                if object_name in {"pack", "pak", "expr"}:
                    with self.subTest(
                        object=destination_id,
                        inlet=destination_inlet,
                    ):
                        self.assertGreaterEqual(destination_inlet, 0)
                        self.assertLess(
                            destination_inlet,
                            destination["numinlets"],
                        )

    def test_only_loopback_senders_and_no_audio_or_other_network_output(self):
        senders = [text for text in self.texts if text.startswith("udpsend")]
        self.assertCountEqual(
            senders,
            [
                "udpsend 127.0.0.1 9001",
                f"udpsend 127.0.0.1 {CUE_PORT}",
                "udpsend 127.0.0.1 9004",
                "udpsend 127.0.0.1 9004",
            ],
        )
        self.assertEqual(
            self.by_id["score-receiver"]["text"],
            f"udpreceive {SCORE_PORT}",
        )
        object_names = {
            box.get("text", "").split(maxsplit=1)[0]
            for box in self.boxes
            if box.get("maxclass") == "newobj" and box.get("text")
        }
        self.assertNotIn("oscparse", object_names)
        self.assertIn(
            ("score-receiver", 0, "score-address-route", 0),
            self.edges,
        )
        self.assertIn(f"udpreceive {SCORE_PORT}", self.texts)

        forbidden = (
            r"\bezdac~\b",
            r"\bsfrecord~\b",
            r"\bbuffer~\s+write\b",
            r"\bsend~\b",
            r"\bplugsend~\b",
            r"\bmxj\s+net\b",
            r"\bjweb\b",
            r"\bmaxurl\b",
            rf"\budpsend\b(?!\s+127\.0\.0\.1\s+(?:9001|{CUE_PORT}|9004)\b)",
        )
        all_text = "\n".join(self.texts)
        for pattern in forbidden:
            with self.subTest(pattern=pattern):
                self.assertNotRegex(all_text, re.compile(pattern, re.IGNORECASE))

        network_objects = [
            box.get("text", "")
            for box in self.boxes
            if box.get("maxclass") == "newobj"
            and re.match(
                r"^\s*(udp|mxj\s+net|jweb|maxurl)",
                box.get("text", ""),
                re.IGNORECASE,
            )
        ]
        self.assertCountEqual(
            network_objects,
            [
                f"udpreceive {SCORE_PORT}",
                "udpsend 127.0.0.1 9001",
                f"udpsend 127.0.0.1 {CUE_PORT}",
                "udpsend 127.0.0.1 9004",
                "udpsend 127.0.0.1 9004",
            ],
        )
        self.assertEqual(
            [
                box.get("text")
                for box in self.boxes
                if box.get("maxclass") == "newobj"
                and box.get("text", "").startswith("dac~")
            ],
            ["dac~ 15 16"],
        )
        self.assertFalse(any(box.get("maxclass") == "ezdac~" for box in self.boxes))

        comments = "\n".join(
            box.get("text", "")
            for box in self.boxes
            if box.get("maxclass") == "comment"
        )
        self.assertIn("listens on all interfaces", comments)
        self.assertIn("Only the 127.0.0.1 score sender is used", comments)
        self.assertIn("OWNER CHECK", comments)
        self.assertIn("macOS firewall", comments)

    def test_both_sources_have_contract_pack_and_address_prepend(self):
        metro_intervals = [
            int(match.group(1))
            for text in self.texts
            if (match := re.match(r"^metro\s+(\d+)$", text))
        ]
        self.assertEqual(metro_intervals.count(125), 2)
        self.assertEqual(metro_intervals.count(1000), 1)

        for source in ("lottery", "voice"):
            with self.subTest(source=source):
                pack = [
                    box
                    for box in self.boxes
                    if box.get("varname") == f"{source}_feature_pack"
                ]
                prepend = [
                    box
                    for box in self.boxes
                    if box.get("varname") == f"{source}_osc_prepend"
                ]
                self.assertEqual(len(pack), 1)
                self.assertEqual(pack[0]["text"], "pack i i f f i f f")
                self.assertEqual(len(prepend), 1)
                self.assertEqual(prepend[0]["text"], "prepend /euterpe/features")

        self.assertIn("adc~ 1 2", self.texts)
        self.assertIn("adc~ 15 16", self.texts)
        self.assertEqual(self.texts.count("metro 125"), 2)

    def test_second_source_is_the_analysis_only_program_bus_output_tap(self):
        self.assertIn("OUTPUT TAP (analysis only; source 1)", self.texts)
        self.assertIn(
            "Output tap (analysis only): Live Program Bus → Ext. Out 13/14 → "
            "BlackHole 3–4 = aggregate inputs 15–16; never a Live input "
            "(OWNER CHECK)",
            self.texts,
        )
        self.assertNotIn("VOICE ANALYSIS FEED (source 1)", self.texts)

    def test_each_packed_feature_comes_from_its_bounded_source_chain(self):
        edges = {
            (
                line["patchline"]["source"][0],
                line["patchline"]["source"][1],
                line["patchline"]["destination"][0],
                line["patchline"]["destination"][1],
            )
            for line in self.patch["patcher"]["lines"]
        }
        by_id = {box["id"]: box for box in self.boxes}

        for source in ("lottery", "voice"):
            pack_id = f"{source}-feature-pack"
            expected_edges = (
                (f"{source}-counter", 0, pack_id, 0),
                (f"{source}-source-constant", 0, pack_id, 1),
                (f"{source}-loudness-store", 0, pack_id, 2),
                (f"{source}-brightness-clip", 0, pack_id, 3),
                (f"{source}-onset-latch", 0, pack_id, 4),
                (f"{source}-pitch-store", 0, pack_id, 5),
                (f"{source}-salience", 0, pack_id, 6),
                (f"{source}-sigmund", 0, f"{source}-pitch-normalize", 0),
                (f"{source}-pitch-normalize", 0, f"{source}-pitch-store", 1),
                (f"{source}-env-offset-add", 0, f"{source}-env-dbfs-store", 1),
                (f"{source}-env-dbfs-display-load", 0, f"{source}-env-dbfs-display", 0),
                (f"{source}-pitch-env-order", 1, f"{source}-env-dbfs-store", 0),
                (f"{source}-env-dbfs-store", 0, f"{source}-salience-pair", 1),
                (f"{source}-env-dbfs-store", 0, f"{source}-env-dbfs-display", 0),
                (f"{source}-env-dbfs-store", 0, f"{source}-onset-frame-order", 0),
                (f"{source}-pitch-store", 0, f"{source}-pitch-stability-order", 0),
                (f"{source}-pitch-stability-order", 1, f"{source}-pitch-change", 0),
                (f"{source}-pitch-stability-order", 0, f"{source}-pitch-change", 1),
                (f"{source}-pitch-change-initial", 0, f"{source}-pitch-change", 1),
                (f"{source}-pitch-change", 0, f"{source}-salience-pair", 3),
                (f"{source}-pitch-stability-order", 0, f"{source}-salience-pair", 0),
                (f"{source}-salience-gate-load", 0, f"{source}-salience-gate-number", 0),
                (f"{source}-salience-gate-number", 0, f"{source}-salience-pair", 2),
                (f"{source}-salience-pair", 0, f"{source}-salience", 0),
                (f"{source}-zerox", 1, f"{source}-crossings-average", 0),
                (f"{source}-crossings-average", 0, f"{source}-snapshot", 0),
                (f"{source}-sample-order", 2, f"{source}-snapshot", 1),
                (f"{source}-snapshot", 0, f"{source}-brightness-inputs", 0),
                (f"{source}-brightness-window-samples", 0, f"{source}-crossings-average", 0),
                ("dspstate", 1, f"{source}-brightness-inputs", 1),
                ("dspstate", 1, f"{source}-brightness-window-samples", 0),
                (f"{source}-brightness-inputs", 0, f"{source}-brightness-rate", 0),
                (f"{source}-brightness-rate", 0, f"{source}-brightness-clip", 0),
                (f"{source}-env-offset-add", 0, f"{source}-onset-env-order", 0),
                (f"{source}-onset-env-order", 1, f"{source}-onset-current", 1),
                (f"{source}-onset-env-order", 0, f"{source}-onset-detect-order", 0),
                (f"{source}-onset-detect-order", 1, f"{source}-onset-floor", 0),
                (f"{source}-onset-floor", 0, f"{source}-onset-detect-inputs", 1),
                (f"{source}-onset-detect-order", 0, f"{source}-onset-detect-inputs", 0),
                (f"{source}-onset-threshold-load", 0, f"{source}-onset-threshold-number", 0),
                (f"{source}-onset-threshold-number", 0, f"{source}-onset-detect-inputs", 2),
                (f"{source}-onset-detect-inputs", 0, f"{source}-onset-rise-test", 0),
                (f"{source}-onset-frame-order", 1, f"{source}-onset-floor", 0),
                (f"{source}-onset-frame-order", 0, f"{source}-onset-floor-inputs", 0),
                (f"{source}-onset-floor", 0, f"{source}-onset-floor-inputs", 1),
                (f"{source}-onset-floor-inputs", 0, f"{source}-onset-floor-next", 0),
                (f"{source}-onset-floor-next", 0, f"{source}-onset-floor", 1),
                (f"{source}-onset-select", 0, f"{source}-onset-current", 0),
                (f"{source}-onset-current", 0, f"{source}-onset-floor", 1),
                (f"{source}-sample-order", 4, f"{source}-onset-read-reset-order", 0),
                (f"{source}-onset-read-reset-order", 1, f"{source}-onset-latch", 0),
                (f"{source}-onset-read-reset-order", 0, f"{source}-onset-reset", 0),
                (f"{source}-onset-reset", 0, f"{source}-onset-latch", 1),
                (f"{source}-sample-order", 1, f"{source}-rms-sample-order", 0),
                (f"{source}-rms-sample-order", 1, f"{source}-rms-snapshot", 1),
                (f"{source}-rms-sample-order", 0, f"{source}-loudness-store", 0),
                (f"{source}-rms-average", 0, f"{source}-rms-snapshot", 0),
                (f"{source}-rms-snapshot", 0, f"{source}-rms-dbfs", 0),
                (f"{source}-brightness-window-samples", 0, f"{source}-rms-average", 0),
                ("dspstate", 1, f"{source}-brightness-window-samples", 0),
                (f"{source}-prepend", 0, f"{source}-monitor-gate", 1),
                (f"{source}-monitor-gate", 0, "osc-print", 0),
            )
            if source == "voice":
                expected_edges += (
                    ("voice-half", 0, "voice-rms-average", 0),
                    ("voice-loudness-clip", 0, "voice-loudness-store", 1),
                    ("voice-sigmund", 1, "voice-env-offset-add", 0),
                    ("voice-rms-dbfs", 0, "voice-loudness-clip", 0),
                    ("voice-half", 0, "voice-sigmund", 0),
                    ("voice-half", 0, "voice-zerox", 0),
                    ("voice-pitch-env-order", 0, "voice-pitch-store", 0),
                )
            else:
                expected_edges += (
                    ("lottery-pitch-env-order", 2, "lottery-pitch-store", 0),
                    ("lottery-pitch-env-order", 0, "lottery-pitch-reset", 0),
                    ("lottery-pitch-reset", 0, "lottery-pitch-store", 1),
                    ("lottery-selector", 0, "lottery-dc-lowpass", 0),
                    ("lottery-selector", 0, "lottery-dc-highpass", 0),
                    ("lottery-dc-lowpass", 0, "lottery-dc-highpass", 1),
                    ("lottery-pitch-selector", 0, "lottery-sigmund", 0),
                    ("lottery-dc-highpass", 0, "lottery-zerox", 0),
                    ("lottery-dc-highpass", 0, "lottery-rms-average", 0),
                    ("lottery-rms-dbfs", 0, "lottery-env-offset-add", 0),
                    ("lottery-env-offset-add", 0, "lottery-loudness-clip", 0),
                    ("lottery-loudness-clip", 0, "lottery-loudness-store", 1),
                )
            for edge in expected_edges:
                with self.subTest(source=source, edge=edge):
                    self.assertIn(edge, edges)

            self.assertEqual(by_id[f"{source}-loudness-clip"]["text"], "clip -120. 6.")
            self.assertEqual(by_id[f"{source}-brightness-clip"]["text"], "clip 0. 24000.")
            self.assertIn("-1.", by_id[f"{source}-pitch-normalize"]["text"])
            self.assertIn("127.", by_id[f"{source}-pitch-normalize"]["text"])
            self.assertIn("($f1 < 0.)", by_id[f"{source}-pitch-normalize"]["text"])
            self.assertIn(
                "expr $f1 * $f2 / 2.",
                by_id[f"{source}-brightness-rate"]["text"],
            )
            self.assertEqual(by_id[f"{source}-brightness-inputs"]["text"], "pak f f")
            self.assertEqual(by_id[f"{source}-brightness-rate"]["numinlets"], 2)
            self.assertIn(
                "($f1 >= 0. && $f2 >= $f3)",
                by_id[f"{source}-salience"]["text"],
            )
            self.assertIn("abs($f4) / 0.5", by_id[f"{source}-salience"]["text"])
            self.assertNotIn("value", by_id[f"{source}-salience-gate-number"])
            self.assertNotIn("value", by_id[f"{source}-onset-threshold-number"])
            self.assertEqual(by_id[f"{source}-onset-frame-order"]["text"], "t f b")
            self.assertEqual(by_id[f"{source}-onset-env-order"]["text"], "t f f")
            self.assertEqual(by_id[f"{source}-onset-detect-order"]["text"], "t f b")
            self.assertEqual(by_id[f"{source}-onset-floor"]["text"], "f -120.")
            self.assertEqual(
                by_id[f"{source}-pitch-env-order"]["text"],
                "t b b" if source == "voice" else "t b b b",
            )
            self.assertEqual(
                f"{source}-pitch-reset" in by_id,
                source == "lottery",
            )
            self.assertEqual(
                by_id[f"{source}-onset-rise-test"]["text"],
                "expr ($f1 - $f2) > $f3",
            )
            self.assertIn(
                r"min($f1\, $f2 + 1.)",
                by_id[f"{source}-onset-floor-next"]["text"],
            )
            offset_default = "0." if source == "lottery" else "-100."
            self.assertEqual(
                by_id[f"{source}-env-offset-add"]["text"],
                f"+ {offset_default}",
            )
            self.assertEqual(
                by_id[f"{source}-env-offset-load"]["text"],
                f"loadmess {offset_default}",
            )
            self.assertEqual(by_id[f"{source}-env-offset-number"]["maxclass"], "flonum")
            self.assertNotIn("value", by_id[f"{source}-env-offset-number"])
            self.assertEqual(
                by_id[f"{source}-env-offset-number"].get("varname"),
                f"{source}_env_offset",
            )
            self.assertEqual(
                by_id[f"{source}-env-dbfs-display"].get("varname"),
                f"{source}_env_dbfs_display",
            )
            self.assertIn("Editable env dBFS offset", self.texts)
            if source == "lottery":
                self.assertIn("Editable RMS dBFS correction", self.texts)

    def test_mic_and_output_tap_use_rms_loudness_with_mic_pitch_only_from_sigmund(self):
        by_id = {box["id"]: box for box in self.boxes}
        for source in ("lottery", "voice"):
            self.assertEqual(
                by_id[f"{source}-rms-average"]["text"],
                "average~ 192000 @mode rms",
            )
            self.assertEqual(
                by_id[f"{source}-rms-dbfs"]["text"],
                r"expr 20. * log10(max($f1\, 0.000001))",
            )
            self.assertEqual(
                by_id[f"{source}-loudness-clip"]["text"],
                "clip -120. 6.",
            )
            self.assertIn(
                (
                    f"{source}-loudness-store",
                    0,
                    f"{source}-feature-pack",
                    2,
                ),
                self.edges,
            )

        self.assertIn(
            ("voice-env-offset-add", 0, "voice-env-dbfs-store", 1),
            self.edges,
        )
        self.assertNotIn(
            ("voice-env-offset-add", 0, "voice-loudness-clip", 0),
            self.edges,
        )
        self.assertNotIn(("lottery-sigmund", 1, "lottery-env-offset-add", 0), self.edges)
        self.assertNotIn(
            ("lottery-sigmund", 1, "lottery-env-dbfs-store", 1),
            self.edges,
        )
        self.assertEqual(
            {
                edge
                for edge in self.edges
                if edge[0] == "lottery-sigmund" and edge[1] == 1
            },
            set(),
        )
        for edge in (
            ("lottery-env-offset-add", 0, "lottery-loudness-clip", 0),
            ("lottery-loudness-clip", 0, "lottery-loudness-store", 1),
            ("lottery-sample-order", 1, "lottery-rms-sample-order", 0),
            ("lottery-rms-sample-order", 1, "lottery-rms-snapshot", 1),
            ("lottery-rms-sample-order", 0, "lottery-loudness-store", 0),
            ("lottery-rms-dbfs", 0, "lottery-env-offset-add", 0),
            ("lottery-env-offset-add", 0, "lottery-env-dbfs-store", 1),
            ("lottery-env-offset-add", 0, "lottery-onset-env-order", 0),
        ):
            with self.subTest(microphone_edge=edge):
                self.assertIn(edge, self.edges)

    def test_mic_and_output_tap_rms_sampling_order_and_dbfs_mapping_floor(self):
        by_id = {box["id"]: box for box in self.boxes}
        for source in ("lottery", "voice"):
            self.assertEqual(by_id[f"{source}-rms-sample-order"]["text"], "t b b")
            self.assertEqual(
                by_id[f"{source}-brightness-window-samples"]["text"],
                "expr int($f1 * 0.125)",
            )
            self.assertIn(
                (f"{source}-sample-order", 1, f"{source}-rms-sample-order", 0),
                self.edges,
            )
            self.assertIn(
                (
                    f"{source}-rms-sample-order",
                    1,
                    f"{source}-rms-snapshot",
                    1,
                ),
                self.edges,
            )
            self.assertIn(
                (
                    f"{source}-rms-sample-order",
                    0,
                    f"{source}-loudness-store",
                    0,
                ),
                self.edges,
            )
            order = _MessageDomainSimulator(
                self.patch, {f"{source}-rms-sample-order"}
            )
            order.send(f"{source}-rms-sample-order", 0, _BANG)
            self.assertEqual(
                [(outlet, value) for _, outlet, value in order.emissions],
                [(1, _BANG), (0, _BANG)],
            )

        for amplitude, expected_dbfs in (
            (0.0, -120.0),
            (1e-8, -120.0),
            (1e-6, -120.0),
            (0.5, 20.0 * log10(0.5)),
            (1.0, 0.0),
            (2.0, 6.0),
        ):
            for source in ("lottery", "voice"):
                with self.subTest(source=source, amplitude=amplitude):
                    object_ids = {
                        f"{source}-rms-dbfs",
                        f"{source}-env-offset-add",
                        f"{source}-loudness-clip",
                        f"{source}-loudness-store",
                        f"{source}-feature-pack",
                    }
                    loudness = _MessageDomainSimulator(self.patch, object_ids)
                    loudness.load()
                    loudness.send(f"{source}-rms-dbfs", 0, amplitude)
                    loudness.send(f"{source}-loudness-store", 0, _BANG)
                    loudness.send(f"{source}-feature-pack", 0, 1)
                    self.assertAlmostEqual(
                        loudness.outputs_from(f"{source}-feature-pack")[-1][2],
                        expected_dbfs,
                    )

    def test_every_flonum_is_initialized_by_a_loadmess_default(self):
        by_id = {box["id"]: box for box in self.boxes}
        edges = {
            (
                line["patchline"]["source"][0],
                line["patchline"]["source"][1],
                line["patchline"]["destination"][0],
                line["patchline"]["destination"][1],
            )
            for line in self.patch["patcher"]["lines"]
        }

        flonums = [box for box in self.boxes if box.get("maxclass") == "flonum"]
        self.assertEqual(len(flonums), 8)
        for box in self.boxes:
            if box.get("maxclass") in {"flonum", "toggle", "live.toggle"}:
                with self.subTest(canonical_box=box["id"]):
                    self.assertNotIn("value", box)
        expected_defaults = {
            "env_offset": -100.0,
            "env_dbfs_display": -120.0,
            "onset_rise_db": 6.0,
            "salience_gate_dbfs": -60.0,
        }
        for box in flonums:
            with self.subTest(box=box["id"]):
                self.assertNotIn("value", box)
                loaders = [
                    source_id
                    for source_id, outlet, destination_id, inlet in edges
                    if destination_id == box["id"] and inlet == 0 and outlet == 0
                    and by_id[source_id].get("text", "").startswith("loadmess ")
                ]
                self.assertEqual(len(loaders), 1)
                loader = by_id[loaders[0]]
                self.assertEqual(loader["maxclass"], "newobj")
                loaded_value = float(loader["text"].split(maxsplit=1)[1])
                suffix = (
                    box["varname"]
                    .removeprefix("lottery_")
                    .removeprefix("voice_")
                )
                expected = (
                    0.0
                    if box["varname"] == "lottery_env_offset"
                    else expected_defaults[suffix]
                )
                self.assertEqual(loaded_value, expected)

    def test_message_domain_pitch_salience_and_onset_ordering(self):
        pitch_ids = {
            "lottery-pitch-store",
            "lottery-pitch-stability-order",
            "lottery-pitch-change",
            "lottery-pitch-change-initial",
            "lottery-salience-pair",
            "lottery-salience-gate-number",
            "lottery-salience-gate-load",
            "lottery-salience",
            "lottery-env-dbfs-store",
        }
        pitch = _MessageDomainSimulator(self.patch, pitch_ids)
        pitch.load()
        self.assertEqual(pitch.values["lottery-salience-pair"][2], -60.0)

        def pitch_frame(midi_pitch, dbfs):
            pitch.send("lottery-env-dbfs-store", 1, dbfs)
            pitch.send("lottery-env-dbfs-store", 0, _BANG)
            pitch.send("lottery-pitch-store", 1, midi_pitch)
            pitch.send("lottery-pitch-store", 0, _BANG)
            return (
                pitch.outputs_from("lottery-pitch-change")[-1],
                pitch.outputs_from("lottery-salience")[-1],
            )

        stable = [pitch_frame(64, -20.0) for _ in range(3)]
        self.assertEqual(stable[-1], (0.0, 1.0))
        self.assertEqual(stable[1:], [(0.0, 1.0), (0.0, 1.0)])
        self.assertEqual(pitch_frame(-1, -20.0)[1], 0.0)
        self.assertEqual(pitch_frame(64, -20.0)[1], 0.0)
        self.assertEqual(pitch_frame(64, -61.0)[1], 0.0)

        pitch_frame_order = _MessageDomainSimulator(
            self.patch,
            {
                "lottery-pitch-store",
                "lottery-pitch-env-order",
                "lottery-pitch-reset",
            },
        )
        pitch_frame_order.send("lottery-pitch-store", 1, 64.0)
        pitch_frame_order.send("lottery-pitch-env-order", 0, _BANG)
        pitch_frame_order.send("lottery-pitch-env-order", 0, _BANG)
        self.assertEqual(
            pitch_frame_order.outputs_from("lottery-pitch-store"),
            [64.0, -1.0],
        )

        onset_ids = {
            "lottery-onset-env-order",
            "lottery-onset-current",
            "lottery-onset-detect-order",
            "lottery-onset-floor",
            "lottery-onset-detect-inputs",
            "lottery-onset-threshold-load",
            "lottery-onset-threshold-number",
            "lottery-onset-rise-test",
            "lottery-onset-select",
            "lottery-onset-one",
            "lottery-onset-hold",
            "lottery-onset-latch",
            "lottery-onset-read-reset-order",
            "lottery-onset-reset",
        }
        onset = _MessageDomainSimulator(self.patch, onset_ids)
        onset.load()
        self.assertEqual(onset.values["lottery-onset-detect-inputs"][2], 6.0)
        onset.send("lottery-onset-floor", 1, -40.0)
        onset.send("lottery-onset-env-order", 0, -40.0)
        self.assertEqual(onset.values["lottery-onset-latch"], 0)
        onset.send("lottery-onset-env-order", 0, -25.0)
        self.assertEqual(onset.values["lottery-onset-latch"], 1)
        onset.send("lottery-onset-read-reset-order", 0, _BANG)
        self.assertEqual(onset.outputs_from("lottery-onset-latch")[-1], 1)
        self.assertEqual(onset.values["lottery-onset-latch"], 0)
        onset.send("lottery-onset-read-reset-order", 0, _BANG)
        self.assertEqual(onset.outputs_from("lottery-onset-latch")[-1], 0)

    def test_lottery_input_selection_defaults_to_average_and_meters_are_display_only(self):
        by_id = {box["id"]: box for box in self.boxes}
        edges = {
            (
                line["patchline"]["source"][0],
                line["patchline"]["source"][1],
                line["patchline"]["destination"][0],
                line["patchline"]["destination"][1],
            )
            for line in self.patch["patcher"]["lines"]
        }
        self.assertEqual(by_id["lottery-adc"]["text"], "adc~ 1 2")
        self.assertEqual(by_id["lottery-adc"]["numoutlets"], 2)
        self.assertEqual(by_id["lottery-selector"]["text"], "selector~ 3 3")
        self.assertEqual((by_id["lottery-selector"]["numinlets"], by_id["lottery-selector"]["numoutlets"]), (4, 1))
        self.assertIn(
            "opens input 3 at load",
            by_id["lottery-selector-note"]["text"],
        )
        self.assertEqual(by_id["lottery-half"]["text"], "*~ 0.5")
        self.assertEqual(
            by_id["lottery-dc-lowpass"]["text"],
            f"onepole~ {self.generator['MIC_DC_BLOCK_ONEPOLE_COEFFICIENT']:.8g}",
        )
        self.assertEqual(by_id["lottery-dc-highpass"]["text"], "-~")
        self.assertIn(
            "a0 = sin(20π/24000) at 48 kHz",
            by_id["lottery-dc-block-note"]["text"],
        )
        for edge in (
            ("lottery-adc", 0, "lottery-channel-1-meter", 0),
            ("lottery-adc", 1, "lottery-channel-2-meter", 0),
            ("lottery-adc", 0, "lottery-selector", 1),
            ("lottery-adc", 1, "lottery-selector", 2),
            ("lottery-half", 0, "lottery-selector", 3),
            ("lottery-selector", 0, "lottery-selected-meter", 0),
            ("lottery-selector", 0, "lottery-dc-lowpass", 0),
            ("lottery-selector", 0, "lottery-dc-highpass", 0),
            ("lottery-dc-lowpass", 0, "lottery-dc-highpass", 1),
            ("lottery-dc-highpass", 0, "lottery-pitch-selector", 2),
            ("lottery-pitch-selector", 0, "lottery-sigmund", 0),
            ("lottery-dc-highpass", 0, "lottery-zerox", 0),
            ("lottery-dc-highpass", 0, "lottery-rms-average", 0),
            ("lottery-select-1", 0, "lottery-selector", 0),
            ("lottery-select-2", 0, "lottery-selector", 0),
            ("lottery-select-3", 0, "lottery-selector", 0),
        ):
            self.assertIn(edge, edges)

        self.assertEqual(by_id["voice-adc"]["text"], "adc~ 15 16")
        self.assertIn(("voice-half", 0, "voice-input-meter", 0), edges)
        meter_ids = {
            "lottery-channel-1-meter",
            "lottery-channel-2-meter",
            "lottery-selected-meter",
            "voice-input-meter",
        }
        self.assertTrue(meter_ids.issubset({box["id"] for box in self.boxes}))
        self.assertFalse(
            any(
                line["patchline"]["source"][0] in meter_ids
                for line in self.patch["patcher"]["lines"]
            )
        )

    def test_lottery_pitch_selector_raw_fallback_and_isolation(self):
        by_id = self.root_by_id
        edges = self.edges
        self.assertIn(("lottery-pitch-selector", 0, "lottery-sigmund", 0), edges)
        self.assertIn(("lottery-dc-highpass", 0, "lottery-pitch-selector", 2), edges)

        signal_sources = {
            "lottery-ortf-clean",
            "lottery-clean-mono-sum",
            "lottery-clean-mono-half",
            "lottery-clean-pitch-lowpass",
            "lottery-clean-pitch-highpass",
            "lottery-pitch-selector",
        }
        signal_edges = {
            edge
            for edge in edges
            if edge[0] in signal_sources
            and edge[1] < len(by_id[edge[0]].get("outlettype", []))
            and by_id[edge[0]]["outlettype"][edge[1]] == "signal"
        }
        self.assertEqual(
            signal_edges,
            {
                ("lottery-ortf-clean", 0, "lottery-clean-mono-sum", 0),
                ("lottery-ortf-clean", 1, "lottery-clean-mono-sum", 1),
                ("lottery-ortf-clean", 2, "lottery-clean-valid-snapshot", 0),
                ("lottery-clean-mono-sum", 0, "lottery-clean-mono-half", 0),
                ("lottery-clean-mono-half", 0, "lottery-clean-pitch-lowpass", 0),
                ("lottery-clean-mono-half", 0, "lottery-clean-pitch-highpass", 0),
                ("lottery-clean-pitch-lowpass", 0, "lottery-clean-pitch-highpass", 1),
                ("lottery-clean-pitch-highpass", 0, "lottery-pitch-selector", 1),
                ("lottery-pitch-selector", 0, "lottery-sigmund", 0),
            },
        )

        mode = _MessageDomainSimulator(
            self.patch,
            {
                "lottery-pitch-source-pair",
                "lottery-pitch-source-unpack",
                "lottery-pitch-source-map",
            },
        )
        mode.send("lottery-pitch-source-pair", 0, 1)  # cleaned requested; valid remains 0
        self.assertEqual(mode.outputs_from("lottery-pitch-source-map")[-1], 2)

    def test_brightness_uses_mean_crossings_per_sample_times_sample_rate_over_two(self):
        by_id = {box["id"]: box for box in self.boxes}
        edges = {
            (
                line["patchline"]["source"][0],
                line["patchline"]["source"][1],
                line["patchline"]["destination"][0],
                line["patchline"]["destination"][1],
            )
            for line in self.patch["patcher"]["lines"]
        }
        for source in ("lottery", "voice"):
            with self.subTest(source=source):
                self.assertIn(
                    (f"{source}-zerox", 1, f"{source}-crossings-average", 0),
                    edges,
                )
                self.assertNotIn(
                    (f"{source}-zerox", 0, f"{source}-crossings-average", 0),
                    edges,
                )
                self.assertEqual(
                    by_id[f"{source}-crossings-average"]["text"],
                    "average~ 192000",
                )
                self.assertEqual(
                    by_id[f"{source}-brightness-window-samples"]["text"],
                    "expr int($f1 * 0.125)",
                )
                self.assertEqual(
                    by_id[f"{source}-brightness-rate"]["text"],
                    "expr $f1 * $f2 / 2.",
                )
                self.assertEqual(by_id[f"{source}-brightness-inputs"]["text"], "pak f f")

        mean_crossings_per_sample = 2000 / 48000
        estimated_frequency_hz = mean_crossings_per_sample * 48000 / 2
        self.assertAlmostEqual(estimated_frequency_hz, 1000.0)
        comments = "\n".join(
            box.get("text", "")
            for box in self.boxes
            if box.get("maxclass") == "comment"
        )
        self.assertIn("average~'s default bipolar mode", comments)
        self.assertIn("zerox~ right outlet emits positive unit impulses", comments)

    def test_max_canonical_message_and_object_text_serialization(self):
        by_id = {box["id"]: box for box in self.boxes}
        self.assertEqual(by_id["dsp-start"]["text"], ";\rdsp start")
        self.assertEqual(by_id["dsp-stop"]["text"], ";\rdsp stop")
        self.assertEqual(by_id["dsp-rate-48000"]["text"], ";\rdsp sr 48000")
        self.assertEqual(by_id["dsp-rate-on-load"]["text"], "loadbang")
        self.assertIn(
            ("dsp-rate-on-load", 0, "dsp-rate-48000", 0),
            self.edges,
        )
        self.assertEqual(
            {
                edge
                for edge in self.edges
                if edge[0] == "dsp-rate-on-load" or edge[2] == "dsp-rate-on-load"
            },
            {("dsp-rate-on-load", 0, "dsp-rate-48000", 0)},
        )
        self.assertNotIn(("dsp-rate-on-load", 0, "dsp-start", 0), self.edges)
        self.assertIn(("master-toggle-on-load", 0, "obj-12", 0), self.edges)
        self.assertEqual(by_id["lottery-env-offset-number"]["outlettype"], ["", "bang"])
        for box in self.boxes:
            if box.get("maxclass") == "newobj" and box.get("text", "").startswith("expr"):
                with self.subTest(object_id=box["id"]):
                    if "," in box["text"]:
                        self.assertIn(r"\,", box["text"])
                    self.assertNotRegex(box["text"], re.compile(r"\bif\s*\(|\?", re.IGNORECASE))

    def test_mic_rms_dbfs_and_output_tap_env_keep_their_separate_roles(self):
        edges = {
            (
                line["patchline"]["source"][0],
                line["patchline"]["source"][1],
                line["patchline"]["destination"][0],
                line["patchline"]["destination"][1],
            )
            for line in self.patch["patcher"]["lines"]
        }
        for source in ("lottery", "voice"):
            with self.subTest(source=source):
                for edge in (
                    (f"{source}-env-offset-load", 0, f"{source}-env-offset-number", 0),
                    (f"{source}-env-offset-number", 0, f"{source}-env-offset-add", 1),
                    (f"{source}-env-offset-add", 0, f"{source}-env-dbfs-store", 1),
                    (f"{source}-env-dbfs-store", 0, f"{source}-salience-pair", 1),
                    (f"{source}-salience-pair", 0, f"{source}-salience", 0),
                    (f"{source}-pitch-change", 0, f"{source}-salience-pair", 3),
                ):
                    self.assertIn(edge, edges)
        self.assertIn(
            ("lottery-rms-dbfs", 0, "lottery-env-offset-add", 0),
            edges,
        )
        self.assertIn(
            ("voice-sigmund", 1, "voice-env-offset-add", 0),
            edges,
        )
        self.assertNotIn(
            ("lottery-sigmund", 1, "lottery-env-offset-add", 0),
            edges,
        )
        self.assertIn(
            ("lottery-env-offset-add", 0, "lottery-loudness-clip", 0),
            edges,
        )
        self.assertNotIn(
            ("voice-env-offset-add", 0, "voice-loudness-clip", 0),
            edges,
        )

        comments = "\n".join(
            box.get("text", "")
            for box in self.boxes
            if box.get("maxclass") == "comment"
        )
        self.assertIn(
            "Lottery In sigmund~ is used for pitch only; its pitch store resets after each 125 ms frame read, so a prior estimate cannot persist indefinitely. Source 1 env remains unchanged; both loudness paths use RMS.",
            comments,
        )
        boxes_by_id = {box.get("id"): box for box in self.boxes}
        self.assertEqual(boxes_by_id["lottery-sigmund"]["text"], "sigmund~ @npts 4096 @hop 1024 pitch env")
        self.assertEqual(boxes_by_id["voice-sigmund"]["text"], "sigmund~ pitch env")
        self.assertIn("Editable RMS dBFS correction", comments)
        self.assertIn("Onset compares dBFS to a short-term floor", comments)
        self.assertIn("Editable salience floor (default -60 dBFS)", comments)

    def test_rate_clamps_feature_bounds_and_documents_estimators(self):
        self.assertEqual(self.texts.count("clip -120. 6."), 3)
        self.assertEqual(self.texts.count("clip 0. 24000."), 3)
        self.assertEqual(self.texts.count("speedlim 80"), 2)
        self.assertEqual(self.texts.count("counter 1 2147483647"), 3)

        comments = "\n".join(
            box.get("text", "")
            for box in self.boxes
            if box.get("maxclass") == "comment"
        )
        for required in (
            "Local aggregate device",
            "aggregate inputs 1–12",
            "BlackHole 3–4",
            "BlackHole 1–2",
            "BlackHole ≥5",
            "OWNER TO CONFIRM",
            "OWNER CHECK",
            "0.125 × sample-rate samples",
            "mean crossings/sample × sample rate / 2",
            "short-term floor",
            "default -60 dBFS",
            "default 6",
            "speedlim 80 ms",
            "16 datagrams/s total",
        ):
            with self.subTest(required=required):
                self.assertIn(required, comments)

    def test_generator_imports_and_routes_the_score_osc_map_v1_constants(self):
        generator = self.generator
        self.assertEqual(generator["MAP_VERSION"], MAP_VERSION)
        self.assertEqual(generator["NOTE_CHANNELS"], NOTE_CHANNELS)
        self.assertEqual(generator["CONTROL_CHANNEL"], CONTROL_CHANNEL)
        self.assertEqual(generator["CONTROL_CCS"], CONTROL_CCS)
        self.assertEqual(generator["MAX_FEATURE_CCS"], MAX_FEATURE_CCS)
        self.assertEqual(generator["SLEW_SECONDS"], SLEW_SECONDS)
        self.assertEqual(generator["SCORE_PORT"], SCORE_PORT)
        self.assertEqual(generator["SAMPLER_SLOT_IDS"], SAMPLER_SLOT_IDS)
        self.assertEqual(generator["IAC_PORT_NAME"], "IAC Driver Euterpe")
        self.assertEqual(
            generator["ALLOWED_OSC_CCS"],
            tuple(cc for cc in CONTROL_CCS if cc not in MAX_FEATURE_CCS),
        )

        self.assertEqual(
            self.by_id["score-note-channel-route"]["text"],
            "route " + " ".join(str(channel) for channel in NOTE_CHANNELS),
        )
        self.assertEqual(
            self.by_id["score-note-output-channel-route"]["text"],
            "route " + " ".join(str(channel) for channel in NOTE_CHANNELS),
        )
        allowed_ccs = tuple(cc for cc in CONTROL_CCS if cc not in MAX_FEATURE_CCS)
        self.assertEqual(
            self.by_id["score-cc-map-route"]["text"],
            "route " + " ".join(str(cc) for cc in allowed_ccs),
        )
        self.assertEqual(
            self.by_id["score-cc-map-route"]["numoutlets"],
            len(allowed_ccs) + 1,
        )
        self.assertFalse(set(MAX_FEATURE_CCS).intersection(allowed_ccs))

    def test_iac_master_gate_is_closed_on_load_and_uses_owner_named_port(self):
        master = [
            box
            for box in self.boxes
            if box.get("varname") == "master_send_toggle"
        ]
        self.assertEqual(len(master), 1)
        self.assertEqual(master[0]["maxclass"], "toggle")
        self.assertNotIn("value", master[0])
        self.assertEqual(self.root_by_id["obj-12"]["maxclass"], "live.toggle")
        self.assertNotIn("value", self.root_by_id["obj-12"])
        self.assertEqual(self.root_by_id["obj-1"]["text"], "sel 1 0")
        self.assertEqual(self.root_by_id["obj-3"]["text"], "t 1 1 1")
        self.assertEqual(self.root_by_id["obj-2"]["text"], "t 0 0 0")
        self.assertIn(
            ("master-toggle-on-load", 0, "obj-12", 0),
            self.edges,
        )
        self.assertIn(("obj-12", 0, "obj-1", 0), self.edges)
        self.assertIn(("obj-1", 0, "obj-3", 0), self.edges)
        self.assertIn(("obj-1", 1, "obj-2", 0), self.edges)
        for edge in (
            ("obj-3", 2, "dsp-start", 0),
            ("obj-3", 1, "master-toggle", 0),
            ("obj-3", 0, "iac-subpatch", 5),
            ("obj-2", 2, "iac-subpatch", 5),
            ("obj-2", 1, "master-toggle", 0),
            ("obj-2", 0, "dsp-stop", 0),
        ):
            self.assertIn(edge, self.edges)

        gate = self.by_id["iac-master-gate"]
        self.assertEqual(gate["text"], "gate 1")
        self.assertEqual(gate["varname"], "iac_master_gate")
        self.assertEqual(
            [
                box
                for box in self.boxes
                if box.get("varname") == "iac_master_gate"
            ],
            [gate],
        )
        self.assertEqual(self.by_id["iac-close-on-load"]["text"], "loadmess 0")
        self.assertIn(
            ("iac-close-on-load", 0, "iac-master-gate", 0),
            self.edges,
        )
        self.assertIn(("iac-toggle", 0, "iac-toggle-order", 0), self.edges)
        self.assertIn(("iac-toggle-order", 0, "iac-master-gate", 0), self.edges)

        for source in ("lottery", "voice"):
            with self.subTest(source=source):
                close_on_load = [
                    box
                    for box in self.boxes
                    if box.get("id") == f"{source}-monitor-close-on-load"
                ]
                self.assertEqual(len(close_on_load), 1)
                self.assertEqual(close_on_load[0]["text"], "loadmess 0")
                self.assertIn(
                    (
                        f"{source}-monitor-close-on-load",
                        0,
                        f"{source}-monitor-gate",
                        0,
                    ),
                    self.edges,
                )
                self.assertIn(
                    ("monitor-toggle", 0, f"{source}-monitor-gate", 0),
                    self.edges,
                )

        iac_toggles = [
            box
            for box in self.boxes
            if box.get("varname") == "iac_enable_toggle"
        ]
        self.assertEqual(len(iac_toggles), 1)
        self.assertNotIn("value", iac_toggles[0])
        self.assertEqual(
            self.by_id["iac-subpatch"]["numinlets"], len(MAX_FEATURE_CCS) + 1
        )
        self.assertEqual(self.by_id["iac-subpatch"]["numoutlets"], 4)
        self.assertEqual(
            self.by_id["note-output-1-noteout"]["text"],
            'noteout "IAC Driver Euterpe" 1',
        )
        self.assertEqual(
            self.by_id["score-cc-ctlout"]["text"],
            'ctlout "IAC Driver Euterpe"',
        )

        iac_comments = "\n".join(
            box.get("text", "")
            for box in self.boxes
            if box.get("maxclass") == "comment"
        )
        self.assertIn("IAC MIDI map v1", iac_comments)
        self.assertIn("OWNER CHECK: rename the IAC Driver bus to “Euterpe”", iac_comments)
        self.assertIn("Toggle opens the one master IAC gate", iac_comments)

    def test_feature_ccs_use_lottery_in_bounds_slew_and_20hz_limits(self):
        feature_sources = (
            "lottery-loudness-store",
            "lottery-brightness-clip",
            "lottery-density-value",
            "lottery-onset-latch",
            "lottery-salience",
        )
        names = {cc: CONTROL_CCS[cc] for cc in sorted(MAX_FEATURE_CCS)}
        for index, cc in enumerate(sorted(MAX_FEATURE_CCS)):
            name = names[cc]
            with self.subTest(cc=cc, feature=name):
                self.assertIn(
                    (feature_sources[index], 0, "iac-subpatch", index),
                    self.edges,
                )
                self.assertIn(
                    (f"feature-{name}-in", 0, f"feature-{name}-clip", 0),
                    self.edges,
                )
                self.assertIn(
                    (f"feature-{name}-clip", 0, f"feature-{name}-scale", 0),
                    self.edges,
                )
                self.assertIn(
                    (f"feature-{name}-scale", 0, f"feature-{name}-target-order", 0),
                    self.edges,
                )
                self.assertIn(
                    (f"feature-{name}-target-time", 0, f"feature-{name}-line", 0),
                    self.edges,
                )
                self.assertIn(
                    (f"feature-{name}-line", 0, f"feature-{name}-int", 0),
                    self.edges,
                )
                self.assertIn(
                    (f"feature-{name}-int", 0, f"feature-{name}-change", 0),
                    self.edges,
                )
                self.assertIn(
                    (f"feature-{name}-change", 0, f"feature-{name}-speedlim", 0),
                    self.edges,
                )
                self.assertNotIn(
                    (f"feature-{name}-line", 0, f"feature-{name}-speedlim", 0),
                    self.edges,
                )
                self.assertEqual(self.by_id[f"feature-{name}-int"]["text"], "i")
                self.assertEqual(self.by_id[f"feature-{name}-int"]["outlettype"], ["int"])
                self.assertEqual(self.by_id[f"feature-{name}-change"]["text"], "change")
                self.assertEqual(
                    self.by_id[f"feature-{name}-change"]["outlettype"],
                    ["", "int", "int"],
                )
                self.assertEqual(
                    self.by_id[f"feature-{name}-speedlim"]["text"],
                    "speedlim 100",
                )
                self.assertEqual(
                    self.by_id[f"feature-{name}-slew-ms"]["text"],
                    "i 2000",
                )
                self.assertEqual(
                    self.by_id[f"feature-{name}-slew-select"]["text"],
                    "sel " + " ".join(f"{seconds:g}." for seconds in SLEW_SECONDS),
                )
                self.assertIn(
                    (f"feature-{name}-type-prepend", 0, "normal-cc-output-gate", 1),
                    self.edges,
                )

        self.assertEqual(
            sum(
                box.get("text") == "line 0."
                for box in self.boxes
                if box["id"].startswith("feature-")
            ),
            len(MAX_FEATURE_CCS),
        )
        self.assertEqual(
            sum(
                box.get("text") == "speedlim 100"
                for box in self.boxes
                if box["id"].startswith("feature-")
            ),
            len(MAX_FEATURE_CCS),
        )
        self.assertEqual(self.texts.count("i 2000"), len(MAX_FEATURE_CCS))
        self.assertIn(("lottery-onset-select", 0, "lottery-density-counter", 0), self.edges)
        self.assertIn(("lottery-density-clock", 0, "lottery-density-clock-order", 0), self.edges)
        comments = "\n".join(
            box.get("text", "")
            for box in self.boxes
            if box.get("maxclass") == "comment"
        )
        self.assertIn("density 0..20 onsets/s", comments)
        self.assertIn("local Lottery In accepted onset count in a one-second bucket", comments)

    def test_note_input_ranges_and_flush_path_cover_every_mapped_channel(self):
        channels = tuple(NOTE_CHANNELS)
        self.assertEqual(
            self.by_id["score-address-route"]["text"].split()[1],
            "/eu/note",
        )
        self.assertIn(
            ("score-address-route", 0, "score-note-channel-route", 0),
            self.edges,
        )
        self.assertNotIn(
            ("score-note-channel-route", len(channels), "note-1-unpack", 0),
            self.edges,
        )
        for index, channel in enumerate(channels):
            with self.subTest(channel=channel):
                self.assertEqual(
                    self.by_id[f"note-{channel}-range-expr"]["text"],
                    "expr ($i1 >= 0 && $i1 <= 127 && $i2 >= 0 && $i2 <= 127)",
                )
                for edge in (
                    ("score-note-channel-route", index, f"note-{channel}-unpack", 0),
                    (f"note-{channel}-unpack", 1, f"note-{channel}-range-expr", 1),
                    (f"note-{channel}-unpack", 1, f"note-{channel}-pack", 1),
                    (f"note-{channel}-validation-order", 1, f"note-{channel}-range-expr", 0),
                    (f"note-{channel}-range-expr", 0, f"note-{channel}-validation-gate", 0),
                    (f"note-{channel}-pack", 0, f"note-{channel}-validation-gate", 1),
                    (f"note-{channel}-type-prepend", 0, "iac-master-gate", 1),
                    ("iac-master-gate", 0, "score-output-route", 0),
                    ("score-output-route", 0, "score-note-output-channel-route", 0),
                    ("score-note-output-channel-route", index, f"note-output-{channel}-unpack", 0),
                    (f"note-output-{channel}-flush", 0, f"note-output-{channel}-noteout", 0),
                    (f"note-output-{channel}-flush", 1, f"note-output-{channel}-noteout", 1),
                ):
                    self.assertIn(edge, self.edges)
                self.assertEqual(
                    self.by_id[f"note-output-{channel}-noteout"]["text"],
                    f'noteout "IAC Driver Euterpe" {channel}',
                )

    def test_score_cc_filter_rejects_max_owned_feature_ccs_and_checks_values(self):
        allowed = tuple(cc for cc in CONTROL_CCS if cc not in MAX_FEATURE_CCS)
        self.assertIn(
            ("score-address-route", 1, "score-cc-map-route", 0),
            self.edges,
        )
        for index, cc in enumerate(allowed):
            with self.subTest(cc=cc):
                self.assertIn(
                    ("score-cc-map-route", index, f"score-cc-{cc}-range", 0),
                    self.edges,
                )
                self.assertIn(
                    (f"score-cc-{cc}-range", 0, f"score-cc-{cc}-prepend", 0),
                    self.edges,
                )
                self.assertIn(
                    (f"score-cc-{cc}-type-prepend", 0, "normal-cc-output-gate", 1),
                    self.edges,
                )
                self.assertNotIn(
                    (f"score-cc-{cc}-range", 1, f"score-cc-{cc}-prepend", 0),
                    self.edges,
                )
        self.assertEqual(
            self.by_id["score-slew-map-route"]["text"],
            "route " + " ".join(str(cc) for cc in CONTROL_CCS),
        )
        self.assertEqual(
            self.by_id["score-slew-map-route"]["numoutlets"],
            len(CONTROL_CCS) + 1,
        )
        self.assertIn(("score-output-route", 1, "score-cc-unpack", 0), self.edges)
        self.assertIn(("score-cc-channel-load", 0, "score-cc-ctlout", 2), self.edges)
        self.assertEqual(self.by_id["score-cc-channel-load"]["text"], f"loadmess {CONTROL_CHANNEL}")

    def test_gate_close_alloff_and_heartbeat_timeout_flush_and_send_cc123(self):
        channels = tuple(NOTE_CHANNELS)
        for edge in (
            ("iac-toggle-order", 1, "iac-close-select", 0),
            ("iac-close-select", 0, "release-all", 0),
            ("score-address-route", 4, "release-all", 0),
            ("heartbeat-delay", 0, "release-all", 0),
            ("score-address-route", 3, "heartbeat-order", 0),
            ("heartbeat-order", 1, "heartbeat-stop", 0),
            ("heartbeat-stop", 0, "heartbeat-delay", 0),
            ("heartbeat-order", 0, "heartbeat-delay", 0),
        ):
            self.assertIn(edge, self.edges)
        self.assertEqual(self.by_id["heartbeat-delay"]["text"], "delay 3000")
        self.assertEqual(self.by_id["heartbeat-order"]["text"], "t b b")
        self.assertEqual(
            self.by_id["release-all"]["text"],
            "t " + " ".join(["b"] * (len(channels) * 2 + 2)),
        )
        for index, channel in enumerate(channels):
            with self.subTest(channel=channel):
                self.assertIn(
                    ("release-all", index, f"note-output-{channel}-flush", 0),
                    self.edges,
                )
                self.assertIn(
                    (
                        "release-all",
                        len(channels) + index,
                        f"alloff-{channel}-message",
                        0,
                    ),
                    self.edges,
                )
                self.assertEqual(
                    self.by_id[f"alloff-{channel}-ctlout"]["text"],
                    f'ctlout "IAC Driver Euterpe" 123 {channel}',
                )
                self.assertIn(
                    (
                        f"alloff-{channel}-message",
                        0,
                        f"alloff-{channel}-ctlout",
                        0,
                    ),
                    self.edges,
                )
        self.assertIn(
            ("release-all", len(channels) * 2, "learn-finish", 0),
            self.edges,
        )
        self.assertIn(
            ("release-all", len(channels) * 2 + 1, "learn-note-stop", 0),
            self.edges,
        )

    def test_capture_uses_stereo_preroll_and_a_loopback_write_ack(self):
        self.assertIn(
            ("score-address-route", 5, "capture-duration-prepend", 0),
            self.edges,
        )
        self.assertEqual(
            self.by_id["capture-preroll-buffer"]["text"],
            "buffer~ euterpe_capture_preroll 12000 2",
        )
        self.assertEqual(
            self.by_id["capture-preroll-record"]["text"],
            "record~ euterpe_capture_preroll 2 @loop 1 @append 1",
        )
        self.assertEqual(
            self.by_id["capture-export-buffer"]["text"],
            "buffer~ euterpe_capture_export 9000 2 @filetype wave @format int24",
        )
        self.assertEqual(
            self.by_id["capture-preroll-resize-message"]["text"],
            "setsize 12000 2",
        )
        self.assertEqual(
            self.by_id["capture-export-resize-message"]["text"],
            "setsize 9000 2",
        )
        for edge in (
            ("lottery-adc", 0, "capture-subpatch", 0),
            ("lottery-adc", 1, "capture-subpatch", 1),
            ("iac-subpatch", 0, "capture-subpatch", 2),
            ("dspstate", 1, "capture-subpatch", 3),
            ("capture-duration-prepend", 0, "capture-task-7-stub-outlet", 0),
            ("capture-lottery-left", 0, "capture-preroll-record", 0),
            ("capture-lottery-right", 0, "capture-preroll-record", 1),
            ("capture-control-input", 0, "capture-script", 0),
            ("capture-preroll-record", 0, "capture-phase-snapshot", 0),
            ("capture-phase-snapshot", 0, "capture-phase-prepend", 0),
            ("capture-phase-prepend", 0, "capture-script", 0),
            ("capture-stop-record-message", 0, "capture-recording-prepend", 0),
            ("capture-start-record-message", 0, "capture-recording-prepend", 0),
            ("capture-recording-prepend", 0, "capture-script", 0),
            ("capture-export-buffer", 1, "capture-written-message", 0),
            ("capture-script-route", 2, "capture-ack-success-unpack", 0),
            ("capture-ack-success-unpack", 0, "capture-ack-success-pack", 0),
            ("capture-ack-success-unpack", 1, "capture-ack-success-pack", 1),
            ("capture-ack-success-pack", 0, "capture-ack-address-prepend", 0),
            ("capture-script-route", 3, "capture-busy-message", 0),
            ("capture-busy-message", 0, "capture-ack-address-prepend", 0),
            ("capture-ack-address-prepend", 0, "capture-ack-sender", 0),
            ("capture-sample-rate", 0, "capture-sample-rate-order", 0),
            ("capture-sample-rate-order", 1, "capture-sample-rate-valid", 0),
            ("capture-sample-rate-valid", 0, "capture-sample-rate-gate", 0),
            ("capture-sample-rate-order", 0, "capture-sample-rate-gate", 1),
            ("capture-sample-rate-gate", 0, "capture-sample-rate-dispatch", 0),
            (
                "capture-sample-rate-dispatch",
                1,
                "capture-buffer-config-order",
                0,
            ),
            ("capture-buffer-config-order", 1, "capture-buffer-sr-prepend", 0),
            (
                "capture-buffer-config-order",
                0,
                "capture-preroll-resize-message",
                0,
            ),
            (
                "capture-buffer-config-order",
                0,
                "capture-export-resize-message",
                0,
            ),
            ("capture-buffer-sr-prepend", 0, "capture-preroll-buffer", 0),
            ("capture-buffer-sr-prepend", 0, "capture-export-buffer", 0),
            (
                "capture-preroll-resize-message",
                0,
                "capture-preroll-buffer",
                0,
            ),
            (
                "capture-export-resize-message",
                0,
                "capture-export-buffer",
                0,
            ),
            (
                "capture-sample-rate-dispatch",
                0,
                "capture-script-samplerate-prepend",
                0,
            ),
            (
                "capture-script-samplerate-prepend",
                0,
                "capture-script",
                0,
            ),
        ):
            self.assertIn(edge, self.edges)
        self.assertEqual(
            self.by_id["capture-ack-address-prepend"]["text"],
            "prepend /eu/captured",
        )
        self.assertEqual(
            self.by_id["capture-ack-sender"]["text"],
            "udpsend 127.0.0.1 9004",
        )
        self.assertEqual(self.by_id["capture-busy-message"]["text"], "busy")
        self.assertEqual(self.root_by_id["capture-subpatch"]["numinlets"], 4)
        for inlet_id in ("capture-lottery-left", "capture-lottery-right"):
            with self.subTest(inlet=inlet_id):
                self.assertEqual(self.by_id[inlet_id]["maxclass"], "inlet")
                self.assertEqual(self.by_id[inlet_id]["outlettype"], ["signal"])
                self.assertEqual(self.by_id[inlet_id]["numinlets"], 0)
                self.assertEqual(self.by_id[inlet_id]["numoutlets"], 1)
        capture_script = (ROOT / "max" / "euterpe_capture.js").read_text(
            encoding="utf-8"
        )
        self.assertIn("const PRE_ROLL_SECONDS = 12;", capture_script)
        self.assertIn("const MAX_CAPTURE_SECONDS = 9;", capture_script)
        self.assertIn("const MAX_FRAGMENT_BYTES = 4 * 1024 * 1024;", capture_script)
        self.assertIn("const STEREO_INT24_FRAME_BYTES = 6;", capture_script)
        self.assertIn("let dspSampleRate = null;", capture_script)
        self.assertIn("const sampleRate = dspSampleRate;", capture_script)
        self.assertNotIn("frameCount * 1000 / lengthMs", capture_script)
        self.assertNotIn("48000", capture_script)
        self.assertIn("tmp/dissolution/fragments", capture_script)
        self.assertIn('outlet(0, "ack", completed.filename, completed.seconds);',
                      capture_script)
        self.assertIn('outlet(0, "busy");', capture_script)
        self.assertIn(
            "const availableFrames = hasWrapped ? frameCount : head;",
            capture_script,
        )
        self.assertIn("function recording(value)", capture_script)
        self.assertIn(
            "`frag-${Date.now()}-${nextFilenameCounter}.wav`",
            capture_script,
        )
        self.assertIn(
            "`frag-${Date.now()}-cleaned-${nextFilenameCounter}.wav`",
            capture_script,
        )
        self.assertIn("function patchdir(value)", capture_script)
        self.assertIn(
            'patchDirectory.slice(parentSeparator + 1) !== "max"',
            capture_script,
        )
        self.assertNotIn('endsWith(".maxpat")', capture_script)
        self.assertIn('fragment.send("writewave", filePath);', capture_script)
        self.assertIn('fragment.setattr("sr", sampleRate);', capture_script)
        self.assertLess(9 * 48_000 * 2 * 3 + 1024, 4 * 1024 * 1024)
        self.assertIn(
            ("capture-patch-path-request", 0, "capture-thispatcher", 0),
            self.edges,
        )
        self.assertIn(
            ("capture-thispatcher", 1, "capture-path-prepend", 0),
            self.edges,
        )
        self.assertNotIn("Live", capture_script)
        self.assertEqual(self.by_id["iac-subpatch"]["numoutlets"], 4)
        self.assertIn(
            ("score-address-route", 6, "meso-status-outlet", 0),
            self.edges,
        )
        self.assertIn(
            ("iac-subpatch", 1, "meso-status-outlet", 0),
            self.edges,
        )
        self.assertIn("/eu/status", self.by_id["score-address-route"]["text"])

    def test_sampler_has_bounded_slots_strict_load_slice_and_blackhole_route(self):
        score_addresses = self.by_id["score-address-route"]["text"].split()[1:]
        self.assertEqual(
            score_addresses[-2:],
            ["/eu/sampler/load", "/eu/sampler/slice"],
        )
        self.assertEqual(
            (
                self.by_id["sampler-subpatch"]["numinlets"],
                self.by_id["sampler-subpatch"]["numoutlets"],
                self.by_id["sampler-subpatch"]["outlettype"],
            ),
            (5, 2, ["signal", "signal"]),
        )
        self.assertEqual(
            self.by_id["iac-subpatch"]["numoutlets"],
            4,
        )

        buffers = [
            box for box in self.boxes
            if box.get("maxclass") == "newobj"
            and box.get("text", "").startswith("buffer~ euterpe_sampler_")
        ]
        grooves = [
            box for box in self.boxes
            if box.get("maxclass") == "newobj"
            and box.get("text", "").startswith("groove~ euterpe_sampler_")
        ]
        self.assertEqual(len(buffers), len(SAMPLER_SLOT_IDS))
        self.assertEqual(len(grooves), len(SAMPLER_SLOT_IDS))
        for slot in SAMPLER_SLOT_IDS:
            slug = slot.replace("-", "_")
            buffer_id = f"sampler-buffer-{slug}"
            groove_id = f"sampler-groove-{slug}"
            done_box = self.by_id[f"sampler-buffer-done-{slug}"]
            with self.subTest(slot=slot):
                self.assertEqual(
                    self.by_id[buffer_id]["text"],
                    f"buffer~ euterpe_sampler_{slug} 1000 2",
                )
                self.assertEqual(
                    self.by_id[groove_id]["text"],
                    f"groove~ euterpe_sampler_{slug} 2 @loop 0",
                )
                self.assertEqual(
                    (
                        done_box["maxclass"],
                        done_box["text"],
                        done_box["numinlets"],
                        done_box["numoutlets"],
                        done_box["outlettype"],
                    ),
                    ("message", f"bufferdone {slot}", 2, 1, [""]),
                )
                for edge in (
                    (buffer_id, 1, f"sampler-buffer-done-{slug}", 0),
                    (f"sampler-buffer-done-{slug}", 0, "sampler-control", 0),
                    (f"sampler-position-{slug}", 0, groove_id, 0),
                    (f"sampler-rate-signal-{slug}", 0, groove_id, 0),
                    (f"sampler-groove-{slug}", 0, f"sampler-left-multiply-{slug}", 0),
                    (f"sampler-groove-{slug}", 1, f"sampler-right-multiply-{slug}", 0),
                    (f"sampler-gain-line-{slug}", 0, f"sampler-left-multiply-{slug}", 1),
                    (f"sampler-gain-line-{slug}", 0, f"sampler-right-multiply-{slug}", 1),
                ):
                    self.assertIn(edge, self.edges)

        for edge in (
            ("score-address-route", 9, "sampler-subpatch", 0),
            ("score-address-route", 10, "sampler-subpatch", 1),
            ("obj-7", 0, "sampler-subpatch", 2),
            ("release-all", 0, "sampler-subpatch", 3),
            ("score-address-route", 6, "sampler-subpatch", 4),
            ("sampler-subpatch", 0, "sampler-left-outlet", 0),
            ("sampler-subpatch", 1, "sampler-right-outlet", 0),
            ("iac-subpatch", 2, "sampler-blackhole-dac", 0),
            ("iac-subpatch", 3, "sampler-blackhole-dac", 1),
            ("sampler-master-gate-line", 0, "sampler-master-left-multiply", 1),
            ("sampler-master-gate-line", 0, "sampler-master-right-multiply", 1),
            ("sampler-master-left-multiply", 0, "sampler-output-scale-left", 0),
            ("sampler-master-right-multiply", 0, "sampler-output-scale-right", 0),
            ("sampler-output-scale-left", 0, "sampler-output-limit-left", 0),
            ("sampler-output-scale-right", 0, "sampler-output-limit-right", 0),
            ("sampler-output-limit-left", 0, "sampler-audio-left-outlet", 0),
            ("sampler-output-limit-right", 0, "sampler-audio-right-outlet", 0),
            ("sampler-control", 0, "sampler-ack-address", 0),
            ("sampler-ack-address", 0, "sampler-ack-sender", 0),
        ):
            with self.subTest(edge=edge):
                self.assertIn(edge, self.edges)
        for meter_id, source, label in (
            (
                "sampler-output-left-meter",
                "sampler-output-limit-left",
                "SLICES LEFT (post-limit)",
            ),
            (
                "sampler-output-right-meter",
                "sampler-output-limit-right",
                "SLICES RIGHT (post-limit)",
            ),
        ):
            with self.subTest(meter=meter_id):
                self.assertEqual(
                    (
                        self.by_id[meter_id]["maxclass"],
                        self.by_id[meter_id].get("text"),
                        self.by_id[meter_id]["numinlets"],
                        self.by_id[meter_id]["numoutlets"],
                    ),
                    ("meter~", None, 1, 1),
                )
                self.assertIn((source, 0, meter_id, 0), self.edges)
                self.assertEqual(self.by_id[f"{meter_id}-label"]["text"], label)
                self.assertFalse(
                    any(edge[0] == meter_id for edge in self.edges),
                    f"{meter_id} must be read-only",
                )
        self.assertEqual(
            self.by_id["sampler-blackhole-dac"]["text"],
            "dac~ 15 16",
        )
        sampler_patcher = self.by_id["sampler-subpatch"]["patcher"]
        sampler_lines = {
            (
                line["patchline"]["source"][0],
                line["patchline"]["source"][1],
                line["patchline"]["destination"][0],
                line["patchline"]["destination"][1],
            )
            for line in sampler_patcher["lines"]
        }
        sampler_boxes = {
            item["box"]["id"]: item["box"]
            for item in sampler_patcher["boxes"]
        }
        self.assertEqual(
            sampler_boxes["sampler-peak-read-reset"]["maxclass"],
            "button",
        )
        self.assertEqual(
            sampler_boxes["sampler-peak-read-reset-label"]["text"],
            "READ / RESET SLICES PEAK (L/R)",
        )
        for channel in ("left", "right"):
            peak_id = f"sampler-output-peak-{channel}"
            print_id = f"sampler-output-peak-print-{channel}"
            source_id = f"sampler-output-limit-{channel}"
            with self.subTest(peak_channel=channel):
                self.assertEqual(
                    (
                        sampler_boxes[peak_id]["text"],
                        sampler_boxes[peak_id]["numinlets"],
                        sampler_boxes[peak_id]["numoutlets"],
                        sampler_boxes[peak_id]["outlettype"],
                    ),
                    ("peakamp~ 0", 2, 1, ["float"]),
                )
                self.assertEqual(
                    sampler_boxes[print_id]["text"],
                    f"print euterpe-slices-peak-{channel}",
                )
                self.assertEqual(sampler_boxes[print_id]["numoutlets"], 0)
                self.assertCountEqual(
                    [
                        edge for edge in sampler_lines
                        if edge[2] == peak_id
                    ],
                    [
                        (source_id, 0, peak_id, 0),
                        ("sampler-peak-read-reset", 0, peak_id, 0),
                    ],
                )
                self.assertEqual(
                    [
                        edge for edge in sampler_lines
                        if edge[0] == peak_id
                    ],
                    [(peak_id, 0, print_id, 0)],
                )
        self.assertFalse(
            any(
                source.startswith(("lottery-adc", "voice-adc"))
                and "sampler" in destination
                for source, _, destination, _ in self.edges
            )
        )

        sampler_script = (ROOT / "max" / "euterpe_sampler.js").read_text(
            encoding="utf-8"
        )
        for required in (
            "const MAX_LOAD_WAIT_MS = 5000;",
            "const MAX_SAMPLER_PATH_BYTES = 400;",
            '"blake-a": {',
            '"fragment-5": {',
            '"choir-ah": {',
            'root: "tmp/dissolution/renders/"',
            'root: "tmp/dissolution/fragments/"',
            'exactPath: "assets/choir/ah.wav"',
            "maxBytes: 16 * 1024 * 1024",
            "maxBytes: 4 * 1024 * 1024",
            "maxDurationMs: 9000",
            "function validRelativePath(slot, relativePath)",
            "function load(slot, relativePath)",
            "function bufferdone(slot)",
            "function slice(channel, slot, start, length, transpose, reverse, gain)",
            "function failLoad(slot, token, quarantineLateRead, reason)",
            'state.buffer.send(\n                "read",',
            "state.ready = false;",
            "if (masterEnabled !== true)",
            "function alloff()",
            "function status(region, index, frozen, isSilenced",
            'messnamed("euterpe_sampler_master_gain", "list", value, SLICE_FADE_MS);',
        ):
            with self.subTest(required=required):
                self.assertIn(required, sampler_script)
        self.assertIn(
            "udpsend 127.0.0.1 9004",
            self.texts,
        )
        for slot in SAMPLER_SLOT_IDS:
            with self.subTest(slot=slot):
                self.assertIn(f'"{slot}": {{', sampler_script)
                allowed_path = SAMPLER_SLOT_PATHS[slot]
                if slot.startswith("choir-"):
                    self.assertIn(f'exactPath: "{allowed_path}"', sampler_script)
                else:
                    self.assertIn(f'root: "{allowed_path}"', sampler_script)
        self.assertIn(
            "function failLoad(slot, token, quarantineLateRead, reason)",
            sampler_script,
        )
        self.assertIn('if (state.quarantined)', sampler_script)
        self.assertIn('state.buffer.send("clear");', sampler_script)
        self.assertIn('MAX_LOAD_WAIT_MS = 5000', sampler_script)
        self.assertIn('SLICE_FADE_MS = 5', sampler_script)
        self.assertIn('state.ready = true;', sampler_script)
        self.assertIn('state.ready = false;', sampler_script)
        self.assertIn('function alloff()', sampler_script)
        self.assertIn('function status(region, index, frozen, isSilenced', sampler_script)
        self.assertIn('Number.isInteger(reverse)', sampler_script)

    def test_master_sampler_inlet_is_explicitly_control_only(self):
        iac = self.root_by_id["iac-subpatch"]["patcher"]
        iac_boxes = {
            item["box"]["id"]: item["box"] for item in iac.get("boxes", [])
        }
        inlet_boxes = [
            item["box"]
            for item in iac.get("boxes", [])
            if item["box"].get("maxclass") == "inlet"
        ]
        inlet_layout = sorted(
            (
                (
                    box["patching_rect"][0],
                    box["index"],
                    box["id"],
                )
                for box in inlet_boxes
            )
        )
        self.assertEqual(
            inlet_layout,
            [
                (20, 1, "feature-loudness-in"),
                (350, 2, "feature-brightness-in"),
                (680, 3, "feature-density-in"),
                (1010, 4, "feature-onset-in"),
                (1340, 5, "feature-salience-in"),
                (1690, 6, "obj-7"),
            ],
        )
        top_level_master_sources = [
            tuple(line["patchline"]["source"])
            for line in self.patch["patcher"]["lines"]
            if line["patchline"]["destination"] == ["iac-subpatch", 5]
        ]
        self.assertCountEqual(
            top_level_master_sources,
            [("obj-3", 0), ("obj-2", 2)],
        )
        sampler = iac_boxes["sampler-subpatch"]["patcher"]
        sampler_boxes = {
            item["box"]["id"]: item["box"]
            for item in sampler.get("boxes", [])
        }
        self.assertEqual(iac_boxes["obj-7"]["outlettype"], ["float"])
        self.assertIn("control only", iac_boxes["obj-7"]["comment"])
        self.assertEqual(
            sampler_boxes["sampler-master-input"]["outlettype"],
            ["float"],
        )
        self.assertIn(
            "control only",
            sampler_boxes["sampler-master-input"]["comment"],
        )
        self.assertIn(
            ("obj-7", 0, "sampler-subpatch", 2),
            {
                (
                    line["patchline"]["source"][0],
                    line["patchline"]["source"][1],
                    line["patchline"]["destination"][0],
                    line["patchline"]["destination"][1],
                )
                for line in iac.get("lines", [])
            },
        )

    def test_dac_signal_paths_are_signal_only_and_mic_free_across_subpatches(self):
        self.assertEqual(_dac_signal_path_errors(self.patch), [])

    def test_dac_signal_audit_follows_nested_boundaries_and_rejects_control_and_adc(self):
        control_leak = copy.deepcopy(self.patch)
        iac = next(
            item["box"]["patcher"]
            for item in control_leak["patcher"]["boxes"]
            if item["box"]["id"] == "iac-subpatch"
        )
        for outlet_id in ("sampler-left-outlet", "sampler-right-outlet"):
            iac["lines"].append(
                {
                    "patchline": {
                        "source": ["obj-7", 0],
                        "destination": [outlet_id, 0],
                    }
                }
            )
        control_errors = _dac_signal_path_errors(control_leak)
        self.assertTrue(
            any("obj-7:out0" in error for error in control_errors),
            control_errors,
        )

        mic_leak = copy.deepcopy(self.patch)
        iac = next(
            item["box"]["patcher"]
            for item in mic_leak["patcher"]["boxes"]
            if item["box"]["id"] == "iac-subpatch"
        )
        sampler = next(
            item["box"]["patcher"]
            for item in iac["boxes"]
            if item["box"]["id"] == "sampler-subpatch"
        )
        sampler["boxes"].append(
            {
                "box": {
                    "id": "test-mic-adc",
                    "maxclass": "newobj",
                    "text": "adc~ 5 6",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": ["signal", "signal"],
                }
            }
        )
        sampler["lines"].append(
            {
                "patchline": {
                    "source": ["test-mic-adc", 0],
                    "destination": ["sampler-master-left-multiply", 0],
                }
            }
        )
        mic_errors = _dac_signal_path_errors(mic_leak)
        self.assertTrue(
            any("adc~ signal reaches dac~" in error for error in mic_errors),
            mic_errors,
        )

    def test_mira_cue_path_is_strict_loopback_and_status_has_an_outlet(self):
        mira = self.root_by_id["obj-17"]
        inner = mira["patcher"]
        inner_by_id = {
            item["box"]["id"]: item["box"] for item in inner.get("boxes", [])
        }
        self.assertEqual((mira["text"], mira["numinlets"], mira["numoutlets"]),
                         ("p mira", 9, 0))
        cues = (
            "prev", "next", "denser", "sparser", "speak", "capture",
            "silence", "freeze", "end",
        )
        for cue in cues:
            self.assertEqual(inner_by_id[f"mira-{cue}-message"]["text"], cue)
            self.assertIn(
                (f"mira-{cue}-press", 0, f"mira-{cue}-message", 0),
                {
                    (
                        line["patchline"]["source"][0],
                        line["patchline"]["source"][1],
                        line["patchline"]["destination"][0],
                        line["patchline"]["destination"][1],
                    )
                    for line in inner["lines"]
                },
            )
        self.assertEqual(
            inner_by_id["mira-cue-sequence"]["text"],
            "counter 1 2147483647",
        )
        self.assertEqual(inner_by_id["mira-cue-order"]["text"], "t s b")
        self.assertEqual(inner_by_id["mira-cue-pack"]["text"], "pack s i")
        inner_edges = {
            (
                line["patchline"]["source"][0],
                line["patchline"]["source"][1],
                line["patchline"]["destination"][0],
                line["patchline"]["destination"][1],
            )
            for line in inner["lines"]
        }
        self.assertIn(
            ("mira-cue-order", 1, "mira-cue-sequence", 0),
            inner_edges,
        )
        self.assertIn(
            ("mira-cue-pack", 0, "mira-cue-address", 0),
            inner_edges,
        )
        self.assertIn(
            ("mira-cue-address", 0, "mira-cue-sender", 0),
            inner_edges,
        )
        self.assertEqual(
            inner_by_id["mira-cue-address"]["text"],
            "prepend /euterpe/cue",
        )
        self.assertEqual(
            inner_by_id["mira-cue-osc-note"]["text"],
            "pack s i → prepend /euterpe/cue sends OSC /euterpe/cue with ,si arguments.",
        )
        self.assertEqual(inner_by_id["mira-cue-pack"]["text"], "pack s i")
        self.assertEqual(
            inner_by_id["mira-cue-sender"]["text"],
            f"udpsend 127.0.0.1 {CUE_PORT}",
        )
        momentary = (
            ("obj-18", "prev", 0),
            ("obj-20", "next", 1),
            ("obj-21", "sparser", 3),
            ("obj-22", "denser", 2),
            ("obj-24", "speak", 4),
            ("obj-28", "capture", 5),
            ("obj-30", "end", 8),
        )
        for control_id, cue, inlet in momentary:
            with self.subTest(cue=cue):
                message_id = f"mira-pad-{cue}-one"
                self.assertEqual(self.root_by_id[message_id]["maxclass"], "message")
                self.assertEqual(self.root_by_id[message_id]["text"], "1")
                self.assertNotIn("presentation", self.root_by_id[message_id])
                self.assertIn((control_id, 0, message_id, 0), self.edges)
                self.assertIn((message_id, 0, "obj-17", inlet), self.edges)
                self.assertNotIn((control_id, 0, "obj-17", inlet), self.edges)
        for control_id, inlet in (("obj-33", 6), ("obj-23", 7)):
            self.assertIn((control_id, 0, "obj-17", inlet), self.edges)
        self.assertEqual(
            self.root_by_id["meso-status-outlet"]["maxclass"],
            "outlet",
        )
        self.assertIn(
            ("iac-subpatch", 1, "meso-status-outlet", 0),
            self.edges,
        )

    def test_learn_routes_suppress_normal_ccs_and_sweep_one_cc_through_master_gate(self):
        addresses = self.by_id["score-address-route"]["text"].split()[1:]
        self.assertEqual(addresses[7:9], ["/eu/learn", "/eu/learn_note"])
        self.assertIn(
            ("score-address-route", 7, "learn-request-unpack", 0),
            self.edges,
        )
        self.assertIn(
            ("score-address-route", 8, "learn-note-unpack", 0),
            self.edges,
        )

        for cc in sorted(MAX_FEATURE_CCS):
            name = CONTROL_CCS[cc]
            with self.subTest(source="feature", cc=cc):
                self.assertIn(
                    (f"feature-{name}-type-prepend", 0, "normal-cc-output-gate", 1),
                    self.edges,
                )
        for cc in (cc for cc in CONTROL_CCS if cc not in MAX_FEATURE_CCS):
            with self.subTest(source="meso", cc=cc):
                self.assertIn(
                    (f"score-cc-{cc}-type-prepend", 0, "normal-cc-output-gate", 1),
                    self.edges,
                )
        self.assertIn(
            ("normal-cc-output-gate", 0, "iac-master-gate", 1),
            self.edges,
        )
        self.assertIn(
            ("learn-normal-cc-close", 0, "normal-cc-output-gate", 0),
            self.edges,
        )
        self.assertIn(
            ("learn-normal-cc-open", 0, "normal-cc-output-gate", 0),
            self.edges,
        )
        self.assertIn(
            ("normal-cc-open-on-load", 0, "normal-cc-output-gate", 0),
            self.edges,
        )

        self.assertEqual(self.by_id["learn-sweep-metro"]["text"], "metro 2000")
        self.assertEqual(
            self.by_id["learn-sweep-rate-limit"]["text"],
            "speedlim 50",
        )
        self.assertEqual(
            self.by_id["learn-sweep-message"]["text"],
            "0, 127 1000, 0 1000",
        )
        self.assertEqual(
            self.by_id["learn-request-range"]["text"],
            "expr ((" + " || ".join(f"$i1 == {cc}" for cc in CONTROL_CCS)
            + ") && $i2 >= 1 && $i2 <= 20)",
        )
        self.assertEqual(
            self.by_id["learn-sweep-pack"]["text"],
            "pack i i",
        )
        incoming_target_cc = [
            edge
            for edge in self.edges
            if edge[2:] == ("learn-sweep-pack", 0)
        ]
        self.assertEqual(
            incoming_target_cc,
            [("learn-sweep-cc-store", 0, "learn-sweep-pack", 0)],
        )
        for edge in (
            ("learn-request-store-unpack", 0, "learn-current-cc", 1),
            ("learn-request-start", 2, "learn-current-cc", 0),
            ("learn-current-cc", 0, "learn-sweep-cc-store", 1),
            ("learn-sweep-line", 0, "learn-sweep-rate-limit", 0),
            ("learn-sweep-rate-limit", 0, "learn-sweep-value-order", 0),
            ("learn-sweep-value-order", 1, "learn-sweep-pack", 1),
            ("learn-sweep-pack", 0, "learn-sweep-type-prepend", 0),
            ("learn-sweep-type-prepend", 0, "iac-master-gate", 1),
            ("iac-master-gate", 0, "score-output-route", 0),
            ("learn-duration-ms", 0, "learn-duration-delay", 1),
            ("learn-duration-delay", 0, "learn-finish", 0),
            ("learn-finish", 2, "learn-timers-stop", 0),
            ("learn-timers-stop", 0, "learn-sweep-metro", 0),
            ("learn-timers-stop", 0, "learn-duration-delay", 0),
            ("learn-timers-stop", 0, "learn-sweep-line", 0),
            ("learn-finish", 1, "learn-sweep-zero", 0),
            ("learn-sweep-zero", 0, "learn-sweep-line", 0),
            ("learn-finish", 0, "learn-normal-cc-open", 0),
            ("normal-cc-open-on-load", 0, "normal-cc-output-gate", 0),
        ):
            self.assertIn(edge, self.edges)

    def test_learn_note_uses_one_second_note_and_existing_release_paths(self):
        self.assertEqual(self.by_id["learn-note-delay"]["text"], "delay 1000")
        for edge in (
            ("learn-note-on-type-prepend", 0, "iac-master-gate", 1),
            ("learn-note-off-type-prepend", 0, "iac-master-gate", 1),
            ("learn-note-on-order", 1, "learn-note-delay", 0),
            ("learn-note-delay", 0, "learn-note-off-channel", 0),
            ("learn-note-on-channel", 0, "learn-note-on-pack", 0),
            ("learn-note-off-channel", 0, "learn-note-off-pack", 0),
            ("learn-note-unpack", 0, "learn-note-channel-order", 0),
            ("learn-note-channel-order", 2, "learn-note-off-channel", 1),
            ("learn-note-channel-order", 1, "learn-note-on-channel", 1),
            ("learn-note-channel-order", 0, "learn-note-range", 0),
            ("iac-master-gate", 0, "score-output-route", 0),
            ("score-output-route", 0, "score-note-output-channel-route", 0),
            ("score-note-output-channel-route", 0, "note-output-1-unpack", 0),
            ("note-output-1-unpack", 1, "note-output-1-flush", 1),
            ("note-output-1-unpack", 0, "note-output-1-flush", 0),
            ("note-output-1-flush", 0, "note-output-1-noteout", 0),
            ("note-output-1-flush", 1, "note-output-1-noteout", 1),
            ("release-all", len(NOTE_CHANNELS) * 2, "learn-finish", 0),
            (
                "release-all",
                len(NOTE_CHANNELS) * 2 + 1,
                "learn-note-stop",
                0,
            ),
            ("learn-note-stop", 0, "learn-note-delay", 0),
            ("heartbeat-delay", 0, "release-all", 0),
            ("score-address-route", 4, "release-all", 0),
        ):
            self.assertIn(edge, self.edges)
        self.assertEqual(
            self.by_id["learn-note-range"]["text"],
            "expr (($i1 == 1 || $i1 == 2 || $i1 == 3 || $i1 == 4 || $i1 == 5 || $i1 == 6) && $i2 >= 0 && $i2 <= 127)",
        )

    def test_owner_mira_controls_are_preserved_as_max_canonical_boxes(self):
        owner = json.loads(OWNER_PATCH_PATH.read_text(encoding="utf-8"))["patcher"]
        owner_root = {
            item["box"]["id"]: item["box"] for item in owner.get("boxes", [])
        }
        presentation_ids = (
            "obj-12", "obj-18", "obj-20", "obj-21", "obj-22", "obj-23",
            "obj-24", "obj-28", "obj-30", "obj-33", "obj-11", "obj-16",
            "obj-26", "obj-27", "obj-29", "obj-31", "obj-32", "obj-4",
        )
        for object_id in presentation_ids:
            with self.subTest(object_id=object_id):
                self.assertEqual(
                    self.root_by_id[object_id],
                    owner_root[object_id],
                )

        owner_mira = owner_root["obj-17"]
        generated_mira = self.root_by_id["obj-17"]
        self.assertEqual(
            {key: value for key, value in generated_mira.items() if key != "patcher"},
            {key: value for key, value in owner_mira.items() if key != "patcher"},
        )
        owner_inlets = sorted(
            (
                item["box"] for item in owner_mira["patcher"]["boxes"]
                if item["box"]["maxclass"] == "inlet"
            ),
            key=lambda box: box["index"],
        )
        generated_inlets = sorted(
            (
                item["box"] for item in generated_mira["patcher"]["boxes"]
                if item["box"]["maxclass"] == "inlet"
            ),
            key=lambda box: box["index"],
        )
        self.assertEqual(generated_inlets, owner_inlets)
        self.assertEqual(
            self.patch["patcher"]["parameters"]["obj-12"],
            owner["parameters"]["obj-12"],
        )
        self.assertEqual(
            self.patch["patcher"]["parameters"]["obj-18"],
            owner["parameters"]["obj-18"],
        )
        owner_boxes = {box["id"]: box for box in _boxes({"patcher": owner})}
        for object_id in self.by_id.keys() & owner_boxes.keys():
            if object_id in {
                "iac-subpatch",
                "score-address-route",
                "score-cc-map-route",
                "score-slew-map-route",
                "lottery-pitch-env-order",
            }:
                # Task 7.4 adds sampler/OSC route ports; CC112 adds a score CC
                # outlet to the generated CC and slew routes.
                continue
            with self.subTest(object_id=object_id, ports=True):
                for key in ("numinlets", "numoutlets", "outlettype"):
                    self.assertEqual(
                        self.by_id[object_id].get(key),
                        owner_boxes[object_id].get(key),
                    )

    def test_status_display_unpacks_nine_fields_and_routes_pitch_class(self):
        status = self.by_id["st-unpack"]
        self.assertEqual(status["text"], "unpack i f i i i i i i i")
        self.assertEqual(status["numoutlets"], 9)
        for edge in (
            ("iac-subpatch", 1, "st-unpack", 0),
            ("st-unpack", 0, "st-region", 0),
            ("st-unpack", 1, "st-index", 0),
            ("st-unpack", 2, "st-frozen", 0),
            ("st-unpack", 3, "st-silenced", 0),
            ("st-unpack", 4, "st-ending", 0),
            ("st-unpack", 5, "st-macrostale", 0),
            ("st-unpack", 6, "st-runaway", 0),
            ("st-unpack", 7, "st-selfecho", 0),
            ("st-unpack", 8, "st-pc-none", 0),
            ("st-pc-none", 0, "st-pc-dash", 0),
            ("st-pc-dash", 0, "st-pitch", 0),
            ("st-pc-none", 1, "st-pitch", 0),
            ("obj-5", 1, "obj-9", 0),
            ("obj-9", 0, "obj-8", 0),
        ):
            with self.subTest(edge=edge):
                self.assertIn(edge, self.edges)

    def test_generator_output_matches_committed_patch(self):
        self.assertEqual(json.loads(self.generator["render"]()), self.patch)


if __name__ == "__main__":
    unittest.main()
