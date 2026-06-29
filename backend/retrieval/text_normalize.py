from __future__ import annotations

import re

_NON_WORD_CHAR = re.compile(r"[^a-z0-9\s]")
_EXTRA_WHITESPACE = re.compile(r"\s+")
_STOPWORDS = frozenset({
    "a", "an", "the", "and", "or", "of", "for", "to", "in", "on", "at",
    "is", "are", "was", "were", "be", "been", "being",
    "i", "me", "my", "you", "your", "he", "she", "it", "we", "they",
    "this", "that", "these", "those",
    "what", "which", "who", "whom", "how", "do", "does", "did",
    "can", "could", "will", "would", "should", "may", "might",
    "with", "as", "by", "from", "about", "into", "than", "then",
    "there", "here", "not", "no", "if", "so", "but",
    "scheme", "schemes", "overview", "eligibility", "benefits", "funding",
    "required", "documents", "districts", "covered", "application",
    "process", "contact", "office",
})


def normalize_text(text: str) -> str:
    lowered = text.lower()
    stripped = _NON_WORD_CHAR.sub(" ", lowered)
    return _EXTRA_WHITESPACE.sub(" ", stripped).strip()


def tokenize_for_bm25(text: str) -> list[str]:
    """normalize_text() then drop stopwords. Used for BOTH the BM25
    corpus and every BM25 query (bm25_index.py, hybrid.py's
    browse_matches) so the two sides always tokenize the same way."""
    return [tok for tok in normalize_text(text).split() if tok not in _STOPWORDS]
