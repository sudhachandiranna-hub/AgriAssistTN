from __future__ import annotations

import time
from typing import TYPE_CHECKING

from langsmith import traceable

from backend.embeddings.embedder import Embedder
from backend.retrieval.bm25_index import BM25Index
from backend.retrieval.text_normalize import normalize_text, tokenize_for_bm25
from backend.vectorstore.store import VectorStore

if TYPE_CHECKING:
   
    from backend.reranker.reranker import Reranker

def _drop_self(inputs: dict) -> dict:
    """process_inputs hook for @traceable on instance methods -- keeps the
    bulky/non-serializable `self` (holds the FAISS index, BM25 index, etc.)
    out of the logged trace input."""
    return {k: v for k, v in inputs.items() if k != "self"}


RRF_K = 60  # standard constant from the original RRF paper -- dampens
            # how much being rank 1 vs rank 2 matters, so one retriever
            # can't dominate purely by placing a chunk first.


def _diversify(chunks: list[dict], top_k: int, max_per_scheme: int) -> list[dict]:
    selected: list[dict] = []
    counts: dict[str, int] = {}
    for chunk in chunks:
        sid = chunk["scheme_id"]
        if counts.get(sid, 0) >= max_per_scheme:
            continue
        selected.append(chunk)
        counts[sid] = counts.get(sid, 0) + 1
        if len(selected) == top_k:
            break
    return selected


def _reciprocal_rank_fusion(*ranked_lists: list[dict], k: int = RRF_K) -> list[dict]:
    fused_scores: dict[str, float] = {}
    chunk_by_id: dict[str, dict] = {}
    for ranked_list in ranked_lists:
        for rank, chunk in enumerate(ranked_list, start=1):
            chunk_id = chunk["chunk_id"]
            fused_scores[chunk_id] = fused_scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
            chunk_by_id[chunk_id] = chunk
    ranked_ids = sorted(fused_scores, key=lambda cid: fused_scores[cid], reverse=True)
    return [{**chunk_by_id[cid], "rrf_score": fused_scores[cid]} for cid in ranked_ids]


class HybridRetriever:

    def __init__(
        self,
        vector_store: VectorStore,
        bm25_index: BM25Index,
        embedder: Embedder,
        reranker: "Reranker | None" = None,
    ) -> None:
        self._vector_store = vector_store
        self._bm25_index = bm25_index
        self._embedder = embedder
        self._reranker = reranker

    @traceable(name="hybrid_retrieve", run_type="retriever", process_inputs=_drop_self)
    def retrieve(
        self,
        query: str,
        top_k: int = 8,
        candidate_pool: int = 30,
        rerank_pool: int = 12,
        max_per_scheme: int = 2,
    ) -> list[dict]:

        t0 = time.perf_counter()
        query_vector = self._embedder.embed_one(normalize_text(query))
        t1 = time.perf_counter()
        semantic_results = self._vector_store.search(query_vector, top_k=candidate_pool)
        t2 = time.perf_counter()
        keyword_results = self._bm25_index.search(query, top_k=candidate_pool)
        t3 = time.perf_counter()
        fused = _reciprocal_rank_fusion(semantic_results, keyword_results)
        t4 = time.perf_counter()
        print(
            f"[timing]   embed_query: {t1 - t0:.3f}s | faiss_search: {t2 - t1:.3f}s | "
            f"bm25_search: {t3 - t2:.3f}s | rrf_fuse: {t4 - t3:.3f}s"
        )

        if self._reranker is None:
            return _diversify(fused, top_k, max_per_scheme)

        pool = fused[:rerank_pool]
        t5 = time.perf_counter()
        reranked = self._reranker.rerank(query, pool, top_k=len(pool))
        t6 = time.perf_counter()
       
        return _diversify(reranked, top_k, max_per_scheme)

    @traceable(name="browse_matches", run_type="retriever", process_inputs=_drop_self)
    def browse_matches(self, query: str, max_results: int = 30) -> list[dict]:
        t0 = time.perf_counter()
        query_terms = set(tokenize_for_bm25(query))
        min_overlap = 1 if len(query_terms) <= 1 else max(2, (len(query_terms) + 1) // 2)

        ranked = self._bm25_index.search(query, top_k=10_000)
        best_by_scheme: dict[str, dict] = {}
        for chunk in ranked:
            if chunk["score"] <= 0:
                continue
            overlap = len(query_terms & set(tokenize_for_bm25(chunk["text"])))
            if overlap < min_overlap:
                continue
            sid = chunk["scheme_id"]
            if sid not in best_by_scheme or chunk["score"] > best_by_scheme[sid]["score"]:
                best_by_scheme[sid] = chunk
        ranked_schemes = sorted(best_by_scheme.values(), key=lambda c: c["score"], reverse=True)
        t1 = time.perf_counter()
        print(
            f"[timing]   browse_matches: {t1 - t0:.3f}s | "
            f"min_overlap={min_overlap} | "
            f"{len(ranked_schemes)} distinct schemes matched"
        )
        return [
            {
                "scheme_id": c["scheme_id"],
                "scheme_name": c["scheme_name"],
                "source_url": c.get("source_url", ""),
                "matched_field": c["field_type"],
                "score": c["score"],
            }
            for c in ranked_schemes[:max_results]
        ]
