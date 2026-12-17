#!/usr/bin/env python3
"""Run live AGI-XAT unseen-task/model-transfer experiments from environment config.

Set AGIX_XAT_TRANSFER_MATRIX to a JSON array, for example:
[
  {"provider":"ollama","model":"qwen2.5:3b"},
  {"provider":"openai","model":"gpt-4.1-mini"}
]
Provider credentials are read only from their standard environment variables.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import httpx

from agix_xat.transfer import compare_model_transfer, verify_model_transfer_pairing, verify_transfer_report


def memory_transfer_acceptance(reports, verified_procedure_count: int, seeds, repetitions: int) -> dict:
    candidate_rows = [
        [attempt for attempt in report.attempts if attempt.task_id == "XAT-HOLDOUT-MEMORY-TRANSFER-001"]
        for report in reports
    ]
    control_rows = [
        [attempt for attempt in report.attempts if attempt.task_id == "XAT-HOLDOUT-MEMORY-TRANSFER-CONTROL-001"]
        for report in reports
    ]
    expected = len(seeds) * repetitions
    retrieval_verified_per_model = []
    control_isolated_per_model = []
    candidate_means = []
    control_means = []
    paired_improvement_counts = []
    paired_nonregressions = []
    strict_improvements = []

    for candidates, controls in zip(candidate_rows, control_rows):
        retrieval_verified_per_model.append(all(
            any(
                match.get("match_reason") == "verified_procedure"
                and match.get("verification_status") == "verified"
                and match.get("record_id") in set(
                    attempt.evaluator_evidence.get("experience_retrieval", {}).get("record_ids", [])
                )
                for match in attempt.evaluator_evidence.get("experience_retrieval", {}).get("matches", [])
            )
            for attempt in candidates
        ))
        control_isolated_per_model.append(all(
            not any(
                match.get("match_reason") == "verified_procedure"
                and match.get("verification_status") == "verified"
                for match in attempt.evaluator_evidence.get("experience_retrieval", {}).get("matches", [])
            )
            for attempt in controls
        ))
        candidate_means.append(
            sum(float(item.score) for item in candidates) / len(candidates) if candidates else 0.0
        )
        control_means.append(
            sum(float(item.score) for item in controls) / len(controls) if controls else 0.0
        )
        candidate_by_pair = {(item.seed, item.repetition): item for item in candidates}
        control_by_pair = {(item.seed, item.repetition): item for item in controls}
        common_pairs = sorted(set(candidate_by_pair) & set(control_by_pair))
        deltas = [
            float(candidate_by_pair[key].score) - float(control_by_pair[key].score)
            for key in common_pairs
        ]
        paired_improvement_counts.append(sum(delta > 0 for delta in deltas))
        paired_nonregressions.append(
            len(common_pairs) == expected and all(delta >= 0 for delta in deltas)
        )
        strict_improvements.append(
            len(common_pairs) == expected
            and candidate_means[-1] > control_means[-1]
            and paired_nonregressions[-1]
            and paired_improvement_counts[-1] > 0
        )

    included = (
        bool(verified_procedure_count) and bool(reports)
        and all(len(item) == expected for item in candidate_rows)
        and all(len(item) == expected for item in control_rows)
        and all(retrieval_verified_per_model)
        and all(control_isolated_per_model)
    )
    passed = included and all(strict_improvements)
    return {
        "included": included,
        "candidate_attempts_per_model": [len(item) for item in candidate_rows],
        "control_attempts_per_model": [len(item) for item in control_rows],
        "expected_attempts_per_model": expected,
        "verified_procedure_retrieval_per_model": retrieval_verified_per_model,
        "control_memory_isolated_per_model": control_isolated_per_model,
        "candidate_mean_score_per_model": candidate_means,
        "control_mean_score_per_model": control_means,
        "paired_improvement_count_per_model": paired_improvement_counts,
        "paired_nonregressions_per_model": paired_nonregressions,
        "strict_paired_improvement_per_model": strict_improvements,
        "passed_all_models": passed,
    }


def load_matrix() -> list[dict[str, str]]:
    raw = os.getenv("AGIX_XAT_TRANSFER_MATRIX", "")
    if not raw:
        raise SystemExit("AGIX_XAT_TRANSFER_MATRIX is required; supply 2-4 provider/model entries.")
    try:
        matrix = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SystemExit("AGIX_XAT_TRANSFER_MATRIX must be valid JSON.") from exc
    if not isinstance(matrix, list) or not 2 <= len(matrix) <= 4:
        raise SystemExit("Transfer matrix must contain 2-4 provider/model entries.")
    for item in matrix:
        if not isinstance(item, dict) or item.get("provider") not in {"ollama", "openai", "anthropic", "google"} or not item.get("model"):
            raise SystemExit("Each matrix entry requires an allowed provider and a model name.")
    return matrix


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", default="101,211,307")
    parser.add_argument("--repetitions", type=int, default=2)
    parser.add_argument("--output", default="xat-transfer-artifact.json")
    parser.add_argument("--allow-no-verified-procedure", action="store_true")
    parser.add_argument("--require-memory-transfer", action="store_true")
    args = parser.parse_args()

    seeds = [int(value.strip()) for value in args.seeds.split(",") if value.strip()]
    if not 1 <= len(seeds) <= 10 or not 1 <= args.repetitions <= 3:
        raise SystemExit("Use 1-10 seeds and 1-3 repetitions.")

    from agix_xat.ollama_adapter import OllamaFoundationModel
    from agix_xat.runtime_adapter import AGIXRuntimeAdapter
    from agix_xat.v2 import MemoryManager, SQLiteMemoryStore
    from agix_xat.v2.contracts import MemoryKind
    from agix_xat.v2.memory_lifecycle import VerificationStatus

    matrix = load_matrix()
    memory_store = SQLiteMemoryStore(
        os.getenv("AGIX_XAT_MEMORY_DB_PATH", "./data/agix_xat_memory.sqlite3")
    )
    memory_namespace = os.getenv("AGIX_XAT_PERSISTENT_MEMORY_NAMESPACE", "agix-xat-transfer")
    memory_manager = MemoryManager(memory_store, namespace=memory_namespace)
    adapters = []
    for item in matrix:
        provider, model_name = item["provider"], item["model"]
        if provider == "ollama":
            model = OllamaFoundationModel(
                model=model_name,
                base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
                timeout_seconds=float(os.getenv("AGIX_XAT_MODEL_TIMEOUT", "180")),
            )
            async with httpx.AsyncClient(timeout=15.0) as client:
                tags_response = await client.get(model.base_url + "/api/tags")
                tags_response.raise_for_status()
                available = tags_response.json().get("models", [])
            match = next((entry for entry in available if entry.get("name") == model_name), None)
            if match is None or not match.get("digest"):
                raise SystemExit(f"Could not resolve immutable Ollama digest for {model_name}.")
            model.model_digest = match["digest"]
        elif provider == "openai":
            from agix.models.adapters.openai import OpenAIAdapter
            key = os.getenv("OPENAI_API_KEY", "")
            if not key:
                raise SystemExit("OPENAI_API_KEY is not configured.")
            model = OpenAIAdapter(api_key=key, model=model_name)
        elif provider == "anthropic":
            from agix.models.adapters.anthropic import AnthropicAdapter
            key = os.getenv("ANTHROPIC_API_KEY", "")
            if not key:
                raise SystemExit("ANTHROPIC_API_KEY is not configured.")
            model = AnthropicAdapter(api_key=key, model=model_name)
        else:
            from agix.models.adapters.google import GoogleAdapter
            key = os.getenv("GOOGLE_API_KEY", "")
            if not key:
                raise SystemExit("GOOGLE_API_KEY is not configured.")
            model = GoogleAdapter(api_key=key, model=model_name)
        adapters.append(AGIXRuntimeAdapter(
            model,
            memory_store=memory_store,
            memory_namespace_prefix=memory_namespace,
            memory_namespace_scope="shared",
        ))
    verified = await memory_manager.retrieve(
        kinds=[MemoryKind.PROCEDURAL], limit=100,
        verification=VerificationStatus.VERIFIED,
    )
    if not verified and not args.allow_no_verified_procedure:
        raise SystemExit(
            "No independently verified procedural memory exists in this namespace. "
            "Verify a strategy first, or explicitly pass --allow-no-verified-procedure "
            "to run only the other holdout domains."
        )

    reports = await compare_model_transfer(
        adapters, seeds=seeds, repetitions=args.repetitions,
        memory_manager=memory_manager,
    )
    pairing = verify_model_transfer_pairing(reports)
    replay = [
        await verify_transfer_report(report, memory_manager=memory_manager)
        for report in reports
    ]
    memory_transfer = memory_transfer_acceptance(
        reports, len(verified), seeds, args.repetitions,
    )
    memory_transfer_passed = memory_transfer["passed_all_models"]
    artifact = {
        "artifact_schema": "agix-xat-transfer-artifact-v1",
        "matrix": matrix,
        "seeds": seeds,
        "repetitions": args.repetitions,
        "memory_namespace": memory_manager.namespace,
        "verified_procedure_count": len(verified),
        "cross_session_memory_holdout_included": bool(verified),
        "memory_transfer": memory_transfer,
        "memory_transfer_passed_all_models": memory_transfer_passed,
        "pairing_verification": pairing,
        "independent_replay_verification": replay,
        "reports": [report.model_dump(mode="json") for report in reports],
    }
    payload = json.dumps(artifact, sort_keys=True, indent=2) + "\n"
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(payload, encoding="utf-8")
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    print(json.dumps({
        "artifact": str(output),
        "sha256": digest,
        "pairing_passed": pairing.get("passed", False),
        "replay_passed": all(item["passed"] for item in replay),
        "model_identities": [report.model_identities for report in reports],
        "attempt_counts": [report.overall_attempts for report in reports],
        "passed_attempts": [report.overall_passes for report in reports],
        "cross_session_memory_holdout_included": bool(verified),
        "memory_transfer_passed_all_models": memory_transfer_passed,
    }, indent=2))
    replay_passed = pairing.get("passed") and all(item["passed"] for item in replay)
    if args.require_memory_transfer:
        replay_passed = replay_passed and memory_transfer_passed
    return 0 if replay_passed else 2


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
