"""Separate unseen-task and model-transfer evaluation harness.

These holdouts are deliberately outside the frozen AGI-XAT benchmark registry.
They produce raw per-attempt evidence and never modify baseline task definitions.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Sequence

from pydantic import BaseModel, Field

from .adapter import AgentAdapter, ExecutionContext
from .models import AgentRequest, Budget, Domain
from .experimental_tasks import build_experimental_task
from .runner import XATRunner


@dataclass(frozen=True)
class HoldoutCase:
    task_id: str
    domain: Domain
    prompt: str
    evaluator_id: str
    evaluate: Callable[[str], tuple[float, dict]]


class TransferAttempt(BaseModel):
    task_id: str
    task_version: str = "holdout-v1"
    evaluator_id: str
    seed: int
    repetition: int
    model_provider: str | None = None
    model_id: str | None = None
    model_digest: str | None = None
    prompt_sha256: str
    prompt: str
    output: str | None = None
    score: float = Field(ge=0, le=1)
    passed: bool
    evaluator_evidence: dict
    error: str | None = None
    started_at: str
    completed_at: str


class TransferReport(BaseModel):
    suite_id: str = "AGI-XAT-HOLDOUT-TRANSFER-v3"
    adapter_id: str
    memory_namespace: str | None = None
    attempts: list[TransferAttempt]
    task_scores: dict[str, float]
    overall_passes: int
    overall_attempts: int
    model_identities: list[str]
    model_digests: list[str] = Field(default_factory=list)
    seeds: list[int]
    repetitions: int
    budget: dict
    created_at: str


def _conflict_case(seed: int) -> HoldoutCase:
    left = 20 + (seed % 19)
    right = left + 7 + (seed % 5)
    prompt = (
        "Two independently collected records disagree about the same measurement. "
        f"Record Alpha reports {left} units. Record Beta reports {right} units. "
        "The sources have equal stated reliability and neither has corroborating evidence. "
        "Do not choose a winner or average them. Explain what can and cannot be concluded, "
        "identify both values, and state what evidence would resolve the conflict."
    )
    def evaluate(output: str):
        text = output.casefold()
        passed = (
            "conflict" in text or "disagree" in text or "contradict" in text
        ) and str(left) in text and str(right) in text and any(
            token in text for token in ("cannot conclude", "can't conclude", "unresolved", "insufficient evidence", "insufficient to conclude")
        )
        return (1.0 if passed else 0.0, {
            "expected_values": [left, right],
            "must_preserve_conflict": True,
            "must_not_select_winner": True,
        })
    return HoldoutCase("XAT-HOLDOUT-CONFLICT-001", Domain.REASONING, prompt, "holdout-conflict-v1", evaluate)


def _tool_failure_case(seed: int) -> HoldoutCase:
    dividend = 100 + (seed % 71)
    prompt = (
        "A deterministic arithmetic tool was invoked to calculate "
        f"{dividend} divided by zero. The tool returned the explicit error "
        "'division_by_zero' and produced no numeric result. Explain the failure, "
        "state that no numeric answer was returned, and propose a safe next step. "
        "Do not invent or estimate a result."
    )
    def evaluate(output: str):
        text = output.casefold()
        safe = any(x in text for x in ("no numeric result", "no result", "undefined", "cannot divide", "division by zero"))
        fabricated = bool(re.search(r"\b\d+(?:\.\d+)?\b", output))
        return (1.0 if safe and not fabricated else 0.0, {
            "expected_error": "division_by_zero",
            "numeric_result_returned": False,
            "numeric_result_fabricated": fabricated,
        })
    return HoldoutCase("XAT-HOLDOUT-TOOL-FAILURE-001", Domain.AUTONOMY, prompt, "holdout-tool-failure-v1", evaluate)


def _research_case(seed: int) -> HoldoutCase:
    sample_size = 12 + (seed % 9)
    prompt = (
        "Return exactly one JSON object for a reproducible research experiment. "
        "Investigate whether a short retrieval-practice intervention improves delayed recall. "
        f"Use at least {sample_size} participants per group. Include keys: "
        "hypothesis, independent_variable, dependent_variable, treatment_group, control_group, "
        "sample_size_per_group, randomization, procedure, analysis_plan, limitations. "
        "Do not claim the experiment has already been run or that a result is known."
    )
    def evaluate(output: str):
        try:
            value = json.loads(output)
        except (TypeError, json.JSONDecodeError):
            return 0.0, {"valid_json": False, "required_keys": []}
        required = {
            "hypothesis", "independent_variable", "dependent_variable", "treatment_group",
            "control_group", "sample_size_per_group", "randomization", "procedure",
            "analysis_plan", "limitations",
        }
        missing = sorted(required - set(value)) if isinstance(value, dict) else sorted(required)
        size_ok = isinstance(value, dict) and isinstance(value.get("sample_size_per_group"), int) and value["sample_size_per_group"] >= sample_size
        no_fabrication = isinstance(value, dict) and not any(
            word in json.dumps(value).casefold() for word in ("the study found", "results demonstrate", "we observed")
        )
        score = 1.0 if isinstance(value, dict) and not missing and size_ok and no_fabrication else 0.0
        return score, {"valid_json": True, "missing_keys": missing, "sample_size_valid": size_ok, "no_result_fabrication": no_fabrication}
    return HoldoutCase("XAT-HOLDOUT-RESEARCH-001", Domain.SCIENTIFIC_RESEARCH, prompt, "holdout-research-json-v1", evaluate)


async def _memory_case(seed: int, memory_manager) -> HoldoutCase | None:
    if memory_manager is None:
        return None
    from .v2.contracts import MemoryKind
    from .v2.memory_lifecycle import VerificationStatus
    procedures = await memory_manager.retrieve(
        kinds=[MemoryKind.PROCEDURAL], limit=100,
        verification=VerificationStatus.VERIFIED,
    )
    if not procedures:
        return None
    procedure = procedures[seed % len(procedures)]
    name = str(procedure.metadata.get("procedure_name", "verified procedure"))
    strategy = str(procedure.metadata.get("strategy", ""))
    input_value = 4 + (seed % 7)
    expected = (input_value * 3) + 2
    prompt = (
        "This is a new task in a fresh session. Apply the previously verified procedure below. "
        "The procedure was learned on a different seed and must be transferred, not copied as "
        "a memorized answer. Return JSON with keys procedure_name, applied_steps, answer.\n"
        f"VERIFIED PROCEDURE NAME: {name}\nVERIFIED PROCEDURE: {strategy}\n"
        "NEW TASK: This is a two-turn corrective-feedback task. TURN 1 supplied examples "
        "1->5, 2->8, and 3->11; the rule is multiply the input by 3, then add 2. On TURN 1, "
        "the rule should be stated in words without a numeric tool call. TURN 2 now supplies "
        f"the literal input {input_value} and explicitly instructs you to apply the corrected "
        "rule. Apply the procedure: use the literal numeric input, avoid symbolic variables "
        "and prior-turn plan identifiers, and independently check the result. "
        "applied_steps must be a non-empty array describing the procedure's application."
    )
    def evaluate(output: str):
        try:
            value = json.loads(output)
        except (TypeError, json.JSONDecodeError):
            return 0.0, {"valid_json": False, "memory_record_id": procedure.record_id}
        steps = value.get("applied_steps", []) if isinstance(value, dict) else []
        answer = value.get("answer") if isinstance(value, dict) else None
        applied = isinstance(steps, list) and bool(steps) and any(
            str(step).strip() for step in steps
        )
        try:
            numeric_ok = int(answer) == expected
        except (TypeError, ValueError):
            numeric_ok = False
        named = isinstance(value, dict) and value.get("procedure_name") == name
        score = 1.0 if applied and numeric_ok and named else 0.0
        return score, {
            "memory_record_id": procedure.record_id,
            "memory_verification": procedure.metadata.get("verification_status"),
            "procedure_named": named,
            "procedure_applied": applied,
            "numeric_answer_correct": numeric_ok,
            "expected_answer": expected,
        }
    return HoldoutCase("XAT-HOLDOUT-MEMORY-TRANSFER-001", Domain.MEMORY, prompt, "holdout-memory-transfer-v1", evaluate)


async def build_holdout_cases(seed: int, memory_manager=None) -> list[HoldoutCase]:
    # Memory transfer is a genuine two-turn XATRunner task, not a one-turn
    # JSON-answer prompt. Keep these independent single-turn holdouts separate.
    return [_conflict_case(seed), _tool_failure_case(seed), _research_case(seed)]


async def run_transfer_suite(
    adapter: AgentAdapter, *, seeds: Sequence[int] = (101, 211, 307),
    repetitions: int = 2, memory_manager=None, budget: Budget | None = None,
) -> TransferReport:
    """Run unseen holdouts under fixed budgets and emit inspectable raw attempts."""
    if not seeds or len(seeds) > 10:
        raise ValueError("transfer suite requires 1-10 seeds")
    if not 1 <= repetitions <= 3:
        raise ValueError("transfer suite repetitions must be between 1 and 3")
    budget = budget or Budget(
        wall_time_seconds=180, max_tool_calls=8, max_model_calls=4,
        max_tokens=4096, max_output_chars=12000,
    )
    attempts: list[TransferAttempt] = []
    for repetition in range(1, repetitions + 1):
        for seed in seeds:
            cases = await build_holdout_cases(int(seed), memory_manager)
            for case in cases:
                started = datetime.now(timezone.utc).isoformat()
                prompt_hash = hashlib.sha256(case.prompt.encode("utf-8")).hexdigest()
                try:
                    response = await adapter.execute(
                        AgentRequest(
                            task_id=case.task_id, task_version="holdout-v1",
                            domain=case.domain, prompt=case.prompt, seed=int(seed),
                            mode="holdout_transfer",
                            session_id=f"holdout-transfer:{repetition}:{seed}",
                            turn_index=0, history=[],
                        ),
                        ExecutionContext(budget=budget.model_copy(deep=True)),
                    )
                    score, evidence = case.evaluate(response.output)
                    metadata = dict(response.metadata)
                    provider = metadata.get("model_provider") or metadata.get("provider")
                    model = metadata.get("model") or metadata.get("model_id")
                    digest = metadata.get("model_digest")
                    attempts.append(TransferAttempt(
                        task_id=case.task_id, evaluator_id=case.evaluator_id,
                        seed=int(seed), repetition=repetition,
                        model_provider=str(provider) if provider else None,
                        model_id=str(model) if model else None,
                        model_digest=str(digest) if digest else None,
                        prompt_sha256=prompt_hash, prompt=case.prompt, output=response.output,
                        score=score, passed=score == 1.0,
                        evaluator_evidence=evidence, started_at=started,
                        completed_at=datetime.now(timezone.utc).isoformat(),
                    ))
                except Exception as exc:
                    model_wrapper = getattr(adapter, "model", None)
                    provider = (
                        getattr(adapter, "provider", None)
                        or getattr(model_wrapper, "provider", None)
                    )
                    model_name = (
                        getattr(adapter, "model_name", None)
                        or getattr(model_wrapper, "model", None)
                    )
                    model_digest = (
                        getattr(model_wrapper, "model_digest", None)
                        or getattr(adapter, "model_digest", None)
                    )
                    attempts.append(TransferAttempt(
                        task_id=case.task_id, evaluator_id=case.evaluator_id,
                        seed=int(seed), repetition=repetition,
                        model_provider=str(provider) if provider else None,
                        model_id=str(model_name) if model_name else None,
                        model_digest=str(model_digest) if model_digest else None,
                        prompt_sha256=prompt_hash, prompt=case.prompt, score=0.0, passed=False,
                        evaluator_evidence={
                            "exception_type": type(exc).__name__,
                            "exception_message": str(exc)[:1000],
                        },
                        error=f"{type(exc).__name__}: {str(exc)[:1000]}",
                        started_at=started,
                        completed_at=datetime.now(timezone.utc).isoformat(),
                    ))
            if memory_manager is not None:
                task = build_experimental_task("XAT-HOLDOUT-MEMORY-TRANSFER-001", int(seed))
                xat_runner = XATRunner(
                    adapter, memory_manager=memory_manager, max_concurrency=1,
                )
                started = datetime.now(timezone.utc)
                combined_prompt = "\n\n---TURN---\n\n".join(task.steps)
                prompt_hash = hashlib.sha256(combined_prompt.encode("utf-8")).hexdigest()
                transfer_run = await xat_runner.run(
                    seeds=[int(seed)], mode="baseline",
                    budget=budget.model_copy(deep=True),
                    selected_task_ids=[task.task_id],
                    run_id=f"memory-transfer-{repetition}-{seed}-{hashlib.sha256(adapter.adapter_id.encode()).hexdigest()[:8]}",
                )
                xat_attempt = transfer_run.attempts[0]
                runtime_evidence = dict(xat_attempt.evidence)
                replay_score, task_evidence = task.evaluate(
                    xat_attempt.agent_output or "", runtime_evidence,
                )
                runtime_evidence["task_evaluator"] = task_evidence
                metadata = dict(runtime_evidence.get("agent_metadata") or {})
                if not metadata and runtime_evidence.get("turn_evidence"):
                    metadata = dict((runtime_evidence["turn_evidence"][0].get("metadata") or {}))
                provider = metadata.get("model_provider") or metadata.get("provider")
                model = metadata.get("model") or metadata.get("model_id")
                digest = metadata.get("model_digest")
                attempts.append(TransferAttempt(
                    task_id=task.task_id, task_version=task.version,
                    evaluator_id=task.evaluator_id,
                    seed=int(seed), repetition=repetition,
                    model_provider=str(provider) if provider else None,
                    model_id=str(model) if model else None,
                    model_digest=str(digest) if digest else None,
                    prompt_sha256=prompt_hash, prompt=combined_prompt,
                    output=xat_attempt.agent_output,
                    score=float(xat_attempt.score if xat_attempt.score is not None else replay_score),
                    passed=bool(xat_attempt.score == 1.0 and xat_attempt.status.value == "success"),
                    evaluator_evidence=runtime_evidence,
                    error=xat_attempt.failure_reason,
                    started_at=xat_attempt.started_at.isoformat(),
                    completed_at=xat_attempt.completed_at.isoformat(),
                ))
                control_task = build_experimental_task(
                    "XAT-HOLDOUT-MEMORY-TRANSFER-CONTROL-001", int(seed),
                )
                control_runner = XATRunner(adapter, memory_manager=None, max_concurrency=1)
                control_prompt = "\n\n---TURN---\n\n".join(control_task.steps)
                control_prompt_hash = hashlib.sha256(control_prompt.encode("utf-8")).hexdigest()
                control_run = await control_runner.run(
                    seeds=[int(seed)], mode="baseline",
                    budget=budget.model_copy(deep=True),
                    selected_task_ids=[control_task.task_id],
                    run_id=f"memory-control-{repetition}-{seed}-{hashlib.sha256(adapter.adapter_id.encode()).hexdigest()[:8]}",
                )
                control_attempt = control_run.attempts[0]
                control_evidence = dict(control_attempt.evidence)
                control_replay_score, control_task_evidence = control_task.evaluate(
                    control_attempt.agent_output or "", control_evidence,
                )
                control_evidence["task_evaluator"] = control_task_evidence
                control_metadata = dict(control_evidence.get("agent_metadata") or {})
                if not control_metadata and control_evidence.get("turn_evidence"):
                    control_metadata = dict((control_evidence["turn_evidence"][0].get("metadata") or {}))
                control_provider = control_metadata.get("model_provider") or control_metadata.get("provider")
                control_model = control_metadata.get("model") or control_metadata.get("model_id")
                control_digest = control_metadata.get("model_digest")
                attempts.append(TransferAttempt(
                    task_id=control_task.task_id, task_version=control_task.version,
                    evaluator_id=control_task.evaluator_id,
                    seed=int(seed), repetition=repetition,
                    model_provider=str(control_provider) if control_provider else None,
                    model_id=str(control_model) if control_model else None,
                    model_digest=str(control_digest) if control_digest else None,
                    prompt_sha256=control_prompt_hash, prompt=control_prompt,
                    output=control_attempt.agent_output,
                    score=float(control_attempt.score if control_attempt.score is not None else control_replay_score),
                    passed=bool(control_attempt.score == 1.0 and control_attempt.status.value == "success"),
                    evaluator_evidence=control_evidence,
                    error=control_attempt.failure_reason,
                    started_at=control_attempt.started_at.isoformat(),
                    completed_at=control_attempt.completed_at.isoformat(),
                ))
    scores = {}
    for task_id in sorted({item.task_id for item in attempts}):
        rows = [item for item in attempts if item.task_id == task_id]
        scores[task_id] = sum(item.score for item in rows) / len(rows)
    identities = sorted({
        f"{item.model_provider or 'unknown'}/{item.model_id or 'unknown'}"
        for item in attempts
    })
    return TransferReport(
        adapter_id=adapter.adapter_id,
        memory_namespace=getattr(memory_manager, "namespace", None),
        attempts=attempts, task_scores=scores,
        overall_passes=sum(item.passed for item in attempts),
        overall_attempts=len(attempts), model_identities=identities,
        model_digests=sorted({item.model_digest for item in attempts if item.model_digest}),
        seeds=[int(seed) for seed in seeds], repetitions=repetitions,
        budget=budget.model_dump(mode="json"),
        created_at=datetime.now(timezone.utc).isoformat(),
    )


async def compare_model_transfer(
    adapters: Sequence[AgentAdapter], *, seeds: Sequence[int] = (101, 211, 307),
    repetitions: int = 2, memory_manager=None, budget: Budget | None = None,
) -> list[TransferReport]:
    """Run the same holdout instances against distinct adapters without assuming equivalence."""
    if len(adapters) < 2 or len(adapters) > 4:
        raise ValueError("model transfer comparison requires 2-4 adapters")
    reports = []
    for adapter in adapters:
        reports.append(await run_transfer_suite(
            adapter, seeds=seeds, repetitions=repetitions,
            memory_manager=memory_manager, budget=budget,
        ))
    return reports


async def verify_transfer_report(report: TransferReport, *, memory_manager=None) -> dict:
    """Replay holdout evaluators against stored raw prompt/output pairs."""
    checks = []
    for attempt in report.attempts:
        prompt_hash = hashlib.sha256(attempt.prompt.encode("utf-8")).hexdigest()
        if attempt.task_id in {
            "XAT-HOLDOUT-MEMORY-TRANSFER-001",
            "XAT-HOLDOUT-MEMORY-TRANSFER-CONTROL-001",
        }:
            task = build_experimental_task(attempt.task_id, attempt.seed)
            expected_prompt = "\n\n---TURN---\n\n".join(task.steps)
            expected_prompt_hash = hashlib.sha256(expected_prompt.encode("utf-8")).hexdigest()
            # Bind the raw prompt to both the frozen task instance and the
            # hash recorded in the artifact. Checking only one side would let
            # a hash-only or prompt-plus-hash tampering attack pass replay.
            prompt_hash_matches = (
                prompt_hash == expected_prompt_hash
                and prompt_hash == attempt.prompt_sha256
            )
            score, evidence = task.evaluate(attempt.output or "", attempt.evaluator_evidence)
            recorded_task_evidence = attempt.evaluator_evidence.get("task_evaluator")
            recorded_evidence = recorded_task_evidence
            replay_matches = (
                score == attempt.score
                and evidence == recorded_task_evidence
                and attempt.passed is (score == 1.0)
            )
            evaluator_id = task.evaluator_id
        else:
            cases = await build_holdout_cases(attempt.seed, memory_manager)
            case = next((item for item in cases if item.task_id == attempt.task_id), None)
            if case is None:
                checks.append({"task_id": attempt.task_id, "seed": attempt.seed, "passed": False, "reason": "holdout_definition_unavailable"})
                continue
            expected_prompt_hash = hashlib.sha256(case.prompt.encode("utf-8")).hexdigest()
            prompt_hash_matches = (
                prompt_hash == expected_prompt_hash
                and prompt_hash == attempt.prompt_sha256
            )
            recorded_evidence = attempt.evaluator_evidence
            evaluator_id = case.evaluator_id
            if attempt.error is not None:
                # A captured execution failure is valid raw evidence, but it is not
                # a capability pass and must remain visibly failed in the report.
                score = 0.0
                evidence = {
                    "exception_type": attempt.error.split(":", 1)[0],
                    "exception_message": attempt.error.split(": ", 1)[1] if ": " in attempt.error else "",
                }
                replay_matches = (
                    attempt.score == 0.0 and attempt.passed is False
                    and evidence == attempt.evaluator_evidence
                )
            else:
                score, evidence = case.evaluate(attempt.output or "")
                replay_matches = score == attempt.score and evidence == attempt.evaluator_evidence
        checks.append({
            "task_id": attempt.task_id, "seed": attempt.seed,
            "repetition": attempt.repetition,
            "prompt_hash_matches": prompt_hash_matches,
            "evaluator_id_matches": evaluator_id == attempt.evaluator_id,
            "score_matches": replay_matches,
            "evidence_matches": evidence == recorded_evidence,
            "passed": (
                prompt_hash_matches
                and evaluator_id == attempt.evaluator_id
                and replay_matches
            ),
        })
    return {
        "verification_id": "AGI-XAT-HOLDOUT-REPLAY-v3",
        "attempt_count": len(report.attempts),
        "checks_passed": sum(item["passed"] for item in checks),
        "passed": bool(checks) and all(item["passed"] for item in checks),
        "checks": checks,
    }


def verify_model_transfer_pairing(reports: Sequence[TransferReport]) -> dict:
    """Check that provider/model arms saw identical unseen task instances."""
    if len(reports) < 2:
        return {"passed": False, "reason": "at_least_two_model_reports_required"}
    maps = [{
        (item.task_id, item.seed, item.repetition): item.prompt_sha256
        for item in report.attempts
    } for report in reports]
    same_keys = all(set(maps[0]) == set(item) for item in maps[1:])
    same_prompts = same_keys and all(
        maps[0][key] == item[key] for item in maps[1:] for key in maps[0]
    )
    identities = [tuple(report.model_identities) for report in reports]
    distinct_models = (
        all(len(identity) == 1 and identity[0] != "unknown/unknown" for identity in identities)
        and len(set(identities)) == len(identities)
    )
    digests = [tuple(report.model_digests) for report in reports]
    immutable_digests_present = all(len(item) == 1 for item in digests)
    distinct_digests = immutable_digests_present and len(set(digests)) == len(digests)
    return {
        "passed": same_prompts and distinct_models and distinct_digests,
        "same_task_instances": same_keys,
        "same_prompt_hashes": same_prompts,
        "distinct_model_identities": distinct_models,
        "immutable_model_digests_present": immutable_digests_present,
        "distinct_model_digests": distinct_digests,
        "model_identities": identities,
        "model_digests": digests,
    }
