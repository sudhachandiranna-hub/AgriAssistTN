
from __future__ import annotations

from langchain_openai import ChatOpenAI

from backend.config import settings

CHAT_MODEL = "gpt-4o-mini"

_SYSTEM_PROMPT = (
    "Translate the following agriculture scheme answer into natural, "
    "fluent Tamil that a farmer would actually speak and understand. "
    "Keep scheme names, numbers, and place names accurate. Reply with "
    "only the Tamil translation, nothing else."
)


class Translator:
    def __init__(self, model: str = CHAT_MODEL) -> None:
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not set. Add it to your .env file.")
        self._llm = ChatOpenAI(model=model, temperature=0, api_key=settings.openai_api_key)

    def translate_to_tamil(self, english_text: str) -> str:
        response = self._llm.invoke([
            ("system", _SYSTEM_PROMPT),
            ("human", english_text),
        ])
        return response.content.strip()