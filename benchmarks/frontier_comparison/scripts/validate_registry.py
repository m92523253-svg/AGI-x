#!/usr/bin/env python3
"""Validate the frontier benchmark registry without external dependencies."""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from pathlib import Path
import sys

ALLOWED = {
    "REPRODUCIBLE",
    "PARTIALLY REPRODUCIBLE",
    "RESULTS-ONLY",
    "UNAVAILABLE",
}
REQUIRED = {
    "benchmark_id",
    "official_name",
    "version",
    "owner_or_steward",
    "model_publication_source",
    "task_access",
    "scoring_access",
    "initial_classification",
    "access_or_reproduction_notes",
}


def validate(path: Path) -> tuple[list[str], Counter[str]]:
    errors: list[str] = []
    counts: Counter[str] = Counter()
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if set(reader.fieldnames or []) != REQUIRED:
            return [f"Unexpected CSV header: {reader.fieldnames!r}"], counts
        seen: set[str] = set()
        for line_number, row in enumerate(reader, start=2):
            benchmark_id = (row.get("benchmark_id") or "").strip()
            if not benchmark_id:
                errors.append(f"line {line_number}: missing benchmark_id")
            elif benchmark_id in seen:
                errors.append(f"line {line_number}: duplicate benchmark_id {benchmark_id}")
            seen.add(benchmark_id)
            for field in REQUIRED:
                if not (row.get(field) or "").strip():
                    errors.append(f"line {line_number}: missing {field}")
            classification = (row.get("initial_classification") or "").strip()
            if classification not in ALLOWED:
                errors.append(f"line {line_number}: invalid classification {classification!r}")
            else:
                counts[classification] += 1
    if not seen:
        errors.append("registry contains no benchmark records")
    return errors, counts


def main() -> int:
    default_path = Path(__file__).resolve().parents[1] / "benchmark_registry" / "registry.csv"
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", type=Path, default=default_path)
    args = parser.parse_args()
    errors, counts = validate(args.registry)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    total = sum(counts.values())
    print(f"Validated {total} benchmark registry entries.")
    for classification in sorted(ALLOWED):
        print(f"{classification}: {counts[classification]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
