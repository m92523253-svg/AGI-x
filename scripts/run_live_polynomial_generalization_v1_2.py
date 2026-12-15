#!/usr/bin/env python3
"""Run a bounded live-model baseline on randomized AGI-XAT polynomial tasks."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import httpx

from agix_xat.experimental_tasks import build_experimental_task
from agix_xat.models import Budget
from agix_xat.ollama_adapter import OllamaFoundationModel
from agix_xat.runner import XATRunner
from agix_xat.runtime_adapter import AGIXRuntimeAdapter
from agix_xat.storage import XATStore

TASK_ID = "XAT-02-POLYNOMIAL-INDUCTION-001"
TASK_VERSION = "1.2.1"
EVALUATOR_ID = "polynomial-exact-and-heldout-v1"


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="qwen2.5:3b")
    parser.add_argument("--seeds", default="101,211,307")
    parser.add_argument("--repetitions", type=int, default=2)
    parser.add_argument("--runs-db", default="artifacts/polynomial-v1.2-runs.sqlite3")
    parser.add_argument("--output", default="artifacts/polynomial-v1.2-live-baseline.json")
    args = parser.parse_args()

    seeds = [int(value.strip()) for value in args.seeds.split(",") if value.strip()]
    if not 2 <= len(seeds) <= 8 or len(set(seeds)) != len(seeds):
        raise SystemExit("Use between two and eight unique seeds.")
    if not 1 <= args.repetitions <= 4:
        raise SystemExit("Repetitions must be between one and four.")

    base_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    model = OllamaFoundationModel(
        model=args.model,
        base_url=base_url,
        timeout_seconds=float(os.getenv("AGIX_XAT_MODEL_TIMEOUT", "120")),
    )
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(base_url.rstrip("/") + "/api/tags")
        response.raise_for_status()
    model_entry = next(
        (item for item in response.json().get("models", []) if item.get("name") == args.model),
        None,
    )
    if not model_entry or not model_entry.get("digest"):
        raise SystemExit("Pinned Ollama model digest is unavailable.")
    model.model_digest = model_entry["digest"]

    runs_db = Path(args.runs_db)
    runs_db.parent.mkdir(parents=True, exist_ok=True)
    store = XATStore(str(runs_db))
    store.initialize()
    budget = Budget(
        wall_time_seconds=240,
        max_tool_calls=1,
        max_model_calls=2,
        max_tokens=2048,
        max_memory_reads=0,
        max_output_chars=4000,
    )

    attempts = []
    for repetition in range(1, args.repetitions + 1):
        for seed in seeds:
            task = build_experimental_task(TASK_ID, seed)
            runner = XATRunner(
                AGIXRuntimeAdapter(model),
                store=store,
                max_concurrency=1,
            )
            run = await runner.run(
                seeds=[seed],
                selected_task_ids=[TASK_ID],
                budget=budget,
                run_id=f"polynomial-v1.2:{args.model}:r{repetition}:s{seed}",
            )
            if len(run.attempts) != 1:
                raise RuntimeError("Expected exactly one attempt per task run.")
            attempt = run.attempts[0]
            metadata = attempt.evidence.get("agent_metadata", {})
            identity = {
                "provider": metadata.get("model_provider"),
                "model": metadata.get("model"),
                "digest": metadata.get("model_digest"),
            }
            valid = (
                attempt.task_id == TASK_ID
                and attempt.task_version == TASK_VERSION
                and attempt.evaluator_id == EVALUATOR_ID
                and attempt.seed == seed
                and attempt.evidence.get("instance_hash") == task.instance_hash
                and identity["provider"] == "ollama"
                and identity["model"] == args.model
                and identity["digest"] == model_entry["digest"]
            )
            attempts.append({
                "repetition": repetition,
                "seed": seed,
                "task_id": attempt.task_id,
                "task_version": attempt.task_version,
                "evaluator_id": attempt.evaluator_id,
                "instance_hash": task.instance_hash,
                "model_identity": identity,
                "identity_and_pairing_valid": valid,
                "attempt": attempt.model_dump(mode="json"),
            })

    scores = [float(item["attempt"]["score"]) for item in attempts]
    repeat_stability = all(
        attempts[index]["attempt"]["score"] == attempts[index + len(seeds)]["attempt"]["score"]
        for index in range(len(seeds))
    ) if args.repetitions == 2 else None
    artifact = {
        "schema": "agix-xat-polynomial-generalization-live-v1",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source_commit": os.getenv("GITHUB_SHA"),
        "python_version": platform.python_version(),
        "task_id": TASK_ID,
        "task_version": TASK_VERSION,
        "evaluator_id": EVALUATOR_ID,
        "model_identity": {
            "provider": "ollama",
            "model": args.model,
            "digest": model_entry["digest"],
        },
        "seeds": seeds,
        "repetitions": args.repetitions,
        "attempt_count": len(attempts),
        "all_attempt_identities_valid": all(item["identity_and_pairing_valid"] for item in attempts),
        "mean_score": sum(scores) / len(scores) if scores else None,
        "strict_successes": sum(
            1 for item in attempts
            if item["attempt"]["evidence"].get("passed") is True
        ),
        "repeat_stability": repeat_stability,
        "attempts": attempts,
        "interpretation": (
            "Baseline reasoning measurement only. This run does not test memory benefit, "
            "learning, cross-model transfer, or general intelligence."
        ),
    }

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(artifact, sort_keys=True, indent=2, default=str) + "\n"
    output.write_text(payload, encoding="utf-8")
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    output.with_suffix(output.suffix + ".sha256").write_text(
        f"{digest}  {output.name}\n", encoding="utf-8"
    )
    print(json.dumps({
        "artifact": str(output),
        "sha256": digest,
        "attempt_count": len(attempts),
        "mean_score": artifact["mean_score"],
        "strict_successes": artifact["strict_successes"],
        "repeat_stability": repeat_stability,
        "all_attempt_identities_valid": artifact["all_attempt_identities_valid"],
    }, indent=2))
    return 0 if artifact["all_attempt_identities_valid"] else 2


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
