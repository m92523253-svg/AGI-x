#!/usr/bin/env python3
"""Model-designed paired research: a true no-memory control and memory treatment."""
from __future__ import annotations
import argparse, asyncio, hashlib, json, os, subprocess, sys
from pathlib import Path
from types import SimpleNamespace
import httpx

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from agix_xat.ollama_adapter import OllamaFoundationModel
from agix_xat.research_design import RouterResearchDesignProposer


class OllamaResearchRouter:
    def __init__(self, model, base_url):
        self.model, self.base_url = model, base_url.rstrip("/")
    async def complete(self, route, request):
        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in request.messages],
            "stream": False, "format": request.response_schema,
            "options": {"temperature": 0, "num_predict": request.budget.max_output_tokens},
        }
        async with httpx.AsyncClient(timeout=180) as client:
            response = await client.post(self.base_url + "/api/chat", json=payload)
            response.raise_for_status()
        value = response.json().get("message", {}).get("content")
        if not isinstance(value, str) or not value.strip():
            raise RuntimeError("Research designer returned an empty response")
        return SimpleNamespace(text=value, provider_id="ollama", model_id=self.model)


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="qwen2.5:3b")
    parser.add_argument("--base-url", default=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"))
    parser.add_argument("--memory-db", default="artifacts/autonomous-paired-memory.sqlite3")
    parser.add_argument("--runs-db", default="artifacts/autonomous-paired-runs.sqlite3")
    parser.add_argument("--output", default="artifacts/autonomous-paired-research.json")
    args = parser.parse_args()
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(args.base_url.rstrip("/") + "/api/tags")
        response.raise_for_status()
    model_info = next((m for m in response.json().get("models", []) if m.get("name") == args.model), None)
    if not model_info or not model_info.get("digest"):
        raise SystemExit("No immutable model digest is available.")
    digest = model_info["digest"]

    proposer = RouterResearchDesignProposer(
        OllamaResearchRouter(args.model, args.base_url), route="research",
        allowed_tools={"arithmetic"}, max_input_tokens=4096, max_output_tokens=1600,
        fixed_seeds=[101, 211, 307],
    )
    question = (
        "Propose a falsifiable hypothesis for frozen task XAT-02-FEEDBACK-001. "
        "Test whether evaluator-grounded experience improves unseen-task performance. "
        "Use a paired control/treatment design: control has no memory; treatment retrieves "
        "the same historical failure lesson. The seeds field must be the exact JSON array "
        "[101, 211, 307] with three separate integer elements (never concatenate digits). "
        "Use exactly two repetitions, six matched pairs and twelve attempts. Hold model digest, task hashes, evaluator, "
        "runtime and budgets constant; arithmetic is the only tool. Improvement requires "
        "treatment mean strictly greater than control, no paired regression, repeat stability "
        "and all integrity/retrieval checks. Falsifier: any failed integrity check, missing "
        "retrieval, regression, instability or no strict improvement. Do not claim significance."
    )
    proposal = await proposer.propose(question)
    if proposal.task_ids != ["XAT-02-FEEDBACK-001"]:
        raise ValueError("Designer changed the frozen task ID.")
    if proposal.seeds != [101, 211, 307] or proposal.repetitions != 2:
        raise ValueError("Designer changed the preregistered six-pair design.")
    if proposal.required_tools != ["arithmetic"] or not proposal.hypothesis.strip():
        raise ValueError("Designer exceeded tool scope or omitted a hypothesis.")

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    paired_path = out.with_name("autonomous-paired-experiment.json")
    command = [
        sys.executable, str(ROOT / "scripts/run_live_experience_learning_pair.py"),
        "--model", args.model, "--seeds", "101,211,307", "--repetitions", "2",
        "--memory-db", args.memory_db, "--runs-db", args.runs_db, "--output", str(paired_path),
    ]
    result = subprocess.run(
        command, cwd=ROOT, env={**os.environ, "OLLAMA_BASE_URL": args.base_url},
        text=True, capture_output=True, timeout=900,
    )
    if result.returncode:
        raise RuntimeError("Paired research execution failed; no claim permitted.\n" + result.stdout[-4000:] + result.stderr[-4000:])
    paired = json.loads(paired_path.read_text())
    acceptance = paired.get("acceptance", {})
    valid = (
        acceptance.get("observed_pairs") == 6
        and acceptance.get("all_pairs_valid") is True
        and acceptance.get("all_candidate_attempts_retrieved_experience") is True
    )
    improved = acceptance.get("strict_paired_improvement") is True
    artifact = {
        "schema": "agix-xat-autonomous-paired-research-v1",
        "model_identity": f"ollama/{args.model}@{digest}",
        "research_question": question,
        "design_proposal": proposal.model_dump(mode="json"),
        "activation": {"explicit": True, "actor": "explicit-ci-operator"},
        "preregistered_protocol": {
            "control": "no memory store attached",
            "treatment": "historical evaluator-grounded failure lesson retrieved",
            "task_id": "XAT-02-FEEDBACK-001", "seeds": [101, 211, 307],
            "repetitions": 2, "expected_pairs": 6, "expected_attempts": 12,
            "decision_rule": "strict treatment mean improvement, no paired regression, repeat stability, and all integrity/retrieval checks",
            "falsifier": "any invalid pair, missing retrieval, identity/hash/evaluator mismatch, regression, instability, or no strict improvement",
            "tool_allowlist": ["arithmetic"],
        },
        "paired_experiment": paired,
        "acceptance": {
            "all_six_pairs_valid": valid,
            "twelve_raw_attempts": len(paired.get("pairs", [])) == 6,
            "strict_paired_improvement": improved,
            "hypothesis_supported": valid and improved,
            "interpretation": "improvement demonstrated under this bounded protocol" if valid and improved else "no demonstrated improvement; hypothesis remains inconclusive",
        },
        "execution_stdout": result.stdout[-3000:],
    }
    payload = json.dumps(artifact, indent=2, sort_keys=True) + "\n"
    out.write_text(payload, encoding="utf-8")
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    Path(str(out) + ".sha256").write_text(sha + "  " + out.name + "\n")
    print(json.dumps({"artifact": str(out), "sha256": sha, "valid_pairs": valid, "improvement": improved}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
