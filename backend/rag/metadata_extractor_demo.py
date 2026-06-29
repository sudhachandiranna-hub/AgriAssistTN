
from __future__ import annotations

from backend.rag.metadata_extractor import extract_profile

SAMPLE_QUERIES = [
    "I have 2 acres of paddy land in Coimbatore, what subsidy can I get?",
    "I am a woman farmer with 2 acres in Erode growing groundnut.",
    "What are the details and eligibility criteria for the seed subsidy scheme in Tamil Nadu?",
    "I have 1.5 hectares in Salem and grow maize.",
]


def main() -> None:
    for query in SAMPLE_QUERIES:
        profile = extract_profile(query)
        print(f"\nquery: {query}")
        print(
            f"  district={profile.district!r} crop={profile.crop!r} "
            f"gender={profile.gender!r} land_size_acres={profile.land_size_acres}"
        )


if __name__ == "__main__":
    main()