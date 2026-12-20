import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import unittest
import uuid
from unittest.mock import Mock

from euterpe.blake_corpus import load_corpus, passage
from euterpe.blake_voice import (
    BlakeVoiceError,
    APPLE_PHONEMES,
    ErasureCycle,
    INSTRUMENT_VOICE_PALETTE,
    allowed_levels,
    choose_level,
    drone_pbas,
    index_band,
    instrument_voice_palette,
    ordered_subset,
    realise_entry,
    split_cmds,
    validate_text_entry,
)
from euterpe.chance_ledger import Lot, cast_lot
from euterpe.voice_engine import (
    ENGINE_STATE_SCHEMA,
    MAX_RENDER_AHEAD,
    MAX_RETAINED_RENDER_FILES,
    TEXT_QUEUE_SCHEMA,
    BLACKHOLE_DEVICE,
    MAX_CUTUP_BYTES,
    MAX_CUTUP_DURATION_SECONDS,
    MAX_CUTUP_FILES,
    SoxStreamPlayer,
    VoiceEngine,
    VoiceEngineError,
    audio_duration_seconds,
    main as voice_engine_main,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
TMP_ROOT = Path("tmp")


class FakeClock:
    def __init__(self, value=0.0):
        self.value = value

    def __call__(self):
        return self.value


class MockRenderer:
    def __init__(self, audio=b"mock-aiff-render"):
        self.calls = []
        self.audio = audio

    def render(self, text, voice, destination):
        self.calls.append((text, voice, destination))
        target = REPO_ROOT / destination
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(self.audio)
        return destination


def aiff_bytes(*, frames=8000, sample_rate=8000, channels=1, sample_bits=16):
    samples = frames * channels * (sample_bits // 8)
    significand, exponent = math.frexp(sample_rate)
    exponent_field = exponent - 1 + 16383
    mantissa = int(significand * 2 * (1 << 63))
    extended_rate = exponent_field.to_bytes(2, "big") + mantissa.to_bytes(8, "big")
    comm = (
        channels.to_bytes(2, "big")
        + frames.to_bytes(4, "big")
        + sample_bits.to_bytes(2, "big")
        + extended_rate
    )
    sound = b"\0" * 8 + (b"\0" * samples)
    chunks = (
        b"COMM"
        + len(comm).to_bytes(4, "big")
        + comm
        + b"SSND"
        + len(sound).to_bytes(4, "big")
        + sound
    )
    return b"FORM" + (4 + len(chunks)).to_bytes(4, "big") + b"AIFF" + chunks


class BlakeVoiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        TMP_ROOT.mkdir(parents=True, exist_ok=True)

    def setUp(self):
        self.root = TMP_ROOT / f"blake-voice-test-{uuid.uuid4().hex}"
        self.root.mkdir(parents=True)
        self.queue_path = self.root / "text-queue.json"
        self.state_path = self.root / "state.json"
        self.summary_path = self.root / "summary.json"
        self.ledger_path = self.root / "ledger.jsonl"
        self.engine_state_path = self.root / "engine-state.json"
        self.render_directory = self.root / "renders"
        self.cutup_directory = self.root / "cutups"
        self.voice_state_path = self.root / "voice-state.json"

    def tearDown(self):
        shutil.rmtree(REPO_ROOT / self.root, ignore_errors=True)

    def write_runtime(self, *, index=0.1, held_notes=None, entries=None, summary=None):
        self.state_path.write_text(
            json.dumps(
                {
                    "schema": "euterpe.dissolution-state/1",
                    "index": index,
                    "region": "auguries",
                    "held_notes": {"1": [] if held_notes is None else held_notes},
                }
            ),
            encoding="utf-8",
        )
        self.queue_path.write_text(
            json.dumps(
                {
                    "schema": TEXT_QUEUE_SCHEMA,
                    "entries": [] if entries is None else entries,
                }
            ),
            encoding="utf-8",
        )
        if summary is not None:
            self.summary_path.write_text(json.dumps(summary), encoding="utf-8")

    def build_engine(
        self,
        *,
        renderer=None,
        clock=None,
        index=0.1,
        held_notes=None,
        entries=None,
        summary=None,
    ):
        self.write_runtime(
            index=index,
            held_notes=held_notes,
            entries=entries,
            summary=summary,
        )
        return VoiceEngine(
            renderer=MockRenderer() if renderer is None else renderer,
            queue_path=self.queue_path,
            state_path=self.state_path,
            summary_path=self.summary_path,
            ledger_path=self.ledger_path,
            engine_state_path=self.engine_state_path,
            render_directory=self.render_directory,
            cutup_directory=self.cutup_directory,
            voice_state_path=self.voice_state_path,
            config_path=self.root / "missing-config.json",
            available_voices=["Karen", "Fred", "Zarvox"],
            preferred_voice="Fred",
            clock=FakeClock(0.0) if clock is None else clock,
            unix_clock=lambda: 1000.0,
            seed="voice-test-seed",
        )

    def test_ladder_bands_auto_mapping_and_two_level_floor(self):
        self.assertEqual(index_band(0.0), "whole_line")
        self.assertEqual(index_band(0.125), "erasure")
        self.assertEqual(index_band(0.5), "syllable")
        self.assertEqual(index_band(0.875), "breath")
        self.assertEqual(allowed_levels(0.1), ("whole_line", "erasure"))
        self.assertEqual(choose_level("erasure", 0.1, 0.0), "erasure")
        self.assertEqual(
            allowed_levels(0.9),
            ("phoneme", "vowel_drone", "breath"),
        )
        self.assertEqual(choose_level("auto", 0.9, 0.0), "phoneme")
        self.assertEqual(choose_level("auto", 0.9, 0.5), "vowel_drone")
        self.assertEqual(choose_level("auto", 0.9, 0.99), "breath")

        corpus = load_corpus()
        entry = {
            "id": "band-test",
            "level": "scatter",
            "passage": "the-tyger",
            "line": 0,
            "mode": "considered",
        }
        with self.assertRaises(BlakeVoiceError) as raised:
            validate_text_entry(entry, corpus, index=0.9)
        self.assertEqual(raised.exception.code, "text_level_outside_band")
        entry["level"] = "phoneme"
        self.assertEqual(validate_text_entry(entry, corpus, index=0.9)["level"], "phoneme")

    def test_natural_voice_forces_whole_line_outside_instrument_band(self):
        corpus = load_corpus()
        natural_entry = {
            "id": "natural-whole-line",
            "level": "whole_line",
            "passage": "the-tyger",
            "line": 0,
            "mode": "considered",
            "voice": "Fiona",
        }
        self.assertEqual(
            validate_text_entry(natural_entry, corpus, index=0.9)["level"],
            "whole_line",
        )
        realised = realise_entry(
            natural_entry,
            corpus=corpus,
            index=0.9,
            lot=Lot(0.5, False, "fixture", 1),
            state={},
            erasure_cycle=ErasureCycle(),
        )
        self.assertEqual(realised.level, "whole_line")
        self.assertTrue(
            realised.text.endswith(passage(corpus, "the-tyger")["lines"][0])
        )

        robotic_entry = {**natural_entry, "id": "robotic-whole-line", "voice": "Fred"}
        with self.assertRaises(BlakeVoiceError) as raised:
            validate_text_entry(robotic_entry, corpus, index=0.9)
        self.assertEqual(raised.exception.code, "text_level_outside_band")

    def test_erasure_is_a_strict_ordered_subset_for_a_full_cycle(self):
        source = passage(load_corpus(), "auguries-of-innocence")["lines"][0]
        self.assertEqual(source, "To see a World in a Grain of Sand")
        words = tuple(re.findall(r"[^\W_]+(?:['’ʼ-][^\W_]+)*", source, re.UNICODE))
        cycle = ErasureCycle()
        previous = words
        completed = False
        for tick in range(1, len(words) + 3):
            current = cycle.next_pass(
                "auguries-of-innocence",
                "0",
                words,
                cast_lot("erasure-test", tick, {"density": 0.5}),
            )
            self.assertTrue(ordered_subset(previous, current))
            previous = current
            if not current:
                completed = True
                break
        self.assertTrue(completed, "erasure must reach one word or none and finish its cycle")
        restarted = cycle.next_pass(
            "auguries-of-innocence",
            "0",
            words,
            cast_lot("erasure-test", 100, {"density": 0.5}),
        )
        self.assertTrue(ordered_subset(words, restarted))

    def test_say_markup_splits_semicolon_commands_into_single_command_brackets(self):
        score = split_cmds(
            "[[volm 0.35; rate 165]] [[pbas 60]] [[inpt PHON]] HH [[inpt TEXT]]"
        )
        brackets = re.findall(r"\[\[([^\]]+)\]\]", score)
        self.assertEqual(
            brackets,
            ["volm 0.35", "rate 165", "pbas 60", "inpt PHON", "inpt TEXT"],
        )
        self.assertTrue(all(";" not in command for command in brackets))

    def test_default_ladder_is_text_mode_and_spelled_texture_keeps_apple_phonemes(self):
        corpus = load_corpus()
        levels = (("syllable", 0.56), ("phoneme", 0.69),
                  ("vowel_drone", 0.81), ("breath", 0.94))
        for item in corpus["passages"]:
            words = tuple(
                word for line in item["lines"]
                for word in re.findall(r"[^\W_]+(?:['’ʼ-][^\W_]+)*", line, re.UNICODE)
            )
            for word_index, word in enumerate(words):
                for level, index in levels:
                    result = realise_entry(
                        {"id": "apple-test", "level": level, "passage": item["id"],
                         "tokens": [word], "mode": "considered"},
                        corpus=corpus, index=index,
                        lot=cast_lot("apple-test", word_index + 1, {"density": 0.5}),
                        state={}, erasure_cycle=ErasureCycle(),
                        spelled_probability=0.0,
                    )
                    commands = re.findall(r"\[\[([^\]]+)\]\]", result.text)
                    self.assertTrue(all(";" not in command for command in commands))
                    self.assertNotIn("inpt", result.text)
                    self.assertEqual(result.texture, "text")
                    self.assertTrue(result.token_sources)
                    self.assertTrue(all(source == word for _token, source in result.token_sources))
                    if level == "syllable":
                        self.assertEqual(
                            result.text.count("[[slnc 80]]"),
                            max(0, len(result.token_sources) - 1),
                        )

                    spelled = realise_entry(
                        {"id": "apple-spelled", "level": level, "passage": item["id"],
                         "tokens": [word], "mode": "considered", "texture": "spelled"},
                        corpus=corpus, index=index,
                        lot=cast_lot("apple-spelled", word_index + 1, {"density": 0.5}),
                        state={}, erasure_cycle=ErasureCycle(),
                    )
                    if level != "syllable":
                        self.assertIn("[[inpt PHON]]", spelled.text)
                        self.assertIn("[[inpt TEXT]]", spelled.text)
                        body = re.search(
                            r"\[\[inpt PHON\]\]\s*(.*?)\s*\[\[inpt TEXT\]\]",
                            spelled.text,
                        ).group(1)
                        for token in body.split():
                            symbol = token[1:] if token[:1] in {"1", "2"} else token
                            self.assertIn(symbol, APPLE_PHONEMES)
                        self.assertTrue(
                            all(source == word for _token, source in spelled.token_sources)
                        )

        for word, expected in (("the", ("T", "EH")),
                               ("ship", ("S", "IH", "p")),
                               ("thing", ("T", "IH", "N")),
                               ("church", ("C", "UX", "r", "C"))):
            from euterpe.blake_voice import _phonemes
            self.assertEqual(_phonemes((word,)), expected)

    def test_vowel_drone_default_is_one_sustained_text_vowel(self):
        corpus = load_corpus()
        for source_word, spelling in (("a", "aaaah"), ("burning", "uuuuuuuh")):
            result = realise_entry(
                {
                    "id": f"vowel-drone-{source_word}",
                    "level": "vowel_drone",
                    "passage": "the-tyger",
                    "tokens": [source_word],
                    "mode": "considered",
                },
                corpus=corpus,
                index=0.81,
                lot=Lot(0.5, False, None, 1),
                state={"drone_pitch": 67},
                erasure_cycle=ErasureCycle(),
                spelled_probability=0.0,
            )
            self.assertEqual(
                result.text,
                f"[[volm 0.23]] [[rate 60]] [[pbas 67]] {spelling}",
            )
            self.assertEqual(result.token_sources, ((spelling, source_word),))
            self.assertNotIn("inpt", result.text)

    def test_spelled_texture_choice_is_deterministic_by_lot_and_explicit_override(self):
        corpus = load_corpus()
        for level in ("phoneme", "breath"):
            entry = {
                "id": f"texture-{level}",
                "level": level,
                "passage": "the-tyger",
                "tokens": ["Tyger"],
                "mode": "considered",
            }
            spelled_lot = Lot(0.149, False, "fixture", 7)
            first = realise_entry(
                entry, corpus=corpus, index=0.94, lot=spelled_lot, state={},
                erasure_cycle=ErasureCycle(),
            )
            repeated = realise_entry(
                entry, corpus=corpus, index=0.94, lot=spelled_lot, state={},
                erasure_cycle=ErasureCycle(),
            )
            self.assertEqual(first.texture, "spelled")
            self.assertEqual(first.text, repeated.text)

            text = realise_entry(
                entry, corpus=corpus, index=0.94,
                lot=Lot(0.15, False, "fixture", 8), state={},
                erasure_cycle=ErasureCycle(),
            )
            self.assertEqual(text.texture, "text")
            self.assertNotIn("inpt", text.text)

            forced = realise_entry(
                {**entry, "texture": "spelled"},
                corpus=corpus, index=0.94,
                lot=Lot(0.99, False, "fixture", 9), state={},
                erasure_cycle=ErasureCycle(),
            )
            self.assertEqual(forced.texture, "spelled")
            self.assertIn("[[inpt PHON]]", forced.text)

        drone = realise_entry(
            {
                "id": "vowel-no-auto-spell",
                "level": "vowel_drone",
                "passage": "the-tyger",
                "tokens": ["Tyger"],
                "mode": "considered",
            },
            corpus=corpus, index=0.81, lot=Lot(0.0, False, "fixture", 10),
            state={}, erasure_cycle=ErasureCycle(),
        )
        self.assertEqual(drone.texture, "text")
        with self.assertRaises(BlakeVoiceError) as raised:
            validate_text_entry(
                {
                    "id": "bad-texture",
                    "level": "phoneme",
                    "passage": "the-tyger",
                    "tokens": ["Tyger"],
                    "mode": "considered",
                    "texture": "phonetic",
                },
                corpus,
            )
        self.assertEqual(raised.exception.code, "invalid_text_texture")

    def test_invented_token_is_rejected(self):
        entry = {
            "id": "invented-test",
            "level": "whole_line",
            "passage": "the-tyger",
            "line": 0,
            "tokens": ["unattested"],
            "mode": "considered",
        }
        with self.assertRaises(BlakeVoiceError) as raised:
            validate_text_entry(entry, load_corpus(), index=0.1)
        self.assertEqual(raised.exception.code, "text_not_in_corpus")

    def test_installed_instrument_palette_never_includes_karen(self):
        palette = instrument_voice_palette(
            ["Karen", "Fred", "Zarvox", "Samantha", "Bells"]
        )
        self.assertEqual(palette, ("Fred", "Zarvox", "Bells"))
        self.assertNotIn("Karen", palette)
        self.assertNotIn("Karen", INSTRUMENT_VOICE_PALETTE)

    def test_pbas_uses_sustained_drone_register(self):
        self.assertEqual(drone_pbas({"held_notes": {"1": [48, 64, 55]}}), 55)
        self.assertEqual(drone_pbas({"drone_pitch": 71, "held_notes": {"1": [48]}}), 71)
        self.assertEqual(drone_pbas({"held_notes": {"1": []}}), 60)

    def test_render_ahead_is_bounded_at_two_with_mocked_renderer(self):
        entries = [
            {
                "id": f"queued-{index}",
                "level": "whole_line",
                "passage": "the-tyger",
                "line": 0,
                "mode": "considered",
            }
            for index in range(4)
        ]
        renderer = MockRenderer()
        engine = self.build_engine(renderer=renderer, entries=entries)

        first = engine.fill_ahead()
        self.assertEqual(len(first), MAX_RENDER_AHEAD)
        self.assertEqual(engine.rendered_ahead, MAX_RENDER_AHEAD)
        self.assertEqual(len(renderer.calls), MAX_RENDER_AHEAD)
        self.assertEqual(len(list((REPO_ROOT / self.render_directory).glob("*.aiff"))), 2)
        self.assertEqual(engine.fill_ahead(), [])
        self.assertEqual(len(renderer.calls), 2)

        claimed = engine.next_render_for_playback()
        self.assertIsNotNone(claimed)
        self.assertTrue((REPO_ROOT / claimed.path).is_file())
        self.assertIsNone(engine.next_render_for_playback())
        added = engine.fill_ahead()
        self.assertEqual(len(added), 1)
        self.assertEqual(engine.rendered_ahead, MAX_RENDER_AHEAD)
        render_files = list((REPO_ROOT / self.render_directory).glob("*.aiff"))
        self.assertLessEqual(len(render_files), MAX_RETAINED_RENDER_FILES)
        self.assertEqual(len({item.id for item in first + added}), 3)
        self.assertTrue(engine.finish_playback(claimed.id))
        self.assertFalse(engine.finish_playback(claimed.id))

    def test_fallback_starts_after_ninety_seconds_and_logs_features(self):
        clock = FakeClock(10.0)
        summary = {
            "schema": "euterpe.feature-summary/4",
            "fresh": True,
            "observed_at_unix": 999.0,
            "accepted": {
                "brightness": {"value": 1200.0, "confidence": 0.8},
                "pitch_class": {"value": 7, "confidence": 0.9},
            },
            "output": {"fresh": True, "loudness_db": -22.0},
        }
        engine = self.build_engine(
            clock=clock,
            index=0.9,
            summary=summary,
            entries=[],
        )
        self.assertEqual(engine.fill_ahead(max_new_renders=1), [])
        clock.value = 99.9
        self.assertEqual(engine.fill_ahead(max_new_renders=1), [])
        clock.value = 100.0
        rendered = engine.fill_ahead(max_new_renders=1)
        self.assertEqual(len(rendered), 1)
        utterance = rendered[0]
        self.assertTrue(utterance.id.startswith("fallback:"))
        self.assertIn(utterance.level, allowed_levels(0.9))
        self.assertEqual(utterance.mode, "cast")

        records = [
            json.loads(line)
            for line in self.ledger_path.read_text(encoding="utf-8").splitlines()
        ]
        action = next(record for record in records if record.get("action") == "blake_voice_render")
        self.assertEqual(action["passage"], utterance.passage)
        self.assertEqual(action["level"], utterance.level)
        self.assertEqual(action["mode"], "cast")
        self.assertEqual(action["feature_snapshot"]["accepted"]["brightness"]["value"], 1200.0)
        self.assertEqual(action["feature_snapshot"]["output"]["loudness_db"], -22.0)

    def test_consumed_ids_and_ready_render_state_are_persisted(self):
        engine = self.build_engine(
            entries=[
                {
                    "id": "persistent-id",
                    "level": "whole_line",
                    "passage": "the-tyger",
                    "line": 0,
                    "mode": "considered",
                }
            ]
        )
        engine.fill_ahead(max_new_renders=1)
        document = json.loads(self.engine_state_path.read_text(encoding="utf-8"))
        self.assertEqual(document["schema"], ENGINE_STATE_SCHEMA)
        self.assertIn("persistent-id", document["seen_ids"])
        self.assertEqual(len(document["ready"]), 1)
        self.queue_path.write_text(
            json.dumps(
                {
                    "schema": TEXT_QUEUE_SCHEMA,
                    "entries": [
                        {
                            "id": "persistent-id",
                            "level": "whole_line",
                            "passage": "the-tyger",
                            "line": 0,
                            "mode": "considered",
                        },
                        {
                            "id": "next-persistent-id",
                            "level": "whole_line",
                            "passage": "the-tyger",
                            "line": 1,
                            "mode": "considered",
                        },
                    ],
                }
            ),
            encoding="utf-8",
        )
        resumed_renderer = MockRenderer()
        resumed = VoiceEngine(
            renderer=resumed_renderer,
            queue_path=self.queue_path,
            state_path=self.state_path,
            summary_path=self.summary_path,
            ledger_path=self.ledger_path,
            engine_state_path=self.engine_state_path,
            render_directory=self.render_directory,
            cutup_directory=self.cutup_directory,
            voice_state_path=self.voice_state_path,
            config_path=self.root / "missing-config.json",
            available_voices=["Fred"],
            preferred_voice="Fred",
            clock=FakeClock(1.0),
            unix_clock=lambda: 1001.0,
            seed="voice-test-seed",
        )
        newly_rendered = resumed.fill_ahead(max_new_renders=1)
        self.assertEqual([item.id for item in newly_rendered], ["next-persistent-id"])
        self.assertEqual(len(resumed_renderer.calls), 1)

    def test_stream_player_uses_fixed_mono_blackhole_sox_argv_without_shell(self):
        self.write_runtime()
        self.render_directory.mkdir(parents=True)
        audio = self.render_directory / f"{uuid.uuid4().hex}.aiff"
        audio.write_bytes(aiff_bytes())
        process = Mock()
        process.poll.return_value = 0
        popen = Mock(return_value=process)
        player = SoxStreamPlayer(
            render_directory=self.render_directory,
            state_path=self.state_path,
            sox_path="/opt/homebrew/bin/sox",
            popen_factory=popen,
        )

        result = player.play(audio)

        self.assertEqual(result, "played")
        args, kwargs = popen.call_args
        self.assertEqual(
            args[0],
            [
                "/opt/homebrew/bin/sox",
                "-q",
                audio.as_posix(),
                "-t",
                "coreaudio",
                "-c",
                "16",
                BLACKHOLE_DEVICE,
                "remix",
                "1",
                "1",
                *(["0"] * 14),
            ],
        )
        self.assertIs(kwargs["shell"], False)
        self.assertEqual(kwargs["cwd"], REPO_ROOT)
        self.assertNotIn("Model 12", args[0])

    def test_stream_player_routes_stereo_and_zeros_channels_three_through_sixteen(self):
        self.write_runtime()
        self.render_directory.mkdir(parents=True)
        audio = self.render_directory / f"{uuid.uuid4().hex}.aiff"
        audio.write_bytes(aiff_bytes(channels=2))
        process = Mock()
        process.poll.return_value = 0
        popen = Mock(return_value=process)
        player = SoxStreamPlayer(
            render_directory=self.render_directory,
            state_path=self.state_path,
            sox_path="/opt/homebrew/bin/sox",
            popen_factory=popen,
        )

        self.assertEqual(player.play(audio), "played")
        argv = popen.call_args.args[0]
        self.assertEqual(
            argv,
            [
                "/opt/homebrew/bin/sox", "-q", audio.as_posix(),
                "-t", "coreaudio", "-c", "16", BLACKHOLE_DEVICE,
                "remix", "1", "2", *(["0"] * 14),
            ],
        )
        remix = argv[argv.index("remix") + 1:]
        self.assertEqual(len(remix), 16)
        self.assertEqual(remix[2:], ["0"] * 14)

    def test_stream_player_rejects_non_blackhole_device(self):
        with self.assertRaises(VoiceEngineError) as raised:
            SoxStreamPlayer(device="Model 12")
        self.assertEqual(raised.exception.code, "device_not_allowed")

    def test_missing_sox_publishes_stream_unavailable_without_playback(self):
        self.write_runtime(
            entries=[
                {
                    "id": "no-sox",
                    "level": "whole_line",
                    "passage": "the-tyger",
                    "line": 0,
                    "mode": "considered",
                }
            ]
        )
        popen = Mock()
        player = SoxStreamPlayer(
            render_directory=self.render_directory,
            state_path=self.state_path,
            auto_discover=False,
            popen_factory=popen,
        )
        args = [
            "--queue", str(self.queue_path),
            "--state", str(self.state_path),
            "--summary", str(self.summary_path),
            "--ledger", str(self.ledger_path),
            "--engine-state", str(self.engine_state_path),
            "--render-dir", str(self.render_directory),
            "--cutup-dir", str(self.cutup_directory),
            "--voice-state", str(self.voice_state_path),
            "--config", str(self.root / "missing-config.json"),
            "--once",
        ]

        result = voice_engine_main(
            args,
            renderer=MockRenderer(),
            available_voices=["Fred"],
            stream_player=player,
        )

        self.assertEqual(result, 0)
        self.assertFalse(player.available)
        popen.assert_not_called()
        voice_state = json.loads(self.voice_state_path.read_text(encoding="utf-8"))
        self.assertEqual(voice_state["status"], "stream-unavailable")

    def test_stream_player_terminates_for_silence_freeze_or_stop_flags(self):
        self.render_directory.mkdir(parents=True)
        audio = self.render_directory / f"{uuid.uuid4().hex}.aiff"
        audio.write_bytes(aiff_bytes())

        class RunningProcess:
            def __init__(self):
                self.returncode = None
                self.terminated = False

            def poll(self):
                return self.returncode

            def terminate(self):
                self.terminated = True
                self.returncode = -15

            def wait(self, timeout=None):
                if self.returncode is None:
                    raise subprocess.TimeoutExpired("sox", timeout)
                return self.returncode

            def kill(self):
                self.returncode = -9

        for stop_flag in ("silenced", "frozen", "stop"):
            with self.subTest(flag=stop_flag):
                self.write_runtime()
                state = json.loads(self.state_path.read_text(encoding="utf-8"))
                state["flags"] = {
                    "silenced": False,
                    "frozen": False,
                    "ending": False,
                    "stop": False,
                }
                self.state_path.write_text(json.dumps(state), encoding="utf-8")
                process = RunningProcess()
                sleep_calls = []

                def sleep_then_stop(_seconds):
                    sleep_calls.append(_seconds)
                    updated = json.loads(self.state_path.read_text(encoding="utf-8"))
                    updated["flags"][stop_flag] = True
                    self.state_path.write_text(json.dumps(updated), encoding="utf-8")

                player = SoxStreamPlayer(
                    render_directory=self.render_directory,
                    state_path=self.state_path,
                    sox_path="sox-test-double",
                    popen_factory=lambda *_args, **_kwargs: process,
                    sleep_fn=sleep_then_stop,
                )
                self.assertEqual(player.play(audio), "interrupted")
                self.assertTrue(process.terminated)
                self.assertEqual(len(sleep_calls), 1)

    def test_cutup_directory_keeps_eight_files_and_evicts_oldest_first(self):
        entries = [
            {
                "id": f"cut-up-{index}",
                "level": "cut_up",
                "passage": "the-tyger",
                "line": 0,
                "mode": "considered",
            }
            for index in range(9)
        ]
        engine = self.build_engine(
            renderer=MockRenderer(aiff_bytes()),
            index=0.3,
            entries=entries,
        )
        oldest = None
        for index in range(9):
            self.assertEqual(len(engine.fill_ahead(max_new_renders=1)), 1)
            if index == 0:
                oldest = REPO_ROOT / engine.cutups_ready[0]
                os.utime(oldest, ns=(1, 1))
            claimed = engine.next_render_for_playback()
            self.assertIsNotNone(claimed)
            self.assertTrue(engine.finish_playback(claimed.id))

        files = list(self.cutup_directory.glob("*.aiff"))
        self.assertEqual(len(files), MAX_CUTUP_FILES)
        self.assertFalse(oldest.exists())
        self.assertLessEqual(sum(path.stat().st_size for path in files), MAX_CUTUP_BYTES)
        self.assertTrue(
            all(audio_duration_seconds(path) <= MAX_CUTUP_DURATION_SECONDS for path in files)
        )
        voice_state = json.loads(self.voice_state_path.read_text(encoding="utf-8"))
        self.assertEqual(len(voice_state["cutups_ready"]), MAX_CUTUP_FILES)

    def test_cutup_total_size_limit_also_evicts_oldest_first(self):
        large_audio = aiff_bytes(
            frames=350_000,
            sample_rate=48_000,
            channels=2,
            sample_bits=24,
        )
        engine = self.build_engine(
            renderer=MockRenderer(large_audio),
            index=0.3,
            entries=[
                {
                    "id": f"large-cut-up-{index}",
                    "level": "cut_up",
                    "passage": "the-tyger",
                    "line": 0,
                    "mode": "considered",
                }
                for index in range(2)
            ],
        )
        self.assertEqual(len(engine.fill_ahead(max_new_renders=1)), 1)
        oldest = REPO_ROOT / engine.cutups_ready[0]
        os.utime(oldest, ns=(1, 1))
        claimed = engine.next_render_for_playback()
        self.assertTrue(engine.finish_playback(claimed.id))

        self.assertEqual(len(engine.fill_ahead(max_new_renders=1)), 1)

        files = list(self.cutup_directory.glob("*.aiff"))
        self.assertEqual(len(files), 1)
        self.assertFalse(oldest.exists())
        self.assertLessEqual(sum(path.stat().st_size for path in files), MAX_CUTUP_BYTES)


if __name__ == "__main__":
    unittest.main()
