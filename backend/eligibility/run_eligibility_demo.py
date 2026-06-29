
from __future__ import annotations

import json
from pathlib import Path

from backend.eligibility.checker import EligibilityChecker, FarmerProfile, Verdict

CHUNKS_PATH = Path("data/processed/chunks.jsonl")


def _load_chunks() -> list[dict]:
    return [json.loads(line) for line in CHUNKS_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]


def demo_eligibility(chunks: list[dict]) -> None:
    eligibility_chunks = [c for c in chunks if c["field_type"] == "eligibility"]
    checker = EligibilityChecker()

    profiles = {
        "md example 1 -- Erode groundnut woman farmer, 3 acres": FarmerProfile(
            district="Erode", crop="groundnut", gender="female", land_size_acres=3
        ),
        "md example 2 -- Coimbatore paddy woman farmer, 2 acres": FarmerProfile(
            district="Coimbatore", crop="paddy", gender="female", land_size_acres=2
        ),
    }

    for label, profile in profiles.items():
        print(f"\n=== Eligibility for: {label} ===")
        results = checker.check_all(profile, eligibility_chunks)
        counts = {v: 0 for v in Verdict}
        for r in results:
            counts[r.verdict] += 1
        print(
            f"  {counts[Verdict.ELIGIBLE]} eligible, "
            f"{counts[Verdict.NOT_ELIGIBLE]} not eligible, "
            f"{counts[Verdict.UNCERTAIN]} uncertain (of {len(results)} schemes checked)"
        )
        shown = 0
        for r in results:
            if r.verdict == Verdict.ELIGIBLE and r.matched and shown < 3:
                print(f"  [ELIGIBLE] {r.scheme_name} -- {r.matched[0]}")
                shown += 1
        for r in results:
            if r.verdict == Verdict.NOT_ELIGIBLE:
                print(f"  [NOT ELIGIBLE] {r.scheme_name} -- {r.blocked_by[0]}")


def main() -> None:
    chunks = _load_chunks()
    demo_eligibility(chunks)


if __name__ == "__main__":
    main()
