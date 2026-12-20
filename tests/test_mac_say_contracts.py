import unittest
from dataclasses import FrozenInstanceError

from euterpe.mac_say_contracts import (
    HOST_TEXT_MAX_CODEPOINTS,
    HOST_TEXT_MAX_UTF8_BYTES,
    Articulation,
    ContractError,
    HostDraft,
    InstrumentPhonemeScore,
    InstrumentTextScore,
    InstalledVoice,
    OperatorConfig,
    RouteKind,
    SpeechRoute,
    VoiceClassification,
    is_valid_text,
    validate_host_content,
    validate_instrument_content,
)

_DEFAULT = object()


def sample_config(
    *,
    host_voice_id="Fixture Host Voice",
    instrument_voice_id="Fixture Instrument Voice",
    host_classification=VoiceClassification.PREMIUM,
    host_route=_DEFAULT,
    instrument_route=_DEFAULT,
):
    # Synthetic inventory only; production values must come from the operator.
    voices = (
        InstalledVoice("Fixture Host Voice", host_classification),
        InstalledVoice("Fixture Instrument Voice", VoiceClassification.UNVERIFIED),
    )
    devices = ("Fixture Output Device",)
    if host_route is _DEFAULT:
        host_route = SpeechRoute(
            RouteKind.RENDER, render_directory="tmp/mac-say/host"
        )
    if instrument_route is _DEFAULT:
        instrument_route = SpeechRoute(
            RouteKind.DIRECT, intended_device="Fixture Output Device"
        )
    return OperatorConfig(
        installed_voices=voices,
        installed_output_devices=devices,
        host_voice_id=host_voice_id,
        instrument_voice_id=instrument_voice_id,
        host_route=host_route,
        instrument_route=instrument_route,
    )


class HostContentTests(unittest.TestCase):
    def assert_rejected(self, payload, expected_code=None):
        with self.assertRaises(ContractError) as raised:
            validate_host_content(payload)
        if expected_code is not None:
            self.assertEqual(raised.exception.code, expected_code)

    def test_accepts_exact_single_line_plain_text(self):
        draft = validate_host_content({"text": "A brief announcement."})
        self.assertEqual(draft, HostDraft("A brief announcement."))
        self.assertTrue(is_valid_text(draft.text))

    def test_rejects_model_supplied_renderer_options_or_unknown_fields(self):
        for field, value in (
            ("voice", "different voice"),
            ("device", "Built-in Output"),
            ("output_path", "tmp/mac-say/elsewhere.aiff"),
            ("renderer_options", ["--rate", "500"]),
            ("args", ["-o", "elsewhere.aiff"]),
            ("approval", True),
        ):
            with self.subTest(field=field):
                self.assert_rejected(
                    {"text": "Speak only this.", field: value}, "invalid_fields"
                )

    def test_rejects_markup_and_unsupported_tags(self):
        for value in (
            "<speak>Hello</speak>",
            "[[rate 300]]hello",
            "[phoneme value='s']",
        ):
            with self.subTest(value=value):
                self.assert_rejected(
                    {"text": value}, "markup_not_allowed"
                )

    def test_rejects_empty_control_and_multiline_text(self):
        for value in ("", " \t ", "line one\nline two", "bell\x07"):
            with self.subTest(value=value):
                self.assert_rejected({"text": value}, "invalid_text")

    def test_rejects_invalid_unicode_without_leaking_encode_error(self):
        invalid_unicode = "bad\ud800text"
        self.assert_rejected({"text": invalid_unicode}, "invalid_unicode")
        self.assertFalse(is_valid_text(invalid_unicode))

    def test_enforces_both_codepoint_and_utf8_byte_limits(self):
        self.assertEqual(
            len("x" * HOST_TEXT_MAX_CODEPOINTS), HOST_TEXT_MAX_CODEPOINTS
        )
        self.assertTrue(is_valid_text("x" * HOST_TEXT_MAX_CODEPOINTS))
        self.assert_rejected(
            {"text": "x" * (HOST_TEXT_MAX_CODEPOINTS + 1)}, "text_too_long"
        )
        self.assertEqual(len("😀" * 128), 128)
        self.assertEqual(len(("😀" * 128).encode("utf-8")), HOST_TEXT_MAX_UTF8_BYTES)
        self.assertTrue(is_valid_text("😀" * 128))
        self.assert_rejected({"text": "😀" * 129}, "text_too_long")


class InstrumentContentTests(unittest.TestCase):
    def test_text_grammar_accepts_only_recital_and_leap_fall(self):
        recital = validate_instrument_content(
            {"articulation": "plain_recital", "text": "A short line."}
        )
        leap_fall = validate_instrument_content(
            {"articulation": "leap_fall", "text": "Another short line."}
        )
        self.assertEqual(
            recital,
            InstrumentTextScore(Articulation.PLAIN_RECITAL, "A short line."),
        )
        self.assertEqual(
            leap_fall,
            InstrumentTextScore(Articulation.LEAP_FALL, "Another short line."),
        )

    def test_phoneme_grammar_accepts_one_closed_token_for_each_articulation(self):
        vowel = validate_instrument_content(
            {"articulation": "sustained_vowel", "phoneme": "a"}
        )
        noise = validate_instrument_content(
            {"articulation": "consonant_noise", "phoneme": "sh"}
        )
        self.assertEqual(
            vowel, InstrumentPhonemeScore(Articulation.SUSTAINED_VOWEL, "a")
        )
        self.assertEqual(
            noise, InstrumentPhonemeScore(Articulation.CONSONANT_NOISE, "sh")
        )

    def test_rejects_unknown_articulations_unsupported_phonemes_and_tags(self):
        for payload, expected_code in (
            (
                {"articulation": "singing_glide", "text": "ah"},
                "unsupported_articulation",
            ),
            (
                {"articulation": "sustained_vowel", "phoneme": "z"},
                "unsupported_phoneme",
            ),
            (
                {"articulation": "consonant_noise", "phoneme": "[s]"},
                "unsupported_phoneme",
            ),
            (
                {"articulation": "plain_recital", "text": "line", "tag": "rate"},
                "invalid_fields",
            ),
            (
                {
                    "articulation": "plain_recital",
                    "text": "line",
                    "phoneme": "a",
                },
                "invalid_fields",
            ),
        ):
            with self.subTest(payload=payload):
                with self.assertRaises(ContractError) as raised:
                    validate_instrument_content(payload)
                self.assertEqual(raised.exception.code, expected_code)

    def test_validated_score_types_cannot_be_constructed_with_raw_articulation(self):
        with self.assertRaises(ContractError) as raised:
            InstrumentTextScore("plain_recital", "line")
        self.assertEqual(raised.exception.code, "invalid_score_grammar")

    def test_rejects_renderer_options_on_every_instrument_grammar_branch(self):
        payloads = (
            {"articulation": "plain_recital", "text": "line", "voice": "other"},
            {
                "articulation": "sustained_vowel",
                "phoneme": "a",
                "device": "Built-in Output",
            },
        )
        for payload in payloads:
            with self.subTest(payload=payload):
                with self.assertRaises(ContractError) as raised:
                    validate_instrument_content(payload)
                self.assertEqual(raised.exception.code, "invalid_fields")

    def test_instrument_text_is_bounded_and_rejects_markup_controls_and_bad_unicode(self):
        for text, expected_code in (
            ("x" * 281, "text_too_long"),
            ("<em>gesture</em>", "markup_not_allowed"),
            ("one\ntwo", "invalid_text"),
            ("\ud800", "invalid_unicode"),
        ):
            with self.subTest(text=repr(text)):
                with self.assertRaises(ContractError) as raised:
                    validate_instrument_content(
                        {"articulation": "leap_fall", "text": text}
                    )
                self.assertEqual(raised.exception.code, expected_code)


class OperatorConfigTests(unittest.TestCase):
    def test_operator_config_is_frozen_and_uses_explicit_voice_inventory(self):
        config = sample_config()
        self.assertEqual(config.host_voice_id, "Fixture Host Voice")
        self.assertEqual(config.instrument_voice_id, "Fixture Instrument Voice")
        self.assertEqual(config.host_route.kind, RouteKind.RENDER)
        self.assertEqual(
            config.instrument_route.intended_device, "Fixture Output Device"
        )
        with self.assertRaises(FrozenInstanceError):
            config.host_voice_id = "Fixture Instrument Voice"

    def test_unknown_selected_voice_is_rejected_without_fallback(self):
        for field in ("host_voice_id", "instrument_voice_id"):
            with self.subTest(field=field):
                kwargs = {field: "Not Installed"}
                with self.assertRaises(ContractError) as raised:
                    sample_config(**kwargs)
                self.assertEqual(raised.exception.code, "unknown_voice")

    def test_host_can_be_deliberately_disabled_while_instrument_remains_configured(self):
        config = sample_config(
            host_voice_id=None,
            host_route=None,
            host_classification=VoiceClassification.UNVERIFIED,
        )
        self.assertIsNone(config.host_voice_id)
        self.assertIsNone(config.host_route)
        self.assertEqual(config.instrument_voice_id, "Fixture Instrument Voice")

    def test_partial_or_invalid_host_configuration_is_rejected(self):
        for kwargs, expected_code in (
            ({"host_voice_id": None}, "partial_host_configuration"),
            ({"host_route": None}, "partial_host_configuration"),
            (
                {"host_classification": VoiceClassification.UNVERIFIED},
                "host_voice_unverified",
            ),
            ({"host_voice_id": "Not Installed"}, "unknown_voice"),
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ContractError) as raised:
                    sample_config(**kwargs)
                self.assertEqual(raised.exception.code, expected_code)

    def test_host_voice_requires_operator_owned_premium_or_enhanced_classification(self):
        with self.assertRaises(ContractError) as raised:
            sample_config(host_classification=VoiceClassification.UNVERIFIED)
        self.assertEqual(raised.exception.code, "host_voice_unverified")

    def test_direct_route_requires_a_configured_installed_device(self):
        with self.assertRaises(ContractError) as raised:
            SpeechRoute(RouteKind.DIRECT)
        self.assertEqual(raised.exception.code, "invalid_direct_route")

        route = SpeechRoute(RouteKind.DIRECT, intended_device="Unknown Device")
        with self.assertRaises(ContractError) as raised:
            sample_config(host_route=route)
        self.assertEqual(raised.exception.code, "unknown_output_device")

    def test_route_modes_cannot_smuggle_devices_or_escape_render_directory(self):
        with self.assertRaises(ContractError) as raised:
            SpeechRoute(
                RouteKind.RENDER,
                intended_device="Fixture Output Device",
                render_directory="tmp/mac-say",
            )
        self.assertEqual(raised.exception.code, "invalid_render_route")

        for directory in (
            "/outside/mac-say",
            "tmp/mac-say/../outside",
            "tmp/other",
        ):
            with self.subTest(directory=directory):
                with self.assertRaises(ContractError) as raised:
                    SpeechRoute(RouteKind.RENDER, render_directory=directory)
                self.assertEqual(
                    raised.exception.code, "invalid_render_directory"
                )

    def test_render_directory_rejects_control_characters_and_invalid_unicode(self):
        for directory in (
            "tmp/mac-say/\x00render",
            "tmp/mac-say/line\nbreak",
            "tmp/mac-say/\u202e",
            "tmp/mac-say/\ud800",
        ):
            with self.subTest(directory=repr(directory)):
                with self.assertRaises(ContractError) as raised:
                    SpeechRoute(RouteKind.RENDER, render_directory=directory)
                self.assertEqual(
                    raised.exception.code, "invalid_render_directory"
                )

    def test_question_mark_is_not_a_voice_or_device_target_identifier(self):
        with self.assertRaises(ContractError) as raised:
            InstalledVoice("?", VoiceClassification.PREMIUM)
        self.assertEqual(raised.exception.code, "invalid_voice_id")

        with self.assertRaises(ContractError) as raised:
            OperatorConfig(
                installed_voices=(
                    InstalledVoice(
                        "Fixture Host Voice", VoiceClassification.PREMIUM
                    ),
                    InstalledVoice(
                        "Fixture Instrument Voice",
                        VoiceClassification.UNVERIFIED,
                    ),
                ),
                installed_output_devices=("?",),
                host_voice_id="Fixture Host Voice",
                instrument_voice_id="Fixture Instrument Voice",
                host_route=SpeechRoute(
                    RouteKind.RENDER, render_directory="tmp/mac-say/host"
                ),
                instrument_route=SpeechRoute(
                    RouteKind.RENDER, render_directory="tmp/mac-say/instrument"
                ),
            )
        self.assertEqual(raised.exception.code, "invalid_output_device")

        with self.assertRaises(ContractError) as raised:
            SpeechRoute(RouteKind.DIRECT, intended_device="?")
        self.assertEqual(raised.exception.code, "invalid_output_device")

    def test_rejects_mutable_or_duplicate_operator_inventory(self):
        base = sample_config()
        with self.assertRaises(ContractError) as raised:
            OperatorConfig(
                installed_voices=list(base.installed_voices),
                installed_output_devices=base.installed_output_devices,
                host_voice_id=base.host_voice_id,
                instrument_voice_id=base.instrument_voice_id,
                host_route=base.host_route,
                instrument_route=base.instrument_route,
            )
        self.assertEqual(raised.exception.code, "invalid_voice_inventory")

        with self.assertRaises(ContractError) as raised:
            OperatorConfig(
                installed_voices=(
                    InstalledVoice("Duplicate", VoiceClassification.PREMIUM),
                    InstalledVoice("Duplicate", VoiceClassification.ENHANCED),
                ),
                installed_output_devices=base.installed_output_devices,
                host_voice_id="Duplicate",
                instrument_voice_id="Duplicate",
                host_route=base.host_route,
                instrument_route=base.instrument_route,
            )
        self.assertEqual(raised.exception.code, "duplicate_voice")


if __name__ == "__main__":
    unittest.main()
