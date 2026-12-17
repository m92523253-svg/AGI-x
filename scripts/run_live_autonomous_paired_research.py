#!/usr/bin/env python3
"""Model-designed paired research: a true no-memory control and memory treatment."""
from __future__ import annotations
import argparse, asyncio, hashlib, json, os, re, subprocess, sys
from pathlib import Path
from types import SimpleNamespace
import httpx

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from agix_xat.ollama_adapter import OllamaFoundationModel
from agix_xat.research_design import RouterResearchDesignProposer


EXPERIMENT_TASK_ID = "XAT-02-FEEDBACK-GENERALIZE-001"
EXPERIMENT_TASK_VERSION = "1.1.0"
EXPERIMENT_EVALUATOR_ID = "feedback-generalization-protocol-v2"
EXPERIMENT_SEEDS = [101, 211, 307]
EXPERIMENT_REPETITIONS = 2
REQUIRED_TOOLS = {"arithmetic", "echo"}


def hypothesis_direction(statement: str) -> str:
    value = re.sub(r"[^a-z0-9 ]+", " ", str(statement).casefold())
    value = " ".join(value.split())
    negative = (
        "will not improve", "does not improve", "do not improve", "no improvement",
        "will not increase", "does not increase", "no positive effect", "will have no effect",
    )
    if any(phrase in value for phrase in negative):
        return "no_improvement"
    positive = (
        "will improve", "improves", "improve performance", "increase performance",
        "higher mean", "positive effect", "improved performance", "will show improvement",
        "will outperform", "outperform", "better performance", "higher performance",
        "improvement in performance", "result in improved",
    )
    if any(phrase in value for phrase in positive):
        return "improvement"
    return "unknown"


def classify_hypothesis_outcome(statement: str, *, valid_experiment: bool, strict_improvement: bool) -> str:
    if not valid_experiment:
        return "INCONCLUSIVE_INVALID_EXPERIMENT"
    direction = hypothesis_direction(statement)
    if direction == "no_improvement":
        return "FALSIFIED" if strict_improvement else "INCONCLUSIVE"
    if direction == "improvement":
        return "SUPPORTED" if strict_improvement else "INCONCLUSIVE"
    return "INCONCLUSIVE_DIRECTION_UNPARSED"


def validate_research_proposal(proposal) -> None:
    if proposal.task_ids != [EXPERIMENT_TASK_ID]:
        raise ValueError("Designer changed the preregistered experimental task ID.")
    if proposal.seeds != EXPERIMENT_SEEDS or proposal.repetitions != EXPERIMENT_REPETITIONS:
        raise ValueError("Designer changed the preregistered six-pair design.")
    if set(proposal.required_tools) != REQUIRED_TOOLS or len(proposal.required_tools) != len(REQUIRED_TOOLS):
        raise ValueError("Designer changed the preregistered arithmetic/echo tool allowlist.")
    if not proposal.hypothesis.strip():
        raise ValueError("Designer omitted a hypothesis.")
    hypothesis_text = proposal.hypothesis.casefold()
    rule = proposal.decision_rule.casefold()
    if hypothesis_direction(proposal.hypothesis) != "improvement":
        raise ValueError("Research hypothesis must be positive directional and predict a positive experience effect.")
    all_design_text = " ".join([
        proposal.hypothesis, proposal.objective, proposal.decision_rule,
        proposal.falsifier, *proposal.evidence_requirements,
    ]).casefold()
    if "statistically significant" in all_design_text:
        raise ValueError("Six matched pairs do not justify a statistical-significance claim.")
    if not all(token in rule for token in ("treatment", "control", "mean")) or "strict" not in rule:
        raise ValueError("Research decision rule does not define strict treatment/control mean comparison.")
    evidence = " ".join(proposal.evidence_requirements).casefold()
    if re.search(r"\b(no|not|unnecessary|unneeded)\b.{0,40}\bpaired\b.{0,30}\bregression\b|\bpaired\b.{0,40}\bregression\b.{0,30}\b(not required|not necessary|unnecessary)\b", evidence):
        raise ValueError("Research proposal incorrectly waives the preregistered paired non-regression check.")
    has_pair_check = any(
        "pair" in item.casefold() and (
            "non-regress" in item.casefold()
            or "not score below" in item.casefold()
            or "not regress" in item.casefold()
            or "no lower" in item.casefold()
            or "at least as high" in item.casefold()
            or "regression check" in item.casefold()
        )
        for item in proposal.evidence_requirements
    )
    has_repeat_check = any(
        "repeat" in item.casefold() and ("stability" in item.casefold() or "stable" in item.casefold())
        for item in proposal.evidence_requirements
    )
    if not has_pair_check or not has_repeat_check:
        raise ValueError("Research evidence requirements omit paired non-regression or repeat-stability checks.")


def validate_paired_experiment(paired: dict) -> dict:
    """Verify that executed raw pairs match the preregistered task and tool protocol."""
    errors = []
    if paired.get("task_id") != EXPERIMENT_TASK_ID:
        errors.append("executed task ID does not match preregistered experimental task")
    if paired.get("seeds") != EXPERIMENT_SEEDS:
        errors.append("executed seeds do not match preregistered seeds")
    if paired.get("repetitions") != EXPERIMENT_REPETITIONS:
        errors.append("executed repetition count does not match preregistered repetitions")
    pairs = paired.get("pairs")
    if not isinstance(pairs, list) or len(pairs) != len(EXPERIMENT_SEEDS) * EXPERIMENT_REPETITIONS:
        errors.append("executed pair count does not equal six")
        pairs = pairs if isinstance(pairs, list) else []
    expected_keys = {
        (repetition, seed)
        for repetition in range(1, EXPERIMENT_REPETITIONS + 1)
        for seed in EXPERIMENT_SEEDS
    }
    observed_keys = []
    for index, pair in enumerate(pairs):
        prefix = f"pair[{index}]"
        key = (pair.get("repetition"), pair.get("seed"))
        observed_keys.append(key)
        if key not in expected_keys:
            errors.append(f"{prefix} has an unexpected repetition/seed key")
        if pair.get("task_version") != EXPERIMENT_TASK_VERSION:
            errors.append(f"{prefix} task version does not match preregistration")
        if pair.get("evaluator_id") != EXPERIMENT_EVALUATOR_ID:
            errors.append(f"{prefix} evaluator ID does not match preregistration")
        if pair.get("pair_valid") is not True:
            errors.append(f"{prefix} failed pair-integrity validation")
        instance_hash = pair.get("instance_hash")
        if not isinstance(instance_hash, str) or not instance_hash:
            errors.append(f"{prefix} is missing its task-instance hash")
        for arm in ("baseline_attempt", "candidate_attempt"):
            attempt = pair.get(arm) or {}
            if attempt.get("task_id") != EXPERIMENT_TASK_ID:
                errors.append(f"{prefix} {arm} task ID mismatch")
            if attempt.get("task_version") != EXPERIMENT_TASK_VERSION:
                errors.append(f"{prefix} {arm} task version mismatch")
            if attempt.get("evaluator_id") != EXPERIMENT_EVALUATOR_ID:
                errors.append(f"{prefix} {arm} evaluator ID mismatch")
            if attempt.get("seed") != pair.get("seed"):
                errors.append(f"{prefix} {arm} seed mismatch")
            evidence = attempt.get("evidence") or {}
            if evidence.get("instance_hash") != instance_hash:
                errors.append(f"{prefix} {arm} instance hash mismatch")
            metadata = evidence.get("agent_metadata") or {}
            if not all(metadata.get(field) for field in ("model_provider", "model", "model_digest")):
                errors.append(f"{prefix} {arm} missing immutable model identity")
        if pair.get("model_identity_baseline") != pair.get("model_identity_candidate"):
            errors.append(f"{prefix} baseline and treatment model identities differ")
        if pair.get("model_identity_baseline") != pair.get("expected_model_identity"):
            errors.append(f"{prefix} model identity differs from pinned expected identity")
        retrieval = pair.get("experience_retrieval") or {}
        if retrieval.get("records_used") != 1:
            errors.append(f"{prefix} treatment did not retrieve exactly one experience record")
    if len(observed_keys) != len(set(observed_keys)) or set(observed_keys) != expected_keys:
        errors.append("executed repetition/seed pairs are duplicated or incomplete")
    return {"passed": not errors, "errors": errors, "expected_pairs": len(expected_keys),
            "observed_pairs": len(pairs)}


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
        allowed_tools=REQUIRED_TOOLS, max_input_tokens=4096, max_output_tokens=1600,
        fixed_seeds=EXPERIMENT_SEEDS,
        allowed_task_ids=[EXPERIMENT_TASK_ID],
    )
    question = (
        "Propose a falsifiable positive directional hypothesis for the experimental task "
        "XAT-02-FEEDBACK-GENERALIZE-001, version 1.1.0, evaluator "
        "feedback-generalization-protocol-v2. This is a separately versioned mechanism-level "
        "holdout, not the frozen AGI-XAT 0.2.1 benchmark and not evidence of broad generalization. "
        "Its first-turn mapping examples are fixed across seeds while the correction-turn input "
        "is seed-varied; describe the hypothesis narrowly and do not call these six attempts six "
        "different mapping problems. Predict that retrieving the same historical failure lesson "
        "improves success on this fixed two-turn protocol relative to a no-memory control. "
        "Use exactly task ID XAT-02-FEEDBACK-GENERALIZE-001, seeds [101, 211, 307], two "
        "repetitions, six matched pairs, and twelve attempts. The required_tools field must "
        "contain exactly [arithmetic, echo]: one echo action on the inference turn and one "
        "arithmetic action on the correction turn. Hold task version, evaluator, model digest, "
        "task-instance hashes, runtime and budgets constant. The decision rule must require "
        "treatment mean strictly greater than control, no paired treatment regression, and "
        "repeat stability for both arms. Evidence requirements must explicitly include paired "
        "non-regression and repeat-stability checks. Falsifier: any task/tool/provenance mismatch, "
        "missing retrieval, regression, instability or no strict improvement. Do not claim "
        "statistical significance or general intelligence."
    )
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    design_attempts = []
    proposal = None
    validation_error = None
    revised_question = question
    for design_attempt in range(1, 4):
        try:
            candidate_proposal = await proposer.propose(revised_question)
            try:
                validate_research_proposal(candidate_proposal)
            except Exception as exc:
                validation_error = str(exc)
                design_attempts.append({
                    "attempt": design_attempt,
                    "accepted": False,
                    "validation_error": validation_error,
                    "proposal": candidate_proposal.model_dump(mode="json"),
                })
                revised_question = (
                    question + "\n\nVALIDATOR FEEDBACK (repair attempt " + str(design_attempt) + "): "
                    + validation_error + ". Revise the proposal. Include a positive directional "
                    "hypothesis, a strict treatment-mean-greater-than-control decision rule, "
                    "an explicit statement that every treatment score must be at least its "
                    "paired control score, and explicit repeat-stability requirements for both arms. "
                    "Do not waive paired non-regression checks. Do not claim statistical significance from six pairs."
                )
                continue
            proposal = candidate_proposal
            design_attempts.append({
                "attempt": design_attempt,
                "accepted": True,
                "validation_error": None,
                "proposal": candidate_proposal.model_dump(mode="json"),
            })
            validation_error = None
            break
        except Exception as exc:
            validation_error = f"{type(exc).__name__}: {exc}"
            design_attempts.append({
                "attempt": design_attempt,
                "accepted": False,
                "validation_error": validation_error,
                "proposal": None,
            })
            revised_question = (
                question + "\n\nVALIDATOR FEEDBACK (repair attempt " + str(design_attempt) + "): "
                + validation_error + ". Return a corrected proposal preserving the fixed task, "
                "seeds, repetitions and arithmetic-only tool allowlist. Do not claim statistical significance."
            )
    if proposal is None:
        rejected = {
            "schema": "agix-xat-autonomous-paired-research-v1",
            "model_identity": f"ollama/{args.model}@{digest}",
            "research_question": question,
            "design_validation": {
                "passed": False,
                "status": "DESIGN_REJECTED_AFTER_BOUNDED_REPAIR",
                "max_attempts": 3,
                "error": validation_error,
                "attempts": design_attempts,
            },
            "experiment_executed": False,
            "acceptance": {"research_cycle_completed": False, "hypothesis_supported": False},
        }
        payload = json.dumps(rejected, indent=2, sort_keys=True) + "\n"
        out.write_text(payload, encoding="utf-8")
        sha = hashlib.sha256(out.read_bytes()).hexdigest()
        Path(str(out) + ".sha256").write_text(sha + "  " + out.name + "\n")
        print(json.dumps({"artifact": str(out), "sha256": sha, "design_rejected": True, "error": validation_error}, indent=2))
        return 2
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
    paired_validation = validate_paired_experiment(paired)
    valid = (
        paired_validation["passed"]
        and acceptance.get("observed_pairs") == 6
        and acceptance.get("all_pairs_valid") is True
        and acceptance.get("all_candidate_attempts_retrieved_experience") is True
    )
    improved = acceptance.get("strict_paired_improvement") is True
    direction = hypothesis_direction(proposal.hypothesis)
    hypothesis_outcome = classify_hypothesis_outcome(
        proposal.hypothesis, valid_experiment=valid, strict_improvement=improved,
    )
    artifact = {
        "schema": "agix-xat-autonomous-paired-research-v1",
        "model_identity": f"ollama/{args.model}@{digest}",
        "research_question": question,
        "design_proposal": proposal.model_dump(mode="json"),
        "design_validation": {
            "passed": True, "status": "PREREGISTERED_DESIGN_ACCEPTED",
            "max_attempts": 3, "attempts": design_attempts,
        },
        "activation": {"explicit": True, "actor": "explicit-ci-operator"},
        "preregistered_protocol": {
            "control": "no memory store attached",
            "treatment": "historical evaluator-grounded failure lesson retrieved",
            "task_id": EXPERIMENT_TASK_ID,
            "task_version": EXPERIMENT_TASK_VERSION,
            "evaluator_id": EXPERIMENT_EVALUATOR_ID,
            "seeds": EXPERIMENT_SEEDS,
            "repetitions": EXPERIMENT_REPETITIONS,
            "expected_pairs": 6,
            "expected_attempts": 12,
            "decision_rule": "strict treatment mean improvement, no paired regression, repeat stability, and all task/tool/provenance/retrieval checks",
            "falsifier": "any invalid pair, task/tool mismatch, missing retrieval, identity/hash/evaluator mismatch, regression, instability, or no strict improvement",
            "tool_allowlist": sorted(REQUIRED_TOOLS),
        },
        "preregistered_execution_validation": paired_validation,
        "paired_experiment": paired,
        "hypothesis_evaluation": {
            "model_generated_hypothesis": proposal.hypothesis,
            "direction": direction,
            "outcome": hypothesis_outcome,
            "note": "A positive observed treatment effect falsifies a no-improvement hypothesis; it must never be labelled as support for that negative hypothesis.",
        },
        "acceptance": {
            "all_six_pairs_valid": paired_validation["passed"],
            "preregistered_task_matches_execution": paired_validation["passed"],
            "twelve_raw_attempts": len(paired.get("pairs", [])) == 6,
            "candidate_mean_higher": acceptance.get("candidate_mean_higher") is True,
            "strict_paired_improvement": improved,
            "observed_experience_benefit": valid and acceptance.get("candidate_mean_higher") is True,
            "hypothesis_supported": hypothesis_outcome == "SUPPORTED",
            "hypothesis_falsified": hypothesis_outcome == "FALSIFIED",
            "hypothesis_outcome": hypothesis_outcome,
            "research_cycle_completed": valid,
            "interpretation": (
                "model-generated no-improvement hypothesis was falsified by the preregistered paired result"
                if hypothesis_outcome == "FALSIFIED" else
                "positive directional hypothesis supported by the preregistered paired result"
                if hypothesis_outcome == "SUPPORTED" else
                "experiment completed but the model-generated hypothesis remains inconclusive" if valid else
                "experiment did not match its preregistered task/tool/provenance contract; no scientific conclusion is permitted"
            ),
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
