
from __future__ import annotations

from openai import OpenAI

from backend.config import settings

EMBEDDING_MODEL = "text-embedding-3-large"
EMBEDDING_DIM = 3072  # native output size of text-embedding-3-large


class Embedder:

    def __init__(self, model: str = EMBEDDING_MODEL) -> None:
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not set. Add it to your .env file.")
        client = OpenAI(api_key=settings.openai_api_key)
  
        if settings.langchain_tracing_v2:
            from langsmith.wrappers import wrap_openai

            client = wrap_openai(client)
        self._client = client
        self._model = model

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        response = self._client.embeddings.create(model=self._model, input=texts)
        return [item.embedding for item in response.data]

    def embed_one(self, text: str) -> list[float]:
        """Convenience for embedding a single string (e.g. a user query)."""
        return self.embed([text])[0]
