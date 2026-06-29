
from __future__ import annotations

from dataclasses import dataclass, field, fields
from enum import Enum


class FieldType(str, Enum):
    """The 8 structured fields: Scheme Name -> Eligibility -> Benefits ->
    Funding -> Documents -> Districts -> Application -> Contact."""

    OVERVIEW = "overview"
    ELIGIBILITY = "eligibility"
    BENEFITS = "benefits"
    FUNDING = "funding"
    DOCUMENTS = "documents"
    DISTRICTS = "districts"
    APPLICATION = "application"
    CONTACT = "contact"


@dataclass
class SchemeRecord:

    scheme_id: str
    scheme_name: str
    source_url: str
    department: str = ""
    last_scraped: str = ""

    overview: str = ""
    eligibility: str = ""
    benefits: str = ""
    funding: str = ""
    documents: str = ""
    districts: str = ""
    application_process: str = ""
    contact: str = ""

    @classmethod
    def from_dict(cls, data: dict) -> "SchemeRecord":
        """Builds a SchemeRecord from a dict already in our shape (e.g.
        the sample fixtures). Ignores unknown keys."""
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})

    @classmethod
    def from_tn_gov_raw(cls, data: dict) -> "SchemeRecord":
        name = data.get("Scheme Title/Name") or data.get("list_name") or "Untitled Scheme"
        dept = data.get("Concerned Department", "")
        scheme_type = data.get("Scheme Type", "")
        sponsor = data.get("Sponsered By", "")

        overview_bits = [
            bit
            for bit in (
                f"a {scheme_type} scheme" if scheme_type and scheme_type.lower() != "na" else "",
                f"under {dept}" if dept else "",
                f"sponsored by {sponsor}" if sponsor and sponsor.lower() != "na" else "",
            )
            if bit
        ]
        overview = f"{name} is " + ", ".join(overview_bits) + "." if overview_bits else ""

        benefits_bits = [
            bit
            for bit in (
                data.get("Types of Benefits", ""),
                data.get("Funding Pattern", ""),
                f"Beneficiaries: {data.get('Beneficiaries')}" if data.get("Beneficiaries") else "",
            )
            if bit and str(bit).lower() != "na"
        ]
        benefits = " ".join(benefits_bits)

        return cls(
            scheme_id=str(data.get("scheme_id", "")),
            scheme_name=name,
            source_url=data.get("source_url", ""),
            department=dept,
            last_scraped=data.get("Introduced On", ""),
            overview=overview,
            eligibility=data.get("Description", ""),
            benefits=benefits,
            application_process=data.get("How To avail", ""),
        )


@dataclass
class SchemeChunk:
    """One structured, field-aware chunk -- ready for embedding."""

    chunk_id: str
    scheme_id: str
    scheme_name: str
    field_type: FieldType
    text: str
    source_url: str
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """JSON-safe dict (FieldType enum -> its string value)."""
        return {
            "chunk_id": self.chunk_id,
            "scheme_id": self.scheme_id,
            "scheme_name": self.scheme_name,
            "field_type": self.field_type.value,
            "text": self.text,
            "source_url": self.source_url,
            "metadata": self.metadata,
        }
