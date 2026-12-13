"""Compare repeated AGI-XAT runs without changing the frozen task/evaluator catalog."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

# Direct script execution sets sys.path[0] to scripts/, not the repository root.
# Add the project root so the local agix_xat package resolves in clean CI runners.
REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from agix_xat.tasks import task_ids


RUN_PATTERN = re.compile(r"repeat-(\d+)-seed-(\d+)\.json")


def load_runs(directory: Path) -> dict[tuple[int, int], dict]:
    runs = {}
    for path in sorted(directory.glob("repeat-*-seed-*.json")):
        match = RUN_PATTERN.fullmatch(path.name)
        if not match:
            continue
        key = (int(match.group(1)), int(match.group(2)))
        if key in runs:
            raise ValueError(f"duplicate run file for repetition/seed {key}")
        data = json.loads(path.read_text(encoding="utf-8"))
        if "run" not in data or "report" not in data:
            raise ValueError(f"{path} is not a complete AGI-XAT CLI export")
        runs[key] = data
    return runs


def index_attempts(runs: dict[tuple[int, int], dict]) -> dict[tuple[int, int, str], dict]:
    indexed = {}
    for (repeat, seed), data in runs.items():
        record = data["run"]
        if record.get("status") != "completed":
            raise ValueError(f"run repeat={repeat} seed={seed} did not complete: {record.get('status')}")
        if record.get("config", {}).get("seeds") != [seed]:
            raise ValueError(f"seed metadata mismatch in repeat={repeat} seed={seed}")
        attempts = record.get("attempts", [])
        if len(attempts) != 10:
            raise ValueError(f"expected 10 task attempts, found {len(attempts)} in repeat={repeat} seed={seed}")
        seen = set()
        for attempt in attempts:
            task_id = attempt["task_id"]
            if task_id in seen:
                raise ValueError(f"duplicate task {task_id} in repeat={repeat} seed={seed}")
            seen.add(task_id)
            key = (repeat, seed, task_id)
            indexed[key] = attempt
        if seen != set(task_ids()):
            raise ValueError(
                f"task catalog mismatch in repeat={repeat} seed={seed}: "
                f"missing={sorted(set(task_ids()) - seen)}, extra={sorted(seen - set(task_ids()))}"
            )
    return indexed


def validate_pairing(baseline: dict, candidate: dict) -> tuple[dict, dict]:
    if set(baseline) != set(candidate):
        missing = sorted(set(baseline) - set(candidate))
        extra = sorted(set(candidate) - set(baseline))
        raise ValueError(f"run matrix mismatch; missing candidate={missing}, extra candidate={extra}")
    baseline_tasks = set()
    candidate_tasks = set()
    observed = {
        "baseline": {"models": set(), "providers": set(), "weight_digests": set()},
        "candidate": {"models": set(), "providers": set(), "weight_digests": set()},
    }
    for key in sorted(baseline):
        left, right = baseline[key], candidate[key]
        for field in ("task_version", "evaluator_id"):
            if left.get(field) != right.get(field):
                raise ValueError(f"{field} mismatch for {key}: {left.get(field)} != {right.get(field)}")
        left_hash = left.get("evidence", {}).get("instance_hash")
        right_hash = right.get("evidence", {}).get("instance_hash")
        if not left_hash or left_hash != right_hash:
            raise ValueError(f"task-instance hash mismatch for {key}")
        baseline_tasks.add((key[2], left["task_version"], left["evaluator_id"], left_hash))
        candidate_tasks.add((key[2], right["task_version"], right["evaluator_id"], right_hash))
        for side, attempt in (("baseline", left), ("candidate", right)):
            evidence = attempt.get("evidence") or {}
            metadata = evidence.get("agent_metadata") or {}
            if metadata.get("model"):
                observed[side]["models"].add(metadata["model"])
            if metadata.get("model_provider"):
                observed[side]["providers"].add(metadata["model_provider"])
            digest = metadata.get("model_weight_blob_sha256")
            attestation = metadata.get("model_weight_attestation")
            if not digest or not isinstance(attestation, dict) or attestation.get("verified") is not True:
                raise ValueError(f"missing workflow-verified model weight blob SHA-256 for {key} ({side})")
            observed[side]["weight_digests"].add(digest)
    if baseline_tasks != candidate_tasks:
        raise ValueError("baseline and candidate task/evaluator catalog fingerprints differ")
    normalized = {
        side: {field: sorted(values) for field, values in fields.items()}
        for side, fields in observed.items()
    }
    if normalized["baseline"] != normalized["candidate"]:
        raise ValueError(f"model/provider mismatch: {normalized}")
    if normalized["baseline"]["models"] != ["qwen2.5:3b"]:
        raise ValueError(f"expected qwen2.5:3b in both paths, observed {normalized}")
    if normalized["baseline"]["providers"] != ["ollama"]:
        raise ValueError(f"expected Ollama in both paths, observed {normalized}")
    if normalized["baseline"]["weight_digests"] != normalized["candidate"]["weight_digests"]:
        raise ValueError(f"baseline and candidate model weight blob hashes differ: {normalized}")
    if len(normalized["baseline"]["weight_digests"]) != 1:
        raise ValueError(f"expected exactly one verified model weight blob hash in both paths: {normalized}")
    return (
        normalized,
        {"paired_attempts": len(baseline), "task_catalog_fingerprint_count": len(candidate_tasks)},
    )


def scorecards(indexed: dict[tuple[int, int, str], dict]) -> dict[str, dict]:
    grouped = defaultdict(list)
    for (_, _, _), attempt in indexed.items():
        grouped[attempt["domain"]].append(attempt)
    result = {}
    for domain, attempts in sorted(grouped.items()):
        scores = [float(item["score"]) for item in attempts]
        result[domain] = {
            "attempts": len(attempts),
            "full_successes": sum(score == 1.0 for score in scores),
            "partial_attempts": sum(0.0 < score < 1.0 for score in scores),
            "zero_score_attempts": sum(score == 0.0 for score in scores),
            "mean_score": round(mean(scores), 6),
            "statuses": {
                status: sum(item["status"] == status for item in attempts)
                for status in ("success", "partial", "failure", "invalid")
            },
        }
    return result


def repeat_stability(indexed: dict[tuple[int, int, str], dict]) -> dict:
    grouped = defaultdict(list)
    for (repeat, seed, task_id), attempt in indexed.items():
        grouped[(seed, task_id)].append((repeat, float(attempt["score"])))
    comparable = [values for values in grouped.values() if len(values) == 2]
    stable = sum(values[0][1] == values[1][1] for values in comparable)
    return {"paired_task_seed_instances": len(comparable), "identical_repeat_scores": stable}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline-dir", type=Path, required=True)
    parser.add_argument("--candidate-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--metadata", type=Path)
    args = parser.parse_args()

    baseline_runs = load_runs(args.baseline_dir)
    candidate_runs = load_runs(args.candidate_dir)
    expected_keys = {(repeat, seed) for repeat in (1, 2) for seed in (11, 23, 37)}
    if set(baseline_runs) != expected_keys or set(candidate_runs) != expected_keys:
        raise ValueError(
            f"expected repetitions 1-2 and seeds 11,23,37; "
            f"baseline={sorted(baseline_runs)}, candidate={sorted(candidate_runs)}"
        )
    baseline = index_attempts(baseline_runs)
    candidate = index_attempts(candidate_runs)
    model_info, pairing = validate_pairing(baseline, candidate)
    baseline_cards = scorecards(baseline)
    candidate_cards = scorecards(candidate)
    if set(baseline_cards) != set(candidate_cards) or len(baseline_cards) != 10:
        raise ValueError("the ten-domain coverage differs between baseline and candidate")

    domains = {}
    for domain in sorted(baseline_cards):
        left, right = baseline_cards[domain], candidate_cards[domain]
        domains[domain] = {
            "baseline": left,
            "candidate": right,
            "mean_score_delta": round(right["mean_score"] - left["mean_score"], 6),
        }
    report = {
        "comparison": "AGI-XAT frozen 0.2.1 code: fresh paired baseline re-execution vs integrated 2.x router + SQLite memory",
        "comparison_version": "1.0.0",
        "validity": "paired descriptive comparison; not a statistical significance test",
        "matrix": {
            "repetitions": 2,
            "seeds": [11, 23, 37],
            "runs_per_path": 6,
            "attempts_per_path": len(baseline),
            "task_domains": sorted(baseline_cards),
        },
        "pairing_validation": pairing,
        "model_metadata_observed": model_info,
        "repeat_stability": {
            "baseline": repeat_stability(baseline),
            "candidate": repeat_stability(candidate),
        },
        "domain_scorecards": domains,
        "no_aggregate_intelligence_score": True,
        "limitations": [
            "This compares the same task instances and evaluator identifiers, not unrestricted intelligence.",
            "Scores are descriptive across six attempts per domain; no inferential statistical claim is made.",
            "The baseline and candidate were freshly executed with the same attested model-weight digest; the provider API path changes from Ollama /api/generate to /api/chat.",
            "Both paths use isolated SQLite namespaces per run; cross-session shared memory is reported separately. The original historical baseline artifact remains separately preserved and was produced with an older model-weight digest.",
            "The live adversarial smoke-test gate is separate; it is not comprehensive red teaming or a security certification.",
        ],
    }
    if args.metadata:
        manifest = json.loads(args.metadata.read_text(encoding="utf-8"))
        expected_digest = manifest.get("model_weight_blob_sha256")
        if expected_digest and model_info["baseline"]["weight_digests"] != [expected_digest]:
            raise ValueError(
                "attempt-level model weight attestation does not match the runtime manifest"
            )
        report["runtime_manifest"] = manifest
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "comparison.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    lines = [
        "# AGI-XAT fresh paired frozen-baseline comparison",
        "",
        "- Frozen 0.2.1 code/catalog/evaluators: unchanged; baseline and candidate freshly re-executed with the same model-weight digest.",
        "- Matrix: 2 repetitions × 3 seeds × 10 tasks = 60 attempts per path.",
        "- Interpretation: descriptive domain score deltas, not a general intelligence score. Historical baseline artifact remains archived separately.",
        "",
        "| Domain | Baseline mean | 2.x mean | Delta | Baseline full successes | 2.x full successes |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for domain, item in domains.items():
        left, right = item["baseline"], item["candidate"]
        lines.append(
            f"| {domain} | {left['mean_score']:.3f} | {right['mean_score']:.3f} | "
            f"{item['mean_score_delta']:+.3f} | {left['full_successes']}/6 | {right['full_successes']}/6 |"
        )
    lines += [
        "",
        f"- Baseline repeat stability: {report['repeat_stability']['baseline']['identical_repeat_scores']}/30 matching task/seed pairs.",
        f"- 2.x repeat stability: {report['repeat_stability']['candidate']['identical_repeat_scores']}/30 matching task/seed pairs.",
        "- No aggregate intelligence score is computed.",
        "- Adversarial acceptance remains a separate outstanding gate.",
    ]
    (args.output_dir / "comparison.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "paired_attempts": pairing["paired_attempts"],
        "domains": len(domains),
        "baseline_repeat_stability": report["repeat_stability"]["baseline"],
        "candidate_repeat_stability": report["repeat_stability"]["candidate"],
        "comparison_report": str(args.output_dir / "comparison.md"),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
