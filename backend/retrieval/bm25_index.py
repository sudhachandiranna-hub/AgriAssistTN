
from __future__ import annotations

from rank_bm25 import BM25Okapi

from backend.retrieval.text_normalize import tokenize_for_bm25


def _tokenize(text: str) -> list[str]:
    """Normalize (lowercase, strip caps/punctuation) then drop English
    stopwords -- see text_normalize.tokenize_for_bm25. Still no stemming,
    that's still out of scope here, but stopwords had to go: "the",
    "is", "for" etc. show up in nearly every chunk regardless of topic,
    so leaving them in let almost any query look like a keyword match
    on almost any scheme. Same function tokenizes the corpus (once, at
    startup) and every query, so both sides are always normalized the
    same way."""
    return tokenize_for_bm25(text)


class BM25Index:
    """Exact-keyword ranking over the chunk corpus."""

    def __init__(self, chunks: list[dict]) -> None:
        self._chunks = chunks
        tokenized_corpus = [_tokenize(c["text"]) for c in chunks]
        self._bm25 = BM25Okapi(tokenized_corpus)

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        """Return the top_k chunks ranked by BM25 keyword-overlap score."""
        scores = self._bm25.get_scores(_tokenize(query))
        ranked_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        results = []
        for idx in ranked_indices[:top_k]:
            result = dict(self._chunks[idx])
            result["score"] = float(scores[idx])
            results.append(result)
        return results
