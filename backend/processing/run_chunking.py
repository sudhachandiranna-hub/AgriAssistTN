
from __future__ import annotations

import argparse
import json
from pathlib import Path

from backend.processing.chunker import chunk_scheme
from backend.processing.schemas import SchemeRecord

_TN_GOV_RAW_MARKERS = ("Scheme Title/Name", "Description")


def _record_from_item(item: dict) -> SchemeRecord:
    if any(marker in item for marker in _TN_GOV_RAW_MARKERS):
        return SchemeRecord.from_tn_gov_raw(item)
    return SchemeRecord.from_dict(item)


def _load_records(path: Path) -> list:
    raw = json.loads(path.read_text(encoding="utf-8"))
    items = raw if isinstance(raw, list) else [raw]
    return [_record_from_item(item) for item in items]


def _iter_json_files(input_path: Path) -> list:
    if input_path.is_file():
        return [input_path]
    return sorted(input_path.glob("*.json"))


def run(input_path: Path, output_path: Path) -> int:
    json_files = _iter_json_files(input_path)
    if not json_files:
        raise FileNotFoundError(
            f"No .json scheme files found at {input_path}. Point --input at "
            "tests/backend/fixtures/sample_schemes to test with sample data."
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    with output_path.open("w", encoding="utf-8") as out_f:
        for path in json_files:
            for record in _load_records(path):
                for chunk in chunk_scheme(record):
                    out_f.write(json.dumps(chunk.to_dict(), ensure_ascii=False) + "\n")
                    total += 1
    return total


def main() -> None:
    parser = argparse.ArgumentParser(
        description="chunk scheme JSON into field-aware chunks (JSONL output)."
    )
    parser.add_argument("--input", type=Path, default=Path("data/raw/tn_agri_schemes.json"))
    parser.add_argument("--output", type=Path, default=Path("data/processed/chunks.jsonl"))
    args = parser.parse_args()

    total = run(args.input, args.output)
    print(f"{total} chunks written: {args.input} -> {args.output}")


if __name__ == "__main__":
    main()
