
from __future__ import annotations

import json
from pathlib import Path

import faiss
import numpy as np


class VectorStore:
    """A FAISS index plus the chunk metadata for each vector in it."""

    def __init__(self, dim: int) -> None:
        self._dim = dim
        # IndexFlatIP = exact inner-product search. Inner product on
        # unit-length vectors IS cosine similarity -- and OpenAI's
        # embeddings are already unit-normalized, so this is exact
        # cosine similarity with no extra normalization step needed.
        self._index = faiss.IndexFlatIP(dim)
        self._metadata: list[dict] = []

    def add(self, vectors: list[list[float]], metadata: list[dict]) -> None:
        """Add a batch of vectors and their matching metadata dicts."""
        if len(vectors) != len(metadata):
            raise ValueError("vectors and metadata must be the same length")
        self._index.add(np.array(vectors, dtype="float32"))
        self._metadata.extend(metadata)

    @property
    def metadata(self) -> list[dict]:
        
        return self._metadata

    def reconstruct(self, idx: int) -> np.ndarray:
      
        return self._index.reconstruct(idx)

    def search(self, query_vector: list[float], top_k: int = 5) -> list[dict]:
        
        scores, indices = self._index.search(np.array([query_vector], dtype="float32"), top_k)
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:  # FAISS pads with -1 if fewer than top_k exist
                continue
            result = dict(self._metadata[idx])
            result["score"] = float(score)
            results.append(result)
        return results

    def save(self, dir_path: Path) -> None:
        """Persist the index (binary) and metadata (JSON) to disk."""
        dir_path.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self._index, str(dir_path / "index.faiss"))
        (dir_path / "metadata.json").write_text(
            json.dumps(self._metadata, ensure_ascii=False), encoding="utf-8"
        )

    @classmethod
    def load(cls, dir_path: Path) -> "VectorStore":
        """Load a previously saved index + metadata back into memory."""
        index = faiss.read_index(str(dir_path / "index.faiss"))
        metadata = json.loads((dir_path / "metadata.json").read_text(encoding="utf-8"))
        store = cls(dim=index.d)
        store._index = index
        store._metadata = metadata
        return store
