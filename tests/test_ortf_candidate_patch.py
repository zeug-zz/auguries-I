import json
from collections import Counter
from pathlib import Path
import unittest

from scripts.max.gen_euterpe_listen import build_patch
from scripts.max.gen_euterpe_ortf_candidate import (
    ORTF_PROCESSOR_PATH,
    build_candidate_patch,
)


ROOT = Path(__file__).resolve().parents[1]


def _by_id(patcher):
    return {
        item["box"]["id"]: item["box"]
        for item in patcher["boxes"]
    }


def _routes(patcher):
    routes = []
    for item in patcher["lines"]:
        line = item["patchline"]
        source = line["source"]
        destination = line["destination"]
        routes.append(
            (source[0], source[1], destination[0], destination[1])
        )
    return Counter(routes)


class OrtfCandidatePatchTests(unittest.TestCase):
    def setUp(self):
        self.canonical = build_patch()
        self.candidate = build_candidate_patch()
        self.base_root = self.canonical["patcher"]
        self.root = self.candidate["patcher"]
        self.base_boxes = _by_id(self.base_root)
        self.boxes = _by_id(self.root)

    def test_only_capture_and_cleaner_routes_change_in_staging_candidate(self):
        removed = Counter(
            {
                ("lottery-adc", 0, "capture-subpatch", 0): 1,
                ("lottery-adc", 1, "capture-subpatch", 1): 1,
                ("iac-subpatch", 0, "capture-subpatch", 2): 1,
            }
        )
        added = Counter(
            {
                ("lottery-adc", 0, "ortf-clean-subpatch", 0): 1,
                ("lottery-adc", 1, "ortf-clean-subpatch", 1): 1,
                ("ortf-clean-subpatch", 0, "capture-subpatch", 0): 1,
                ("ortf-clean-subpatch", 1, "capture-subpatch", 1): 1,
            }
        )
        base_routes = _routes(self.base_root)
        candidate_routes = _routes(self.root)

        self.assertEqual(base_routes - candidate_routes, removed)
        self.assertEqual(candidate_routes - base_routes, added)
        self.assertEqual(
            set(self.boxes) - set(self.base_boxes),
            {"ortf-clean-subpatch", "ortf-candidate-staging-note"},
        )
        self.assertEqual(
            set(self.base_boxes) - set(self.boxes),
            set(),
        )

    def test_only_cleaned_outputs_enter_the_existing_capture_ring(self):
        processor = self.boxes["ortf-clean-subpatch"]
        self.assertEqual(processor["text"], "p euterpe-ortf-clean")
        self.assertEqual(processor["numinlets"], 6)
        self.assertEqual(processor["numoutlets"], 3)
        self.assertEqual(
            processor["patcher"],
            json.loads(ORTF_PROCESSOR_PATH.read_text(encoding="utf-8"))[
                "patcher"
            ],
        )

        processor_routes = [
            route
            for route in _routes(self.root)
            if route[0] == "ortf-clean-subpatch"
            or route[2] == "ortf-clean-subpatch"
        ]
        self.assertCountEqual(
            processor_routes,
            [
                ("lottery-adc", 0, "ortf-clean-subpatch", 0),
                ("lottery-adc", 1, "ortf-clean-subpatch", 1),
                ("ortf-clean-subpatch", 0, "capture-subpatch", 0),
                ("ortf-clean-subpatch", 1, "capture-subpatch", 1),
            ],
        )
        self.assertFalse(
            any(
                item["box"].get("text", "").startswith("buffer~")
                for item in processor["patcher"]["boxes"]
            )
        )
        self.assertEqual(
            {
                object_id: box["text"]
                for object_id, box in self.base_boxes.items()
                if box.get("text", "").startswith("selector~")
            },
            {
                object_id: box["text"]
                for object_id, box in self.boxes.items()
                if box.get("text", "").startswith("selector~")
            },
        )

        clean = _by_id(processor["patcher"])
        self.assertEqual(
            clean["reference-left-in"]["comment"],
            "Processed digital 9/10 reference L",
        )
        self.assertEqual(
            clean["reference-right-in"]["comment"],
            "Processed digital 9/10 reference R",
        )
        self.assertEqual(clean["reference-left-in"]["index"], 3)
        self.assertEqual(clean["reference-right-in"]["index"], 4)
        self.assertEqual(clean["reference-health-in"]["index"], 5)
        self.assertEqual(clean["processor-health-in"]["index"], 6)
        for inlet in (2, 3, 4, 5):
            self.assertNotIn(
                ("ortf-clean-subpatch", inlet),
                {(route[2], route[3]) for route in _routes(self.root)},
            )

        # No cleaned signal is sent to an output/monitor or the sampler DAC.
        self.assertFalse(
            any(
                route[0] == "ortf-clean-subpatch"
                and route[2] != "capture-subpatch"
                for route in _routes(self.root)
            )
        )
        self.assertFalse(
            any(
                route[0] == "ortf-clean-subpatch"
                and route[2] == "sampler-blackhole-dac"
                for route in _routes(self.root)
            )
        )

    def test_reference_health_and_capture_cue_fail_closed_by_default(self):
        processor = self.boxes["ortf-clean-subpatch"]
        clean = _by_id(processor["patcher"])
        routes = _routes(self.root)

        # No reference source or health assertion is fabricated or inferred
        # from the ADC/protection path.
        self.assertFalse(
            any(
                route[2] == "ortf-clean-subpatch"
                and route[3] in (2, 3, 4, 5)
                for route in routes
            )
        )
        self.assertEqual(clean["health-gate-signal"]["text"], "sig~ 0.")
        self.assertEqual(
            clean["clean-ortf-fft"]["text"], "pfft~ euterpe_ortf_fft 4096 4"
        )

        # Capture remains rolling for its preserved pre-roll, but no cue can
        # reach the existing export control input in this staging patch.
        self.assertFalse(
            any(
                route[2] == "capture-subpatch" and route[3] == 2
                for route in routes
            )
        )
        capture = self.boxes["capture-subpatch"]
        capture_boxes = _by_id(capture["patcher"])
        self.assertEqual(
            capture_boxes["capture-script"]["text"],
            "v8 euterpe_capture.js cleaned_ortf_residual",
        )
        self.assertEqual(
            self.boxes["ortf-candidate-staging-note"]["text"].count(
                "UNCONNECTED"
            ),
            1,
        )
        staging_note = self.boxes["ortf-candidate-staging-note"]["text"]
        self.assertIn("not runtime-verified", staging_note)
        self.assertIn("cleaned_ortf_residual", staging_note)
        self.assertIn("Do not connect the cue", staging_note)

    def test_existing_ring_export_copy_and_other_safety_paths_are_unchanged(self):
        base_capture_boxes = _by_id(
            self.base_boxes["capture-subpatch"]["patcher"]
        )
        capture_boxes = _by_id(self.boxes["capture-subpatch"]["patcher"])
        for object_id in (
            "capture-preroll-buffer",
            "capture-preroll-record",
            "capture-export-buffer",
            "capture-record-on-load",
        ):
            self.assertEqual(
                capture_boxes[object_id],
                base_capture_boxes[object_id],
            )
        self.assertEqual(
            capture_boxes["capture-preroll-buffer"]["text"],
            "buffer~ euterpe_capture_preroll 12000 2",
        )
        self.assertEqual(
            capture_boxes["capture-export-buffer"]["text"],
            "buffer~ euterpe_capture_export 9000 2 @filetype wave @format int24",
        )
        self.assertEqual(capture_boxes["capture-record-on-load"]["text"], "loadmess 1")
        self.assertEqual(
            sorted(
                box["text"]
                for box in capture_boxes.values()
                if box.get("text", "").startswith("buffer~")
            ),
            sorted(
                box["text"]
                for box in base_capture_boxes.values()
                if box.get("text", "").startswith("buffer~")
            ),
        )

        # New assembly leaves all canonical non-capture cords untouched.
        base_routes = _routes(self.base_root)
        candidate_routes = _routes(self.root)
        removed = Counter(
            {
                ("lottery-adc", 0, "capture-subpatch", 0): 1,
                ("lottery-adc", 1, "capture-subpatch", 1): 1,
                ("iac-subpatch", 0, "capture-subpatch", 2): 1,
            }
        )
        added = Counter(
            {
                ("lottery-adc", 0, "ortf-clean-subpatch", 0): 1,
                ("lottery-adc", 1, "ortf-clean-subpatch", 1): 1,
                ("ortf-clean-subpatch", 0, "capture-subpatch", 0): 1,
                ("ortf-clean-subpatch", 1, "capture-subpatch", 1): 1,
            }
        )
        self.assertEqual(
            base_routes - removed,
            candidate_routes - added,
        )

    def test_cleaned_writer_has_one_unconnected_bounded_producer_interface(self):
        capture = self.boxes["capture-subpatch"]
        capture_patcher = capture["patcher"]
        capture_boxes = _by_id(capture_patcher)
        capture_routes = _routes(capture_patcher)

        self.assertEqual((capture["numinlets"], capture["numoutlets"]), (5, 1))
        self.assertEqual(
            capture_boxes["capture-script-route"]["text"],
            "route capture resume ack busy cleaned_request capture_rejected",
        )
        self.assertIn(
            "UNCONNECTED",
            capture_boxes["capture-clean-window-input"]["comment"],
        )
        self.assertIn(
            (
                "capture-clean-window-input",
                0,
                "capture-clean-window-prepend",
                0,
            ),
            capture_routes,
        )
        self.assertIn(
            (
                "capture-clean-window-prepend",
                0,
                "capture-script",
                0,
            ),
            capture_routes,
        )
        self.assertIn(
            (
                "capture-script-route",
                4,
                "capture-cleaned-request-prepend",
                0,
            ),
            capture_routes,
        )
        self.assertIn(
            (
                "capture-script-route",
                5,
                "capture-cleaned-status-prepend",
                0,
            ),
            capture_routes,
        )
        self.assertIn(
            (
                "capture-cleaned-request-prepend",
                0,
                "capture-cleaned-producer-outlet",
                0,
            ),
            capture_routes,
        )
        self.assertIn(
            (
                "capture-cleaned-status-prepend",
                0,
                "capture-cleaned-producer-outlet",
                0,
            ),
            capture_routes,
        )
        self.assertFalse(
            any(
                destination == "capture-subpatch" and inlet == 4
                for _, _, destination, inlet in _routes(self.root)
            )
        )

    def test_candidate_assembly_does_not_mutate_default_generator_or_patch(self):
        canonical_path = ROOT / "max" / "euterpe-listen.maxpat"
        original_bytes = canonical_path.read_bytes()
        original_generated = build_patch()

        build_candidate_patch()

        self.assertEqual(canonical_path.read_bytes(), original_bytes)
        self.assertEqual(build_patch(), original_generated)


if __name__ == "__main__":
    unittest.main()
