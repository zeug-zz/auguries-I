import json
from pathlib import Path
import unittest

from euterpe.ortf_capture_policy import (
    CLEANED_CAPTURE_LABEL,
    CLEANED_CAPTURE_SOURCE,
    MAX_CAPTURE_BYTES,
    MAX_CAPTURE_SECONDS,
    PRE_ROLL_SECONDS,
    CleanedCapturePolicy,
)


ROOT = Path(__file__).resolve().parents[1]
CLEAN_PATCH_PATH = ROOT / "max" / "euterpe_ortf_clean.maxpat"
FFT_PATCH_PATH = ROOT / "max" / "euterpe_ortf_fft.maxpat"
MASK_PATH = ROOT / "max" / "euterpe_ortf_mask.gendsp"


def _patchers(patcher):
    yield patcher
    for item in patcher.get("boxes", []):
        nested = item.get("box", {}).get("patcher")
        if isinstance(nested, dict):
            yield from _patchers(nested)


def _load_patch(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _boxes(patch):
    return [
        item["box"]
        for patcher in _patchers(patch["patcher"])
        for item in patcher.get("boxes", [])
    ]


def _assert_patchline_ports(test, patch):
    for patcher in _patchers(patch["patcher"]):
        boxes = {
            item["box"]["id"]: item["box"]
            for item in patcher.get("boxes", [])
        }
        for item in patcher.get("lines", []):
            line = item["patchline"]
            source_id, source_outlet = line["source"]
            dest_id, dest_inlet = line["destination"]
            test.assertIn(source_id, boxes)
            test.assertIn(dest_id, boxes)
            test.assertGreaterEqual(source_outlet, 0)
            test.assertLess(source_outlet, boxes[source_id]["numoutlets"])
            test.assertGreaterEqual(dest_inlet, 0)
            test.assertLess(dest_inlet, boxes[dest_id]["numinlets"])


def _connections(patch):
    return {
        (
            line["patchline"]["source"][0],
            line["patchline"]["source"][1],
            line["patchline"]["destination"][0],
            line["patchline"]["destination"][1],
        )
        for line in patch["patcher"].get("lines", [])
    }


class ORTFMaxPatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clean = _load_patch(CLEAN_PATCH_PATH)
        cls.fft = _load_patch(FFT_PATCH_PATH)
        cls.mask_document = _load_patch(MASK_PATH)
        cls.mask = next(
            item["box"]["code"]
            for item in cls.mask_document["patcher"]["boxes"]
            if item["box"].get("id") == "mask-code"
        )

    def test_standalone_clean_branch_is_signal_only_and_has_no_monitor_or_ring(self):
        _assert_patchline_ports(self, self.clean)
        boxes = _boxes(self.clean)
        object_names = {
            box.get("text", "").split(maxsplit=1)[0]
            for box in boxes
            if box.get("maxclass") == "newobj" and box.get("text")
        }
        self.assertTrue(
            {
                "adc~",
                "dac~",
                "record~",
                "buffer~",
                "selector~",
                "groove~",
            }.isdisjoint(object_names)
        )
        self.assertEqual(
            sum(
                box.get("maxclass") == "newobj"
                and box.get("text", "").startswith("pfft~ ")
                for box in boxes
            ),
            1,
        )
        self.assertEqual(
            sum(box.get("maxclass") == "inlet" for box in boxes),
            6,
        )
        self.assertEqual(
            sum(box.get("maxclass") == "outlet" for box in boxes),
            3,
        )
        self.assertIn("cleaned_ortf_residual", " ".join(
            box.get("text", "") + " " + box.get("comment", "")
            for box in boxes
        ))
        self.assertIn("pfft~ euterpe_ortf_fft 4096 4", {
            box.get("text") for box in boxes
        })
        by_id = {box["id"]: box for box in boxes}
        self.assertEqual(by_id["reference-health-in"]["outlettype"], [""])
        self.assertEqual(by_id["processor-health-in"]["outlettype"], [""])
        self.assertEqual(by_id["reference-health-select"]["text"], "sel 0 1")
        self.assertEqual(by_id["processor-health-select"]["text"], "sel 0 1")
        self.assertEqual(by_id["health-pair"]["text"], "pak 0 0")
        self.assertEqual(
            by_id["health-combiner"]["text"],
            "expr ($i1 == 1) && ($i2 == 1)",
        )
        self.assertEqual(by_id["health-close-order"]["text"], "t b b")
        self.assertEqual(by_id["health-open-order"]["text"], "t b b")
        self.assertEqual(by_id["health-gate-signal"]["text"], "sig~ 0.")
        self.assertIn("exactly 48 kHz", by_id["health-note"]["text"])
        self.assertIn("coefficients are rate-specific", by_id["health-note"]["text"])
        self.assertTrue(
            {"reference-health-threshold", "processor-health-threshold", "combined-valid"}
            .isdisjoint(by_id)
        )

        connections = _connections(self.clean)
        self.assertIn(("reference-health-in", 0, "reference-health-select", 0), connections)
        self.assertIn(("processor-health-in", 0, "processor-health-select", 0), connections)
        self.assertIn(("reference-health-select", 0, "reference-health-zero-message", 0), connections)
        self.assertIn(("reference-health-select", 1, "reference-health-one-message", 0), connections)
        self.assertIn(("reference-health-select", 2, "reference-health-invalid-trigger", 0), connections)
        self.assertIn(("processor-health-select", 0, "processor-health-zero-message", 0), connections)
        self.assertIn(("processor-health-select", 1, "processor-health-one-message", 0), connections)
        self.assertIn(("processor-health-select", 2, "processor-health-invalid-trigger", 0), connections)
        self.assertIn(("reference-health-invalid-trigger", 0, "reference-health-zero-message", 0), connections)
        self.assertIn(("processor-health-invalid-trigger", 0, "processor-health-zero-message", 0), connections)
        self.assertIn(("reference-health-zero-message", 0, "health-pair", 0), connections)
        self.assertIn(("reference-health-one-message", 0, "health-pair", 0), connections)
        self.assertIn(("processor-health-zero-message", 0, "health-pair", 1), connections)
        self.assertIn(("processor-health-one-message", 0, "health-pair", 1), connections)
        self.assertIn(("health-pair", 0, "health-pair-unpack", 0), connections)
        self.assertIn(("health-pair-unpack", 1, "health-combiner", 1), connections)
        self.assertIn(("health-pair-unpack", 0, "health-combiner", 0), connections)
        self.assertIn(("health-combiner", 0, "combined-health-select", 0), connections)

        # Close the hard signal gate before clearing Gen history; on open,
        # update the Gen Param before releasing the hard gate.
        self.assertIn(("health-close-order", 1, "health-close-gate-message", 0), connections)
        self.assertIn(("health-close-order", 0, "health-close-param-message", 0), connections)
        self.assertIn(("health-open-order", 1, "health-open-param-message", 0), connections)
        self.assertIn(("health-open-order", 0, "health-open-gate-message", 0), connections)
        self.assertIn(("combined-health-select", 2, "health-close-order", 0), connections)
        self.assertIn(("health-close-param-message", 0, "clean-ortf-fft", 4), connections)
        self.assertIn(("health-open-param-message", 0, "clean-ortf-fft", 4), connections)
        self.assertIn(("clean-ortf-fft", 0, "clean-left-gate", 0), connections)
        self.assertIn(("clean-ortf-fft", 1, "clean-right-gate", 0), connections)
        self.assertIn(("health-gate-signal", 0, "clean-left-gate", 1), connections)
        self.assertIn(("health-gate-signal", 0, "clean-right-gate", 1), connections)
        self.assertIn(("clean-left-gate", 0, "clean-left-out", 0), connections)
        self.assertIn(("clean-right-gate", 0, "clean-right-out", 0), connections)
        self.assertIn(("health-gate-signal", 0, "clean-valid-out", 0), connections)

    def test_fft_subpatch_uses_stereo_hann_analysis_and_complex_reconstruction(self):
        _assert_patchline_ports(self, self.fft)
        boxes = _boxes(self.fft)
        text = [box.get("text", "") for box in boxes]
        self.assertEqual(
            sum(item.startswith("fftin~ ") and "hanning" in item for item in text),
            4,
        )
        self.assertFalse(any("nofft" in item for item in text))
        self.assertIn("in 5", text)
        health_in = next(box for box in boxes if box.get("text") == "in 5")
        self.assertEqual(health_in["maxclass"], "newobj")
        self.assertEqual(health_in["numoutlets"], 1)
        self.assertEqual(health_in["outlettype"], [""])
        self.assertEqual(
            sum(item.startswith("fftout~ ") and "hanning" in item for item in text),
            2,
        )
        self.assertEqual(
            sum(item == "gen~ euterpe_ortf_mask" for item in text),
            1,
        )
        gen = next(box for box in boxes if box.get("text") == "gen~ euterpe_ortf_mask")
        self.assertEqual(gen["numinlets"], 9)
        self.assertEqual(gen["numoutlets"], 4)
        self.assertIn(("health-message-in", 0, "ortf-mask-gen", 0), _connections(self.fft))

    def test_gen_mask_implements_bounded_reference_keyed_stereo_behavior(self):
        patcher = self.mask_document["patcher"]
        boxes = {item["box"]["id"]: item["box"] for item in patcher["boxes"]}
        codebox = boxes["mask-code"]
        self.assertNotIn("text", codebox)
        self.assertEqual(codebox["fontface"], 0)
        self.assertEqual(codebox["fontname"], "Lato")
        self.assertEqual(codebox["fontsize"], 12.0)
        connections = _connections(self.mask_document)
        for inlet in range(1, codebox["numinlets"] + 1):
            object_id = f"mask-in-{inlet}"
            self.assertEqual(boxes[object_id]["text"], f"in {inlet}")
            self.assertIn((object_id, 0, "mask-code", inlet - 1), connections)
        for outlet in range(1, codebox["numoutlets"] + 1):
            object_id = f"mask-out-{outlet}"
            self.assertEqual(boxes[object_id]["text"], f"out {outlet}")
            self.assertIn(("mask-code", outlet - 1, object_id, 0), connections)
        self.assertIn(
            "0.5 * (in5 * in5 + in6 * in6 + in7 * in7 + in8 * in8)",
            self.mask,
        )
        self.assertIn("near_ref_peak", self.mask)
        self.assertIn("age_now >= 15", self.mask)
        self.assertIn("hold_now = 6", self.mask)
        self.assertIn("neighborhood_weight", self.mask)
        self.assertIn("0.6526810763", self.mask)
        self.assertIn("0.8988252315", self.mask)
        self.assertIn("4.342944819 * log(", self.mask)
        self.assertIn("target_l = 24 *", self.mask)
        self.assertIn("target_r = 24 *", self.mask)
        self.assertIn("next_cut_l > next_cut_r + 12", self.mask)
        self.assertIn("next_cut_r > next_cut_l + 12", self.mask)
        self.assertTrue(self.mask.startswith("Param health(0);"))
        self.assertIn("if (health > 0.5)", self.mask)
        self.assertNotIn("in10", self.mask)
        self.assertIn("invalid state", self.mask)
        self.assertIn("never depends on a message edge", self.mask)
        invalid_branch = self.mask.split("} else {", 1)[1]
        for history in (
            "ref_a",
            "ref_b",
            "mic_l_a",
            "mic_l_b",
            "mic_r_a",
            "mic_r_b",
            "peak_age",
            "peak_hold",
            "peak_level",
            "cut_l",
            "cut_r",
        ):
            self.assertIn(f"poke({history}, 0, bin)", invalid_branch)
        self.assertIn("poke(peak_age, 0, bin)", self.mask)
        self.assertIn("out1 = 0; out2 = 0; out3 = 0; out4 = 0;", self.mask)

    def test_healthy_silent_reference_is_valid_and_keeps_cleaned_identity(self):
        rate = 100
        policy = CleanedCapturePolicy()
        observation = policy.observe_block(
            0,
            PRE_ROLL_SECONDS * rate,
            epoch="max-ortf-test",
            sample_rate_hz=rate,
            reference_healthy=True,
            processor_output_valid=True,
        )
        self.assertTrue(observation.valid)
        decision = policy.plan_capture(
            PRE_ROLL_SECONDS * rate,
            1.0,
            raw_epoch="max-ortf-test",
            raw_sample_rate_hz=rate,
            raw_generation=observation.generation,
            measured_processing_delay_frames=0,
            existing_ring_frame_count=PRE_ROLL_SECONDS * rate,
        )
        self.assertTrue(decision.ready)
        self.assertEqual(decision.metadata.label, CLEANED_CAPTURE_LABEL)
        self.assertEqual(decision.metadata.source, CLEANED_CAPTURE_SOURCE)

    def test_reference_and_processor_failures_invalidate_affected_pre_roll(self):
        rate = 100
        for failed_flag in ("reference", "processor"):
            with self.subTest(failed_flag=failed_flag):
                policy = CleanedCapturePolicy()
                initial = policy.observe_block(
                    0,
                    PRE_ROLL_SECONDS * rate,
                    epoch="max-ortf-test",
                    sample_rate_hz=rate,
                    reference_healthy=True,
                    processor_output_valid=True,
                )
                failed = policy.observe_block(
                    PRE_ROLL_SECONDS * rate,
                    1,
                    epoch="max-ortf-test",
                    sample_rate_hz=rate,
                    reference_healthy=failed_flag != "reference",
                    processor_output_valid=failed_flag != "processor",
                )
                policy.observe_block(
                    PRE_ROLL_SECONDS * rate + 1,
                    100,
                    epoch="max-ortf-test",
                    sample_rate_hz=rate,
                    reference_healthy=True,
                    processor_output_valid=True,
                )
                self.assertTrue(initial.valid)
                self.assertFalse(failed.valid)
                blocked = policy.plan_capture(
                    PRE_ROLL_SECONDS * rate + 5,
                    1.0,
                    raw_epoch="max-ortf-test",
                    raw_sample_rate_hz=rate,
                    raw_generation=failed.generation,
                    measured_processing_delay_frames=0,
                    existing_ring_frame_count=PRE_ROLL_SECONDS * rate,
                )
                self.assertEqual(blocked.status, "rejected")
                self.assertEqual(blocked.reason, "window_crosses_invalid_samples")

    def test_capture_cue_uses_measured_delay_without_a_fixed_processor_delay(self):
        rate = 100
        measured_delay = 37
        policy = CleanedCapturePolicy()
        initial = policy.observe_block(
            0,
            PRE_ROLL_SECONDS * rate,
            epoch="max-ortf-test",
            sample_rate_hz=rate,
            reference_healthy=True,
            processor_output_valid=True,
        )
        pending = policy.plan_capture(
            PRE_ROLL_SECONDS * rate,
            1.0,
            raw_epoch="max-ortf-test",
            raw_sample_rate_hz=rate,
            raw_generation=initial.generation,
            measured_processing_delay_frames=measured_delay,
            existing_ring_frame_count=PRE_ROLL_SECONDS * rate,
        )
        self.assertEqual(pending.status, "pending")
        self.assertEqual(
            pending.cleaned_endpoint_frame,
            PRE_ROLL_SECONDS * rate + measured_delay,
        )
        policy.observe_block(
            PRE_ROLL_SECONDS * rate,
            measured_delay,
            epoch="max-ortf-test",
            sample_rate_hz=rate,
            reference_healthy=True,
            processor_output_valid=True,
        )
        ready = policy.plan_capture(
            PRE_ROLL_SECONDS * rate,
            1.0,
            raw_epoch="max-ortf-test",
            raw_sample_rate_hz=rate,
            raw_generation=initial.generation,
            measured_processing_delay_frames=measured_delay,
            existing_ring_frame_count=PRE_ROLL_SECONDS * rate,
        )
        self.assertTrue(ready.ready)

    def test_running_rate_export_respects_preroll_duration_format_and_byte_cap(self):
        for rate in (48_000, 192_000):
            with self.subTest(rate=rate):
                policy = CleanedCapturePolicy()
                policy.observe_block(
                    0,
                    PRE_ROLL_SECONDS * rate,
                    epoch="max-ortf-test",
                    sample_rate_hz=rate,
                    reference_healthy=True,
                    processor_output_valid=True,
                )
                decision = policy.plan_capture(
                    PRE_ROLL_SECONDS * rate,
                    MAX_CAPTURE_SECONDS,
                    raw_epoch="max-ortf-test",
                    raw_sample_rate_hz=rate,
                    raw_generation=policy.generation,
                    measured_processing_delay_frames=0,
                    existing_ring_frame_count=PRE_ROLL_SECONDS * rate,
                )
                self.assertTrue(decision.ready)
                self.assertEqual(
                    decision.ring_capacity_frames,
                    PRE_ROLL_SECONDS * rate,
                )
                self.assertLessEqual(
                    decision.frame_count / rate,
                    MAX_CAPTURE_SECONDS,
                )
                self.assertEqual(decision.metadata.channels, 2)
                self.assertEqual(decision.metadata.bits_per_sample, 24)
                self.assertEqual(decision.metadata.sample_rate_hz, rate)
                self.assertLessEqual(
                    decision.bounded_file_bytes,
                    MAX_CAPTURE_BYTES,
                )
                self.assertEqual(decision.metadata.label, CLEANED_CAPTURE_LABEL)
                self.assertEqual(decision.metadata.source, CLEANED_CAPTURE_SOURCE)


if __name__ == "__main__":
    unittest.main()
