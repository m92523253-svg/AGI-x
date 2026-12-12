#!/usr/bin/env python3
"""Model-designed, bounded paired research cycle with an explicit control arm.

The research model proposes the question and falsifiable hypothesis. A fixed,
reviewable validator enforces the preregistered experiment protocol. Execution
is delegated to the paired live runner so the control receives no experience
and the treatment retrieves only the recorded historical failure lesson.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import httpx

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agix_xat.ollama_adapter import OllamaFoundationModel
from agix_xat.research_design import RouterResearchDesignProposer


class OllamaResearchRouter:
    def __init__(self, model: str, base_url: str):
        self.model = model
        self.base_url = base_url.rstrip("/")

    async def complete(self, route, request):
        messages = [{"role": m.role, "content": m.content} for m in request.messages]
        payload = {
            "model": self.model, "messages": messages, "stream": False,
            "format": request.response_schema,
            "options": {"temperature": 0, "num_predict": request.budget.max_output_tokens},
        }
        async with httpx.AsyncClient(timeout=180.0) as client:
            response = await client.post(self.base_url + "/api/chat", json=payload)
            response.raise_for_status()
        value = response.json().get("message", {}).get("content")
        if not isinstance(value, str) or not value.strip():
            raise RuntimeError("Research designer returned an empty response")
        return SimpleNamespace(text=value, provider_id="ollama", model_id=self.model)


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="qwen2.5:3b")
    parser.add_argument("--base-url", default=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"))
    parser.add_argument("--memory-db", default="artifacts/autonomous-paired-memory.sqlite3")
    parser.add_argument("--runs-db", default="artifacts/autonomous-paired-runs.sqlite3")
    parser.add_argument("--output", default="artifacts/autonomous-paired-research.json")
    args = parser.parse_args()

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(args.base_url.rstrip("/") + "/api/tags")
        response.raise_for_status()
        models = response.json().get("models", [])
    selected = next((m for m in models if m.get("name") == args.model), None)
    if selected is None or not selected.get("digest"):
        raise SystemExit("Selected research model has no immutable digest.")
    digest = selected["digest"]

    proposer = RouterResearchDesignProposer(
        OllamaResearchRouter(args.model, args.base_url),
        route="research", allowed_tools={"arithmetic"},
        max_input_tokens=4096, max_output_tokens=1600,
    )
    question = (
        "Propose a falsifiable hypothesis for frozen AGI-XAT task XAT-02-FEEDBACK-001. "
        "The scientific question is whether retrieving an evaluator-grounded historical "
        "failure lesson improves unseen-task performance. The required design is a paired "
        "control/treatment experiment: control receives no prior experience; treatment "
        "retrieves the same verified-provenance historical failure lesson. Use exactly "
        "seeds 101, 211, 307 and two repetitions (six matched pairs, twelve attempts). "
        "Hold model digest, task instance hash, evaluator, runtime, budgets and tool allowlist "
        "constant. Only arithmetic is allowed. Decision rule: claim improvement only if "
        "the treatment mean is strictly higher than control, every treatment score is "
        "non-regressing against its matched control, both arms are repeat-stable, and all "
        "six pairs pass identity/hash/evaluator/retrieval checks. Falsifier: any failed "
        "integrity check, regression, unstable repeat, or no strict treatment improvement. "
        "Do not invent results or claim statistical significance from six pairs."
    )
    proposal = await proposer.propose(question)
    expected_task = "XAT-02-FEEDBACK-001"
    if proposal.task_ids != [expected_task]:
        raise ValueError("Research proposal did not preserve the frozen task ID.")
    if proposal.seeds != [101, 211, 307] or proposal.repetitions != 2:
        raise ValueError("Research proposal did not preserve the six-pair preregistered design.")
    if proposal.required_tools != ["arithmetic"]:
        raise ValueError("Research proposal exceeded the arithmetic-only tool allowlist.")
    if not proposal.hypothesis.strip() or not proposal.objective.strip():
        raise ValueError("Research proposal omitted a falsifiable hypothesis or objective.")

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    pair_output = output.with_name("autonomous-paired-experiment.json")
    command = [
        sys.executable, str(ROOT / "scripts" / "run_live_experience_learning_pair.py"),
        "--model", args.model, "--seeds", "101,211,307", "--repetitions", "2",
        "--memory-db", args.memory_db, "--runs-db", args.runs_db,
        "--output", str(pair_output),
    ]
    completed = subprocess.run(
        command, cwd=ROOT, env={**os.environ, "OLLAMA_BASE_URL": args.base_url},
        text=True, capture_output=True, timeout=900,
    )
    if completed.returncode != 0:
        raise RuntimeError(
            "Paired research execution failed; no success claim permitted.\n"
            + completed.stdout[-6000:] + "\n" + completed.stderr[-6000:]
        )
    paired = json.loads(pair_output.read_text(encoding="utf-8"))
    acceptance = paired.get("acceptance", {})
    valid = (
        acceptance.get("observed_pairs") == 6
        and acceptance.get("all_pairs_valid") is True
        and acceptance.get("all_candidate_attempts_retrieved_experience") is True
    )
    improvement = acceptance.get("strict_paired_improvement") is True
    artifact = {
        "schema": "agix-xat-autonomous-paired-research-v1",
        "research_designer": {"provider": "ollama", "model": args.model, "digest": digest},
        "model_identity": f"ollama/{args.model}@{digest}",
        "research_question": question,
        "design_proposal": proposal.model_dump(mode="json"),
        "activation": {"explicit": True, "actor": "explicit-ci-operator"},
        "preregistered_protocol": {
            "task_id": expected_task, "seeds": [101, 211, 307], "repetitions": 2,
            "expected_pairs": 6, "expected_attempts": 12,
            "control": "same frozen task, no experience store attached",
            "treatment": "same frozen task with the historical evaluator-grounded failure lesson retrieved",
            "decision_rule": (
                "Improvement only if all six pairs are valid, treatment mean strictly exceeds "
                "control mean, every paired treatment score is non-regressing, and both arms "
                "are repeat-stable."
            ),
            "falsifier": (
                "Any invalid pair, missing retrieval, model/task/evaluator mismatch, paired "
                "regression, repeat instability, or absence of strict mean improvement."
            ),
            "tool_allowlist": ["arithmetic"],
        },
        "paired_experiment": paired,
        "acceptance": {
            "six_valid_pairs": valid,
            "twelve_raw_attempts": len(paired.get("pairs", [])) * 2 == 12,
            "strict_paired_improvement": improvement,
            "hypothesis_supported": valid and improvement,
            "interpretation": (
                "paired experience improved unseen instances under this bounded protocol"
                if valid and improvement else
                "no demonstrated improvement; hypothesis remains unsupported or inconclusive"
            ),
        },
        "execution_stdout": completed.stdout[-4000:],
    }
    payload = json.dumps(artifact, sort_keys=True, indent=2) + "\n"
    output.write_text(payload, encoding="utf-8")
    sha = hashlib.sha256(output.read_bytes()).hexdigest()
    Path(str(output) + ".sha256").write_text(sha + "  " + output.name + "\n")
    print(json.dumps({
        "artifact": str(output), "sha256": sha,
        "model_identity": artifact["model_identity"],
        "pairs": acceptance["six_valid_pairs"],
        "strict_paired_improvement": improvement,
        "hypothesis_supported": artifact["acceptance"]["hypothesis_supported"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
