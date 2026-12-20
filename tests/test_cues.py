import unittest

from euterpe.cues import normalize_cue
from euterpe.regions import CUE_POLICIES


class CueNormalizationTests(unittest.TestCase):
    def test_every_policy_key_is_accepted_from_both_symbolic_sources(self):
        for key in CUE_POLICIES:
            for source in ("pad", "live"):
                with self.subTest(key=key, source=source):
                    self.assertEqual(normalize_cue(f"CUE: {key}", source=source), key)

    def test_casing_and_surrounding_ascii_spaces_are_normalized(self):
        self.assertEqual(normalize_cue("  cUe: NeXt ", source="pad"), "next")

    def test_unknown_sources_and_transcribed_speech_are_rejected(self):
        for source in ("speech", "stt", "keyboard", "", None, [], {}):
            with self.subTest(source=source):
                self.assertIsNone(normalize_cue("CUE: next", source=source))
        self.assertIsNone(normalize_cue("next", source="live"))

    def test_malformed_free_text_and_multiline_payloads_are_rejected(self):
        for payload in (
            "CUE: unknown",
            "CUE: next please",
            "please CUE: next",
            "CUE: next\n",
            "CUE:\tnext",
            "CUE:  next",
        ):
            with self.subTest(payload=payload):
                self.assertIsNone(normalize_cue(payload, source="pad"))

    def test_unicode_oversize_and_non_string_payloads_are_rejected(self):
        for payload in ("CUE: néxt", "CUE: next\u00a0", "CUE: next" + " " * 57, None, 12):
            with self.subTest(payload=payload):
                self.assertIsNone(normalize_cue(payload, source="live"))


if __name__ == "__main__":
    unittest.main()
