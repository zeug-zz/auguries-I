"""Load and validate the local, provenance-bearing Blake text corpus."""

import json
import re
import unicodedata
from pathlib import Path


DEFAULT_CORPUS = Path(__file__).resolve().parent.parent / "assets" / "blake" / "corpus.json"
SCHEMA = "euterpe.blake-corpus/1"
_TOKEN_RE = re.compile(r"[^\W_]+(?:['’ʼ-][^\W_]+)*", re.UNICODE)


def _strip_punctuation(value):
    start, end = 0, len(value)
    while start < end and unicodedata.category(value[start]).startswith("P"):
        start += 1
    while end > start and unicodedata.category(value[end - 1]).startswith("P"):
        end -= 1
    return value[start:end]


def normalise_token(token):
    """Lowercase a token, normalising apostrophes and edge punctuation."""
    if not isinstance(token, str):
        raise TypeError("token must be a string")
    token = token.replace("’", "'").replace("ʼ", "'")
    return _strip_punctuation(token).lower()


def load_corpus(path=DEFAULT_CORPUS):
    """Load a corpus JSON file and strictly validate its required structure."""
    path = Path(path)
    if path.stat().st_size > 512 * 1024:
        raise ValueError("Blake corpus exceeds 512 KiB")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read Blake corpus: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ValueError(f"corpus schema must be {SCHEMA}")
    provenance = data.get("provenance")
    passages = data.get("passages")
    if not isinstance(provenance, list) or not isinstance(passages, list):
        raise ValueError("corpus provenance and passages must be lists")
    source_ids = set()
    for source in provenance:
        if not isinstance(source, dict) or not isinstance(source.get("source_id"), str):
            raise ValueError("each provenance entry needs a source_id")
        if source["source_id"] in source_ids:
            raise ValueError(f"duplicate source_id: {source['source_id']}")
        source_ids.add(source["source_id"])
    passage_ids = set()
    for item in passages:
        if not isinstance(item, dict):
            raise ValueError("each passage must be an object")
        pid = item.get("id")
        if not isinstance(pid, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", pid):
            raise ValueError(f"invalid passage id: {pid!r}")
        if pid in passage_ids:
            raise ValueError(f"duplicate passage id: {pid}")
        passage_ids.add(pid)
        if item.get("source_id") not in source_ids:
            raise ValueError(f"passage {pid} has no matching provenance")
        lines = item.get("lines")
        if not isinstance(lines, list) or not lines or any(
            not isinstance(line, str) or not line.strip() for line in lines
        ):
            raise ValueError(f"passage {pid} must have non-empty string lines")
    return data


def vocabulary(corpus):
    """Return the normalized word vocabulary represented in a corpus."""
    words = set()
    for item in corpus["passages"]:
        for line in item["lines"]:
            words.update(normalise_token(token) for token in _TOKEN_RE.findall(line))
    return frozenset(word for word in words if word)


def validate_tokens(text_or_tokens, corpus):
    """Return proposed tokens that do not occur in the corpus vocabulary."""
    if isinstance(text_or_tokens, str):
        tokens = _TOKEN_RE.findall(text_or_tokens)
    else:
        tokens = list(text_or_tokens)
    allowed = vocabulary(corpus)
    return [token for token in tokens if normalise_token(token) not in allowed]


def passage(corpus, id):
    """Return the passage with *id*, or raise KeyError if it is absent."""
    for item in corpus["passages"]:
        if item["id"] == id:
            return item
    raise KeyError(id)
