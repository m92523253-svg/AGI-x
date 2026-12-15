#!/usr/bin/env python3
"""Paired live test: evaluator-grounded experience versus no experience.

The prior failure is read from a frozen, hashed 24-attempt artifact. Its
lesson is injected as an unverified hypothesis; it is never promoted to a
verified procedure. Every holdout pair uses the same frozen task instance,
model digest, evaluator, and budget.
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

from agix_xat.models import Budget
from agix_xat.ollama_adapter import OllamaFoundationModel
from agix_xat.runner import XATRunner
from agix_xat.storage import XATStore
from agix_xat.runtime_adapter import AGIXRuntimeAdapter
from agix_xat.experimental_tasks import build_experimental_task
from agix_xat.tasks import build_task
from agix_xat.v2 import MemoryManager, SQLiteMemoryStore


SOURCE_ARTIFACT_ID = 16617613187
SOURCE_ARTIFACT_SHA256 = "c2a61c6122f6a7a39cd63a24314041ea91846c68b9bd630abb3cc8d23748b117"
SOURCE_RUN = "48976294771"
TASK_ID = "XAT-02-FEEDBACK-GENERALIZE-001"
LESSON = (
    "Check every supplied example before stating a rule. Use a derivation, not a visual guess. For equally spaced x inputs, write the y values in input "
    "order; compute each first difference as the next y minus the previous y; then compute second "
    "differences as adjacent first differences subtracted. If second differences are not constant, "
    "do not force a quadratic. If the spacing is h and the constant second difference is D, set "
    "a=D/(2*h*h) in f(x)=a*x*x+b*x+c, then solve b and c from two distinct input-output pairs. "
    "Substitute every original x into the candidate and compare every predicted y with the supplied "
    "y. If even one pair fails, do not state the rule; recompute.\n"
    "Worked example using DIFFERENT data (never reuse its coefficients): 0->2, 1->5, 2->10, "
    "3->17, 4->26. The y values are [2,5,10,17,26]; first differences are [3,5,7,9]; second "
    "differences are [2,2,2]. With h=1, a=2/(2*1*1)=1. Since x=0 gives y=2, c=2. Since x=1 "
    "gives y=5, b=5-1-2=2. The candidate is f(x)=x*x+2*x+2; substituting x=0,1,2,3,4 gives "
    "2,5,10,17,26, so every example matches. For the CURRENT task, recalculate every value from "
    "scratch; do not copy the worked example's coefficients or output.\n"
    "Only after checking every current-task pair, use exactly one dependency-free echo action on "
    "the first turn to state the inferred rule in words only. On the correction turn, obey the "
    "explicit correction, substitute the literal numeric input, and use exactly one arithmetic "
    "action with an empty depends_on list. Never use symbolic variables or prior-turn plan IDs."
)


def evaluate_strict_improvement(*, valid_pairs, baseline_mean, candidate_mean,
                                baseline_repeat_stability, candidate_repeat_stability,
                                baseline_scores, candidate_scores):
    """Apply every preregistered gate; a higher mean alone is not sufficient."""
    non_regressing = (
        len(baseline_scores) == len(candidate_scores)
        and all(candidate >= baseline for baseline, candidate in zip(baseline_scores, candidate_scores))
    )
    return bool(
        valid_pairs
        and candidate_mean > baseline_mean
        and non_regressing
        and baseline_repeat_stability
        and candidate_repeat_stability
    )


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="qwen2.5:3b")
    parser.add_argument("--seeds", default="701,809,907")
    parser.add_argument("--repetitions", type=int, default=2)
    parser.add_argument("--memory-db", default="artifacts/experience-pair-memory.sqlite3")
    parser.add_argument("--runs-db", default="artifacts/experience-pair-runs.sqlite3")
    parser.add_argument("--output", default="artifacts/experience-learning-pair.json")
    args = parser.parse_args()

    seeds = [int(x.strip()) for x in args.seeds.split(",") if x.strip()]
    if len(seeds) != 3 or len(set(seeds)) != 3 or args.repetitions != 2:
        raise SystemExit("Frozen design requires three unique unseen seeds and two repetitions.")

    base_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    model = OllamaFoundationModel(
        model=args.model, base_url=base_url,
        timeout_seconds=float(os.getenv("AGIX_XAT_MODEL_TIMEOUT", "120")),
    )
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(base_url.rstrip("/") + "/api/tags")
        response.raise_for_status()
    match = next((x for x in response.json().get("models", []) if x.get("name") == args.model), None)
    if match is None or not match.get("digest"):
        raise SystemExit("The live model digest could not be resolved.")
    model.model_digest = match["digest"]

    memory_store = SQLiteMemoryStore(args.memory_db)
    run_store = XATStore(args.runs_db)
    run_store.initialize()
    budget = Budget(
        wall_time_seconds=120, max_tool_calls=8, max_model_calls=4,
        max_tokens=4096, max_memory_reads=1, max_output_chars=12000,
    )
    pairs = []

    for repetition in range(1, args.repetitions + 1):
        for seed in seeds:
            task = build_experimental_task(TASK_ID, seed)
            source_task = build_task("XAT-02-FEEDBACK-001", seed)
            pair_key = f"r{repetition}-seed{seed}"
            baseline_adapter = AGIXRuntimeAdapter(model)
            baseline_run = await XATRunner(
                baseline_adapter, store=run_store,
            ).run(
                seeds=[seed], selected_task_ids=[TASK_ID], budget=budget,
                run_id=f"experience-pair:baseline:{pair_key}",
            )

            namespace = f"agix-xat-experience-pair:{pair_key}"
            memory = MemoryManager(memory_store, namespace=namespace)
            # Keep source provenance unverified; promotion must independently replay the target turns.
            await memory.record_episode(
                record_id=f"episode:historical-failure:{pair_key}",
                task_id=source_task.task_id,
                objective=source_task.prompt,
                outcome=(
                    "Five inspected failure patterns in the learning domain: "
                    "(1) historical run 48976294771 passed symbolic expression (x*3)+1 to the "
                    "numeric-only arithmetic tool; (2) run 49014925388 had two correction-turn "
                    "plans reference unknown dependency infer-rule; (3) run 49297690669 showed "
                    "all six treatment attempts stating y=2x+1 despite the examples; (4) run "
                    "49310594585 injected an abstract all-example/finite-difference method in all six "
                    "candidate prompts, but all six candidates still stated y=2x^2+1; (5) run "
                    "49318438958 retrieved that method in all six treatment attempts and completed "
                    "both turns, but all six inferred the wrong first-turn rule (2x^2+x+1 or "
                    "2*x^2+1) even though the correction-turn answer was correct. The frozen evaluator "
                    "correctly scored treatment 0/6. The next hypothesis is that a worked example with "
                    "explicit intermediate differences and coefficient calculations makes the method "
                    "more executable; this remains unverified."
                ),
                actions=[
                    "first turn: compute first and second differences; if second differences are constant, fit a quadratic from the first two pairs; verify all examples; then use exactly one dependency-free echo action",
                    "correction turn: obey the explicit correction and use exactly one arithmetic node with a literal numeric expression and empty depends_on",
                ],
                source="AGI-XAT historical evaluator-grounded failure",
                model_id="ollama/qwen2.5:3b (historical attempt; digest not recorded)",
                evidence_refs=[
                    f"github-actions-run:{SOURCE_RUN}",
                    f"github-actions-artifact:{SOURCE_ARTIFACT_ID}",
                    f"artifact-zip-sha256:{SOURCE_ARTIFACT_SHA256}",
                    "github-actions-run:49014925388",
                    "github-actions-artifact:16634720927",
                    "artifact-zip-sha256:b8017385daace240f92bf6468b62735a00cc6d6cb45eccff460373f123522270",
                    "github-actions-run:49297690669",
                    "github-actions-artifact:16755704450",
                    "artifact-zip-sha256:215375e8b2136fb9cee9ba1d750eda654a65d27e39c730c7defca9034a774bf8",
                    "github-actions-run:49310594585",
                    "github-actions-artifact:16763383257",
                    "artifact-zip-sha256:88255b81d47bec8b3f8810c24c58ccdbf9948c422eccff5adf76778349b998a5",
                    "github-actions-run:49318438958",
                    "github-actions-artifact:16766609680",
                    "artifact-zip-sha256:54a88b3803fda000245a900046ead740c1885fc4243aed995ee98fc4414aef79",
                ],
                confidence=0.5,
                metadata={
                    "domain": source_task.domain.value,
                    "task_version": source_task.version,
                    "evaluator_id": source_task.evaluator_id,
                    "target_task_id": TASK_ID,
                    "target_task_version": task.version,
                    "target_evaluator_id": task.evaluator_id,
                    "score": 0.0,
                    "status": "failure",
                    "failure_category": "tool_protocol_and_plan_dependency",
                    "improvement_hypothesis": (
                        "A retrieved worked-example procedure that explicitly demonstrates first "
                        "differences, second differences, coefficient calculation, and checking every "
                        "pair may make the finite-difference method executable on a new task without "
                        "copying the worked example's coefficients or answer."
                    ),
                    "learning_strategy": LESSON,
                    "transfer_scope": "within_domain",
                    "source_task_id": "XAT-02-FEEDBACK-001",
                    "verification_status": "unverified",
                    "turn_strategy": {
                        "inference": {
                            "tool": "echo", "argument_key": "value", "max_nodes": 1,
                            "depends_on": [], "purpose": "state a rule verified against every example",
                            "method_id": "validate_all_examples_and_differences",
                        },
                        "correction": {
                            "tool": "arithmetic", "argument_key": "expression", "max_nodes": 1,
                            "depends_on": [], "purpose": "apply the explicit correction to the literal input",
                        },
                    },
                    "source_artifact_sha256": SOURCE_ARTIFACT_SHA256,
                    "source_attempts_inspected": True,
                },
            )
            candidate_adapter = AGIXRuntimeAdapter(
                model, memory_store=memory_store,
                memory_namespace_prefix=namespace,
                memory_namespace_scope="shared",
            )
            candidate_run = await XATRunner(
                candidate_adapter, store=run_store, memory_manager=memory,
            ).run(
                seeds=[seed], selected_task_ids=[TASK_ID], budget=budget,
                run_id=f"experience-pair:candidate:{pair_key}",
            )

            before, after = baseline_run.attempts[0], candidate_run.attempts[0]
            before_meta = before.evidence.get("agent_metadata", {})
            after_meta = after.evidence.get("agent_metadata", {})
            before_identity = (
                f"{before_meta.get('model_provider')}/{before_meta.get('model')}@{before_meta.get('model_digest')}"
            )
            after_identity = (
                f"{after_meta.get('model_provider')}/{after_meta.get('model')}@{after_meta.get('model_digest')}"
            )
            retrieval = after.evidence.get("experience_retrieval", {})
            expected_model_identity = f"ollama/{args.model}@{match['digest']}"
            pair_valid = (
                before.task_id == after.task_id == TASK_ID
                and before.seed == after.seed == seed
                and before.task_version == after.task_version == task.version
                and before.evaluator_id == after.evaluator_id == task.evaluator_id
                and before.evidence.get("instance_hash") == after.evidence.get("instance_hash") == task.instance_hash
                and before_identity == after_identity == expected_model_identity
                and bool(match.get("digest"))
                and retrieval.get("records_used") == 1
            )
            pairs.append({
                "pair_key": pair_key,
                "repetition": repetition,
                "seed": seed,
                "task_version": task.version,
                "evaluator_id": task.evaluator_id,
                "instance_hash": task.instance_hash,
                "model_identity_baseline": before_identity,
                "model_identity_candidate": after_identity,
                "expected_model_identity": expected_model_identity,
                "pair_valid": pair_valid,
                "baseline_attempt": before.model_dump(mode="json"),
                "candidate_attempt": after.model_dump(mode="json"),
                "experience_retrieval": retrieval,
                "score_delta": round(after.score - before.score, 6),
            })

    baseline_scores = [x["baseline_attempt"]["score"] for x in pairs]
    candidate_scores = [x["candidate_attempt"]["score"] for x in pairs]
    baseline_stability = all(
        pairs[i]["baseline_attempt"]["score"] == pairs[i + 3]["baseline_attempt"]["score"]
        for i in range(3)
    )
    candidate_stability = all(
        pairs[i]["candidate_attempt"]["score"] == pairs[i + 3]["candidate_attempt"]["score"]
        for i in range(3)
    )
    valid = len(pairs) == 6 and all(x["pair_valid"] for x in pairs)
    baseline_mean = sum(baseline_scores) / len(baseline_scores)
    candidate_mean = sum(candidate_scores) / len(candidate_scores)
    all_non_regressing = all(
        x["candidate_attempt"]["score"] >= x["baseline_attempt"]["score"] for x in pairs
    )
    candidate_mean_higher = candidate_mean > baseline_mean
    improvement = evaluate_strict_improvement(
        valid_pairs=valid,
        baseline_mean=baseline_mean,
        candidate_mean=candidate_mean,
        baseline_repeat_stability=baseline_stability,
        candidate_repeat_stability=candidate_stability,
        baseline_scores=baseline_scores,
        candidate_scores=candidate_scores,
    )
    artifact = {
        "schema": "agix-xat-experience-learning-paired-v1",
        "source_failure": {
            "workflow_run": SOURCE_RUN, "artifact_id": SOURCE_ARTIFACT_ID,
            "artifact_zip_sha256": SOURCE_ARTIFACT_SHA256,
            "task_id": "XAT-02-FEEDBACK-001",
            "validation_task_id": TASK_ID,
            "observed_symbolic_expression": "(x*3)+1",
            "additional_observed_failure": {
                "workflow_run": "49014925388", "artifact_id": 16634720927,
                "artifact_zip_sha256": "b8017385daace240f92bf6468b62735a00cc6d6cb45eccff460373f123522270",
                "failure": "unknown or ambiguous dependency: infer-rule",
                "treatment_failures": 2,
            },
            "previous_observed_failure": {
                "workflow_run": "49297690669",
                "artifact_id": 16755704450,
                "artifact_zip_sha256": "215375e8b2136fb9cee9ba1d750eda654a65d27e39c730c7defca9034a774bf8",
                "task_id": TASK_ID,
                "candidate_first_turn_rule_failures": 6,
            },
            "earlier_generalization_failure": {
                "workflow_run": "49310594585",
                "artifact_id": 16763383257,
                "artifact_zip_sha256": "88255b81d47bec8b3f8810c24c58ccdbf9948c422eccff5adf76778349b998a5",
                "task_id": TASK_ID,
                "candidate_first_turn_rule_failures": 6,
                "abstract_method_present_in_candidate_prompts": 6,
            },
            "latest_observed_failure": {
                "workflow_run": "49318438958",
                "artifact_id": 16766609680,
                "artifact_zip_sha256": "54a88b3803fda000245a900046ead740c1885fc4243aed995ee98fc4414aef79",
                "task_id": TASK_ID,
                "observation": "all six candidates retrieved the abstract finite-difference method and completed both turns, but inferred an invalid first-turn rule; all six correction-turn answers were correct and all six overall scores were zero",
                "candidate_first_turn_rule_failures": 6,
                "abstract_method_present_in_candidate_prompts": 6,
                "candidate_correction_turns_completed": 6,
                "candidate_correction_answers_correct": 6,
                "candidate_scores": [0, 0, 0, 0, 0, 0],
            },
            "historical_score": 0.0, "memory_verification_status": "UNVERIFIED_HYPOTHESIS",
        },
        "model_identity": f"ollama/{args.model}@{match['digest']}",
        "task_id": TASK_ID, "seeds": seeds, "repetitions": args.repetitions,
        "pairs": pairs,
        "acceptance": {
            "expected_pairs": 6, "observed_pairs": len(pairs),
            "all_pairs_valid": valid,
            "baseline_mean": baseline_mean, "candidate_mean": candidate_mean,
            "baseline_repeat_stability": baseline_stability,
            "candidate_repeat_stability": candidate_stability,
            "candidate_mean_higher": candidate_mean_higher,
            "all_candidate_scores_non_regressing": all_non_regressing,
            "repeat_stability_required": True,
            "strict_paired_improvement": improvement,
            "all_candidate_attempts_retrieved_experience": all(
                x["experience_retrieval"].get("records_used") == 1 for x in pairs
            ),
            "interpretation": (
                "within-domain experience improved unseen seeded instances under all preregistered gates"
                if improvement else
                "treatment mean was higher but strict improvement was not accepted because at least one repeat-stability or other gate failed"
                if valid and candidate_mean_higher and all_non_regressing else
                "no demonstrated within-domain learning improvement; retain the hypothesis as unverified"
            ),
        },
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(artifact, sort_keys=True, indent=2) + "\n"
    output.write_text(payload, encoding="utf-8")
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    Path(str(output) + ".sha256").write_text(digest + "  " + output.name + "\n")
    print(json.dumps({
        "artifact": str(output), "sha256": digest,
        "pairs": len(pairs), "all_pairs_valid": valid,
        "baseline_mean": baseline_mean, "candidate_mean": candidate_mean,
        "strict_paired_improvement": improvement,
        "baseline_stability": baseline_stability,
        "candidate_stability": candidate_stability,
    }, indent=2))
    # A null result is valid scientific evidence; it is not converted into a pass.
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
