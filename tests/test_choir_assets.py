import json
import copy
import math
import tempfile
import unittest
import wave
from pathlib import Path

from euterpe.choir_assets import (
    MAX_ASSET_BYTES,
    PHONEMES,
    SAMPLE_RATE,
    SAMPLE_WIDTH_BYTES,
    inspect_choir_assets,
    resolve_choir_assets,
)


ASSET_DIRECTORY = Path(__file__).resolve().parents[1] / "assets" / "choir"
PROJECT_ROOT = ASSET_DIRECTORY.parents[1]
REFERENCE_MIDI_PITCH = 60
REFERENCE_F0_HZ = 440.0 * 2.0 ** ((REFERENCE_MIDI_PITCH - 69) / 12.0)
MAX_24 = (1 << 23) - 1
VOICE_LAYERS = [
    {"voice": "Synthetic One", "pbas": 60, "measured_f0_hz": round(REFERENCE_F0_HZ, 3)},
    {"voice": "Synthetic Two", "pbas": 60, "measured_f0_hz": round(REFERENCE_F0_HZ, 3)},
    {"voice": "Synthetic Three", "pbas": 60, "measured_f0_hz": round(REFERENCE_F0_HZ, 3)},
]


def _peak_dbfs(path):
    with wave.open(str(path), "rb") as audio:
        data = audio.readframes(audio.getnframes())
    peak = max(
        abs(
            (value := int.from_bytes(data[offset : offset + 3], "little"))
            - ((1 << 24) if value & (1 << 23) else 0)
        )
        for offset in range(0, len(data), 3)
    )
    return 20.0 * math.log10(peak / MAX_24)


def write_pcm_wav(
    path,
    *,
    seconds=4.0,
    rate=SAMPLE_RATE,
    width=SAMPLE_WIDTH_BYTES,
    f0=REFERENCE_F0_HZ,
    peak_dbfs=-6.0,
):
    frames = int(seconds * rate)
    peak = ((1 << (width * 8 - 1)) - 1) * 10.0 ** (peak_dbfs / 20.0)
    data = bytearray()
    for frame in range(frames):
        sample = round(peak * math.sin(2.0 * math.pi * f0 * frame / rate))
        data.extend(sample.to_bytes(width, "little", signed=True))
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(width)
        audio.setframerate(rate)
        audio.writeframes(data)


def write_inventory(directory):
    samples = []
    for vowel in PHONEMES:
        path = Path(directory) / f"{vowel}.wav"
        write_pcm_wav(path)
        samples.append(
            {
                "vowel": vowel,
                "file": path.name,
                "voices": copy.deepcopy(VOICE_LAYERS),
                "reference_midi_pitch": REFERENCE_MIDI_PITCH,
                "duration_seconds": 4.0,
                "peak_dbfs": round(_peak_dbfs(path), 3),
                "file_size_bytes": path.stat().st_size,
            }
        )
    manifest = {
        "schema": "euterpe.phoneme-choir/1",
        "renderer": "/usr/bin/say (text mode)",
        "converter": "/usr/bin/afconvert",
        "render_date": "2026-12-09",
        "macos_version": "0.0",
        "reference_midi_pitch": REFERENCE_MIDI_PITCH,
        "sample_rate_hz": SAMPLE_RATE,
        "bit_depth": SAMPLE_WIDTH_BYTES * 8,
        "channels": 1,
        "samples": samples,
    }
    (Path(directory) / "choir.json").write_text(
        json.dumps(manifest), encoding="utf-8"
    )
    return manifest


class ChoirAssetTests(unittest.TestCase):
    def make_scratch(self):
        (PROJECT_ROOT / "tmp").mkdir(exist_ok=True)
        temporary = tempfile.TemporaryDirectory(dir=PROJECT_ROOT / "tmp")
        self.addCleanup(temporary.cleanup)
        return Path(temporary.name)

    def test_local_inventory_has_exact_names_format_and_consistent_manifest(self):
        if any(
            (ASSET_DIRECTORY / name).exists()
            or (ASSET_DIRECTORY / name).is_symlink()
            for name in ("ah.wav", "ee.wav", "oo.wav", "choir.json")
        ):
            asset_directory = ASSET_DIRECTORY
        else:
            asset_directory = self.make_scratch()
            write_inventory(asset_directory)
        inventory = inspect_choir_assets(asset_directory)
        self.assertIsNotNone(inventory)
        resolved, manifest = inventory
        self.assertEqual(
            resolved,
            tuple(asset_directory / f"{name}.wav" for name in PHONEMES),
        )
        self.assertEqual(resolve_choir_assets(asset_directory), resolved)
        self.assertEqual(manifest["reference_midi_pitch"], REFERENCE_MIDI_PITCH)
        self.assertRegex(manifest["render_date"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertRegex(manifest["macos_version"], r"^\d+\.\d+(?:\.\d+)?$")
        self.assertEqual(
            tuple(item["vowel"] for item in manifest["samples"]), PHONEMES
        )
        for path, item in zip(resolved, manifest["samples"]):
            with wave.open(str(path), "rb") as audio:
                self.assertEqual(audio.getcomptype(), "NONE")
                self.assertEqual(audio.getnchannels(), 1)
                self.assertEqual(audio.getsampwidth(), 3)
                self.assertEqual(audio.getframerate(), 48_000)
                duration = audio.getnframes() / audio.getframerate()
                self.assertTrue(3.0 <= duration <= 8.0)
            self.assertEqual(item["file_size_bytes"], path.stat().st_size)
            self.assertLessEqual(path.stat().st_size, MAX_ASSET_BYTES)
            self.assertAlmostEqual(_peak_dbfs(path), -6.0, delta=0.1)
            self.assertIn(len(item["voices"]), (3, 4))
            for layer in item["voices"]:
                self.assertNotEqual(layer["voice"].casefold(), "karen")
                self.assertTrue(1 <= layer["pbas"] <= 127)
                self.assertLessEqual(
                    abs(
                        12.0
                        * math.log2(layer["measured_f0_hz"] / REFERENCE_F0_HZ)
                    ),
                    2.0,
                )

    def test_missing_asset_omits_the_entire_layer(self):
        scratch = self.make_scratch()
        for name in PHONEMES[:-1]:
            write_pcm_wav(scratch / f"{name}.wav")
        self.assertEqual(resolve_choir_assets(scratch), ())

    def test_missing_or_malformed_manifest_omits_the_entire_layer(self):
        scratch = self.make_scratch()
        write_inventory(scratch)
        (scratch / "choir.json").unlink()
        self.assertEqual(resolve_choir_assets(scratch), ())

        write_inventory(scratch)
        (scratch / "choir.json").write_text('{"schema": NaN}', encoding="utf-8")
        self.assertEqual(resolve_choir_assets(scratch), ())

    def test_malformed_asset_omits_the_entire_layer(self):
        scratch = self.make_scratch()
        write_inventory(scratch)
        (scratch / "ee.wav").write_bytes(b"not a wave file")
        self.assertEqual(resolve_choir_assets(scratch), ())

    def test_wrong_wav_format_omits_the_entire_layer(self):
        scratch = self.make_scratch()
        write_inventory(scratch)
        write_pcm_wav(scratch / "ee.wav", rate=22_050)
        self.assertEqual(resolve_choir_assets(scratch), ())

        write_inventory(scratch)
        write_pcm_wav(scratch / "ee.wav", width=2)
        self.assertEqual(resolve_choir_assets(scratch), ())

    def test_inconsistent_manifest_fields_omit_the_entire_layer(self):
        for mutate in (
            lambda manifest: manifest.update(reference_midi_pitch=61),
            lambda manifest: manifest["samples"][0].update(file_size_bytes=1),
            lambda manifest: manifest["samples"][0]["voices"][0].update(
                measured_f0_hz=440.0
            ),
            lambda manifest: manifest["samples"][1]["voices"].pop(),
            lambda manifest: manifest["samples"][2]["voices"][0].update(
                voice="Karen"
            ),
            lambda manifest: manifest["samples"][0]["voices"][1].update(
                voice="Synthetic One"
            ),
        ):
            with self.subTest(mutate=mutate):
                scratch = self.make_scratch()
                manifest = write_inventory(scratch)
                mutate(manifest)
                (scratch / "choir.json").write_text(
                    json.dumps(manifest), encoding="utf-8"
                )
                self.assertEqual(resolve_choir_assets(scratch), ())

    def test_oversized_or_truncated_pcm_payload_omits_the_entire_layer(self):
        scratch = self.make_scratch()
        write_inventory(scratch)
        oversized = scratch / "ah.wav"
        oversized.write_bytes(oversized.read_bytes() + b"\0" * MAX_ASSET_BYTES)
        self.assertEqual(resolve_choir_assets(scratch), ())

        write_inventory(scratch)
        truncated = scratch / "ee.wav"
        truncated.write_bytes(truncated.read_bytes()[:-2])
        self.assertEqual(resolve_choir_assets(scratch), ())

    def test_symlinked_asset_is_rejected(self):
        scratch = self.make_scratch()
        write_inventory(scratch)
        original = scratch / "ah.wav"
        target = scratch / "ah-target.wav"
        original.rename(target)
        original.symlink_to(target.name)
        self.assertEqual(resolve_choir_assets(scratch), ())

    def test_unlisted_wav_is_rejected(self):
        scratch = self.make_scratch()
        write_inventory(scratch)
        write_pcm_wav(scratch / "extra.wav")
        self.assertEqual(resolve_choir_assets(scratch), ())


if __name__ == "__main__":
    unittest.main()
