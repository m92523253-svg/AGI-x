#!/usr/bin/env python3
"""Run a reproducible multi-seed PROMETHEUS unknown-universe campaign."""
from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agix_xat.prometheus.discovery import run_affine_discovery
from agix_xat.prometheus.genomes import SQLiteGenomeRegistry
from agix_xat.prometheus.mechanisms import MechanismCompiler
from agix_xat.prometheus.worlds import Action, WorldKind, build_world


def seal(value: dict) -> dict:
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    value["artifact_sha256"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return value


def run_seed(seed: int, root: Path) -> dict:
    database = root / f"genomes-{seed}.sqlite3"
    registry = SQLiteGenomeRegistry(database)
    bundle = build_world(WorldKind.ARITHMETIC, seed)
    outcome = run_affine_discovery(
        bundle, registry, genome_id=f"prometheus-affine-{seed}", environment_seed=seed
    )
    registry.close()

    # Reopen persistence in a fresh session and replay on previously unseen inputs.
    recovered = SQLiteGenomeRegistry(database)
    genome = recovered.get(f"prometheus-affine-{seed}")
    if genome is None:
        raise RuntimeError(f"verified genome missing after restart for seed {seed}")
    fresh = build_world(WorldKind.ARITHMETIC, seed)
    compiler = MechanismCompiler()
    replay_inputs = (101, -103, 211, -307)
    replay = []
    for x in replay_inputs:
        observation = fresh.session.perform(Action("query", {"x": x}))
        predicted = compiler.execute(genome.program, {"x": x})
        replay.append({
            "input": x,
            "predicted": predicted,
            "observed": dict(observation.output),
            "passed": predicted == dict(observation.output),
        })
    recovered.close()

    # No-genome control must rediscover from a fresh session; it receives no CSG.
    control = build_world(WorldKind.ARITHMETIC, seed)
    from agix_xat.prometheus.discovery import AgentWorldView, _discover_from_view
    control_trace = _discover_from_view(AgentWorldView.from_session(control.session))
    return seal({
        "seed": seed,
        "discovery": outcome.report,
        "persistence": {
            "registry_closed_and_reopened": True,
            "recovered_status": genome.verification_status.value,
            "fresh_session_replay": replay,
            "fresh_session_replay_score": sum(item["passed"] for item in replay) / len(replay),
        },
        "no_genome_rediscovery_control": {
            "condition": "fresh session with no stored genome",
            "status": control_trace.status,
            "discovery_queries": len(control_trace.records),
            "discovered": control_trace.selected_hypothesis is not None,
        },
        "interpretation": (
            "Deterministic finite-hypothesis discovery and persistent mechanism reuse; "
            "not a live-model, cross-model-transfer, or general-intelligence experiment."
        ),
    })


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", default="431,503,719")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    seeds = tuple(int(item.strip()) for item in args.seeds.split(",") if item.strip())
    if not seeds or len(seeds) > 20 or len(set(seeds)) != len(seeds):
        raise SystemExit("provide 1-20 unique integer seeds")
    with tempfile.TemporaryDirectory(prefix="prometheus-discovery-") as directory:
        root = Path(directory)
        results = [run_seed(seed, root) for seed in seeds]
    artifact = seal({
        "schema": "prometheus-unknown-universe-campaign-v1",
        "seeds": list(seeds),
        "sample_size": len(results),
        "results": results,
        "aggregate": {
            "discovery_successes": sum(r["discovery"]["discovery_status"] == "DISCOVERED" for r in results),
            "verified_genomes": sum(r["discovery"].get("genome", {}).get("verification_status") == "verified" for r in results),
            "fresh_session_replay_successes": sum(r["persistence"]["fresh_session_replay_score"] == 1.0 for r in results),
        },
    })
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
