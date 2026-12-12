import json
import re

import pytest

from agix_xat.models import AgentResponse
from agix_xat.transfer import (
    run_transfer_suite, compare_model_transfer, verify_transfer_report,
    verify_model_transfer_pairing,
)
from agix_xat.v2.memory import SQLiteMemoryStore
from agix_xat.v2.memory_lifecycle import MemoryManager


class HoldoutAdapter:
    def __init__(self, model):
        self.adapter_id = f"test:{model}"
        self.model = model

    async def execute(self, request, context):
        prompt = request.prompt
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
        else:
            name = re.search(r"VERIFIED PROCEDURE NAME: (.+)", prompt).group(1)
            a, b = map(int, re.search(r"Compute (\d+) \* (\d+)", prompt).groups())
            output = json.dumps({
                "procedure_name": name,
                "applied_steps": ["apply the verified procedure", "independently multiply and check"],
                "answer": a * b,
            })
        return AgentResponse(
            output=output, confidence=0.9, tool_calls=0,
            metadata={"model_provider": "test-provider", "model": self.model, "model_digest": f"digest-{self.model}"},
        )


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
async def test_cross_session_holdout_requires_verified_procedure_and_model_transfer_is_separate(tmp_path):
    memory = MemoryManager(SQLiteMemoryStore(tmp_path / "transfer-memory.sqlite3"), namespace="transfer-workspace")
    await memory.record_procedure(
        record_id="verified-procedure-1", name="check-each-operation",
        strategy="Write the operation, compute it, and independently verify the result.",
        successful=True, evidence_refs=["baseline://a", "candidate://b"],
        verifier_id="gate", verification_method="paired-frozen-evaluator-replay",
        promotion_evidence={
            "paired_attempt_count": 6,
            "expected_paired_attempt_count": 6,
            "regression_passed": True,
            "repeat_stable": True,
            "independent_verification_passed": True,
            "independent_verifier": "frozen-original-evaluator",
        },
    )
    reports = await compare_model_transfer(
        [HoldoutAdapter("model-a"), HoldoutAdapter("model-b")],
        seeds=[101], repetitions=1, memory_manager=memory,
    )
    assert len(reports) == 2
    for report in reports:
        assert report.overall_attempts == 4
        memory_attempt = next(x for x in report.attempts if x.task_id == "XAT-HOLDOUT-MEMORY-TRANSFER-001")
        assert memory_attempt.passed is True
        assert memory_attempt.evaluator_evidence["memory_record_id"] == "verified-procedure-1"
        assert (await verify_transfer_report(report, memory_manager=memory))["passed"] is True
    assert reports[0].model_identities != reports[1].model_identities
    assert verify_model_transfer_pairing(reports)["passed"] is True
