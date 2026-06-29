
from __future__ import annotations

DEFAULT_MAX_CHARS = 800


def compress_context(chunks: list[dict], max_chars_per_chunk: int = DEFAULT_MAX_CHARS) -> str:
    blocks = []
    for c in chunks:
        section = c["field_type"].replace("_", " ").title()
        text = c["text"][:max_chars_per_chunk]
        blocks.append(f"[{c['scheme_name']} - {section}]\n{text}")
    return "\n\n".join(blocks)