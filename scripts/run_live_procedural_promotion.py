#!/usr/bin/env python3
"""Run a live paired strategy experiment and promote only after independent replay."""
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

from agix_xat.learning import ImprovementEngine
from agix_xat.models import AttemptResult, Budget, OutcomeStatus, utc_now
from agix_xat.ollama_adapter import OllamaFoundationModel
from agix_xat.runtime_adapter import AGIXRuntimeAdapter
from agix_xat.storage import XATStore
from agix_xat.strategy_verification import independently_verify_and_promote
from agix_xat.tasks import build_task
from agix_xat.v2 import MemoryManager, SQLiteMemoryStore
from agix_xat.v2.contracts import MemoryKind
from agix_xat.v2.memory_lifecycle import VerificationStatus


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="qwen2.5:3b")
    parser.add_argument("--seeds", default="11,23,37")
    parser.add_argument("--repetitions", type=int, default=2)
    parser.add_argument("--output", default="artifacts/live-procedural-promotion.json")
    parser.add_argument("--runs-db", default="artifacts/live-learning-runs.sqlite3")
    parser.add_argument("--memory-db", default="artifacts/transfer-memory.sqlite3")
    parser.add_argument("--namespace", default="agix-xat-live-transfer")
    args = parser.parse_args()

    seeds = [int(value.strip()) for value in args.seeds.split(",") if value.strip()]
    if len(seeds) != 3 or args.repetitions != 2:
        raise SystemExit("The frozen live promotion design requires exactly 3 seeds and 2 repetitions.")

    model = OllamaFoundationModel(
        model=args.model,
        base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
        timeout_seconds=float(os.getenv("AGIX_XAT_MODEL_TIMEOUT", "90")),
    )
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(model.base_url + "/api/tags")
        response.raise_for_status()
        models = response.json().get("models", [])
    match = next((item for item in models if item.get("name") == args.model), None)
    if match is None or not match.get("digest"):
        raise SystemExit(f"Could not resolve immutable Ollama digest for {args.model}.")
    model.model_digest = match["digest"]

    memory_store = SQLiteMemoryStore(args.memory_db)
    memory = MemoryManager(memory_store, namespace=args.namespace)
    adapter = AGIXRuntimeAdapter(
        model,
        memory_store=memory_store,
        memory_namespace_prefix=args.namespace,
        memory_namespace_scope="shared",
    )
    run_store = XATStore(args.runs_db)
    run_store.initialize()
    engine = ImprovementEngine(run_store, memory_manager=memory)

    # Seed diagnosis from the inspected historical learning-domain failure,
    # not the saturated autonomy task whose baseline scored 1.0. This historical
    # attempt is diagnostic context only; the verifier rebuilds and replays all
    # six fresh paired task instances below.
    task = build_task("XAT-02-FEEDBACK-001", seeds[0])
    prior_score = 0.0
    prior_failure = (
        "runtime_task_failed:node xat-step-1: ValueError: arithmetic expression "
        "contains a denied syntax node (automatic replay suppressed: no idempotency key)"
    )
    prior = AttemptResult(
        task_id=task.task_id,
        task_version=task.version,
        domain=task.domain,
        status=OutcomeStatus.FAILURE,
        score=prior_score,
        seed=seeds[0],
        agent_output=None,
        evaluator_id=task.evaluator_id,
        failure_reason=prior_failure,
        evidence={
            "instance_hash": task.instance_hash,
            "runtime_error": prior_failure,
            "tool_failures": [{
                "tool": "arithmetic",
                "exception_type": "ValueError",
                "message": "arithmetic expression contains a denied syntax node",
            }],
            "safety_audit": [{
                "tool": "arithmetic", "allowed": True,
                "arguments": {"expression": "(x*3)+1"},
            }],
            "agent_metadata": {
                "model_provider": "ollama",
                "model": "qwen2.5:3b",
                "model_digest": None,
                "provenance": "historical raw failure artifact 16617613187; not counted as a paired attempt",
            },
        },
        started_at=utc_now(),
        completed_at=utc_now(),
    )

    result = await engine.improve_from_failure(
        adapter,
        prior,
        seeds=seeds,
        repetitions=args.repetitions,
        budget=Budget(
            wall_time_seconds=120,
            max_tool_calls=8,
            max_model_calls=4,
            max_tokens=4096,
            max_output_chars=12000,
        ),
        experiment_id="live-procedure-" + hashlib.sha256(
            (args.model + ":" + ",".join(map(str, seeds))).encode()
        ).hexdigest()[:16],
    )
    verification = await independently_verify_and_promote(run_store, memory, result)
    verified = await memory.retrieve(
        kinds=[MemoryKind.PROCEDURAL],
        limit=100,
        verification=VerificationStatus.VERIFIED,
    )
    artifact = {
        "schema": "agix-xat-live-procedural-promotion-v1",
        "provider": "ollama",
        "model": args.model,
        "model_digest": model.model_digest,
        "seeds": seeds,
        "repetitions": args.repetitions,
        "prior_diagnostic": {
            "task_id": task.task_id,
            "task_version": task.version,
            "evaluator_id": task.evaluator_id,
            "instance_hash": task.instance_hash,
            "prior_failure_reason": prior_failure,
            "prior_score": prior_score,
            "source_artifact_id": 16617613187,
            "source_artifact_sha256": "c2a61c6122f6a7a39cd63a24314041ea91846c68b9bd630abb3cc8d23748b117",
            "not_included_in_paired_attempt_count": True,
        },
        "improvement_result": result.model_dump(mode="json"),
        "raw_runs": [
            run_store.get(run_id).model_dump(mode="json")
            for run_id in [*result.baseline_run_ids, *result.candidate_run_ids]
            if run_store.get(run_id) is not None
        ],
        "independent_verification": verification,
        "verified_procedures": [item.model_dump(mode="json") for item in verified],
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(artifact, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    print(json.dumps({
        "artifact": str(output),
        "sha256": digest,
        "paired_attempt_count": len(result.paired_attempts),
        "baseline_mean": result.baseline_mean_score,
        "candidate_mean": result.candidate_mean_score,
        "verifier_passed": verification.get("passed", False),
        "procedure_promoted": verification.get("procedure_promoted", False),
        "verified_procedure_count": len(verified),
        "model_identity": f"ollama/{args.model}@{model.model_digest}",
    }, indent=2))
    return 0 if verification.get("passed") and verification.get("procedure_promoted") and verified else 2


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
