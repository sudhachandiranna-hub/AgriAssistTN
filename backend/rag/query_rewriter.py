
from __future__ import annotations

from langchain_openai import ChatOpenAI

from backend.config import settings
from backend.rag.language import Language

CHAT_MODEL = "gpt-4o-mini"

_SYSTEM_PROMPT = (
    "You rewrite farmer queries for a Tamil Nadu agriculture scheme "
    "search engine. If the query is in Tamil, translate it to English. "
    "Expand short or vague queries into a clear, complete question. "
    "If conversation history is given and the query refers back to it "
    "(e.g. 'which one', 'that scheme', 'what about that'), resolve the "
    "reference using the history so the rewritten query stands alone "
    "without needing the history. Keep crop names, place names, and "
    "numbers exact. Reply with only the rewritten query and nothing else."
)


class QueryRewriter:
    def __init__(self, model: str = CHAT_MODEL) -> None:
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not set. Add it to your .env file.")
        self._llm = ChatOpenAI(model=model, temperature=0, api_key=settings.openai_api_key)

    def rewrite(self, query: str, language: Language, history: str = "") -> str:
        human = f"Query ({language.value}): {query}"
        if history:
            human = f"Conversation so far:\n{history}\n\n{human}"

        messages = [
            ("system", _SYSTEM_PROMPT),
            ("human", human),
        ]
        response = self._llm.invoke(messages)
        return response.content.strip()