import json
import unittest
from pathlib import Path

from euterpe import macro_tick

ROOT = Path(__file__).resolve().parents[1]
DOC = json.loads((ROOT / "docs/dissolution-set.json").read_text())


class DissolutionSetDocTests(unittest.TestCase):
    def test_documented_set_structure(self):
        self.assertEqual("euterpe.dissolution-set/1", DOC["schema"])
        names = [track["name"] for track in DOC["tracks"]]
        names.extend(return_track["name"] for return_track in DOC["returns"])
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(set(DOC["roles"].values()).issubset(names))
        tracks = {track["name"]: track for track in DOC["tracks"]}
        lottery = tracks["Auguries · Lottery In"]
        self.assertEqual("Sends Only", lottery["output"]["type"])
        self.assertEqual("off", lottery["monitoring"])
        for track in DOC["tracks"]:
            if track["name"] != "Auguries · Lottery In":
                self.assertNotEqual(
                    ("Ext. In", "1/2"),
                    (track["input"]["type"], track["input"]["channel"]),
                )
        self.assertEqual("Ext. Out", tracks["Dissolve · Output tap"]["output"]["type"])
        self.assertEqual("13/14", tracks["Dissolve · Output tap"]["output"]["channel"])
        bus_devices = {device["name"] for device in tracks["Auguries · Program Bus"]["devices"]}
        self.assertIn("Limiter", bus_devices)
        self.assertTrue(any(device["name"] == "Limiter" and device["key_params"].get("Device On") == "On"
                            for device in tracks["Auguries · Program Bus"]["devices"]))
        self.assertEqual(DOC["stems"]["voice"]["bus"], "Bus · Voice")
        self.assertEqual(DOC["stems"]["voice"]["tap"], "Stem · Voice")
        self.assertEqual(DOC["stems"]["voice"]["ext_out"], "3/4")
        self.assertEqual(DOC["stems"]["memory"]["bus"], "Bus · Memory")
        self.assertEqual(DOC["stems"]["memory"]["tap"], "Stem · Memory")
        self.assertEqual(DOC["stems"]["memory"]["ext_out"], "5/6")
        self.assertTrue(all(ret["output"] == "Auguries · Program Bus" for ret in DOC["returns"]))

    def test_real_allowlist_parses_and_matches_roles(self):
        allowlist = macro_tick.load_allowlist(ROOT / "docs/dissolution-allowlist.json")
        self.assertEqual(DOC["roles"], dict(allowlist.roles))

    def test_sampler_track_role_and_optional_midi_tracks(self):
        self.assertEqual(DOC["roles"]["slices_audio"], "Dissolve · Slices")
        self.assertEqual(
            DOC["roles"]["choir_rhythm"], "Dissolve · Choir Rhythm"
        )
        tracks = {track["name"]: track for track in DOC["tracks"]}
        choir_rhythm = tracks["Dissolve · Choir Rhythm"]
        self.assertEqual(choir_rhythm["index"], 10)
        self.assertEqual(choir_rhythm["kind"], "midi")
        self.assertEqual(choir_rhythm["input"], {"type": "No Input", "channel": ""})
        self.assertEqual(choir_rhythm["monitoring"], "off")
        self.assertEqual(choir_rhythm["output"]["type"], "Bus · Voice")
        self.assertEqual(
            {device["name"] for device in choir_rhythm["devices"]},
            {"Sampler", "Reverb"},
        )
        self.assertEqual(len(DOC["tracks"]), 23)
        expected_shifted_indices = {
            "Dissolve · Resonator MIDI": 11,
            "Dissolve · Slices A": 12,
            "Dissolve · Slices B": 13,
            "Dissolve · Gate": 14,
            "Dissolve · Grain": 15,
            "Dissolve · Mnemosyne ring": 16,
            "Dissolve · Output tap": 17,
            "Bus · Voice": 18,
            "Bus · Memory": 19,
            "Stem · Voice": 20,
            "Stem · Memory": 21,
            "Dissolve · Slices": 22,
        }
        self.assertEqual(
            {name: tracks[name]["index"] for name in expected_shifted_indices},
            expected_shifted_indices,
        )
        sampler = tracks["Dissolve · Slices"]
        self.assertEqual(sampler["index"], 22)
        self.assertEqual(sampler["kind"], "audio")
        self.assertEqual(sampler["input"], {"type": "Ext. In", "channel": "17/18"})
        self.assertEqual(sampler["monitoring"], "in")
        self.assertEqual(sampler["output"]["type"], "Bus · Memory")
        self.assertIn("Dissolve · Slices A", tracks)
        self.assertIn("Dissolve · Slices B", tracks)
        self.assertIn("Dissolve · Grain", tracks)
        self.assertIn(
            "Live Input Config Ext. In 17/18 enabled by owner for BlackHole 5–6 → Max sampler",
            DOC["ui_only_settings"],
        )
        self.assertIn(
            "BlackHole 5–6 is Max sampler output (Max dac~ 15/16); never route Live Ext. Out 15/16 back to it",
            DOC["ui_only_settings"],
        )

if __name__ == "__main__":
    unittest.main()
