import unittest

from euterpe.mac_say_contracts import (
    Articulation,
    ContractError,
    InstrumentTextScore,
    validate_instrument_content,
)
from euterpe.mac_say_presets import (
    PRESET_MAX_UTF8_BYTES,
    PRESET_VERSION,
    SupportStatus,
    compile_instrument_preset,
)


class InstrumentPresetTests(unittest.TestCase):
    def compile(self, payload):
        return compile_instrument_preset(validate_instrument_content(payload))

    def test_plain_recital_is_unchanged_and_deterministic(self):
        score = InstrumentTextScore(Articulation.PLAIN_RECITAL, "A short line.")
        first = compile_instrument_preset(score)
        self.assertEqual(first, compile_instrument_preset(score))
        self.assertEqual(first.text, "A short line.")
        self.assertEqual(first.version, PRESET_VERSION)
        self.assertEqual(first.support_status, SupportStatus.PLAIN_TEXT)
        self.assertTrue(first.dispatchable)

    def test_every_named_articulation_compiles_as_candidate(self):
        cases = (
            ({"articulation": "leap_fall", "text": "Rise and fall."}, "[[pbas 90]]"),
            ({"articulation": "sustained_vowel", "phoneme": "a"}, "[[inpt PHON]]AA"),
            ({"articulation": "consonant_noise", "phoneme": "sh"}, "[[inpt PHON]]SH"),
        )
        for payload, expected in cases:
            with self.subTest(payload=payload):
                result = self.compile(payload)
                self.assertTrue(result.text.startswith(expected))
                self.assertEqual(
                    result.support_status, SupportStatus.CANDIDATE_UNVERIFIED
                )
                self.assertFalse(result.dispatchable)
                self.assertEqual(result, self.compile(payload))

    def test_compiled_output_is_bounded_for_maximum_valid_text(self):
        result = self.compile(
            {"articulation": "leap_fall", "text": "😀" * 128}
        )
        self.assertLessEqual(len(result.text.encode("utf-8")), PRESET_MAX_UTF8_BYTES)

    def test_rejects_unvalidated_objects_and_subclasses(self):
        class ScoreSubclass(InstrumentTextScore):
            pass

        for score in (
            {"articulation": "plain_recital", "text": "line"},
            ScoreSubclass(Articulation.PLAIN_RECITAL, "line"),
        ):
            with self.subTest(score=score):
                with self.assertRaises(ContractError) as raised:
                    compile_instrument_preset(score)
                self.assertEqual(raised.exception.code, "invalid_score_type")

    def test_rejects_compiler_options_and_unsupported_score_grammar(self):
        with self.assertRaises(ContractError):
            self.compile(
                {
                    "articulation": "plain_recital",
                    "text": "line",
                    "pitch": 42,
                }
            )


if __name__ == "__main__":
    unittest.main()
