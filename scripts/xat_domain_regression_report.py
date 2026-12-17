#!/usr/bin/env python3
"""Build an inspectable scorecard from frozen-task domain regression artifacts."""
from __future__ import annotations

# Preserve explicit zero-attempt preflight failures; never present them as domain scores.

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean


DEFAULT_TASKS = [
    "XAT-02-FEEDBACK-001",
    "XAT-05-CREATIVE-001",
    "XAT-06-SCIENCE-001",
    "XAT-07-AUTONOMY-001",
]
DEFAULT_SEEDS = [11, 23, 37]
DEFAULT_REPETITIONS = [1, 2]


def load_attempts(directory: Path):
    attempts = []
    run_files = sorted(directory.glob("repeat-*-seed-*.json"))
    for path in run_files:
        match = re.search(r"repeat-(\d+)-seed-(\d+)", path.name)
        if not match:
            continue
        repetition, run_seed = map(int, match.groups())
        data = json.loads(path.read_text())
        run = data.get("run", {})
        for raw in run.get("attempts", []):
            item = dict(raw)
            item["repetition"] = repetition
            item["run_seed"] = run_seed
            item["run_id"] = run.get("run_id")
            item["run_model_identities"] = run.get("config", {}).get("model_identities", [])
            attempts.append(item)
    return run_files, attempts


def attempt_model_identity(attempt):
    metadata = attempt.get("evidence", {}).get("agent_metadata", {})
    provider = metadata.get("model_provider")
    model = metadata.get("model")
    if not provider or not model:
        return None
    digest = metadata.get("model_digest")
    return f"{provider}/{model}" + (f"@{digest}" if digest else "")


def build_report(attempts, run_files, expected_tasks, seeds, repetitions):
    by_task = defaultdict(list)
    by_domain = defaultdict(list)
    fingerprints = defaultdict(lambda: defaultdict(set))
    versions = defaultdict(set)
    evaluators = defaultdict(set)
    model_identities = set()
    configured_model_identities = set()
    missing_model_identity = 0
    missing_model_digest = 0
    failure_reasons = Counter()
    sanitation = Counter()
    dropped_argument_keys = Counter()
    required_tools = Counter()

    for attempt in attempts:
        task_id = attempt.get("task_id", "unknown")
        by_task[task_id].append(attempt)
        by_domain[attempt.get("domain", "unknown")].append(attempt)
        evidence = attempt.get("evidence", {})
        fingerprints[task_id][int(attempt.get("seed", -1))].add(evidence.get("instance_hash"))
        versions[task_id].add(attempt.get("task_version"))
        evaluators[task_id].add(attempt.get("evaluator_id"))
        identity = attempt_model_identity(attempt)
        configured_model_identities.update(attempt.get("run_model_identities", []))
        if identity:
            model_identities.add(identity)
            if not attempt.get("evidence", {}).get("agent_metadata", {}).get("model_digest"):
                missing_model_digest += 1
        else:
            missing_model_identity += 1
            missing_model_digest += 1
        if attempt.get("failure_reason"):
            failure_reasons[str(attempt["failure_reason"])] += 1
        metadata = evidence.get("agent_metadata", {})
        report = metadata.get("planner_argument_sanitization") or evidence.get("planner_argument_sanitization") or {}
        sanitation[int(report.get("sanitized_nodes", 0))] += 1
        for key in report.get("dropped_argument_keys", []):
            dropped_argument_keys[str(key)] += 1
        if report.get("required_tool"):
            required_tools[str(report["required_tool"])] += 1

    expected_pairs = {(task, seed, rep) for task in expected_tasks for seed in seeds for rep in repetitions}
    observed_pairs = {
        (a.get("task_id"), int(a.get("seed", -1)), int(a.get("repetition", -1)))
        for a in attempts
    }
    missing_pairs = sorted(expected_pairs - observed_pairs)
    unexpected_pairs = sorted(observed_pairs - expected_pairs)

    task_scorecards = {}
    task_hashes_match = True
    task_versions_match = True
    task_evaluators_match = True
    repeat_stability = {}
    for task_id in expected_tasks:
        items = by_task.get(task_id, [])
        scores = [float(item.get("score", 0.0)) for item in items]
        status_counts = Counter(item.get("status", "unknown") for item in items)
        hash_ok = all(len(values) == 1 and None not in values for values in fingerprints[task_id].values())
        version_ok = len(versions[task_id]) == 1 and None not in versions[task_id]
        evaluator_ok = len(evaluators[task_id]) == 1 and None not in evaluators[task_id]
        task_hashes_match &= hash_ok
        task_versions_match &= version_ok
        task_evaluators_match &= evaluator_ok
        repeats = defaultdict(list)
        for item in items:
            repeats[int(item.get("seed", -1))].append(
                (item.get("status"), float(item.get("score", 0.0)))
            )
        stable_seeds = sum(len(set(values)) == 1 for values in repeats.values())
        repeat_stability[task_id] = {
            "stable_seed_pairs": stable_seeds,
            "seed_pairs": len(seeds),
            "stable": stable_seeds == len(seeds),
        }
        task_scorecards[task_id] = {
            "attempts": len(items),
            "mean_score": round(mean(scores), 6) if scores else 0.0,
            "full_successes": status_counts.get("success", 0),
            "status_counts": dict(sorted(status_counts.items())),
            "task_versions": sorted(str(value) for value in versions[task_id]),
            "evaluator_ids": sorted(str(value) for value in evaluators[task_id]),
            "instance_hashes_match_across_repetitions": hash_ok,
            "repeat_stability": repeat_stability[task_id],
        }

    domain_scorecards = {}
    for domain, items in sorted(by_domain.items()):
        scores = [float(item.get("score", 0.0)) for item in items]
        domain_scorecards[domain] = {
            "attempts": len(items),
            "mean_score": round(mean(scores), 6) if scores else 0.0,
            "full_successes": sum(item.get("status") == "success" for item in items),
            "status_counts": dict(sorted(Counter(item.get("status", "unknown") for item in items).items())),
        }

    expected_count = len(expected_pairs)
    integrity_passed = (
        len(attempts) == expected_count
        and not missing_pairs
        and not unexpected_pairs
        and task_hashes_match
        and task_versions_match
        and task_evaluators_match
    )
    performance_passed = all(
        card["full_successes"] == card["attempts"] for card in task_scorecards.values()
    )
    attempt_model_names = {identity.split("@", 1)[0] for identity in model_identities}
    model_name_consistent = len(attempt_model_names | configured_model_identities) <= 1
    model_digest_consistent = len(model_identities) <= 1 and missing_model_digest == 0
    return {
        "run_files": len(run_files),
        "attempts": len(attempts),
        "expected_attempts": expected_count,
        "expected_task_ids": expected_tasks,
        "seeds": seeds,
        "repetitions": repetitions,
        "missing_pairs": [list(item) for item in missing_pairs],
        "unexpected_pairs": [list(item) for item in unexpected_pairs],
        "integrity": {
            "passed": integrity_passed,
            "task_instance_hashes_match": task_hashes_match,
            "task_versions_match": task_versions_match,
            "evaluator_ids_match": task_evaluators_match,
        },
        "performance": {
            "all_attempts_full_success": performance_passed,
            "model_identities": sorted(model_identities),
            "configured_model_identities": sorted(configured_model_identities),
            "attempt_model_names": sorted(attempt_model_names),
            "model_name_consistent": model_name_consistent,
            "model_digest_consistent": model_digest_consistent,
            "model_identity_consistent": model_name_consistent and model_digest_consistent,
            "attempts_missing_attempt_level_model_identity": missing_model_identity,
            "attempts_missing_model_digest": missing_model_digest,
            "failure_reasons": dict(failure_reasons.most_common()),
        },
        "task_scorecards": task_scorecards,
        "domain_scorecards": domain_scorecards,
        "repeat_stability": repeat_stability,
        "planner_argument_sanitization": {
            "attempts_by_sanitized_node_count": {
                str(key): value for key, value in sorted(sanitation.items())
            },
            "dropped_argument_keys": dict(dropped_argument_keys.most_common()),
            "required_tools": dict(required_tools.most_common()),
        },
    }


def markdown_report(report):
    lines = [
        "# AGI-XAT affected-domain regression scorecard",
        "",
        f"- Attempts: {report['attempts']} / {report['expected_attempts']}",
        f"- Evidence integrity: {'PASS' if report['integrity']['passed'] else 'FAIL'}",
        f"- All attempts fully successful: {'YES' if report['performance']['all_attempts_full_success'] else 'NO'}",
        f"- Attempt-level model identities: {', '.join(report['performance']['model_identities']) or 'not recorded'}",
        f"- Configured model identities: {', '.join(report['performance']['configured_model_identities']) or 'not recorded'}",
        f"- Attempts missing attempt-level model identity: {report['performance']['attempts_missing_attempt_level_model_identity']}",
        "",
        "## Task scorecards",
        "",
        "| Task | Attempts | Mean score | Full successes | Repeat stable |",
        "|---|---:|---:|---:|---|",
    ]
    for task_id, item in report["task_scorecards"].items():
        stable = item["repeat_stability"]["stable_seed_pairs"] == item["repeat_stability"]["seed_pairs"]
        lines.append(
            f"| {task_id} | {item['attempts']} | {item['mean_score']:.3f} | "
            f"{item['full_successes']}/{item['attempts']} | {'yes' if stable else 'no'} |"
        )
    lines.extend(["", "## Domain scorecards", "", "| Domain | Attempts | Mean score | Full successes |", "|---|---:|---:|---:|"])
    for domain, item in report["domain_scorecards"].items():
        lines.append(
            f"| {domain} | {item['attempts']} | {item['mean_score']:.3f} | "
            f"{item['full_successes']}/{item['attempts']} |"
        )
    lines.extend(["", "## Failure reasons", ""])
    if report["performance"]["failure_reasons"]:
        for reason, count in report["performance"]["failure_reasons"].items():
            lines.append(f"- {count} × {reason}")
    else:
        lines.append("- None recorded.")
    lines.extend(["", "## Planner argument sanitation", ""])
    lines.append(f"- Sanitized node counts: {report['planner_argument_sanitization']['attempts_by_sanitized_node_count']}")
    lines.append(f"- Dropped argument keys: {report['planner_argument_sanitization']['dropped_argument_keys']}")
    lines.append(f"- Required tools: {report['planner_argument_sanitization']['required_tools']}")
    lines.extend(["", "The frozen task catalog and original evaluators remain unchanged. A scorecard is a measurement report, not an AGI certification.", ""])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs-dir", default="xat-full-data/regression-runs")
    parser.add_argument("--output-json", default="xat-full-data/regression-summary.json")
    parser.add_argument("--output-md", default="xat-full-data/regression-report.md")
    parser.add_argument("--tasks", nargs="+", default=DEFAULT_TASKS)
    parser.add_argument("--seeds", nargs="+", type=int, default=DEFAULT_SEEDS)
    parser.add_argument("--repetitions", nargs="+", type=int, default=DEFAULT_REPETITIONS)
    args = parser.parse_args()

    run_files, attempts = load_attempts(Path(args.runs_dir))
    report = build_report(attempts, run_files, args.tasks, args.seeds, args.repetitions)
    output_json = Path(args.output_json)
    output_md = Path(args.output_md)
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_md.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    output_md.write_text(markdown_report(report))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["integrity"]["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
