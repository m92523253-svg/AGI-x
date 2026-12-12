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
from pathlib import Path

from agix_xat import api
from agix_xat.transfer import compare_model_transfer, verify_model_transfer_pairing, verify_transfer_report
from agix_xat.v2.contracts import MemoryKind
from agix_xat.v2.memory_lifecycle import VerificationStatus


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
    args = parser.parse_args()

    seeds = [int(value.strip()) for value in args.seeds.split(",") if value.strip()]
    if not 1 <= len(seeds) <= 10 or not 1 <= args.repetitions <= 3:
        raise SystemExit("Use 1-10 seeds and 1-3 repetitions.")

    matrix = load_matrix()
    adapters = []
    memory_manager = None
    for item in matrix:
        os.environ["AGIX_XAT_MODEL_PROVIDER"] = item["provider"]
        os.environ["AGIX_XAT_MODEL"] = item["model"]
        os.environ.setdefault("AGIX_XAT_USE_V2_ROUTER", "true")
        if not api.configure_adapter_from_environment():
            raise SystemExit(f"Could not configure provider {item['provider']} model {item['model']}; check credentials and provider settings.")
        adapter = api.get_adapter()
        if adapter is None:
            raise SystemExit("Provider configuration returned no live adapter.")
        adapters.append(adapter)
        memory_manager = api.get_memory_manager()

    if memory_manager is None:
        raise SystemExit("Persistent memory is required for cross-session transfer testing.")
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
    artifact = {
        "artifact_schema": "agix-xat-transfer-artifact-v1",
        "matrix": matrix,
        "seeds": seeds,
        "repetitions": args.repetitions,
        "memory_namespace": memory_manager.namespace,
        "verified_procedure_count": len(verified),
        "cross_session_memory_holdout_included": bool(verified),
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
    }, indent=2))
    return 0 if pairing.get("passed") and all(item["passed"] for item in replay) else 2


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
