"""
 cross-encoder reranker.

 A cross-encoder does exactly compares  (query, chunk) as
one joined input and outputs a direct relevance score. That's far more
accurate - model used - cross-encoder/mmarco-mMiniLMv2-L12-H384-v1
"""
from __future__ import annotations

import os

# sentence-transformers (via huggingface_hub) checks the Hub over the
# network for a newer version of the model on every single load, even
# when the model is already fully cached on disk -- if that network
# check is slow, every app launch silently pays for it before falling
# back to the local cache anyway. Setting these BEFORE the
# sentence_transformers import skips that check entirely and loads
# straight from the local cache (~/.cache/huggingface).
# setdefault, not a hard override -- if you ever need to pull a NEW
# model that isn't cached yet, unset these two env vars first (offline
# mode + an uncached model = a hard failure, not a slow download).
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import math

from sentence_transformers import CrossEncoder

RERANKER_MODEL = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"


class Reranker:
    """Re-scores a shortlist of chunks against a query using a
    cross-encoder, for higher precision than the bi-encoder/BM25 scores
    that produced the shortlist."""

    def __init__(self, model: str = RERANKER_MODEL) -> None:
        self._model = CrossEncoder(model)

    def rerank(self, query: str, chunks: list[dict], top_k: int = 5) -> list[dict]:
        """Score every chunk against the query jointly, return the
        top_k re-sorted by that score (highest relevance first)."""
        pairs = [(query, chunk["text"]) for chunk in chunks]
        raw_scores = self._model.predict(pairs)
        for chunk, raw_score in zip(chunks, raw_scores):
            # the model outputs a raw logit; sigmoid maps it to a 0-1
            # relevance probability, which is easier to reason about
            chunk["rerank_score"] = float(1 / (1 + math.exp(-raw_score)))
        return sorted(chunks, key=lambda c: c["rerank_score"], reverse=True)[:top_k]
