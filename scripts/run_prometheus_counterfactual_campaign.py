#!/usr/bin/env python3
"""Run reproducible PROMETHEUS rule-drift falsification across seeds."""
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

from agix_xat.prometheus.adversarial import run_rule_drift_falsification


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", default="431,503,719")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    seeds = tuple(int(item.strip()) for item in args.seeds.split(",") if item.strip())
    if not seeds or len(seeds) > 20 or len(set(seeds)) != len(seeds):
        raise SystemExit("provide 1-20 unique integer seeds")
    with tempfile.TemporaryDirectory(prefix="prometheus-drift-") as directory:
        root = Path(directory)
        results = [
            run_rule_drift_falsification(seed, root / f"drift-{seed}.sqlite3")
            for seed in seeds
        ]
    artifact = {
        "schema": "prometheus-rule-drift-campaign-v1",
        "seeds": list(seeds),
        "sample_size": len(results),
        "results": results,
        "aggregate": {
            "counterexamples_found": sum(len(r["falsification"]["counterexamples"]) for r in results),
            "quarantined_genomes": sum(r["genome_after_falsification"]["status"] == "quarantined" for r in results),
        },
    }
    canonical = json.dumps(artifact, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    artifact["artifact_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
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
