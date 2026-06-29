
from __future__ import annotations

import json
from pathlib import Path

from backend.embeddings.embedder import EMBEDDING_DIM, Embedder
from backend.vectorstore.store import VectorStore

CHUNKS_PATH = Path("data/processed/chunks.jsonl")
INDEX_DIR = Path("data/vectorstore")
BATCH_SIZE = 50  # one OpenAI call per 50 chunks -- keeps each request small


def main() -> None:
    lines = CHUNKS_PATH.read_text(encoding="utf-8").splitlines()
    chunks = [json.loads(line) for line in lines if line.strip()]
    print(f"loaded {len(chunks)} chunks from {CHUNKS_PATH}")

    embedder = Embedder()
    store = VectorStore(dim=EMBEDDING_DIM)

    for start in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[start : start + BATCH_SIZE]
        texts = [c["text"] for c in batch]
        vectors = embedder.embed(texts)
        metadata = [
            {
                "chunk_id": c["chunk_id"],
                "scheme_id": c["scheme_id"],
                "scheme_name": c["scheme_name"],
                "field_type": c["field_type"],
                "text": c["text"],
                "source_url": c["source_url"],
            }
            for c in batch
        ]
        store.add(vectors, metadata)
        print(f"embedded {min(start + BATCH_SIZE, len(chunks))}/{len(chunks)}")

    store.save(INDEX_DIR)
    print(f"saved index -> {INDEX_DIR}/index.faiss + {INDEX_DIR}/metadata.json")


if __name__ == "__main__":
    main()
