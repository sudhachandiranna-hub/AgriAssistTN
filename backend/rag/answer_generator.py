"""
model integration and llm invoking
"""
from __future__ import annotations

from langchain_openai import ChatOpenAI

from backend.config import settings
from backend.eligibility.checker import FarmerProfile

CHAT_MODEL = "gpt-4o-mini"

_SYSTEM_PROMPT = (
    "You are an assistant explaining Tamil Nadu government agriculture "
    "schemes to farmers. Answer ONLY using the scheme information given "
    "below -- never invent a scheme, benefit, or eligibility rule that "
    "isn't in the context. If the context doesn't answer the question, "
    "say so plainly. When you state a fact, name which scheme it came "
    "from. Keep the answer practical and easy to follow in the natural language."
)


class AnswerGenerator:
    def __init__(self, model: str = CHAT_MODEL) -> None:
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not set. Add it to your .env file.")
        self._llm = ChatOpenAI(model=model, temperature=0.2, api_key=settings.openai_api_key)

    def generate(self, query: str, context: str, profile: FarmerProfile) -> str:
        profile_line = (
            f"Farmer profile -- district: {profile.district or 'unknown'}, "
            f"crop: {profile.crop or 'unknown'}, "
            f"land size: {profile.land_size_acres or 'unknown'} acres."
        )
        human_message = f"{profile_line}\n\nQuestion: {query}\n\nScheme information:\n{context}"

        response = self._llm.invoke([
            ("system", _SYSTEM_PROMPT),
            ("human", human_message),
        ])
        return response.content.strip()