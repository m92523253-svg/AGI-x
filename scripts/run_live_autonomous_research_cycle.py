#!/usr/bin/env python3
"""Run one bounded live AGI-XAT research-design-to-evidence cycle.

The model may propose a design, but the script accepts only the frozen learning
task, three declared seeds, two repetitions, and the arithmetic tool. Campaign
activation is an explicit CLI flag. A blocked/inconclusive scientific outcome
still produces a successful evidence artifact; it is not converted to a CI pass.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import httpx

from agix_xat.kernel import CognitiveKernel
from agix_xat.models import Budget
from agix_xat.ollama_adapter import OllamaFoundationModel
from agix_xat.research import CampaignStatus, ResearchCoordinator
from agix_xat.research_design import (
    RouterResearchDesignProposer,
    create_research_campaign_from_design,
)
from agix_xat.runtime_adapter import AGIXRuntimeAdapter
from agix_xat.storage import XATStore
from agix_xat.v2 import MemoryManager, SQLiteMemoryStore
from agix_xat.v2.contracts import MemoryKind, MemoryQuery


class OllamaResearchRouter:
    """Minimal ModelRouter-compatible client restricted to the local Ollama API."""

    def __init__(self, model: str, base_url: str):
        self.model = model
        self.base_url = base_url.rstrip("/")

    async def complete(self, route, request):
        messages = [
            {"role": message.role, "content": message.content}
            for message in request.messages
        ]
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "format": request.response_schema,
            "options": {
                "temperature": 0,
                "num_predict": request.budget.max_output_tokens,
            },
        }
        async with httpx.AsyncClient(timeout=180.0) as client:
            response = await client.post(self.base_url + "/api/chat", json=payload)
            response.raise_for_status()
        body = response.json()
        text = body.get("message", {}).get("content")
        if not isinstance(text, str) or not text.strip():
            raise RuntimeError("Ollama research-design response was empty")
        return SimpleNamespace(
            text=text,
            provider_id="ollama",
            model_id=self.model,
        )


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="qwen2.5:3b")
    parser.add_argument("--base-url", default=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"))
    parser.add_argument("--namespace", default="agix-xat-autonomous-research")
    parser.add_argument("--memory-db", default="artifacts/autonomous-research-memory.sqlite3")
    parser.add_argument("--runs-db", default="artifacts/autonomous-research-runs.sqlite3")
    parser.add_argument("--output", default="artifacts/autonomous-research-cycle.json")
    parser.add_argument("--activate", action="store_true")
    args = parser.parse_args()
    if not args.activate:
        raise SystemExit("Refusing to execute a DRAFT campaign without explicit --activate.")

    model = OllamaFoundationModel(
        model=args.model,
        base_url=args.base_url,
        timeout_seconds=float(os.getenv("AGIX_XAT_MODEL_TIMEOUT", "120")),
    )
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(args.base_url.rstrip("/") + "/api/tags")
        response.raise_for_status()
        models = response.json().get("models", [])
    selected = next((item for item in models if item.get("name") == args.model), None)
    if selected is None or not selected.get("digest"):
        raise SystemExit("Could not resolve the selected Ollama model's immutable digest.")
    model.model_digest = selected["digest"]

    router = OllamaResearchRouter(args.model, args.base_url)
    proposer = RouterResearchDesignProposer(
        router, route="research",
        allowed_tools={"arithmetic"},
        max_input_tokens=4096,
        max_output_tokens=1600,
    )
    question = (
        "Design a bounded, falsifiable within-domain learning experiment specifically "
        "for frozen task XAT-02-FEEDBACK-001. Test whether prior evaluator-grounded "
        "experience retrieval improves performance across fresh seeded instances, "
        "without copying prior answers. Use exactly seeds 11, 23, and 37; exactly "
        "two repetitions; and only the registered arithmetic tool. Require raw "
        "attempts, instance hashes, evaluator IDs, immutable model digest, retrieved "
        "memory record IDs, per-seed scores, repeat stability, and an explicit "
        "comparison against a no-experience condition. State a decision rule and a "
        "clear falsifier."
    )
    proposal = await proposer.propose(question)
    expected_task = "XAT-02-FEEDBACK-001"
    if proposal.task_ids != [expected_task]:
        raise ValueError("research design must select only the frozen learning task")
    if proposal.seeds != [11, 23, 37] or proposal.repetitions != 2:
        raise ValueError("research design must preserve the preregistered seeds and repetitions")
    if proposal.required_tools != ["arithmetic"]:
        raise ValueError("research design exceeded the preregistered arithmetic tool allowlist")

    memory_store = SQLiteMemoryStore(args.memory_db)
    memory = MemoryManager(memory_store, namespace=args.namespace)
    run_store = XATStore(args.runs_db)
    run_store.initialize()
    coordinator = ResearchCoordinator(
        run_store,
        CognitiveKernel(run_store, memory_manager=memory, max_auto_improvements=0),
    )
    budget = Budget(
        wall_time_seconds=120,
        max_tool_calls=8,
        max_model_calls=4,
        max_tokens=4096,
        max_memory_reads=2,
        max_output_chars=12000,
    )
    hypothesis, campaign = create_research_campaign_from_design(
        coordinator,
        proposal,
        workspace="agix-xat-live-research",
        budget=budget,
        actor="live-research-design-agent",
    )
    if campaign.max_total_attempts != 6:
        raise ValueError("campaign attempt bound does not match the preregistered 6-attempt design")

    draft_campaign = campaign.model_dump(mode="json")
    coordinator.activate(campaign.campaign_id, workspace=campaign.workspace, actor="explicit-ci-operator")
    adapter = AGIXRuntimeAdapter(
        model,
        memory_store=memory_store,
        memory_namespace_prefix=args.namespace,
        memory_namespace_scope="shared",
    )

    advances = []
    for _ in range(8):
        step = await coordinator.advance(
            campaign.campaign_id, adapter, workspace=campaign.workspace
        )
        advances.append({
            "action": step.action,
            "executed_run_id": step.executed_run_id,
            "campaign_status": step.campaign.status.value,
            "next_action": step.campaign.next_action,
        })
        if step.campaign.status in {
            CampaignStatus.COMPLETED, CampaignStatus.BLOCKED,
            CampaignStatus.PAUSED,
        }:
            break
    final_campaign = coordinator.get(campaign.campaign_id, workspace=campaign.workspace)
    if final_campaign is None:
        raise RuntimeError("research campaign disappeared from the durable store")
    final_hypothesis = run_store.get_hypothesis(
        hypothesis.hypothesis_id, workspace=campaign.workspace
    )
    run_ids = [
        run_id for milestone in final_campaign.milestones for run_id in milestone.run_ids
    ]
    raw_runs = []
    metacognitive = []
    for run_id in run_ids:
        run = run_store.get(run_id)
        if run is not None:
            raw_runs.append(run.model_dump(mode="json"))
        report = run_store.get_metacognitive_report(run_id)
        if report is not None:
            metacognitive.append(json.loads(report) if isinstance(report, str) else report)
    experiences = await memory_store.search(MemoryQuery(
        namespace=args.namespace, text="", kinds=[MemoryKind.EPISODIC], limit=100,
    ))
    experience_summary = [{
        "record_id": item.record_id,
        "domain": item.metadata.get("domain"),
        "task_id": item.metadata.get("task_id"),
        "status": item.metadata.get("status"),
        "score": item.metadata.get("score"),
        "failure_category": item.metadata.get("failure_category"),
        "learning_strategy": item.metadata.get("learning_strategy"),
        "transfer_scope": item.metadata.get("transfer_scope"),
    } for item in experiences]

    artifact = {
        "schema": "agix-xat-live-autonomous-research-cycle-v1",
        "model_identity": f"ollama/{args.model}@{model.model_digest}",
        "research_designer": {"provider": "ollama", "model": args.model, "digest": model.model_digest},
        "research_question": question,
        "design_proposal": proposal.model_dump(mode="json"),
        "draft_campaign_before_activation": draft_campaign,
        "activation": {"explicit": True, "actor": "explicit-ci-operator"},
        "campaign": final_campaign.model_dump(mode="json"),
        "hypothesis": final_hypothesis.model_dump(mode="json") if final_hypothesis else None,
        "advances": advances,
        "raw_runs": raw_runs,
        "metacognitive_reports": metacognitive,
        "persistent_experiences": experience_summary,
        "acceptance": {
            "attempts_expected": 6,
            "attempts_observed": sum(len(run.get("attempts", [])) for run in raw_runs),
            "all_task_instances_frozen": all(
                all(attempt.get("evidence", {}).get("instance_hash") for attempt in run.get("attempts", []))
                for run in raw_runs
            ),
            "all_model_identities_present": all(
                all(
                    attempt.get("evidence", {}).get("agent_metadata", {}).get("model_digest")
                    for attempt in run.get("attempts", [])
                )
                for run in raw_runs
            ),
            "campaign_completed": final_campaign.status == CampaignStatus.COMPLETED,
            "hypothesis_supported": bool(final_hypothesis and final_hypothesis.status.value == "supported"),
            "interpretation": (
                "supported" if final_campaign.status == CampaignStatus.COMPLETED
                else "inconclusive_or_refuted; inspect raw attempts and revise the hypothesis"
            ),
        },
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(artifact, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    Path(str(output) + ".sha256").write_text(digest + "  " + output.name + "\n", encoding="utf-8")
    print(json.dumps({
        "artifact": str(output),
        "sha256": digest,
        "campaign_status": final_campaign.status.value,
        "hypothesis_status": final_hypothesis.status.value if final_hypothesis else "missing",
        "attempts": artifact["acceptance"]["attempts_observed"],
        "memory_records": len(experience_summary),
        "model_identity": artifact["model_identity"],
    }, indent=2))
    # Scientific outcomes (including a falsified hypothesis) are data, not CI failures.
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
