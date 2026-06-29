"""
Conversation memory: tracks the farmer profile and a short transcript
across turns so follow-up questions 
"""
from __future__ import annotations

from dataclasses import dataclass, field

from backend.eligibility.checker import FarmerProfile

MAX_TURNS_KEPT = 6  # roughly 3 question/answer pairs of context for the rewriter


@dataclass
class Turn:
    query: str
    rewritten_query: str
    answer: str


@dataclass
class ConversationMemory:
    turns: list[Turn] = field(default_factory=list)
    profile: FarmerProfile = field(default_factory=FarmerProfile)

    def merge_profile(self, new_profile: FarmerProfile) -> None:
        """New facts overwrite old ones; blank/None fields never erase
        something already known."""
        if new_profile.district:
            self.profile.district = new_profile.district
        if new_profile.crop:
            self.profile.crop = new_profile.crop
        if new_profile.gender:
            self.profile.gender = new_profile.gender
        if new_profile.land_size_acres is not None:
            self.profile.land_size_acres = new_profile.land_size_acres

    def add_turn(self, query: str, rewritten_query: str, answer: str) -> None:
        self.turns.append(Turn(query=query, rewritten_query=rewritten_query, answer=answer))
        self.turns = self.turns[-MAX_TURNS_KEPT:]

    def history_text(self) -> str:
        lines = []
        for t in self.turns:
            lines.append(f"Farmer asked: {t.rewritten_query}")
            lines.append(f"Assistant answered: {t.answer}")
        return "\n".join(lines)