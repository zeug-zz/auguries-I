"""Blake-only text validation and ladder realisation.


The text queue uses ``euterpe.text-queue/1``. Each entry has the exact shape
``{"id": str, "level": <ladder id | "auto">, "passage": str,
"mode": "considered" | "cast"}``, with optional ``line`` (zero-based corpus
line), ``tokens`` (corpus words for cut-up/fold-in), and ``voice`` (instrument
palette name), and ``texture`` (currently only ``"spelled"``). Extra fields
are rejected. ``tokens`` contains lexical words, not renderer markup; every
word is checked against ``blake_corpus``.

The ladder ids are ``whole_line``, ``erasure``, ``cut_up``, ``scatter``,
``syllable``, ``phoneme``, ``vowel_drone`` and ``breath``. Index bands divide
[0, 1] into eight equal intervals. An explicit level must be in the current
band or at most two levels below it; ``auto`` casts a lot among those allowed
levels. Erasure state is a rotation-gated, ordered deletion cycle.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import hashlib
import math
import re
import subprocess
from typing import Any

from euterpe.blake_corpus import load_corpus, passage, validate_tokens
from euterpe.chance_ledger import Lot
from euterpe.rotations import GOLDEN, gate


LADDER_LEVELS = (
    "whole_line",
    "erasure",
    "cut_up",
    "scatter",
    "syllable",
    "phoneme",
    "vowel_drone",
    "breath",
)
TEXT_QUEUE_SCHEMA = "euterpe.text-queue/1"
MAX_TEXT_ENTRY_BYTES = 300
MAX_QUEUE_ENTRIES = 32
MAX_TOKENS = 32
MAX_ERASURE_CYCLES = 128

NATURAL_VOICES = ("Fiona", "Stephanie", "Zoe")
NATURAL_RATE_SCALE = 0.7

INSTRUMENT_VOICE_PALETTE = (
    "Fred",
    "Zarvox",
    "Albert",
    "Whisper",
    "Ralph",
    "Trinoids",
    "Kathy",
    "Junior",
    "Bad News",
    "Cellos",
    "Organ",
    "Bells",
    "Boing",
    "Bubbles",
    "Deranged",
    "Good News",
    "Hysterical",
    "Pipe Organ",
    "Princess",
    "Superstar",
    "Bahh",
) + NATURAL_VOICES
_HOST_VOICE_NAMES = frozenset({"karen"})

LEVEL_RATE = {
    "whole_line": 150,
    "erasure": 165,
    "cut_up": 185,
    "scatter": 210,
    "syllable": 235,
    "phoneme": 120,
    "vowel_drone": 60,
    "breath": 180,
}
LEVEL_VOLUME = {
    "whole_line": 0.34,
    "erasure": 0.32,
    "cut_up": 0.30,
    "scatter": 0.28,
    "syllable": 0.27,
    "phoneme": 0.25,
    "vowel_drone": 0.23,
    "breath": 0.12,
}
SPELLED_TEXTURE_PROBABILITY = 0.15
SYLLABLE_GAP_MS = 80
PHONEME_GAP_MS = 60
_SPELLED_LEVELS = frozenset({"phoneme", "vowel_drone", "breath"})
_AUTO_SPELLED_LEVELS = frozenset({"phoneme", "breath"})

_WORD = re.compile(r"[^\W_]+(?:['’ʼ-][^\W_]+)*\Z", re.UNICODE)
_WORD_FIND = re.compile(r"[^\W_]+(?:['’ʼ-][^\W_]+)*", re.UNICODE)
_MARKUP = re.compile(r"\[\[([^\[\]]*)\]\]")
_VOWEL_RUN = re.compile(r"[aeiouy]+", re.IGNORECASE)
APPLE_PHONEMES = frozenset({
    "AE", "EY", "AO", "AX", "IY", "EH", "IH", "AY", "IX", "AA",
    "UW", "UH", "UX", "OW", "AW", "OY",
    "b", "C", "d", "D", "f", "g", "h", "J", "k", "l", "m", "n",
    "N", "p", "r", "s", "S", "t", "T", "v", "w", "y", "z", "Z",
    "%", "@",
})
_DIGRAPH_PHONEMES = {
    "ch": "C", "sh": "S", "th": "T", "ng": "N", "ph": "f",
    "wh": "w", "ck": "k", "qu": "k w",
    "ee": "IY", "ea": "IY", "ie": "IY", "oo": "UW",
    "ou": "AW", "ow": "AW", "oi": "OY", "oy": "OY",
    "ai": "EY", "ay": "EY",
}
_LETTER_PHONEMES = {
    "a": "AE",
    "b": "b",
    "c": "k",
    "d": "d",
    "e": "EH",
    "f": "f",
    "g": "g",
    "h": "h",
    "i": "IH",
    "j": "J",
    "k": "k",
    "l": "l",
    "m": "m",
    "n": "n",
    "o": "AA",
    "p": "p",
    "q": "k",
    "r": "r",
    "s": "s",
    "t": "t",
    "u": "UX",
    "v": "v",
    "w": "w",
    "x": "k s",
    "y": "IY",
    "z": "z",
}
_VOWEL_PHONEMES = {
    "a": "AA",
    "e": "EH",
    "i": "IY",
    "o": "OW",
    "u": "UW",
    "y": "IY",
}
_TEXT_VOWEL_SPELLINGS = {
    "a": "aaaah",
    "e": "eeee",
    "i": "iiii",
    "o": "oooooh",
    "u": "uuuuuuuh",
    "y": "eeee",
}
_TEXT_PHONEME_DIGRAPHS = {
    "ch": "chhh", "sh": "shhh", "th": "thhh", "ng": "nggg",
    "ph": "fff", "wh": "whhh", "ck": "kkk", "qu": "quhh",
    "ee": "eeee", "ea": "eea", "ie": "ieee", "oo": "oooo",
    "ou": "ouu", "ow": "oww", "oi": "oii", "oy": "oyy",
    "ai": "aai", "ay": "ayy",
}
_TEXT_PHONEME_LETTERS = {
    "a": "aaaah", "e": "eeeh", "i": "iiii", "o": "oooooh",
    "u": "uuuu", "y": "eeee",
    "b": "bbb", "c": "ccc", "d": "ddd", "f": "fff", "g": "ggg",
    "h": "hhh", "j": "jjj", "k": "kkk", "l": "lll", "m": "mmm",
    "n": "nnn", "p": "ppp", "q": "qqq", "r": "rrr", "s": "sss",
    "t": "ttt", "v": "vvv", "w": "www", "x": "xxx", "z": "zzz",
}
_TEXT_BREATH_DIGRAPHS = {
    "sh": "shhh", "ch": "chhh", "th": "thhh",
}
_TEXT_BREATH_LETTERS = {
    "a": "hhh", "b": "fff", "c": "sss", "d": "fff", "e": "hhh",
    "f": "fff", "g": "hhh", "h": "hhh", "i": "hhh", "j": "fff",
    "k": "fff", "l": "hhh", "m": "hhh", "n": "hhh", "o": "hhh",
    "p": "fff", "q": "fff", "r": "hhh", "s": "sss", "t": "fff",
    "u": "hhh", "v": "fff", "w": "hhh", "x": "sss", "y": "hhh",
    "z": "sss",
}
_NOISE_PHONEMES = {
    "a": "h", "b": "h", "c": "s", "d": "h", "e": "s",
    "f": "f", "g": "h", "h": "h", "i": "s", "j": "S",
    "k": "h", "l": "h", "m": "h", "n": "h", "o": "h",
    "p": "f", "q": "h", "r": "h", "s": "s", "t": "T",
    "u": "h", "v": "f", "w": "h", "x": "s", "y": "h", "z": "s",
}


class BlakeVoiceError(ValueError):
    """Stable validation or realisation failure code."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _unit_interval(value: object, code: str = "invalid_index") -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise BlakeVoiceError(code)
    try:
        result = float(value)
    except (OverflowError, TypeError, ValueError):
        raise BlakeVoiceError(code) from None
    if not math.isfinite(result) or not 0.0 <= result <= 1.0:
        raise BlakeVoiceError(code)
    return result


def validate_spelled_texture_probability(value: object) -> float:
    """Validate the configurable lot probability for the spelled texture."""
    return _unit_interval(value, "invalid_spelled_texture_probability")


def level_rank(level: str) -> int:
    try:
        return LADDER_LEVELS.index(level)
    except ValueError:
        raise BlakeVoiceError("invalid_text_level") from None


def index_band(index: object) -> str:
    """Return the single ladder level whose equal-width band contains index."""
    value = _unit_interval(index)
    return LADDER_LEVELS[min(len(LADDER_LEVELS) - 1, int(value * len(LADDER_LEVELS)))]


def allowed_levels(index: object) -> tuple[str, ...]:
    """Return the current band and no more than two less-dissolved levels.

    The lowest band also admits the adjacent light-erasure level, matching the
    low-index whole-line/erasure transition in the dissolution score.
    """
    rank = level_rank(index_band(index))
    floor = max(0, rank - 2)
    ceiling = min(len(LADDER_LEVELS) - 1, rank + 1) if rank == 0 else rank
    return LADDER_LEVELS[floor : ceiling + 1]


def choose_level(level: str, index: object, lot_value: float) -> str:
    """Validate an explicit ladder level or cast ``auto`` within the band."""
    value = _unit_interval(index)
    choices = allowed_levels(value)
    if level == "auto":
        try:
            selected_lot = float(lot_value)
        except (OverflowError, TypeError, ValueError):
            raise BlakeVoiceError("invalid_lot")
        if (
            isinstance(lot_value, bool)
            or not isinstance(lot_value, (int, float))
            or not math.isfinite(selected_lot)
            or not 0.0 <= selected_lot < 1.0
        ):
            raise BlakeVoiceError("invalid_lot")
        return choices[min(len(choices) - 1, int(selected_lot * len(choices)))]
    if type(level) is not str or level not in LADDER_LEVELS:
        raise BlakeVoiceError("invalid_text_level")
    rank = level_rank(level)
    if level not in choices:
        raise BlakeVoiceError("text_level_outside_band")
    return level


def _is_lexical_token(value: object) -> bool:
    return type(value) is str and bool(_WORD.fullmatch(value))


def validate_text_entry(
    entry: object,
    corpus: Mapping[str, Any] | None = None,
    *,
    index: object | None = None,
) -> dict[str, object]:
    """Validate one strict text-queue entry and all proposed words."""
    if not isinstance(entry, Mapping):
        raise BlakeVoiceError("invalid_text_entry")
    required = {"id", "level", "passage", "mode"}
    optional = {"line", "tokens", "voice", "texture"}
    if not required <= set(entry) or not set(entry) <= required | optional:
        raise BlakeVoiceError("invalid_text_entry")

    entry_id = entry.get("id")
    if (
        type(entry_id) is not str
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,63}", entry_id)
    ):
        raise BlakeVoiceError("invalid_text_id")
    selected_level = entry.get("level")
    if type(selected_level) is not str or (
        selected_level != "auto" and selected_level not in LADDER_LEVELS
    ):
        raise BlakeVoiceError("invalid_text_level")
    mode = entry.get("mode")
    if type(mode) is not str or mode not in {"considered", "cast"}:
        raise BlakeVoiceError("invalid_text_mode")

    source_id = entry.get("passage")
    if type(source_id) is not str:
        raise BlakeVoiceError("invalid_passage")
    active_corpus = load_corpus() if corpus is None else corpus
    try:
        selected_passage = passage(active_corpus, source_id)
    except KeyError:
        raise BlakeVoiceError("unknown_passage") from None

    line = entry.get("line")
    if "line" in entry:
        if (
            type(line) is not int
            or line < 0
            or line >= len(selected_passage["lines"])
        ):
            raise BlakeVoiceError("invalid_passage_line")

    if "tokens" in entry:
        tokens = entry["tokens"]
        if (
            not isinstance(tokens, list)
            or not 1 <= len(tokens) <= MAX_TOKENS
            or any(not _is_lexical_token(token) for token in tokens)
        ):
            raise BlakeVoiceError("invalid_text_tokens")
        if validate_tokens(tokens, active_corpus):
            raise BlakeVoiceError("text_not_in_corpus")

    if "voice" in entry:
        voice = entry["voice"]
        if type(voice) is not str or voice not in INSTRUMENT_VOICE_PALETTE:
            raise BlakeVoiceError("voice_not_in_instrument_palette")

    if "texture" in entry and entry["texture"] != "spelled":
        raise BlakeVoiceError("invalid_text_texture")

    natural_voice = entry.get("voice") in NATURAL_VOICES
    if index is not None and selected_level != "auto" and not natural_voice:
        choose_level(selected_level, index, 0.0)
    try:
        encoded = json_size(entry)
    except (TypeError, ValueError, UnicodeEncodeError):
        raise BlakeVoiceError("invalid_text_entry") from None
    if encoded > MAX_TEXT_ENTRY_BYTES:
        raise BlakeVoiceError("text_entry_too_large")
    return dict(entry)


def json_size(value: object) -> int:
    """Return compact UTF-8 JSON size without accepting NaN or infinities."""
    import json

    return len(
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    )


def instrument_voice_palette(installed_voices: Sequence[str]) -> tuple[str, ...]:
    """Filter the fixed instrument palette against ``say -v ?`` inventory."""
    installed = {
        voice.casefold()
        for voice in installed_voices
        if type(voice) is str and voice
    }
    return tuple(
        name
        for name in INSTRUMENT_VOICE_PALETTE
        if name.casefold() in installed and name.casefold() not in _HOST_VOICE_NAMES
    )


def discover_instrument_voices() -> tuple[str, ...]:
    """Discover only named instrument voices installed by macOS ``say``."""
    try:
        result = subprocess.run(
            ["/usr/bin/say", "-v", "?"],
            capture_output=True,
            text=True,
            timeout=5.0,
            check=False,
            shell=False,
        )
    except (OSError, subprocess.SubprocessError):
        raise BlakeVoiceError("say_voice_inventory_unavailable") from None
    if result.returncode != 0:
        raise BlakeVoiceError("say_voice_inventory_unavailable")
    installed: set[str] = set()
    for line in (result.stdout + "\n" + result.stderr).splitlines():
        for name in INSTRUMENT_VOICE_PALETTE:
            if re.match(
                rf"^\s*{re.escape(name)}(?:\s+\((?:Enhanced|Premium)\))?\s+[A-Za-z]{{2}}_\S*",
                line,
            ):
                installed.add(name)
                break
    return instrument_voice_palette(tuple(installed))


def split_cmds(score: str) -> str:
    """Expand legacy semicolon-separated ``say`` commands to one per bracket."""
    if type(score) is not str:
        raise BlakeVoiceError("invalid_say_markup")

    def expand(match: re.Match[str]) -> str:
        commands = [command.strip() for command in match.group(1).split(";")]
        commands = [command for command in commands if command]
        return " ".join(f"[[{command}]]" for command in commands)

    return _MARKUP.sub(expand, score)


def _words(text: str) -> tuple[str, ...]:
    return tuple(_WORD_FIND.findall(text))


def _ordered_subset(previous: Sequence[str], current: Sequence[str]) -> bool:
    """Whether current is a strict, order-preserving subset of previous."""
    if len(current) >= len(previous):
        return False
    cursor = 0
    for token in current:
        while cursor < len(previous) and previous[cursor] != token:
            cursor += 1
        if cursor == len(previous):
            return False
        cursor += 1
    return True


def ordered_subset(previous: Sequence[str], current: Sequence[str]) -> bool:
    """Public testable form of the strict erasure subset invariant."""
    return _ordered_subset(previous, current)


def _lot_value(lot: Lot) -> float:
    if type(lot) is not Lot or not 0.0 <= lot.value < 1.0:
        raise BlakeVoiceError("invalid_lot")
    return lot.value


@dataclass(frozen=True)
class _ErasureState:
    original: tuple[str, ...]
    remaining: tuple[str, ...]
    pass_number: int


class ErasureCycle:
    """Rotation-gated, progressive deletion with bounded per-source state."""

    def __init__(self) -> None:
        self._states: dict[str, _ErasureState] = {}

    @staticmethod
    def _key(passage_id: str, line_key: str, original: Sequence[str]) -> str:
        return f"{passage_id}:{line_key}"

    def next_pass(
        self,
        passage_id: str,
        line_key: str,
        source_words: Sequence[str],
        lot: Lot,
    ) -> tuple[str, ...]:
        original = tuple(source_words)
        if not original or any(not _is_lexical_token(word) for word in original):
            raise BlakeVoiceError("invalid_erasure_source")
        key = self._key(passage_id, line_key, original)
        previous = self._states.get(key)
        if previous is None or previous.original != original or not previous.remaining:
            remaining = original
            pass_number = 0
        else:
            remaining = previous.remaining
            pass_number = previous.pass_number

        phase = _lot_value(lot)
        deletions: set[int] = set()
        for position in range(len(remaining)):
            selected, _phase = gate(
                GOLDEN,
                phase,
                0.35,
                pass_number * len(remaining) + position,
            )
            if selected:
                deletions.add(position)
        if not deletions:
            deletions.add(min(len(remaining) - 1, int(phase * len(remaining))))
        if len(remaining) > 1 and len(deletions) == len(remaining):
            keep = min(len(remaining) - 1, int((1.0 - phase) * len(remaining)))
            deletions.remove(keep)

        result = tuple(
            word for position, word in enumerate(remaining) if position not in deletions
        )
        if not _ordered_subset(remaining, result):
            raise BlakeVoiceError("erasure_progression_failed")
        self._states[key] = _ErasureState(original, result, pass_number + 1)
        if len(self._states) > MAX_ERASURE_CYCLES:
            oldest_key = next(iter(self._states))
            if oldest_key != key:
                del self._states[oldest_key]
        return result

    def to_json(self) -> dict[str, object]:
        return {
            key: {
                "original": list(state.original),
                "remaining": list(state.remaining),
                "pass_number": state.pass_number,
            }
            for key, state in self._states.items()
        }

    def restore(self, value: object, corpus: Mapping[str, Any]) -> None:
        if not isinstance(value, Mapping) or len(value) > MAX_ERASURE_CYCLES:
            raise BlakeVoiceError("invalid_erasure_state")
        restored: dict[str, _ErasureState] = {}
        for key, raw in value.items():
            if (
                type(key) is not str
                or not isinstance(raw, Mapping)
                or set(raw) != {"original", "remaining", "pass_number"}
            ):
                raise BlakeVoiceError("invalid_erasure_state")
            original, remaining, pass_number = (
                raw["original"],
                raw["remaining"],
                raw["pass_number"],
            )
            if (
                not isinstance(original, list)
                or not original
                or not isinstance(remaining, list)
                or type(pass_number) is not int
                or pass_number < 1
                or any(not _is_lexical_token(word) for word in original + remaining)
                or validate_tokens(original + remaining, corpus)
                or not (
                    tuple(remaining) == ()
                    or _ordered_subset(original, remaining)
                    or tuple(original) == tuple(remaining)
                )
            ):
                raise BlakeVoiceError("invalid_erasure_state")
            restored[key] = _ErasureState(
                tuple(original), tuple(remaining), pass_number
            )
        self._states = restored


def drone_pbas(state: Mapping[str, Any]) -> int:
    """Map the sustained channel-1 MIDI note to pbas; idle fallback is C4=60."""
    explicit = state.get("drone_pitch")
    if isinstance(explicit, Mapping):
        explicit = explicit.get("midi_note")
    if type(explicit) is int and 0 <= explicit <= 127:
        return max(1, explicit)
    held = state.get("held_notes")
    notes: object = held.get("1", held.get(1, [])) if isinstance(held, Mapping) else []
    if isinstance(notes, list):
        pitches = sorted(note for note in notes if type(note) is int and 0 <= note <= 127)
        if pitches:
            return max(1, pitches[(len(pitches) - 1) // 2])
    return 60


def _syllables(word: str) -> tuple[str, ...]:
    vowels = list(_VOWEL_RUN.finditer(word))
    if len(vowels) <= 1:
        return (word,)
    parts: list[str] = []
    start = 0
    for vowel in vowels[1:]:
        boundary = max(start + 1, vowel.start() - 1)
        if boundary < len(word):
            parts.append(word[start:boundary])
            start = boundary
    parts.append(word[start:])
    return tuple(part for part in parts if part)


def _phoneme_atoms(words: Sequence[str]) -> tuple[tuple[str, str, str], ...]:
    output: list[tuple[str, str, str]] = []
    for word in words:
        letters = word.casefold()
        position = 0
        while position < len(letters):
            if letters[position] in {"'", "’", "ʼ", "-"}:
                position += 1
                continue
            digraph = letters[position : position + 2]
            if digraph in _DIGRAPH_PHONEMES:
                output.extend(
                    (phoneme, word, digraph)
                    for phoneme in _DIGRAPH_PHONEMES[digraph].split()
                )
                position += 2
                continue
            phoneme = _LETTER_PHONEMES.get(letters[position])
            if phoneme is not None:
                if letters[position] == "c":
                    phoneme = "s" if position + 1 < len(letters) and letters[position + 1] in "eiy" else "k"
                elif letters[position] == "y" and position == 0:
                    phoneme = "y"
                output.extend(
                    (symbol, word, letters[position])
                    for symbol in phoneme.split()
                )
            position += 1
    return tuple(output)


def _phonemes(words: Sequence[str]) -> tuple[str, ...]:
    return tuple(atom[0] for atom in _phoneme_atoms(words))


def _text_atoms(
    words: Sequence[str],
    *,
    digraphs: Mapping[str, str],
    letters: Mapping[str, str],
) -> tuple[tuple[str, str, str], ...]:
    """Map corpus spelling fragments to text-mode tokens and their source."""
    output: list[tuple[str, str, str]] = []
    for word in words:
        source = word.casefold()
        position = 0
        while position < len(source):
            if source[position] in {"'", "’", "ʼ", "-"}:
                position += 1
                continue
            fragment = source[position : position + 2]
            if fragment in digraphs:
                output.append((digraphs[fragment], word, fragment))
                position += 2
                continue
            letter = source[position]
            token = letters.get(letter)
            if token is not None:
                if letter == "c":
                    token = (
                        "sss"
                        if position + 1 < len(source)
                        and source[position + 1] in "eiy"
                        else "kkk"
                    )
                output.append((token, word, letter))
            position += 1
    return tuple(output)


def _text_phoneme_atoms(words: Sequence[str]) -> tuple[tuple[str, str, str], ...]:
    """Approximate phonemes as speakable, corpus-spelling-derived tokens.

    Greedy digraphs stay recognizable (``sh`` → ``shhh``, ``oo`` → ``oooo``).
    Single consonants are repeated three times (``s`` → ``sss``); vowels use a
    text spelling (``a`` → ``aaaah``, ``o`` → ``oooooh``). These are deliberate
    text-mode approximations, not linguistic transcriptions.
    """
    return _text_atoms(
        words,
        digraphs=_TEXT_PHONEME_DIGRAPHS,
        letters=_TEXT_PHONEME_LETTERS,
    )


def _text_breath_atoms(words: Sequence[str]) -> tuple[tuple[str, str, str], ...]:
    """Render source fragments as low-volume text-mode breath/noise tokens."""
    return _text_atoms(
        words,
        digraphs=_TEXT_BREATH_DIGRAPHS,
        letters=_TEXT_BREATH_LETTERS,
    )


def _vowels(words: Sequence[str]) -> tuple[str, ...]:
    return tuple(atom[0] for atom in _vowel_atoms(words))


def _vowel_atoms(words: Sequence[str]) -> tuple[tuple[str, str, str], ...]:
    return tuple(
        (_VOWEL_PHONEMES[letter.casefold()], word, letter.casefold())
        for word in words
        for letter in word
        if letter.casefold() in _VOWEL_PHONEMES
    )


def _breath_phonemes(words: Sequence[str]) -> tuple[str, ...]:
    output = []
    for word in words:
        letters = word.casefold()
        position = 0
        while position < len(letters):
            pair = letters[position : position + 2]
            if pair in {"sh", "ch", "th"}:
                output.append({"sh": "S", "ch": "C", "th": "T"}[pair])
                position += 2
                continue
            if letters[position] not in {"'", "’", "ʼ", "-"}:
                output.append(_NOISE_PHONEMES.get(letters[position], "h"))
            position += 1
    return tuple(output)


def _main_vowel(words: Sequence[str], lot_value: float) -> tuple[str, str, str]:
    """Pick one corpus word by lot, then its longest written vowel run."""
    candidates: list[tuple[str, str, str]] = []
    for word in words:
        groups = tuple(_VOWEL_RUN.finditer(word))
        if not groups:
            continue
        main = max(groups, key=lambda match: len(match.group(0)))
        letter = main.group(0)[0].casefold()
        candidates.append((word, letter, main.group(0)))
    if not candidates:
        raise BlakeVoiceError("corpus_word_has_no_vowel")
    word, letter, fragment = candidates[
        min(len(candidates) - 1, int(lot_value * len(candidates)))
    ]
    return _TEXT_VOWEL_SPELLINGS[letter], word, fragment


def _join_text_tokens(tokens: Sequence[str], gap_ms: int | None = None) -> str:
    if gap_ms is None:
        return " ".join(tokens)
    return f" [[slnc {gap_ms}]] ".join(tokens)


def _fold_cut_up(words: Sequence[str], lot_value: float) -> tuple[str, ...]:
    if len(words) < 2:
        return tuple(words)
    cut = max(1, min(len(words) - 1, int(lot_value * len(words))))
    left, right = list(words[:cut]), list(words[cut:])
    folded = []
    take_right_first = lot_value >= 0.5
    while left or right:
        if take_right_first and right:
            folded.append(right.pop(0))
        if left:
            folded.append(left.pop(0))
        if not take_right_first and right:
            folded.append(right.pop(0))
    return tuple(folded)


def _scatter(words: Sequence[str], lot: Lot) -> tuple[str, ...]:
    # Sorting hashes gives a deterministic permutation and keeps duplicate words.
    import hashlib

    keyed = []
    for position, word in enumerate(words):
        key = f"{lot.tick}:{lot.value:.17g}:{position}:{word}".encode("utf-8")
        keyed.append((hashlib.sha256(key).digest(), position, word))
    return tuple(item[2] for item in sorted(keyed))


@dataclass(frozen=True)
class RealisedText:
    passage_id: str
    line: int | None
    level: str
    mode: str
    source_tokens: tuple[str, ...]
    text: str
    texture: str
    token_sources: tuple[tuple[str, str], ...]
    pbas: int
    rate: int
    volume: float


def realise_entry(
    entry: Mapping[str, object],
    *,
    corpus: Mapping[str, Any],
    index: object,
    lot: Lot,
    state: Mapping[str, Any],
    erasure_cycle: ErasureCycle,
    force_whole_line: bool = False,
    spelled_probability: object = SPELLED_TEXTURE_PROBABILITY,
) -> RealisedText:
    """Realise a validated queue entry without accepting renderer markup."""
    force_whole_line = force_whole_line or entry.get("voice") in NATURAL_VOICES
    valid = validate_text_entry(
        entry, corpus, index=None if force_whole_line else index
    )
    lot_value = _lot_value(lot)
    selected_passage = passage(corpus, str(valid["passage"]))
    tokens_value = valid.get("tokens")
    line_index: int | None
    if isinstance(tokens_value, list):
        source_tokens = tuple(tokens_value)
        line_index = valid.get("line") if type(valid.get("line")) is int else None
        source_line = " ".join(source_tokens)
    else:
        lines = selected_passage["lines"]
        if "line" in valid:
            line_index = int(valid["line"])
        else:
            line_index = min(len(lines) - 1, int(lot_value * len(lines)))
        source_line = lines[line_index]
        source_tokens = _words(source_line)
    if not source_tokens:
        raise BlakeVoiceError("empty_corpus_line")

    level = "whole_line" if force_whole_line else choose_level(
        str(valid["level"]), index, lot_value
    )
    probability = validate_spelled_texture_probability(spelled_probability)
    requested_texture = valid.get("texture")
    texture = (
        "spelled"
        if level in _SPELLED_LEVELS
        and (
            requested_texture == "spelled"
            or (
                requested_texture is None
                and level in _AUTO_SPELLED_LEVELS
                and lot_value < probability
            )
        )
        else "text"
    )
    pbas = drone_pbas(state)
    rate = LEVEL_RATE[level]
    volume = LEVEL_VOLUME[level]
    words = source_tokens
    token_sources: tuple[tuple[str, str], ...] = tuple(
        (word, word) for word in words
    )

    if level == "erasure":
        line_key = (
            str(line_index)
            if line_index is not None
            else "tokens-"
            + hashlib.sha256("\0".join(source_tokens).encode("utf-8")).hexdigest()[:16]
        )
        words = erasure_cycle.next_pass(
            str(valid["passage"]), line_key, source_tokens, lot
        )
        token_sources = tuple((word, word) for word in words)
        body = " ".join(words) if words else "[[slnc 250]]"
        score = f"[[volm {volume:.2f}]] [[rate {rate}]] [[pbas {pbas}]] {body}"
    elif level == "cut_up":
        words = _fold_cut_up(source_tokens, lot_value)
        token_sources = tuple((word, word) for word in words)
        score = f"[[volm {volume:.2f}]] [[rate {rate}]] [[pbas {pbas}]] {' '.join(words)}"
    elif level == "scatter":
        words = _scatter(source_tokens, lot)
        token_sources = tuple((word, word) for word in words)
        score = f"[[volm {volume:.2f}]] [[rate {rate}]] [[pbas {pbas}]] {' '.join(words)}"
    elif level == "syllable":
        syllables = tuple(
            (syllable, word)
            for word in source_tokens
            for syllable in _syllables(word)
        )
        body = _join_text_tokens(
            tuple(syllable for syllable, _word in syllables),
            SYLLABLE_GAP_MS,
        )
        token_sources = tuple(syllables)
        score = f"[[volm {volume:.2f}]] [[rate {rate}]] [[pbas {pbas}]] {body}"
    elif level == "phoneme":
        if texture == "spelled":
            atoms = _phoneme_atoms(source_tokens)
            phones = tuple(atom[0] for atom in atoms)
            body = " ".join(phones) or "h"
            token_sources = tuple((phone, word) for phone, word, _fragment in atoms)
            score = (
                f"[[volm {volume:.2f}]] [[rate {rate}]] [[pbas {pbas}]] "
                f"[[inpt PHON]] {body} [[inpt TEXT]]"
            )
        else:
            atoms = _text_phoneme_atoms(source_tokens)
            tokens = tuple(atom[0] for atom in atoms) or ("hhh",)
            body = _join_text_tokens(tokens, PHONEME_GAP_MS)
            token_sources = tuple(
                (token, word)
                for token, word, _fragment in atoms
            ) or (("hhh", source_tokens[0]),)
            score = f"[[volm {volume:.2f}]] [[rate {rate}]] [[pbas {pbas}]] {body}"
    elif level == "vowel_drone":
        if texture == "spelled":
            atoms = _vowel_atoms(source_tokens)
            if not atoms:
                raise BlakeVoiceError("corpus_word_has_no_vowel")
            selected, source_word, _fragment = atoms[
                min(len(atoms) - 1, int(lot_value * len(atoms)))
            ]
            phone_tokens = ("1" + selected,) + (selected,) * 11
            body = " ".join(phone_tokens)
            token_sources = tuple((token, source_word) for token in phone_tokens)
            score = (
                f"[[volm {volume:.2f}]] [[rate {rate}]] [[pbas {pbas}]] "
                f"[[inpt PHON]] {body} [[inpt TEXT]]"
            )
        else:
            token, source_word, _fragment = _main_vowel(source_tokens, lot_value)
            token_sources = ((token, source_word),)
            score = f"[[volm {volume:.2f}]] [[rate {rate}]] [[pbas {pbas}]] {token}"
    elif level == "breath":
        if texture == "spelled":
            atoms = _breath_phonemes(source_tokens)
            # Recover the source word for each historical phoneme token in order.
            source_word_by_phone: list[str] = []
            for word in source_tokens:
                source_word_by_phone.extend([word] * len(_breath_phonemes((word,))))
            body = " ".join(atoms) or "h"
            token_sources = tuple(
                (phone, word)
                for phone, word in zip(atoms, source_word_by_phone)
            )
            score = (
                f"[[volm {volume:.2f}]] [[rate {rate}]] [[pbas {pbas}]] "
                f"[[inpt PHON]] {body} [[inpt TEXT]]"
            )
        else:
            atoms = _text_breath_atoms(source_tokens)
            tokens = tuple(atom[0] for atom in atoms) or ("hhh",)
            body = _join_text_tokens(tokens, PHONEME_GAP_MS)
            token_sources = tuple(
                (token, word)
                for token, word, _fragment in atoms
            ) or (("hhh", source_tokens[0]),)
            score = f"[[volm {volume:.2f}]] [[rate {rate}]] [[pbas {pbas}]] {body}"
    else:
        # Whole-line retains the corpus edition's punctuation and capitalisation.
        body = source_line
        score = f"[[volm {volume:.2f}]] [[rate {rate}]] [[pbas {pbas}]] {body}"

    score = split_cmds(score)
    if level in _SPELLED_LEVELS and texture == "spelled":
        phon_match = re.search(r"\[\[inpt PHON\]\]\s*(.*?)\s*\[\[inpt TEXT\]\]", score)
        if phon_match is None:
            raise BlakeVoiceError("invalid_apple_phoneme")
        for token in phon_match.group(1).split():
            symbol = token[1:] if token[:1] in {"1", "2"} else token
            if symbol not in APPLE_PHONEMES:
                raise BlakeVoiceError("invalid_apple_phoneme")
    return RealisedText(
        passage_id=str(valid["passage"]),
        line=line_index,
        level=level,
        mode=str(valid["mode"]),
        source_tokens=tuple(source_tokens),
        text=score,
        texture=texture,
        token_sources=token_sources,
        pbas=pbas,
        rate=rate,
        volume=volume,
    )


__all__ = [
    "BlakeVoiceError",
    "APPLE_PHONEMES",
    "ErasureCycle",
    "INSTRUMENT_VOICE_PALETTE",
    "NATURAL_VOICES",
    "NATURAL_RATE_SCALE",
    "LADDER_LEVELS",
    "LEVEL_RATE",
    "LEVEL_VOLUME",
    "MAX_QUEUE_ENTRIES",
    "MAX_TEXT_ENTRY_BYTES",
    "RealisedText",
    "TEXT_QUEUE_SCHEMA",
    "SPELLED_TEXTURE_PROBABILITY",
    "allowed_levels",
    "choose_level",
    "discover_instrument_voices",
    "drone_pbas",
    "index_band",
    "instrument_voice_palette",
    "ordered_subset",
    "realise_entry",
    "split_cmds",
    "validate_text_entry",
    "validate_spelled_texture_probability",
]
