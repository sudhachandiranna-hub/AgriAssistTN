from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

import streamlit as st

from backend.rag.memory import ConversationMemory

# RAGPipeline pulls in reranker.py -> sentence_transformers -> transformers ->
# torch, plus langchain (answer_generator/translator/query_rewriter) and faiss
# -- on a cold Windows venv that's 20-40s of pure import time (measured
# 2026-06-29: torch alone 6.6s, the rest of that chain 18.6s). This module
# used to import RAGPipeline at the top, so EVERY caller of get_memory() --
# right_panel.py included -- paid that whole tax just to get a dataclass.
# Worse: Streamlit's autoreloader re-executes this top-level code on every
# file save during development, so it wasn't a one-time cost, it was a
# per-save cost. Deferring it into get_pipeline() means the import only
# fires the first time a query actually runs (already gated behind
# st.cache_resource, so it still only pays once per server process) --
# everything else (header, sidebar, profile card, conversation history)
# renders without waiting on it.
if TYPE_CHECKING:
    from backend.rag.pipeline import RAGPipeline, PipelineResult

CHUNKS_PATH = Path("data/processed/chunks.jsonl")
INDEX_DIR = Path("data/vectorstore")


@st.cache_resource(show_spinner=False)
def get_pipeline() -> "RAGPipeline":
    from backend.rag.pipeline import RAGPipeline

    chunks = [json.loads(line) for line in CHUNKS_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    return RAGPipeline(chunks, INDEX_DIR)


def get_memory() -> ConversationMemory:
    if "rag_memory" not in st.session_state:
        st.session_state["rag_memory"] = ConversationMemory()
    return st.session_state["rag_memory"]


def ask(raw_query: str) -> "PipelineResult":
    return get_pipeline().run(raw_query, memory=get_memory())