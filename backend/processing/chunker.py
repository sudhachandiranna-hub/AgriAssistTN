from __future__ import annotations

from backend.processing.schemas import FieldType, SchemeChunk, SchemeRecord

# field_type -> (attribute on SchemeRecord, human label used in the chunk text)
_FIELD_MAP: dict[FieldType, tuple[str, str]] = {
    FieldType.OVERVIEW: ("overview", "Overview"),
    FieldType.ELIGIBILITY: ("eligibility", "Eligibility"),
    FieldType.BENEFITS: ("benefits", "Benefits"),
    FieldType.FUNDING: ("funding", "Funding"),
    FieldType.DOCUMENTS: ("documents", "Required Documents"),
    FieldType.DISTRICTS: ("districts", "Districts Covered"),
    FieldType.APPLICATION: ("application_process", "Application Process"),
    FieldType.CONTACT: ("contact", "Contact / Office"),
}


def chunk_scheme(record: SchemeRecord) -> list[SchemeChunk]:

    chunks: list[SchemeChunk] = []

    for field_type, (attr_name, label) in _FIELD_MAP.items():
        raw_text = (getattr(record, attr_name) or "").strip()
        if not raw_text:
            continue

        chunk_text = f"{label} — {record.scheme_name}: {raw_text}"

        chunks.append(
            SchemeChunk(
                chunk_id=f"{record.scheme_id}__{field_type.value}",
                scheme_id=record.scheme_id,
                scheme_name=record.scheme_name,
                field_type=field_type,
                text=chunk_text,
                source_url=record.source_url,
                metadata={"department": record.department},
            )
        )

    return chunks


def chunk_schemes(records: list[SchemeRecord]) -> list[SchemeChunk]:
    """Batch helper -- used by run_chunking.py."""
    all_chunks: list[SchemeChunk] = []
    for record in records:
        all_chunks.extend(chunk_scheme(record))
    return all_chunks
