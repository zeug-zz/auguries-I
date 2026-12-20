import json
from contextlib import contextmanager
import tempfile
import unittest
from pathlib import Path

from euterpe.blake_corpus import (
    DEFAULT_CORPUS,
    load_corpus,
    normalise_token,
    passage,
    validate_tokens,
    vocabulary,
)


@contextmanager
def _temporary_directory():
    temp_root = Path(__file__).resolve().parents[1] / "tmp"
    created_root = not temp_root.exists()
    temp_root.mkdir(exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=temp_root) as directory:
            yield directory
    finally:
        if created_root:
            temp_root.rmdir()


class BlakeCorpusTests(unittest.TestCase):
    def setUp(self):
        self.corpus = load_corpus()

    def test_corpus_loads_and_contains_initial_passages(self):
        self.assertEqual(self.corpus["schema"], "euterpe.blake-corpus/1")
        expected = {
            "auguries-of-innocence", "the-tyger", "the-sick-rose", "london",
            "a-poison-tree", "proverbs-of-hell", "the-mental-traveller",
        }
        self.assertTrue(expected.issubset({p["id"] for p in self.corpus["passages"]}))
        self.assertEqual(passage(self.corpus, "the-tyger")["title"], "The Tyger")
        self.assertEqual(DEFAULT_CORPUS.name, "corpus.json")

    def test_provenance_is_present_and_passages_are_traceable(self):
        sources = {entry["source_id"]: entry for entry in self.corpus["provenance"]}
        self.assertTrue(all(entry.get("url") for entry in sources.values()))
        self.assertTrue(all(item["source_id"] in sources for item in self.corpus["passages"]))
        self.assertTrue(all(entry["retrieved"] == "2026-12-07" for entry in sources.values()))
        self.assertEqual(len(passage(self.corpus, "proverbs-of-hell")["lines"]), 69)

    def test_tyger_phrase_and_confirmed_cutup_tokens_are_valid(self):
        self.assertEqual(validate_tokens("Tyger Tyger burning bright", self.corpus), [])
        self.assertEqual(validate_tokens("burning sand / the fearful hour", self.corpus), [])

    def test_invented_words_are_rejected(self):
        self.assertEqual(
            validate_tokens("quantum algorithm", self.corpus),
            ["quantum", "algorithm"],
        )

    def test_punctuation_case_and_apostrophe_normalisation(self):
        self.assertEqual(normalise_token("“ENSLAV’D,”"), "enslav'd")
        self.assertEqual(
            validate_tokens(["TYGER!", "BURNING,", "bright."], self.corpus), []
        )

    def test_duplicate_ids_are_rejected(self):
        duplicate = {
            "schema": "euterpe.blake-corpus/1",
            "provenance": [{"source_id": "src"}],
            "passages": [
                {"id": "same-id", "source_id": "src", "lines": ["word"]},
                {"id": "same-id", "source_id": "src", "lines": ["another"]},
            ],
        }
        with _temporary_directory() as directory:
            path = Path(directory) / "duplicate.json"
            path.write_text(json.dumps(duplicate), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate passage id"):
                load_corpus(path)

    def test_corpus_size_limit(self):
        with _temporary_directory() as directory:
            path = Path(directory) / "large.json"
            path.write_bytes(b" " * (512 * 1024 + 1))
            with self.assertRaisesRegex(ValueError, "512 KiB"):
                load_corpus(path)


if __name__ == "__main__":
    unittest.main()
