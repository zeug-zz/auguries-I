import copy
import json
from pathlib import Path
import unittest

from euterpe.score_osc import MAP_VERSION
from euterpe.set_check import check_set, routing_is_valid


ROOT = Path(__file__).resolve().parents[1]
ROLE_NAMES = {
    "drone": "Drone",
    "choir": "Choir",
    "slices_a": "Slices A",
    "slices_b": "Slices B",
    "voice": "Voice",
    "mnemosyne_ring": "Mnemosyne ring",
    "lottery_in": "Lottery In",
    "gate_mod": "Gate/modulation",
    "resonator_midi": "Resonator MIDI",
    "program_bus": "Program Bus",
    "output_tap": "Output tap",
    "slices_audio": "Dissolve · Slices",
}


def device(name, class_name, *, wet_name=None, wet_value=None, on=1.0):
    parameters = [{"name": "Device On", "value": on, "min": 0.0, "max": 1.0}]
    if wet_name is not None:
        parameters.append(
            {
                "name": wet_name,
                "value": wet_value,
                "min": 0.0,
                "max": 1.0,
            }
        )
    return {"name": name, "class_name": class_name, "parameters": parameters}


def passing_snapshot():
    tracks = []
    for index, name in enumerate(ROLE_NAMES.values()):
        row = {"index": index, "name": name, "devices": [], "sends": {}}
        if name == "Voice":
            row["devices"] = [
                device("Vocoder", "Vocoder", wet_name="Dry/Wet", wet_value=0.75),
                device(
                    "Spectral Resonator",
                    "Transmute",
                    wet_name="Dry Wet",
                    wet_value=0.5,
                ),
            ]
        elif name == "Program Bus":
            row["devices"] = [device("Limiter", "Limiter")]
        elif name == "Drone":
            row["devices"] = [device("Limiter", "Limiter")]
        elif name == "Lottery In":
            row["sends"] = {"A": 0.0, "B": 0.0, "C": 0.0, "D": 0.0}
        tracks.append(row)
    tracks.extend([
        {"index": len(tracks), "name": "Stem Voice", "devices": [device("Limiter", "Limiter")]},
        {"index": len(tracks) + 1, "name": "Stem Memory", "devices": [device("Limiter", "Limiter")]},
    ])
    return {"tracks": tracks, "tempo_bpm": 100.0}


def passing_routing(snapshot):
    tracks = {}
    for track in snapshot["tracks"]:
        index = track.get("index", track.get("track_index"))
        name = track.get("name", track.get("track_name"))
        row = {
            "name": name,
            "input": {"type": "No Input", "channel": "No Input"},
            "output": {"type": "Main", "channel": "Track In"},
            "monitoring": "off",
        }
        if name == "Lottery In":
            row["input"] = {"type": "Ext. In", "channel": "1/2"}
            row["output"] = {"type": "Sends Only", "channel": "Sends"}
        elif name == "Dissolve · Slices":
            row["input"] = {"type": "Ext. In", "channel": "17/18"}
            row["output"] = {"type": "Bus · Memory", "channel": "Track In"}
            row["monitoring"] = "in"
        elif name == "Output tap":
            row["output"] = {"type": "Ext. Out", "channel": "13/14"}
        elif name in {"Stem Voice", "Stem Memory"}:
            row["output"] = {"type": "Ext. Out", "channel": "3/4" if name == "Stem Voice" else "5/6"}
        tracks[str(index)] = row
    return {"schema": "euterpe.track-routing/1", "tracks": tracks}


def check(snapshot=None, routing=None, map_version=MAP_VERSION):
    snapshot = passing_snapshot() if snapshot is None else snapshot
    routing = passing_routing(snapshot) if routing is None else routing
    return check_set(snapshot, routing, ROLE_NAMES, map_version)


class SetCheckTests(unittest.TestCase):
    def check_by_id(self, result, ident):
        return next(item for item in result.checks if item["id"] == ident)

    def test_all_pass_fixture(self):
        result = check()
        self.assertTrue(result.performance_ok)
        self.assertEqual(result.disabled_layers, set())
        self.assertTrue(all(item["ok"] for item in result.checks))
        self.assertTrue(routing_is_valid(passing_snapshot(), passing_routing(passing_snapshot())))

    def test_output_limiters_and_channels(self):
        snapshot = passing_snapshot()
        routing = passing_routing(snapshot)
        result = check(snapshot, routing)
        self.assertTrue(self.check_by_id(result, "output_limiters")["ok"])

        snapshot["tracks"][-2]["devices"] = []
        self.assertFalse(self.check_by_id(check(snapshot, routing), "output_limiters")["ok"])
        snapshot = passing_snapshot()
        snapshot["tracks"][-2]["devices"][0]["parameters"][0]["value"] = 0.0
        result = check(snapshot)
        self.assertFalse(self.check_by_id(result, "output_limiters")["ok"])
        self.assertFalse(result.performance_ok)

        snapshot = passing_snapshot()
        routing = passing_routing(snapshot)
        routing["tracks"][str(snapshot["tracks"][-2]["index"])]["output"]["channel"] = "1/2"
        result = check(snapshot, routing)
        self.assertFalse(self.check_by_id(result, "output_limiters")["ok"])
        self.assertFalse(result.performance_ok)

        snapshot = passing_snapshot()
        snapshot["tracks"][-2]["devices"] = []
        result = check(snapshot)
        self.assertTrue(self.check_by_id(result, "tap_isolation")["ok"])

    def test_missing_voice_role_disables_voice_layer(self):
        snapshot = passing_snapshot()
        snapshot["tracks"] = [
            track for track in snapshot["tracks"] if track["name"] != "Voice"
        ]
        result = check(snapshot, passing_routing(snapshot))
        role = self.check_by_id(result, "role:voice")
        self.assertFalse(role["ok"])
        self.assertEqual(role["code"], "role_voice_missing")
        self.assertIn("voice", result.disabled_layers)
        self.assertTrue(result.performance_ok)

    def test_missing_program_bus_fails_performance(self):
        snapshot = passing_snapshot()
        snapshot["tracks"] = [
            track for track in snapshot["tracks"] if track["name"] != "Program Bus"
        ]
        result = check(snapshot, passing_routing(snapshot))
        self.assertEqual(
            self.check_by_id(result, "role:program_bus")["code"],
            "role_program_bus_missing",
        )
        self.assertFalse(result.performance_ok)

    def test_sampler_route_accepts_only_the_designated_input_and_memory_bus(self):
        for channel in ("17/18", "17", "18"):
            with self.subTest(input_channel=channel):
                snapshot = passing_snapshot()
                routing = passing_routing(snapshot)
                sampler_index = next(
                    track["index"]
                    for track in snapshot["tracks"]
                    if track["name"] == "Dissolve · Slices"
                )
                routing["tracks"][str(sampler_index)]["input"]["channel"] = channel
                result = check(snapshot, routing)
                self.assertTrue(self.check_by_id(result, "sampler_routing")["ok"])
                self.assertTrue(result.performance_ok)
                self.assertEqual(result.disabled_layers, set())

        snapshot = passing_snapshot()
        routing = passing_routing(snapshot)
        sampler_index = next(
            track["index"]
            for track in snapshot["tracks"]
            if track["name"] == "Dissolve · Slices"
        )
        routing["tracks"][str(sampler_index)]["output"]["type"] = "Program Bus"
        result = check(snapshot, routing)
        self.assertTrue(self.check_by_id(result, "sampler_routing")["ok"])

    def test_sampler_routing_failures_disable_only_sampler_layer(self):
        cases = []

        snapshot = passing_snapshot()
        routing = passing_routing(snapshot)
        sampler_index = next(
            track["index"]
            for track in snapshot["tracks"]
            if track["name"] == "Dissolve · Slices"
        )
        routing["tracks"][str(sampler_index)]["input"]["channel"] = "3/4"
        cases.append(("wrong sampler input", snapshot, routing))

        snapshot = passing_snapshot()
        routing = passing_routing(snapshot)
        sampler_index = next(
            track["index"]
            for track in snapshot["tracks"]
            if track["name"] == "Dissolve · Slices"
        )
        routing["tracks"][str(sampler_index)]["monitoring"] = "auto"
        cases.append(("sampler monitoring is not in", snapshot, routing))

        snapshot = passing_snapshot()
        routing = passing_routing(snapshot)
        routing["tracks"]["0"]["input"] = {"type": "Ext. In", "channel": "17/18"}
        cases.append(("another track takes sampler input", snapshot, routing))

        for channel in ("15/16", "15", "16"):
            snapshot = passing_snapshot()
            routing = passing_routing(snapshot)
            routing["tracks"]["0"]["output"] = {
                "type": "Ext. Out",
                "channel": channel,
            }
            cases.append((f"Live output to BlackHole 5-6 channel {channel}", snapshot, routing))

        snapshot = passing_snapshot()
        routing = passing_routing(snapshot)
        sampler_index = next(
            track["index"]
            for track in snapshot["tracks"]
            if track["name"] == "Dissolve · Slices"
        )
        routing["tracks"][str(sampler_index)]["output"] = {
            "type": "Ext. Out",
            "channel": "15/16",
        }
        cases.append(("sampler output routed to BlackHole", snapshot, routing))

        for label, snapshot, routing in cases:
            with self.subTest(label=label):
                result = check(snapshot, routing)
                failed = self.check_by_id(result, "sampler_routing")
                self.assertFalse(failed["ok"])
                self.assertEqual(failed["code"], "sampler_routing")
                self.assertEqual(result.disabled_layers, {"sampler"})
                self.assertTrue(result.performance_ok)

    def test_missing_sampler_role_disables_only_sampler_layer(self):
        snapshot = passing_snapshot()
        snapshot["tracks"] = [
            track for track in snapshot["tracks"] if track["name"] != "Dissolve · Slices"
        ]
        result = check(snapshot, passing_routing(snapshot))
        self.assertEqual(
            self.check_by_id(result, "role:slices_audio")["code"],
            "role_slices_audio_missing",
        )
        self.assertEqual(self.check_by_id(result, "sampler_routing")["code"], "sampler_routing")
        self.assertEqual(result.disabled_layers, {"sampler"})
        self.assertTrue(result.performance_ok)

    def test_slices_a_and_b_tracks_remain_optional(self):
        snapshot = passing_snapshot()
        snapshot["tracks"] = [
            track
            for track in snapshot["tracks"]
            if track["name"] not in {"Slices A", "Slices B"}
        ]
        result = check(snapshot, passing_routing(snapshot))
        self.assertTrue(result.performance_ok)
        self.assertEqual(result.disabled_layers, {"slices"})
        self.assertTrue(self.check_by_id(result, "sampler_routing")["ok"])

    def test_ambiguous_role_disables_its_layer(self):
        snapshot = passing_snapshot()
        duplicate = copy.deepcopy(
            next(track for track in snapshot["tracks"] if track["name"] == "Voice")
        )
        duplicate["index"] = len(snapshot["tracks"])
        snapshot["tracks"].append(duplicate)
        routing = passing_routing(snapshot)
        result = check(snapshot, routing)
        self.assertEqual(
            self.check_by_id(result, "role:voice")["code"],
            "role_voice_ambiguous",
        )
        self.assertIn("voice", result.disabled_layers)

    def test_mic_and_room_routing_failures_disable_their_layers(self):
        cases = []

        snapshot = passing_snapshot()
        routing = passing_routing(snapshot)
        routing["tracks"]["6"]["output"]["type"] = "Program Bus"
        cases.append(("lottery output to program bus", snapshot, routing, "mic_isolation", "capture", "mic_path_or_monitoring", True))

        snapshot = passing_snapshot()
        routing = passing_routing(snapshot)
        routing["tracks"]["1"]["input"] = {"type": "Ext. In", "channel": "1"}
        cases.append(("Karen on mic input", snapshot, routing, "mic_isolation", "capture", "mic_path_or_monitoring", True))

        snapshot = passing_snapshot()
        routing = passing_routing(snapshot)
        routing["tracks"]["6"]["monitoring"] = "auto"
        cases.append(("lottery monitoring auto", snapshot, routing, "mic_isolation", "capture", "mic_path_or_monitoring", True))

        snapshot = passing_snapshot()
        routing = passing_routing(snapshot)
        routing["tracks"]["4"]["input"] = {"type": "Ext. In", "channel": "15/16"}
        cases.append(("tap used as a Live input", snapshot, routing, "tap_isolation", "room_response", "tap_routing", True))

        snapshot = passing_snapshot()
        routing = passing_routing(snapshot)
        routing["tracks"]["0"]["output"] = {"type": "Ext. Out", "channel": "11/12"}
        cases.append(("Live output to BlackHole 1-2", snapshot, routing, "tap_isolation", "room_response", "tap_routing", True))

        snapshot = passing_snapshot()
        routing = passing_routing(snapshot)
        routing["tracks"]["10"]["output"] = {"type": "Ext. Out", "channel": "11/12"}
        cases.append(("output tap not on 13/14", snapshot, routing, "tap_isolation", "room_response", "tap_routing", True))

        for label, snapshot, routing, ident, layer, code, performance_ok in cases:
            with self.subTest(label=label):
                result = check(snapshot, routing)
                failed = self.check_by_id(result, ident)
                self.assertFalse(failed["ok"])
                self.assertEqual(failed["code"], code)
                self.assertIn(layer, result.disabled_layers)
                self.assertEqual(result.performance_ok, performance_ok)

    def test_missing_routing_for_snapshot_track_fails_closed(self):
        snapshot = passing_snapshot()
        routing = passing_routing(snapshot)
        routing["tracks"].pop("6")
        self.assertFalse(routing_is_valid(snapshot, routing))
        result = check(snapshot, routing)
        self.assertEqual(
            self.check_by_id(result, "mic_isolation")["code"],
            "mic_path_or_monitoring",
        )
        self.assertIn("capture", result.disabled_layers)

    def test_limiter_off_fails_performance(self):
        snapshot = passing_snapshot()
        limiter = snapshot["tracks"][9]["devices"][0]
        next(param for param in limiter["parameters"] if param["name"] == "Device On")[
            "value"
        ] = 0.0
        result = check(snapshot)
        self.assertEqual(
            self.check_by_id(result, "limiter")["code"],
            "limiter_missing_or_off",
        )
        self.assertFalse(result.performance_ok)

    def test_voice_chain_normalizes_wet_values_and_accepts_spectral_time(self):
        snapshot = passing_snapshot()
        vocoder_wet = snapshot["tracks"][4]["devices"][0]["parameters"][1]
        vocoder_wet.update({"min": 10.0, "max": 20.0, "value": 16.0})
        resonator_wet = snapshot["tracks"][4]["devices"][1]["parameters"][1]
        resonator_wet.update({"min": 20.0, "max": 30.0, "value": 24.0})
        result = check(snapshot)
        self.assertTrue(self.check_by_id(result, "voice_chain")["ok"])

        snapshot["tracks"][4]["devices"] = [
            snapshot["tracks"][4]["devices"][0],
            device("Spectral Time", "SpectralTime", wet_name="Dry/Wet", wet_value=0.4),
        ]
        result = check(snapshot)
        self.assertTrue(self.check_by_id(result, "voice_chain")["ok"])

    def test_spectral_class_requires_exact_spectral_time_name_and_valid_state(self):
        cases = (
            (
                "real Spectral Time class",
                device(
                    "Spectral Time",
                    "Spectral",
                    wet_name="Dry Wet",
                    wet_value=0.6992126,
                ),
                True,
            ),
            (
                "wrong device name",
                device(
                    "Spectral Time Redux",
                    "Spectral",
                    wet_name="Dry Wet",
                    wet_value=0.7,
                ),
                False,
            ),
            (
                "device off",
                device(
                    "Spectral Time",
                    "Spectral",
                    wet_name="Dry Wet",
                    wet_value=0.7,
                    on=0.0,
                ),
                False,
            ),
            (
                "wet below minimum",
                device(
                    "Spectral Time",
                    "Spectral",
                    wet_name="Dry Wet",
                    wet_value=0.399,
                ),
                False,
            ),
        )
        for label, spectral_time, expected_ok in cases:
            with self.subTest(label=label):
                snapshot = passing_snapshot()
                voice_devices = snapshot["tracks"][4]["devices"]
                snapshot["tracks"][4]["devices"] = [
                    voice_devices[0],
                    spectral_time,
                ]
                result = check(snapshot)
                voice_chain = self.check_by_id(result, "voice_chain")
                self.assertEqual(voice_chain["ok"], expected_ok)
                if expected_ok:
                    self.assertNotIn("voice", result.disabled_layers)
                    self.assertTrue(result.performance_ok)
                else:
                    self.assertEqual(voice_chain["code"], "voice_chain_wet")
                    self.assertIn("voice", result.disabled_layers)

    def test_vocoder_below_minimum_disables_voice(self):
        snapshot = passing_snapshot()
        snapshot["tracks"][4]["devices"][0]["parameters"][1]["value"] = 0.3
        result = check(snapshot)
        self.assertEqual(
            self.check_by_id(result, "voice_chain")["code"],
            "voice_chain_wet",
        )
        self.assertIn("voice", result.disabled_layers)

    def test_iac_output_disables_midi_stream(self):
        snapshot = passing_snapshot()
        routing = passing_routing(snapshot)
        routing["tracks"]["0"]["output"]["type"] = "IAC Driver Euterpe"
        result = check(snapshot, routing)
        self.assertEqual(
            self.check_by_id(result, "iac")["code"],
            "iac_output_enabled",
        )
        self.assertIn("midi_stream", result.disabled_layers)

    def test_blank_recorded_map_version_disables_midi_stream(self):
        result = check(map_version=None)
        self.assertEqual(
            self.check_by_id(result, "map_version")["code"],
            "map_version_mismatch",
        )
        self.assertIn("midi_stream", result.disabled_layers)

    def test_named_lottery_and_karen_routes_fail_mic_isolation(self):
        snapshot = passing_snapshot()
        lottery = next(
            track for track in snapshot["tracks"] if track["name"] == "Lottery In"
        )
        lottery["name"] = "Auguries · Lottery In"
        karen_index = len(snapshot["tracks"])
        snapshot["tracks"].append(
            {
                "index": karen_index,
                "name": "Euterpe · Karen",
                "devices": [],
                "sends": {},
            }
        )
        routing = passing_routing(snapshot)
        lottery_route = routing["tracks"][str(lottery["index"])]
        lottery_route["output"] = {
            "type": "Auguries · Program Bus",
            "channel": "Track In",
        }
        routing["tracks"][str(karen_index)] = {
            "name": "Euterpe · Karen",
            "input": {"type": "Ext. In", "channel": "1"},
            "output": {"type": "Main", "channel": "Track In"},
            "monitoring": "off",
        }
        result = check_set(
            snapshot,
            routing,
            {"lottery_in": "Auguries · Lottery In"},
            MAP_VERSION,
        )
        self.assertEqual(
            self.check_by_id(result, "mic_isolation")["code"],
            "mic_path_or_monitoring",
        )
        self.assertIn("capture", result.disabled_layers)


if __name__ == "__main__":
    unittest.main()
