
from __future__ import annotations

import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

from langsmith import traceable
from langsmith.run_helpers import get_current_run_tree

from backend.embeddings.embedder import Embedder
from backend.eligibility.checker import EligibilityChecker, FarmerProfile, Verdict
from backend.rag.answer_generator import AnswerGenerator
from backend.rag.context_compressor import compress_context
from backend.rag.language import Language, detect_language
from backend.rag.memory import ConversationMemory
from backend.rag.metadata_extractor import extract_profile
from backend.rag.query_rewriter import QueryRewriter
from backend.rag.translator import Translator
from backend.reranker.reranker import Reranker
from backend.retrieval.bm25_index import BM25Index
from backend.retrieval.hybrid import HybridRetriever
from backend.vectorstore.store import VectorStore


@contextmanager
def _timed(label: str, timings: dict):
    """Times one stage, prints it immediately, and records it into the
    shared timings dict for this call to run()."""
    start = time.perf_counter()
    try:
        yield
    finally:
        elapsed = time.perf_counter() - start
        timings[label] = elapsed


def _drop_self(inputs: dict) -> dict:
    return {k: v for k, v in inputs.items() if k != "self"}


@dataclass
class PipelineResult:
    language: Language
    rewritten_query: str
    profile: FarmerProfile
    retrieved_chunks: list[dict]
    answer: str
    all_matches: list[dict] = field(default_factory=list)
    timings: dict = field(default_factory=dict)


class RAGPipeline:
    def __init__(self, chunks: list[dict], index_dir: Path) -> None:
        # Debugging the >40s app-launch report (2026-06-29): every one of
        # these is constructed once, synchronously, before the UI can
        # render. Timed individually (same _timed() pattern as run() below)
        # to find out which one actually owns the 40s instead of guessing.
        # Remove this instrumentation once the slow stage is confirmed.
        init_timings: dict[str, float] = {}

        self._eligibility_text_by_scheme = {
            c["scheme_id"]: c["text"] for c in chunks if c["field_type"] == "eligibility"
        }
        with _timed("init_checker", init_timings):
            self._checker = EligibilityChecker()

        with _timed("init_bm25", init_timings):
            self._bm25 = BM25Index(chunks)

        with _timed("init_vectorstore_load", init_timings):
            self._store = VectorStore.load(index_dir)

        with _timed("init_embedder", init_timings):
            self._embedder = Embedder()

        with _timed("init_reranker", init_timings):
            self._reranker = Reranker()

        with _timed("init_retriever", init_timings):
            self._retriever = HybridRetriever(self._store, self._bm25, self._embedder, reranker=self._reranker)

        with _timed("init_rewriter", init_timings):
            self._rewriter = QueryRewriter()

        with _timed("init_answer_generator", init_timings):
            self._answer_generator = AnswerGenerator()

        with _timed("init_translator", init_timings):
            self._translator = Translator()

       

    @traceable(name="eligibility_filter", run_type="tool", process_inputs=_drop_self)
    def _drop_ineligible(self, chunks: list[dict], profile: FarmerProfile) -> list[dict]:
        kept = []
        for c in chunks:
            eligibility_text = self._eligibility_text_by_scheme.get(c["scheme_id"], "")
            if not eligibility_text:
                kept.append(c)
                continue
            result = self._checker.check(profile, c["scheme_id"], c["scheme_name"], eligibility_text)
            if result.verdict != Verdict.NOT_ELIGIBLE:
                kept.append(c)
        return kept

    @traceable(name="rag_pipeline_run", run_type="chain", process_inputs=_drop_self)
    def run(self, raw_query: str, memory: ConversationMemory | None = None, top_k: int = 8) -> PipelineResult:
        memory = memory if memory is not None else ConversationMemory()
        timings: dict[str, float] = {}

        with _timed("language_detect", timings):
            language = detect_language(raw_query)

        with _timed("query_rewrite", timings):
            rewritten = self._rewriter.rewrite(raw_query, language, history=memory.history_text())

        with _timed("profile_extract", timings):
            memory.merge_profile(extract_profile(rewritten))
            profile = memory.profile  # carries forward facts from earlier turns

        run_tree = get_current_run_tree()
        if run_tree is not None:
            run_tree.metadata.update(
                {
                    "language": language.value,
                    "rewritten_query": rewritten,
                    "district": profile.district or None,
                    "crop": profile.crop or None,
                    "land_size_acres": profile.land_size_acres,
                }
            )
            run_tree.tags = list({*(run_tree.tags or []), language.value})

        with _timed("hybrid_retrieve", timings):
            # BM25 + FAISS -> RRF -> reranker, all inside this one call.
            # See backend/retrieval/hybrid.py for the embed/faiss/bm25/
            # rrf/rerank sub-timings it prints.
            top_chunks = self._retriever.retrieve(rewritten, top_k=top_k)

        with _timed("browse_matches", timings):
            # Separate, uncapped, eligibility-UNFILTERED keyword sweep --
            # the transparent "every scheme containing these words, with a
            # source link" list. Deliberately not folded into top_chunks:
            # eligibility filtering and the reranker's precision are
            # exactly what would shrink this back down to a curated few,
            # defeating the reason this list exists (see hybrid.py's
            # browse_matches() docstring).
            all_matches = self._retriever.browse_matches(rewritten)

        with _timed("eligibility_filter", timings):
            eligible_chunks = self._drop_ineligible(top_chunks, profile)

        with _timed("context_compress", timings):
            context = compress_context(eligible_chunks)

        with _timed("answer_generate", timings):
            answer = self._answer_generator.generate(rewritten, context, profile)

        if language != Language.ENGLISH:
            with _timed("tamil_translate", timings):
                answer = self._translator.translate_to_tamil(answer)

        memory.add_turn(query=raw_query, rewritten_query=rewritten, answer=answer)
        
        return PipelineResult(
            language=language,
            rewritten_query=rewritten,
            profile=profile,
            retrieved_chunks=eligible_chunks,
            answer=answer,
            all_matches=all_matches,
            timings=timings,
        )
