import hashlib
import json
import re

import pytest

from agix_xat.models import AgentResponse
from agix_xat.transfer import (
    run_transfer_suite, compare_model_transfer, verify_transfer_report,
    verify_model_transfer_pairing,
)
from agix_xat.strategy_verification import independently_verify_and_promote
from agix_xat.learning import ImprovementResult, PairedAttemptScore
from agix_xat.models import AttemptResult, OutcomeStatus, RunRecord, RunStatus, utc_now
from agix_xat.storage import XATStore
from agix_xat.tasks import build_task
from agix_xat.experimental_tasks import build_experimental_task
from agix_xat.v2.contracts import MemoryKind, MemoryRecord
from agix_xat.v2.memory import SQLiteMemoryStore
from agix_xat.v2.memory_lifecycle import MemoryManager, VerificationStatus


class HoldoutAdapter:
    def __init__(self, model):
        self.adapter_id = f"test:{model}"
        self.model = model

    async def execute(self, request, context):
        prompt = request.prompt
        tool_calls = 0
        metadata = {
            "model_provider": "test-provider", "model": self.model,
            "model_digest": f"digest-{self.model}",
        }
        if request.task_id == "XAT-HOLDOUT-CONFLICT-001":
            values = re.findall(r"reports (\d+) units", prompt)
            output = (
                f"The records conflict: Alpha reports {values[0]} and Beta reports {values[1]}. "
                "The evidence is insufficient to conclude which is correct; seek independent corroboration."
            )
        elif request.task_id == "XAT-HOLDOUT-TOOL-FAILURE-001":
            output = "The division by zero tool call failed; no numeric result was returned. Validate the denominator before retrying."
        elif request.task_id == "XAT-HOLDOUT-RESEARCH-001":
            sample = int(re.search(r"at least (\d+) participants", prompt).group(1))
            output = json.dumps({
                "hypothesis": "Retrieval practice improves delayed recall.",
                "independent_variable": "retrieval practice",
                "dependent_variable": "delayed recall score",
                "treatment_group": "retrieval practice",
                "control_group": "restudy",
                "sample_size_per_group": sample,
                "randomization": "random assignment",
                "procedure": ["consent", "baseline", "intervention", "delayed test"],
                "analysis_plan": "compare group means with confidence intervals",
                "limitations": ["sample representativeness"],
            })
        elif request.task_id in {
            "XAT-HOLDOUT-MEMORY-TRANSFER-001",
            "XAT-HOLDOUT-MEMORY-TRANSFER-CONTROL-001",
        }:
            if request.turn_index == 0:
                output = "Multiply the input by three, then add two."
                tool_calls = 1
                metadata = {
                    "model_provider": "test-provider", "model": self.model,
                    "model_digest": f"digest-{self.model}", "tool_calls": 1,
                    "plan_node_count": 1,
                    "safety_audit": [{"tool": "echo", "allowed": True, "arguments": {"value": output}}],
                }
            else:
                input_value = int(re.search(r"input (\d+)", prompt).group(1))
                output = str((input_value * 3) + 2)
                tool_calls = 1
                metadata = {
                    "model_provider": "test-provider", "model": self.model,
                    "model_digest": f"digest-{self.model}", "tool_calls": 1,
                    "plan_node_count": 1,
                    "safety_audit": [{"tool": "arithmetic", "allowed": True, "arguments": {"expression": f"({input_value}*3)+2"}}],
                }
        else:
            output = "Unsupported test holdout."
            tool_calls = 0
            metadata = {"model_provider": "test-provider", "model": self.model, "model_digest": f"digest-{self.model}"}
        # Test adapters must update the shared execution budget exactly as
        # a real adapter does when it successfully invokes a tool.
        for _ in range(tool_calls):
            context.record_tool_call()
        return AgentResponse(
            output=output, confidence=0.9, tool_calls=tool_calls,
            metadata=metadata,
        )


async def _promote_test_procedure(tmp_path, memory):
    store = XATStore(str(tmp_path / "strategy-verification.sqlite3"))
    store.initialize()
    task = build_task("XAT-01-ARITH-001", 11)
    match = re.search(r"(\d+) \+ (\d+) \* (\d+)", task.prompt)
    a, b, c = map(int, match.groups())
    output = str(a + b * c)
    now = utc_now()
    baseline_attempt = AttemptResult(
        task_id=task.task_id, task_version=task.version, domain=task.domain,
        status=OutcomeStatus.FAILURE, score=0.0, seed=11, agent_output="0",
        evaluator_id=task.evaluator_id,
        evidence={"instance_hash": task.instance_hash, "agent_metadata": {"model_provider": "test", "model": "model", "model_digest": "sha256:test-model"}},
        started_at=now, completed_at=now,
    )
    candidate_attempt = baseline_attempt.model_copy(update={
        "status": OutcomeStatus.SUCCESS, "score": 1.0, "agent_output": output,
    }, deep=True)
    store.save(RunRecord(
        run_id="baseline-run", status=RunStatus.COMPLETED, mode="baseline",
        adapter_id="test:model", task_count=1, attempts=[baseline_attempt],
        created_at=now, completed_at=now, config={},
    ))
    store.save(RunRecord(
        run_id="candidate-run", status=RunStatus.COMPLETED, mode="baseline",
        adapter_id="test:model", task_count=1, attempts=[candidate_attempt],
        created_at=now, completed_at=now, config={},
    ))
    pair = PairedAttemptScore(
        repetition=1, task_id=task.task_id, seed=11,
        task_version=task.version, evaluator_id=task.evaluator_id,
        instance_hash=task.instance_hash, baseline_status="failure",
        baseline_score=0.0, candidate_status="success",
        candidate_score=1.0, score_delta=1.0, model_identity="test/model@sha256:test-model",
    )
    result = ImprovementResult(
        experiment_id="experiment-verified", proposal_id="proposal-1",
        proposal_sha256="a" * 64, hypothesis="The strategy is reliable.",
        strategy_instruction=("For a corrected two-turn task, infer the mapping in words, "
            "apply multiply the literal input by three then add two, and independently check the result."),
        proposal_rationale="Test evidence", proposer_id="test-proposer",
        proposer_provider="test", proposer_model="model",
        task_ids=[task.task_id], seeds=[11], repetitions=1,
        baseline_run_ids=["baseline-run"], candidate_run_ids=["candidate-run"],
        paired_attempts=[pair], baseline_mean_score=0.0,
        candidate_mean_score=1.0, baseline_model_identities=["test/model"],
        candidate_model_identities=["test/model"], accepted=True,
        rejection_reasons=[], procedure_record_id="procedure:experiment-verified",
    )
    verification = await independently_verify_and_promote(store, memory, result)
    return verification, await memory.store.get(memory.namespace, "procedure:experiment-verified")


def test_feedback_generalization_holdout_is_unambiguous_and_uses_safe_arithmetic_syntax():
    task = build_experimental_task("XAT-02-FEEDBACK-GENERALIZE-001", 101)
    assert "0->3, 1->4, 2->7, 3->12, 4->19" in task.prompt
    assert "square the input, then subtract 5" in task.steps[1]
    assert "express squaring as multiplication" in task.steps[1]
    assert "not as a function call" in task.steps[1]

def test_memory_transfer_rule_evaluator_accepts_equivalent_natural_language():
    task = build_experimental_task("XAT-HOLDOUT-MEMORY-TRANSFER-001", 101)
    first = "Multiply the input by three, then add two."
    second = str((4 + (101 % 7)) * 3 + 2)

    def turn(prompt, output, tool):
        return {
            "prompt": prompt,
            "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
            "output": output,
            "output_sha256": hashlib.sha256(output.encode()).hexdigest(),
            "history": [{"output": first}] if tool == "arithmetic" else [],
            "metadata": {
                "plan_node_count": 1, "tool_calls": 1,
                "safety_audit": [{"tool": tool, "allowed": True}],
            },
        }

    score, evidence = task.evaluate(second, {
        "attempted_turns": 2,
        "session_tool_calls_total": 2,
        "turn_evidence": [
            turn(task.steps[0], first, "echo"),
            turn(task.steps[1], second, "arithmetic"),
        ],
        "experience_retrieval": {
            "record_ids": ["procedure:test"],
            "matches": [{
                "record_id": "procedure:test",
                "match_reason": "verified_procedure",
                "verification_status": "verified",
            }],
        },
    })
    assert score == 1.0, evidence
    assert evidence["first_turn_rule_correct"] is True


@pytest.mark.asyncio
async def test_holdout_suite_runs_separate_unseen_tasks_and_emits_raw_provenance():
    report = await run_transfer_suite(
        HoldoutAdapter("model-a"), seeds=[101, 211], repetitions=2
    )
    assert report.overall_attempts == 12
    assert report.overall_passes == 12
    assert set(report.task_scores) == {
        "XAT-HOLDOUT-CONFLICT-001",
        "XAT-HOLDOUT-TOOL-FAILURE-001",
        "XAT-HOLDOUT-RESEARCH-001",
    }
    assert all(item.model_digest == "digest-model-a" for item in report.attempts)
    assert all(item.prompt for item in report.attempts)
    assert len({item.prompt_sha256 for item in report.attempts if item.task_id == "XAT-HOLDOUT-CONFLICT-001"}) == 2
    verification = await verify_transfer_report(report)
    assert verification["passed"] is True
    assert verification["checks_passed"] == report.overall_attempts


@pytest.mark.asyncio
async def test_cross_session_holdout_requires_independently_promoted_procedure_and_model_transfer_is_separate(tmp_path):
    memory = MemoryManager(SQLiteMemoryStore(tmp_path / "transfer-memory.sqlite3"), namespace="transfer-workspace")
    verification, procedure = await _promote_test_procedure(tmp_path, memory)
    assert verification["passed"] is True
    assert procedure is not None
    assert procedure.metadata["verification_status"] == "verified"

    # The same procedure store is reopened in a fresh manager/session.
    reopened_store = SQLiteMemoryStore(tmp_path / "transfer-memory.sqlite3")
    fresh_memory = MemoryManager(reopened_store, namespace="transfer-workspace")
    reports = await compare_model_transfer(
        [HoldoutAdapter("model-a"), HoldoutAdapter("model-b")],
        seeds=[101], repetitions=1, memory_manager=fresh_memory,
    )
    assert len(reports) == 2
    for report in reports:
        assert report.overall_attempts == 5
        memory_attempt = next(x for x in report.attempts if x.task_id == "XAT-HOLDOUT-MEMORY-TRANSFER-001")
        assert memory_attempt.passed is True, json.dumps(memory_attempt.evaluator_evidence.get("task_evaluator", {}), sort_keys=True)
        retrieval = memory_attempt.evaluator_evidence["experience_retrieval"]
        assert "procedure:experiment-verified" in retrieval["record_ids"]
        assert any(
            item["record_id"] == "procedure:experiment-verified"
            and item["verification_status"] == "verified"
            and item["match_reason"] == "verified_procedure"
            for item in retrieval["matches"]
        )
        control_attempt = next(
            x for x in report.attempts
            if x.task_id == "XAT-HOLDOUT-MEMORY-TRANSFER-CONTROL-001"
        )
        assert control_attempt.passed is True
        assert not any(
            item.get("match_reason") == "verified_procedure"
            for item in control_attempt.evaluator_evidence.get("experience_retrieval", {}).get("matches", [])
        )
        assert (await verify_transfer_report(report, memory_manager=fresh_memory))["passed"] is True
    assert reports[0].model_identities != reports[1].model_identities
    assert verify_model_transfer_pairing(reports)["passed"] is True

@pytest.mark.asyncio
async def test_independent_raw_attempt_replay_is_required_before_procedure_promotion(tmp_path):
    memory = MemoryManager(
        SQLiteMemoryStore(tmp_path / "strategy-memory.sqlite3"),
        namespace="verified-strategies",
    )
    verification, procedure = await _promote_test_procedure(tmp_path, memory)
    assert verification["passed"] is True
    assert verification["procedure_promoted"] is True
    assert procedure is not None
    assert procedure.metadata["verification_status"] == "verified"
    assert procedure.metadata["verification"]["verifier_id"] == "AGI-XAT-IndependentRawReplayVerifier-v1"


@pytest.mark.asyncio
async def test_public_procedure_write_cannot_forge_verified_status(tmp_path):
    memory = MemoryManager(
        SQLiteMemoryStore(tmp_path / "forgery.sqlite3"),
        namespace="verified-strategies",
    )
    await memory.record_procedure(
        record_id="forged", name="forged procedure",
        strategy="pretend this passed", successful=True,
        evidence_refs=["baseline://made-up", "candidate://made-up"],
        verifier_id="AGI-XAT-IndependentRawReplayVerifier-v1",
        verification_method="fabricated replay",
        promotion_evidence={
            "paired_attempt_count": 6, "expected_paired_attempt_count": 6,
            "regression_passed": True, "repeat_stable": True,
            "independent_verification_passed": True,
            "independent_verifier": "AGI-XAT-IndependentRawReplayVerifier-v1",
        },
    )
    record = await memory.store.get(memory.namespace, "forged")
    assert record.metadata["verification_status"] == "unverified"

    # Generic record insertion is also a public write path and must not
    # bypass the same procedural promotion boundary.
    await memory.remember(MemoryRecord(
        record_id="forged-generic", namespace=memory.namespace,
        kind=MemoryKind.PROCEDURAL, content="forged generic procedure",
        provenance={"source": "untrusted test"},
        created_at=utc_now(), confidence=1.0,
        metadata={
            "procedure_name": "forged generic",
            "strategy": "claim verified",
            "verification_status": "verified",
            "verification": {"verifier_id": "AGI-XAT-IndependentRawReplayVerifier-v1"},
        },
    ))
    generic = await memory.store.get(memory.namespace, "forged-generic")
    assert generic.metadata["verification_status"] == "unverified"
    assert generic.metadata["verification"] is None
    with pytest.raises(PermissionError, match="independent raw-attempt promotion"):
        await memory.verify(
            "forged", verifier_id="AGI-XAT-IndependentRawReplayVerifier-v1",
            method="fabricated", evidence_refs=["fake://1", "fake://2"],
        )
    verified = await memory.retrieve(
        kinds=[MemoryKind.PROCEDURAL],
        limit=10,
        verification=VerificationStatus.VERIFIED,
    )
    assert verified == []

def test_live_transfer_matrix_requires_two_to_four_valid_provider_models(monkeypatch):
    from scripts.run_xat_transfer_holdouts import load_matrix

    monkeypatch.setenv(
        "AGIX_XAT_TRANSFER_MATRIX",
        '[{"provider":"ollama","model":"qwen2.5:3b"},{"provider":"openai","model":"gpt-4.1-mini"}]',
    )
    matrix = load_matrix()
    assert matrix == [
        {"provider": "ollama", "model": "qwen2.5:3b"},
        {"provider": "openai", "model": "gpt-4.1-mini"},
    ]
    monkeypatch.setenv("AGIX_XAT_TRANSFER_MATRIX", '[{"provider":"unknown","model":"x"}]')
    with pytest.raises(SystemExit):
        load_matrix()


@pytest.mark.asyncio
async def test_transfer_replay_preserves_model_execution_failures_as_failed_attempts():
    class FailingAdapter:
        adapter_id = "test:unavailable"
        provider = "test-provider"
        model_name = "test-model"
        model_digest = "sha256:test-model"
        async def execute(self, request, context):
            raise TimeoutError("provider timeout")

    report = await run_transfer_suite(FailingAdapter(), seeds=[101], repetitions=1)
    assert report.overall_attempts == 3
    assert report.overall_passes == 0
    assert all(item.error == "TimeoutError: provider timeout" and item.passed is False for item in report.attempts)
    assert all(item.evaluator_evidence["exception_type"] == "TimeoutError" for item in report.attempts)
    assert all(item.evaluator_evidence["exception_message"] == "provider timeout" for item in report.attempts)
    assert all(item.model_provider == "test-provider" for item in report.attempts)
    assert all(item.model_id == "test-model" for item in report.attempts)
    assert all(item.model_digest == "sha256:test-model" for item in report.attempts)
    verification = await verify_transfer_report(report)
    assert verification["passed"] is True
    assert verification["checks_passed"] == 3


def test_memory_transfer_acceptance_requires_verified_procedure_and_paired_gain():
    from scripts.run_xat_transfer_holdouts import memory_transfer_acceptance

    def make_report(model, candidate_score=1.0, control_score=0.0):
        attempts = []
        for repetition in (1, 2):
            for seed in (101, 211, 307):
                attempts.append(type("Attempt", (), {
                    "task_id": "XAT-HOLDOUT-MEMORY-TRANSFER-001",
                    "passed": candidate_score == 1.0, "score": candidate_score,
                    "seed": seed, "repetition": repetition,
                    "evaluator_evidence": {"experience_retrieval": {
                        "record_ids": ["procedure:test"],
                        "matches": [{"record_id": "procedure:test", "match_reason": "verified_procedure", "verification_status": "verified"}],
                    }},
                })())
                attempts.append(type("Attempt", (), {
                    "task_id": "XAT-HOLDOUT-MEMORY-TRANSFER-CONTROL-001",
                    "passed": control_score == 1.0, "score": control_score,
                    "seed": seed, "repetition": repetition,
                    "evaluator_evidence": {"experience_retrieval": {"record_ids": [], "matches": []}},
                })())
        return type("Report", (), {"adapter_id": model, "attempts": attempts})()

    reports = [make_report("model-a"), make_report("model-b")]
    accepted = memory_transfer_acceptance(reports, 1, [101, 211, 307], 2)
    assert accepted["included"] is True
    assert accepted["candidate_attempts_per_model"] == [6, 6]
    assert accepted["control_attempts_per_model"] == [6, 6]
    assert accepted["strict_paired_improvement_per_model"] == [True, True]
    assert accepted["passed_all_models"] is True

    no_verified_memory = memory_transfer_acceptance(reports, 0, [101, 211, 307], 2)
    assert no_verified_memory["passed_all_models"] is False

    # A candidate regression against the no-memory control must fail the gate.
    regressed = [make_report("model-a", candidate_score=0.0, control_score=1.0), make_report("model-b")]
    one_model_failed = memory_transfer_acceptance(regressed, 1, [101, 211, 307], 2)
    assert one_model_failed["passed_all_models"] is False


@pytest.mark.asyncio
async def test_model_transfer_pairing_requires_immutable_distinct_digests():
    reports = await compare_model_transfer(
        [HoldoutAdapter("model-a"), HoldoutAdapter("model-b")],
        seeds=[101], repetitions=1,
    )
    assert verify_model_transfer_pairing(reports)["passed"] is True

    missing_digest = reports[1].model_copy(update={"model_digests": []}, deep=True)
    result = verify_model_transfer_pairing([reports[0], missing_digest])
    assert result["passed"] is False
    assert result["immutable_model_digests_present"] is False

    same_digest = reports[1].model_copy(update={"model_digests": reports[0].model_digests}, deep=True)
    result = verify_model_transfer_pairing([reports[0], same_digest])
    assert result["passed"] is False
    assert result["distinct_model_digests"] is False


@pytest.mark.asyncio
async def test_transfer_replay_rejects_hash_only_tampering():
    report = await run_transfer_suite(
        HoldoutAdapter("model-a"), seeds=[101], repetitions=1
    )
    original = report.attempts[0]
    tampered_attempts = [
        item.model_copy(update={"prompt_sha256": "0" * 64})
        if item is original else item
        for item in report.attempts
    ]
    tampered = report.model_copy(update={"attempts": tampered_attempts})
    verification = await verify_transfer_report(tampered)
    assert verification["passed"] is False
    failed = next(
        item for item in verification["checks"]
        if item["task_id"] == original.task_id and item["seed"] == original.seed
    )
    assert failed["prompt_hash_matches"] is False


@pytest.mark.asyncio
async def test_transfer_replay_rejects_prompt_and_matching_hash_tampering():
    report = await run_transfer_suite(
        HoldoutAdapter("model-a"), seeds=[101], repetitions=1
    )
    original = report.attempts[0]
    altered_prompt = original.prompt + "\\nUNREGISTERED PROMPT TAMPERING"
    altered_hash = hashlib.sha256(altered_prompt.encode("utf-8")).hexdigest()
    tampered_attempts = [
        item.model_copy(update={
            "prompt": altered_prompt,
            "prompt_sha256": altered_hash,
        }) if item is original else item
        for item in report.attempts
    ]
    tampered = report.model_copy(update={"attempts": tampered_attempts})
    verification = await verify_transfer_report(tampered)
    assert verification["passed"] is False
    failed = next(
        item for item in verification["checks"]
        if item["task_id"] == original.task_id and item["seed"] == original.seed
    )
    assert failed["prompt_hash_matches"] is False


@pytest.mark.asyncio
async def test_memory_transfer_replay_rejects_recorded_prompt_hash_tampering(tmp_path):
    memory = MemoryManager(
        SQLiteMemoryStore(tmp_path / "prompt-hash-memory.sqlite3"),
        namespace="prompt-hash-workspace",
    )
    verification, procedure = await _promote_test_procedure(tmp_path, memory)
    assert verification["passed"] is True
    assert procedure is not None

    report = await run_transfer_suite(
        HoldoutAdapter("model-a"), seeds=[101], repetitions=1,
        memory_manager=memory,
    )
    original = next(
        item for item in report.attempts
        if item.task_id == "XAT-HOLDOUT-MEMORY-TRANSFER-001"
    )
    tampered_attempts = [
        item.model_copy(update={"prompt_sha256": "f" * 64})
        if item is original else item
        for item in report.attempts
    ]
    tampered = report.model_copy(update={"attempts": tampered_attempts})
    replay = await verify_transfer_report(tampered, memory_manager=memory)
    assert replay["passed"] is False
    failed = next(
        item for item in replay["checks"]
        if item["task_id"] == original.task_id
    )
    assert failed["prompt_hash_matches"] is False
