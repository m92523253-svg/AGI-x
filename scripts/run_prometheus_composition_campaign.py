#!/usr/bin/env python3
"""Run a reproducible verified-genome composition campaign."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agix_xat.prometheus.recombination_experiment import run_composition_campaign


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pairs", default="431:503,503:719,719:431")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    pairs = tuple(
        (int(left), int(right))
        for item in args.pairs.split(",")
        for left, right in (item.split(":", 1),)
    )
    if not pairs or len(pairs) > 20 or any(a == b for a, b in pairs):
        raise SystemExit("provide 1-20 distinct seed pairs")
    with tempfile.TemporaryDirectory(prefix="prometheus-composition-") as directory:
        artifact = run_composition_campaign(pairs, Path(directory) / "genomes.sqlite3")
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(artifact, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    Path(str(target) + ".sha256").write_text(
        hashlib.sha256(target.read_bytes()).hexdigest() + "  " + target.name + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(target),
        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        "aggregate": artifact["aggregate"],
    }, sort_keys=True))


if __name__ == "__main__":
    main()
