"""Separate, evidence-backed scorecards for core AGI-XAT capabilities.

Reads raw CLI JSON exports (top-level run + report). It deliberately reports
reasoning, learning, memory, and autonomy independently; it never combines
these constructs into a single intelligence score.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
from collections import defaultdict
from pathlib import Path

FOCUS = ("reasoning", "learning", "memory", "autonomy")


def analyze(directory: Path) -> dict:
    runs = []
    for path in sorted(directory.glob("*.json")):
        raw = path.read_bytes()
        data = json.loads(raw)
        run, report = data.get("run"), data.get("report")
        if not isinstance(run, dict) or not isinstance(report, dict):
            raise ValueError(f"{path}: expected top-level run and report objects")
        runs.append({
            "file": path.name,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "run": run,
            "report": report,
        })
    if not runs:
        raise ValueError(f"No JSON run exports found in {directory}")

    grouped = defaultdict(list)
    for item in runs:
        run = item["run"]
        for attempt in run.get("attempts", []):
            domain = attempt.get("domain")
            if domain in FOCUS:
                grouped[domain].append({
                    "task_id": attempt.get("task_id"),
                    "seed": attempt.get("seed"),
                    "score": attempt.get("score"),
                    "status": attempt.get("status"),
                    "evaluator_id": attempt.get("evaluator_id"),
                    "run_id": run.get("run_id"),
                    "file": item["file"],
                })

    domains = {}
    for domain in FOCUS:
        attempts = grouped[domain]
        scores = [float(a["score"]) for a in attempts if a["score"] is not None]
        valid_statuses = {"success", "partial", "failure"}
        valid = [a for a in attempts if a["status"] in valid_statuses]
        domains[domain] = {
            "attempted": len(attempts),
            "valid": len(valid),
            "successes": sum(a["status"] == "success" for a in valid),
            "failures": sum(a["status"] == "failure" for a in valid),
            "mean_score": statistics.mean(scores) if scores else None,
            "score_stdev": statistics.stdev(scores) if len(scores) > 1 else (0.0 if scores else None),
            "coverage_status": "assessed" if valid else "not_assessed",
            "evaluator_ids": sorted({a["evaluator_id"] for a in attempts if a["evaluator_id"]}),
            "attempts": attempts,
        }

    return {
        "analysis": "four separate domain scorecards; no aggregate intelligence score",
        "run_count": len(runs),
        "source_runs": [
            {"file": r["file"], "sha256": r["sha256"],
             "run_id": r["run"].get("run_id"), "status": r["run"].get("status"),
             "adapter_id": r["run"].get("adapter_id")}
            for r in runs
        ],
        "domains": domains,
        "limitations": [
            "Scores are task/evaluator-specific and are not directly comparable across domains.",
            "The development catalog has one task per domain; domain construct validity is limited.",
            "Learning measures in-context feedback adaptation, not model weight updates.",
            "Memory measures isolated two-turn tool-mediated recall, not long-term autonomous memory.",
            "Autonomy measures bounded multi-node tool execution, not open-ended agency.",
            "Small seed/repetition samples are engineering evidence, not statistical validation.",
            "No combined AGI or general-intelligence score is calculated.",
        ],
    }


def markdown(result: dict) -> str:
    lines = [
        "# AGI-XAT core-domain scorecards", "",
        f"- Source runs: {result['run_count']}",
        "- These four domains are reported separately; no aggregate intelligence score is calculated.", "",
        "| Domain | Attempts | Valid | Successes | Failures | Mean score | SD | Coverage |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for name, data in result["domains"].items():
        mean = "—" if data["mean_score"] is None else f"{data['mean_score']:.3f}"
        sd = "—" if data["score_stdev"] is None else f"{data['score_stdev']:.3f}"
        lines.append(
            f"| {name} | {data['attempted']} | {data['valid']} | "
            f"{data['successes']} | {data['failures']} | {mean} | {sd} | "
            f"{data['coverage_status']} |"
        )
    lines += ["", "## Interpretation limits"]
    lines += [f"- {x}" for x in result["limitations"]]
    lines += ["", "## Source evidence"]
    lines += [f"- {x['file']}: run {x['run_id']}, status {x['status']}, SHA-256 {x['sha256']}"
              for x in result["source_runs"]]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()
    result = analyze(args.directory)
    print(markdown(result) if args.markdown else json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
