
from __future__ import annotations

import json
from pathlib import Path

from backend.rag.memory import ConversationMemory
from backend.rag.pipeline import RAGPipeline

CHUNKS_PATH = Path("data/processed/chunks.jsonl")
INDEX_DIR = Path("data/vectorstore")


def main() -> None:
    chunks = [json.loads(line) for line in CHUNKS_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    pipeline = RAGPipeline(chunks, INDEX_DIR)
    memory = ConversationMemory()

    turn1 = pipeline.run(
        "நான் கோயம்புத்தூரில் 2 ஏக்கர் நிலத்தில் நெல் சாகுபடி செய்கிறேன். மானியங்கள் என்ன?",
        memory=memory,
    )
    print("=== Turn 1 ===")
    print("rewritten:", turn1.rewritten_query)
    print("profile:", turn1.profile)
    print("answer:", turn1.answer)

    turn2 = pipeline.run("அவற்றில் எது அதிக மானியம் தருகிறது?", memory=memory)
    print("\n=== Turn 2 (follow-up, district/crop NOT restated) ===")
    print("rewritten:", turn2.rewritten_query)
    print("profile (should still show Coimbatore/rice):", turn2.profile)
    print("answer:", turn2.answer)


if __name__ == "__main__":
    main()