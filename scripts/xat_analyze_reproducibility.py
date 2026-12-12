"""Independent reproducibility analysis for archived AGI-XAT JSON run exports.

This checks repeatability of generated instances and evaluator scores. It does
not claim that stochastic model outputs should be byte-identical or that a
small sample establishes statistical reliability.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
from collections import defaultdict
from pathlib import Path


def load_runs(directory: Path):
    runs = []
    for path in sorted(directory.glob("*.json")):
        raw = path.read_bytes()
        data = json.loads(raw)
        run = data.get("run", {})
        report = data.get("report", {})
        if not run or not report:
            raise ValueError(f"{path}: expected top-level run and report objects")
        runs.append({
            "file": path.name,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "run": run,
            "report": report,
        })
    if not runs:
        raise ValueError(f"No JSON run exports found in {directory}")
    return runs


def analyze(runs):
    by_task = defaultdict(list)
    for item in runs:
        run = item["run"]
        seed_values = run.get("config", {}).get("seeds", [])
        for attempt in run.get("attempts", []):
            by_task[(attempt["task_id"], attempt["seed"])].append({
                "file": item["file"],
                "instance_hash": attempt.get("evidence", {}).get("instance_hash"),
                "score": attempt.get("score"),
                "status": attempt.get("status"),
                "evaluator_id": attempt.get("evaluator_id"),
                "output_sha256": hashlib.sha256(
                    (attempt.get("agent_output") or "").encode()
                ).hexdigest(),
            })

    rows = []
    for (task_id, seed), attempts in sorted(by_task.items()):
        hashes = {a["instance_hash"] for a in attempts}
        scores = [float(a["score"]) for a in attempts if a["score"] is not None]
        rows.append({
            "task_id": task_id,
            "seed": seed,
            "repetitions": len(attempts),
            "instance_hash_stable": len(hashes) == 1 and None not in hashes,
            "score_mean": statistics.mean(scores) if scores else None,
            "score_stdev": statistics.stdev(scores) if len(scores) > 1 else 0.0 if scores else None,
            "score_values": scores,
            "output_hashes": [a["output_sha256"] for a in attempts],
            "statuses": [a["status"] for a in attempts],
            "evaluator_ids": sorted({a["evaluator_id"] for a in attempts}),
        })

    run_metadata = [{
        "file": item["file"],
        "sha256": item["sha256"],
        "run_id": item["run"].get("run_id"),
        "status": item["run"].get("status"),
        "adapter_id": item["run"].get("adapter_id"),
        "benchmark_version": item["run"].get("benchmark_version"),
        "task_attempts": item["report"].get("task_attempts"),
        "valid_attempts": item["report"].get("valid_attempts"),
    } for item in runs]

    return {
        "analysis": "repeatability checks; not a significance test",
        "run_count": len(runs),
        "run_files": run_metadata,
        "task_seed_comparisons": rows,
        "instance_hash_stable_all": all(r["instance_hash_stable"] for r in rows),
        "comparisons_with_multiple_repetitions": sum(r["repetitions"] > 1 for r in rows),
        "identical_score_all_repetitions": sum(
            len(set(r["score_values"])) <= 1 for r in rows if r["repetitions"] > 1
        ),
        "limitations": [
            "Model output hashes are descriptive; stochastic providers may vary between runs.",
            "Stable instance hashes establish deterministic task generation, not model determinism.",
            "Three seeds and two repetitions are an engineering smoke sample, not a statistically powered study.",
            "Scores are compared only within matching task ID and seed.",
            "No cross-model ranking or AGI claim is produced.",
        ],
    }


def render_markdown(result):
    lines = [
        "# AGI-XAT reproducibility analysis",
        "",
        f"- Run exports: {result['run_count']}",
        f"- All task instance hashes stable: {result['instance_hash_stable_all']}",
        f"- Task/seed comparisons with repeats: {result['comparisons_with_multiple_repetitions']}",
        f"- Repeated comparisons with identical scores: {result['identical_score_all_repetitions']}",
        "",
        "| Task | Seed | Repeats | Instance stable | Mean score | Score SD | Statuses |",
        "|---|---:|---:|---|---:|---:|---|",
    ]
    for row in result["task_seed_comparisons"]:
        mean = "—" if row["score_mean"] is None else f"{row['score_mean']:.3f}"
        sd = "—" if row["score_stdev"] is None else f"{row['score_stdev']:.3f}"
        lines.append(
            f"| {row['task_id']} | {row['seed']} | {row['repetitions']} | "
            f"{row['instance_hash_stable']} | {mean} | {sd} | "
            f"{', '.join(row['statuses'])} |"
        )
    lines.extend(["", "## Limitations", *[f"- {item}" for item in result["limitations"]]])
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--markdown", action="store_true")
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    result = analyze(load_runs(args.directory))
    print(render_markdown(result) if args.markdown else json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
