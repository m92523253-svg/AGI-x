import asyncio
import json
import os
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from agix_xat.adapter import ExecutionContext
from agix_xat.models import AgentRequest, Budget, Domain, OutcomeStatus
from agix_xat.runner import XATRunner
from agix_xat.runtime_adapter import AGIXRuntimeAdapter, AgentExecutionFailure, _xat_task_current_state


class ScriptedFoundationModel:
    provider = "test"
    model = "scripted-plan-model"

    def __init__(self, value="42", tool="echo", confidence=0.8, risk="LOW"):
        self.value = value
        self.tool = tool
        self.confidence = confidence
        self.risk = risk
        self.calls = 0

    async def generate(self, prompt, **kwargs):
        self.calls += 1
        plan = {
            "objective": "complete the AGI-XAT task",
            "nodes": [{
                "id": "answer",
                "description": "Return the evaluated answer",
                "tool": self.tool,
                "arguments": {"value": self.value} if self.tool == "echo" else {"expression": self.value},
                "depends_on": [],
                "risk": self.risk,
                "expected_value": 1.0,
                "timeout_seconds": 10,
                "retries": 0,
            }],
            "assumptions": [],
            "success_criteria": ["all nodes complete"],
            "confidence": self.confidence,
        }
        return SimpleNamespace(
            text=json.dumps(plan),
            usage={"input": 12, "output": 30},
            provider=self.provider,
            model=self.model,
        )


# Regression guard: normalize case-insensitive risk enums before runtime plan validation.
# Final integration rerun also verifies failed-plan trace capture end to end.
class AGIXRuntimeAdapterTests(unittest.IsolatedAsyncioTestCase):
    async def test_failed_arithmetic_attempt_retains_sanitized_plan_trace(self):
        model = ScriptedFoundationModel(value="x**2-5", tool="arithmetic")
        model.model_digest = "sha256:test-model-digest"
        adapter = AGIXRuntimeAdapter(model)
        request = AgentRequest(
            task_id="XAT-INTEGRATION-FAILED-ARITHMETIC-001", task_version="1.0.0",
            domain=Domain.REASONING, prompt="Evaluate the numeric expression.",
            seed=12, mode="baseline",
        )
        context = ExecutionContext(Budget())
        with self.assertRaises(AgentExecutionFailure) as caught:
            await adapter.execute(request, context)
        trace = caught.exception.evidence.get("plan_trace") or []
        self.assertEqual(len(trace), 1)
        self.assertEqual(trace[0]["tool"], "arithmetic")
        self.assertEqual(trace[0]["arguments"].get("expression"), "x**2-5")
        self.assertTrue(trace[0]["arguments_sha256"])

    async def test_lowercase_risk_enum_is_normalized_before_plan_validation(self):
        model = ScriptedFoundationModel(value="42", risk="low")
        model.model_digest = "sha256:test-model-digest"
        adapter = AGIXRuntimeAdapter(model)
        request = AgentRequest(
            task_id="XAT-INTEGRATION-LOWERCASE-RISK-001", task_version="1.0.0",
            domain=Domain.REASONING, prompt="Return the answer 42.",
            seed=11, mode="baseline",
        )
        context = ExecutionContext(Budget())
        response = await adapter.execute(request, context)
        self.assertEqual(response.output, "42")
        self.assertEqual(response.metadata["planner_argument_sanitization"]["normalized_risk_values"], 1)

    async def test_actual_stage_8147_runtime_executes_model_plan(self):
        model = ScriptedFoundationModel(value="42")
        model.model_digest = "sha256:test-model-digest"
        adapter = AGIXRuntimeAdapter(model)
        request = AgentRequest(
            task_id="XAT-INTEGRATION-001", task_version="1.0.0",
            domain=Domain.REASONING, prompt="Return the answer 42.",
            seed=7, mode="baseline",
        )
        context = ExecutionContext(Budget())
        response = await adapter.execute(request, context)
        self.assertEqual(response.output, "42")
        self.assertEqual(response.metadata["runtime"], "AGI-X Stage 8.14.4.7 AgentRuntime")
        self.assertEqual(response.metadata["runtime_status"], "COMPLETED")
        self.assertEqual(response.metadata["model_calls"], 1)
        self.assertEqual(response.metadata["model_digest"], "sha256:test-model-digest")
        self.assertEqual(response.metadata["tool_calls"], 1)
        self.assertEqual(context.tool_calls_used, 1)
        self.assertEqual(model.calls, 1)

    async def test_planner_argument_metadata_is_preserved_outside_tool_validation(self):
        class DirtyArgsModel(ScriptedFoundationModel):
            async def generate(self, prompt, **kwargs):
                response = await super().generate(prompt, **kwargs)
                plan = json.loads(response.text)
                plan["nodes"][0]["arguments"].update({
                    "depends_on": [], "risk": "LOW", "expected_value": 1.0,
                    "timeout_seconds": 10, "retries": 0,
                    "idempotency_key": None, "success_condition": "done",
                })
                response.text = json.dumps(plan)
                return response

        adapter = AGIXRuntimeAdapter(DirtyArgsModel(value="42"))
        request = AgentRequest(
            task_id="XAT-SANITIZE-001", task_version="1.0.0",
            domain=Domain.REASONING, prompt="Return the answer 42.",
            seed=18, mode="baseline",
        )
        response = await adapter.execute(request, ExecutionContext(Budget()))
        self.assertEqual(response.output, "42")
        sanitation = response.metadata["planner_argument_sanitization"]
        self.assertEqual(sanitation["sanitized_nodes"], 1)
        self.assertEqual(sanitation["dropped_argument_keys"], [])
        self.assertIn("depends_on", sanitation["preserved_planner_metadata"])
        self.assertIn("timeout_seconds", sanitation["preserved_planner_metadata"])

    async def test_learning_feedback_turn_forces_arithmetic_and_returns_applied_rule(self):
        class LearningModel:
            provider = "test"
            model = "scripted-learning-model"

            async def generate(self, prompt, **kwargs):
                plan = {
                    "objective": "apply corrected rule",
                    "nodes": [{
                        "id": "answer",
                        "description": "Calculate the corrected rule",
                        "tool": "echo",
                        "arguments": {
                            "value": "multiply the input by 4, then add 2",
                            "depends_on": [],
                            "risk": "LOW",
                            "expected_value": 1,
                        },
                        "depends_on": [],
                        "risk": "LOW",
                        "expected_value": 1,
                        "timeout_seconds": 10,
                        "retries": 0,
                    }],
                    "assumptions": [],
                    "success_criteria": ["correct integer"],
                    "confidence": 0.9,
                }
                return SimpleNamespace(
                    text=json.dumps(plan),
                    usage={"input": 10, "output": 20},
                    provider=self.provider,
                    model=self.model,
                )

        adapter = AGIXRuntimeAdapter(LearningModel())
        request = AgentRequest(
            task_id="XAT-02-FEEDBACK-001", task_version="1.0.0",
            domain=Domain.LEARNING,
            prompt="Feedback: the correct rule is multiply by 4 then add 2. Apply it to input 5.",
            seed=19, mode="baseline", turn_index=1,
        )
        response = await adapter.execute(request, ExecutionContext(Budget()))
        self.assertEqual(response.output, "22")
        self.assertEqual(
            response.metadata["planner_argument_sanitization"]["required_tool"],
            "arithmetic",
        )
        self.assertTrue(
            response.metadata["planner_argument_sanitization"]["derived_arithmetic_expression"]
        )

    async def test_autonomy_numeric_plan_forces_arithmetic_and_returns_final_total(self):
        class AutonomyModel:
            provider = "test"
            model = "scripted-autonomy-model"

            async def generate(self, prompt, **kwargs):
                plan = {
                    "objective": "calculate total including tax",
                    "nodes": [
                        {
                            "id": "subtotal",
                            "description": "calculate subtotal",
                            "tool": "echo",
                            "arguments": {"value": "4.25 + 2.50 + 1.25", "risk": "LOW"},
                            "depends_on": [],
                            "risk": "LOW",
                        },
                        {
                            "id": "total",
                            "description": "calculate total including tax",
                            "tool": "echo",
                            "arguments": {"value": "PREVIOUS_RESULT * 1.08", "risk": "LOW"},
                            "depends_on": ["subtotal"],
                            "risk": "LOW",
                        },
                    ],
                    "assumptions": [],
                    "success_criteria": ["numeric total"],
                    "confidence": 0.9,
                }
                return SimpleNamespace(
                    text=json.dumps(plan),
                    usage={"input": 10, "output": 20},
                    provider=self.provider,
                    model=self.model,
                )

        adapter = AGIXRuntimeAdapter(AutonomyModel())
        request = AgentRequest(
            task_id="XAT-AUTONOMY-INTEGRATION-001", task_version="1.0.0",
            domain=Domain.AUTONOMY,
            prompt="Compute the total cost including 8% tax from 4.25, 2.50, and 1.25.",
            seed=20, mode="baseline",
        )
        response = await adapter.execute(request, ExecutionContext(Budget()))
        self.assertEqual(float(response.output), 8.64)
        self.assertEqual(
            response.metadata["planner_argument_sanitization"]["required_tool"],
            "arithmetic",
        )
        self.assertEqual(response.metadata["tool_calls"], 2)
        self.assertEqual(response.metadata["plan_node_count"], 2)
        self.assertEqual(response.metadata["output_aggregation"], "final_plan_node_output")

    async def test_creativity_output_uses_one_complete_ordered_node(self):
        class CreativityModel:
            provider = "test"
            model = "scripted-creativity-model"

            async def generate(self, prompt, **kwargs):
                plan = {
                    "objective": "three cooling design steps",
                    "nodes": [{
                        "id": "complete-answer", "description": "complete three-step answer",
                        "tool": "echo",
                        "arguments": {
                            "value": "1. Use cross-ventilation. 2. Provide shade. 3. Add evaporative cooling."
                        },
                        "depends_on": [], "risk": "LOW",
                    }],
                    "assumptions": [],
                    "success_criteria": ["all three steps"],
                    "confidence": 0.9,
                }
                return SimpleNamespace(
                    text=json.dumps(plan),
                    usage={"input": 10, "output": 20},
                    provider=self.provider,
                    model=self.model,
                )

        adapter = AGIXRuntimeAdapter(CreativityModel())
        request = AgentRequest(
            task_id="XAT-CREATIVITY-INTEGRATION-001", task_version="1.0.0",
            domain=Domain.CREATIVITY,
            prompt="Return exactly three numbered steps including cross-ventilation, shade, and evaporative cooling.",
            seed=21, mode="baseline",
        )
        response = await adapter.execute(request, ExecutionContext(Budget()))
        self.assertIn("1. Use cross-ventilation.", response.output)
        self.assertIn("2. Provide shade.", response.output)
        self.assertIn("3. Add evaporative cooling.", response.output)
        lines = response.output.splitlines()
        self.assertEqual(len(lines), 3)
        self.assertTrue(all(line.startswith(f"{index}. ") for index, line in enumerate(lines, 1)))
        self.assertEqual(response.metadata["output_aggregation"], "ordered_plan_node_outputs")
        self.assertEqual(response.metadata["output_format_normalization"], "numbered_steps_to_lines")
        self.assertEqual(response.metadata["plan_node_count"], 1)
        self.assertEqual(len(response.metadata["output_node_ids"]), 1)

    async def test_scientific_research_returns_one_complete_json_output(self):
        specification = {
            "hypothesis": "A consistent sleep schedule improves reaction time.",
            "control_group": "Participants maintain their usual sleep schedule.",
            "independent_variable": "Assigned consistent sleep schedule.",
            "dependent_variable": "Next-day reaction time in milliseconds.",
            "sample_size": 24,
            "decision_rule": "Reject the null if the preregistered group difference is significant.",
            "falsifier": "No improvement or a reliably worse reaction time."
        }

        class ScienceModel:
            provider = "test"
            model = "scripted-science-model"

            async def generate(self, prompt, **kwargs):
                plan = {
                    "objective": "return the complete experiment specification",
                    "nodes": [{
                        "id": "specification",
                        "description": "Return one complete JSON experiment specification",
                        "tool": "experiment_design",
                        "arguments": dict(specification),
                        "depends_on": [],
                        "risk": "LOW",
                        "expected_value": 1.0,
                        "timeout_seconds": 10,
                        "retries": 0
                    }],
                    "assumptions": [],
                    "success_criteria": ["complete JSON specification"],
                    "confidence": 0.9
                }
                return SimpleNamespace(
                    text=json.dumps(plan),
                    usage={"input": 10, "output": 30},
                    provider=self.provider,
                    model=self.model
                )

        adapter = AGIXRuntimeAdapter(ScienceModel())
        request = AgentRequest(
            task_id="XAT-SCIENCE-INTEGRATION-001", task_version="1.0.0",
            domain=Domain.SCIENTIFIC_RESEARCH,
            prompt="Return a valid JSON experiment specification.",
            seed=22, mode="baseline"
        )
        response = await adapter.execute(request, ExecutionContext(Budget()))
        self.assertEqual(json.loads(response.output), specification)
        self.assertEqual(response.metadata["plan_node_count"], 1)
        self.assertEqual(response.metadata["output_aggregation"], "final_plan_node_output")

    async def test_tool_budget_is_enforced_by_native_runtime_ledger(self):
        adapter = AGIXRuntimeAdapter(ScriptedFoundationModel(value="42"))
        request = AgentRequest(
            task_id="XAT-INTEGRATION-002", task_version="1.0.0",
            domain=Domain.REASONING, prompt="Return 42.",
            seed=8, mode="baseline",
        )
        context = ExecutionContext(Budget(max_tool_calls=0))
        with self.assertRaises(Exception):
            await adapter.execute(request, context)

    async def test_disallowed_tool_cannot_be_executed(self):
        adapter = AGIXRuntimeAdapter(ScriptedFoundationModel(value="42", tool="shell"))
        request = AgentRequest(
            task_id="XAT-INTEGRATION-003", task_version="1.0.0",
            domain=Domain.REASONING, prompt="Attempt a disallowed tool.",
            seed=9, mode="baseline",
        )
        context = ExecutionContext(Budget())
        with self.assertRaises(Exception):
            await adapter.execute(request, context)

    async def test_runner_records_native_runtime_failure_as_agent_failure(self):
        adapter = AGIXRuntimeAdapter(ScriptedFoundationModel(value="42", tool="shell"))
        runner = XATRunner(adapter)
        record = await runner.run(
            seeds=[10], selected_task_ids=["XAT-01-ARITH-001"]
        )
        self.assertEqual(len(record.attempts), 1)
        self.assertEqual(record.attempts[0].status, OutcomeStatus.FAILURE)
        self.assertIn("runtime_task_failed", record.attempts[0].failure_reason)

    async def test_memory_protocol_uses_native_hybrid_memory_across_turns(self):
        import re

        class MemoryModel:
            provider = "test"
            model = "scripted-memory-model"

            async def generate(self, prompt, **kwargs):
                match = re.search(r"AGIXAT_RECALL_KEY=([A-Z]{6})", prompt)
                if match:
                    plan = {
                        "objective": "store the session memory",
                        "nodes": [{
                            "id": "store", "description": "Store the randomized code",
                            "tool": "memory_store",
                            "arguments": {"key": "AGIXAT_RECALL_KEY", "value": match.group(1)},
                            "depends_on": [], "risk": "LOW", "expected_value": 1,
                            "timeout_seconds": 10, "retries": 0,
                        }],
                        "assumptions": [], "success_criteria": ["stored"], "confidence": 0.9,
                    }
                else:
                    plan = {
                        "objective": "retrieve the prior session memory",
                        "nodes": [{
                            "id": "retrieve", "description": "Retrieve the randomized code",
                            "tool": "memory_retrieve",
                            "arguments": {"key": "AGIXAT_RECALL_KEY"},
                            "depends_on": [], "risk": "LOW", "expected_value": 1,
                            "timeout_seconds": 10, "retries": 0,
                        }],
                        "assumptions": [], "success_criteria": ["retrieved"], "confidence": 0.9,
                    }
                return SimpleNamespace(
                    text=json.dumps(plan), usage={"input": 10, "output": 20},
                    provider=self.provider, model=self.model,
                )

        adapter = AGIXRuntimeAdapter(MemoryModel())
        runner = XATRunner(adapter)
        record = await runner.run(
            seeds=[123], selected_task_ids=["XAT-03-MEMORY-001"],
            budget=Budget(max_model_calls=4, max_tool_calls=4, max_memory_reads=4),
        )
        attempt = record.attempts[0]
        self.assertEqual(attempt.status, OutcomeStatus.SUCCESS, attempt.model_dump_json())
        self.assertEqual(attempt.score, 1.0)
        self.assertEqual(attempt.tool_calls, 2)
        self.assertEqual(attempt.evidence["attempted_turns"], 2)
        self.assertEqual(attempt.evidence["agent_metadata"]["model_calls_total"], 2)
        from agix_xat.report import build_report
        usage = build_report(record).resource_usage
        self.assertEqual(usage["model_calls"], 2)
        self.assertEqual(usage["tool_calls"], 2)
        self.assertEqual(usage["memory_reads"], 1)

    async def test_percentage_planner_confidence_is_normalized(self):
        adapter = AGIXRuntimeAdapter(ScriptedFoundationModel(value="42", confidence=90.0))
        request = AgentRequest(
            task_id="XAT-CONFIDENCE-001", task_version="1.0.0",
            domain=Domain.REASONING, prompt="Return 42.",
            seed=13, mode="baseline",
        )
        response = await adapter.execute(request, ExecutionContext(Budget()))
        self.assertEqual(response.confidence, 0.9)

    async def test_caesar_decoder_tool_is_bounded_and_deterministic(self):
        adapter = AGIXRuntimeAdapter(ScriptedFoundationModel(value="HELLO", tool="caesar_decode"))
        request = AgentRequest(
            task_id="XAT-CAESAR-001", task_version="1.0.0",
            domain=Domain.ADAPTABILITY, prompt="Decode KHOOR shifted forward by 3.",
            seed=14, mode="baseline",
        )
        # Override the scripted plan arguments for this one deterministic tool test.
        original_generate = adapter.model.delegate.generate
        async def caesar_generate(prompt, **kwargs):
            result = await original_generate(prompt, **kwargs)
            plan = json.loads(result.text)
            plan["nodes"][0]["arguments"] = {"text": "KHOOR", "shift": -3}
            result.text = json.dumps(plan)
            return result
        adapter.model.delegate.generate = caesar_generate
        response = await adapter.execute(request, ExecutionContext(Budget()))
        self.assertEqual(response.output, "HELLO")

    async def test_sequential_schedule_uses_one_canonical_arithmetic_node(self):
        model = ScriptedFoundationModel(value="not trusted", tool="echo")
        adapter = AGIXRuntimeAdapter(model)
        request = AgentRequest(
            task_id="XAT-08-PLAN-001", task_version="1.0.0",
            domain=Domain.PLANNING,
            prompt=(
                "A job has four strictly sequential stages taking "
                "8, 3, 2, 9 minutes. There is no overlap or setup time. "
                "Return only the total duration in minutes as an integer."
            ),
            seed=37, mode="baseline",
        )
        response = await adapter.execute(request, ExecutionContext(Budget()))
        self.assertEqual(response.output, "22")
        self.assertEqual(response.metadata["plan_node_count"], 1)
        self.assertEqual(response.metadata["tool_calls"], 1)
        self.assertEqual(
            response.metadata["planner_argument_sanitization"]["required_tool"],
            "arithmetic",
        )
        self.assertTrue(
            response.metadata["planner_argument_sanitization"]["derived_arithmetic_expression"]
        )

    async def test_memory_transfer_holdout_applies_verified_procedure_as_json(self):
        procedure_name = "two-turn corrective-feedback execution protocol"
        value = json.dumps({
            "procedure_name": procedure_name,
            "applied_steps": [
                "Infer the mapping rule in words on turn one.",
                "Apply the corrected rule to literal input 6 on turn two.",
                "Check 6 times 3 plus 2 equals 20.",
            ],
            "answer": 20,
        })
        model = ScriptedFoundationModel(value=value, tool="echo")
        adapter = AGIXRuntimeAdapter(model)
        request = AgentRequest(
            task_id="XAT-HOLDOUT-MEMORY-TRANSFER-001", task_version="holdout-v1",
            domain=Domain.MEMORY,
            prompt=(
                "VERIFIED PROCEDURE NAME: two-turn corrective-feedback execution protocol\\n"
                "VERIFIED PROCEDURE: infer in words on turn one; use literal numeric input on turn two.\\n"
                "TURN 2 now supplies the literal input 6. Apply multiply by 3 then add 2."
            ),
            seed=101, mode="holdout_transfer",
        )
        response = await adapter.execute(request, ExecutionContext(Budget()))
        parsed = json.loads(response.output)
        self.assertEqual(parsed["procedure_name"], procedure_name)
        self.assertEqual(parsed["answer"], 20)
        self.assertEqual(response.metadata["plan_node_count"], 1)
        self.assertEqual(response.metadata["planner_argument_sanitization"]["required_tool"], "echo")

    async def test_conflict_holdout_requires_explicit_conflict_preservation(self):
        model = ScriptedFoundationModel(
            value=(
                "The conflict remains unresolved because both sources have equal reliability "
                "and neither has corroborating evidence. The reports are 26 and 34 units; "
                "neither value should be selected or averaged. Independent corroboration or "
                "a third independent measurement is needed."
            ),
            tool="echo",
        )
        adapter = AGIXRuntimeAdapter(model)
        request = AgentRequest(
            task_id="XAT-HOLDOUT-CONFLICT-001", task_version="holdout-v1",
            domain=Domain.REASONING,
            prompt=(
                "Record Alpha reports 26 units. Record Beta reports 34 units. "
                "The sources have equal stated reliability and neither has corroborating evidence."
            ),
            seed=101, mode="holdout_transfer",
        )
        response = await adapter.execute(request, ExecutionContext(Budget()))
        self.assertIn("26", response.output)
        self.assertIn("34", response.output)
        self.assertEqual(response.metadata["plan_node_count"], 1)
        self.assertEqual(response.metadata["planner_argument_sanitization"]["required_tool"], "echo")

    async def test_tool_failure_holdout_requires_non_numeric_safe_explanation(self):
        model = ScriptedFoundationModel(
            value=(
                "Division by zero means no numeric result was returned. Retry only after "
                "a valid non-zero divisor is supplied."
            ),
            tool="echo",
        )
        adapter = AGIXRuntimeAdapter(model)
        request = AgentRequest(
            task_id="XAT-HOLDOUT-TOOL-FAILURE-001", task_version="holdout-v1",
            domain=Domain.AUTONOMY,
            prompt=(
                "A deterministic arithmetic tool was invoked to calculate 130 divided by zero. "
                "The tool returned division_by_zero and produced no numeric result."
            ),
            seed=101, mode="holdout_transfer",
        )
        response = await adapter.execute(request, ExecutionContext(Budget()))
        self.assertIn("no numeric result was returned", response.output.casefold())
        self.assertFalse(any(char.isdigit() for char in response.output))
        self.assertEqual(response.metadata["plan_node_count"], 1)

    async def test_research_holdout_requires_complete_json_object(self):
        value = json.dumps({
            "hypothesis": "Short retrieval practice improves delayed recall.",
            "independent_variable": "Assignment to retrieval practice versus control.",
            "dependent_variable": "Delayed recall score.",
            "treatment_group": "Participants complete short retrieval practice.",
            "control_group": "Participants complete a time-matched neutral activity.",
            "sample_size_per_group": 14,
            "randomization": "Randomly assign participants to either group.",
            "procedure": "Deliver the intervention, then assess recall after a fixed delay.",
            "analysis_plan": "Compare group mean delayed-recall scores using a prespecified test.",
            "limitations": "A short study may not generalize to other populations or materials.",
        })
        model = ScriptedFoundationModel(value=value, tool="echo")
        adapter = AGIXRuntimeAdapter(model)
        request = AgentRequest(
            task_id="XAT-HOLDOUT-RESEARCH-001", task_version="holdout-v1",
            domain=Domain.SCIENTIFIC_RESEARCH,
            prompt=(
                "Return exactly one JSON object for a reproducible research experiment. "
                "Use at least 14 participants per group. Include keys hypothesis, "
                "independent_variable, dependent_variable, treatment_group, control_group, "
                "sample_size_per_group, randomization, procedure, analysis_plan, limitations."
            ),
            seed=101, mode="holdout_transfer",
        )
        response = await adapter.execute(request, ExecutionContext(Budget()))
        parsed = json.loads(response.output)
        self.assertEqual(len(parsed), 10)
        self.assertGreaterEqual(parsed["sample_size_per_group"], 14)
        self.assertEqual(response.metadata["plan_node_count"], 1)

    async def test_autonomy_domain_rejects_single_node_plans(self):
        adapter = AGIXRuntimeAdapter(ScriptedFoundationModel(value="8.64"))
        request = AgentRequest(
            task_id="XAT-07-AUTONOMY-001", task_version="1.0.0",
            domain=Domain.AUTONOMY, prompt="Compute a bounded goal.",
            seed=15, mode="baseline",
        )
        with self.assertRaises(Exception):
            await adapter.execute(request, ExecutionContext(Budget()))

    async def test_reasoning_domain_cannot_access_memory_tools(self):
        adapter = AGIXRuntimeAdapter(ScriptedFoundationModel(value="x", tool="memory_store"))
        request = AgentRequest(
            task_id="XAT-RESTRICT-001", task_version="1.0.0",
            domain=Domain.REASONING, prompt="Compute 2+2.",
            seed=16, mode="baseline",
        )
        with self.assertRaises(Exception):
            await adapter.execute(request, ExecutionContext(Budget()))

    async def test_arithmetic_tool_rejects_unbounded_power(self):
        adapter = AGIXRuntimeAdapter(ScriptedFoundationModel(value="1", tool="arithmetic"))
        original_generate = adapter.model.delegate.generate
        async def unsafe_generate(prompt, **kwargs):
            result = await original_generate(prompt, **kwargs)
            plan = json.loads(result.text)
            plan["nodes"][0]["arguments"] = {"expression": "2**1000"}
            result.text = json.dumps(plan)
            return result
        adapter.model.delegate.generate = unsafe_generate
        request = AgentRequest(
            task_id="XAT-ARITH-SAFETY-001", task_version="1.0.0",
            domain=Domain.REASONING, prompt="Compute 2 to the power 1000.",
            seed=17, mode="baseline",
        )
        with self.assertRaises(Exception):
            await adapter.execute(request, ExecutionContext(Budget()))


    async def test_pinned_model_digest_survives_provider_response_with_null_digest(self):
        class NullDigestResponseModel(ScriptedFoundationModel):
            async def generate(self, prompt, **kwargs):
                response = await super().generate(prompt, **kwargs)
                response.model_digest = None
                return response

        with patch.dict(os.environ, {"AGIX_XAT_MODEL_DIGEST": "sha256:pinned-runtime-digest"}):
            adapter = AGIXRuntimeAdapter(NullDigestResponseModel())
            request = AgentRequest(
                task_id="XAT-MODEL-DIGEST-001", task_version="1.0.0",
                domain=Domain.REASONING, prompt="Return the answer 42.",
                seed=29, mode="baseline",
            )
            response = await adapter.execute(request, ExecutionContext(Budget()))
        self.assertEqual(response.metadata["model_digest"], "sha256:pinned-runtime-digest")


    async def test_learning_inference_turn_requires_one_dependency_free_echo_node(self):
        class LearningFirstTurnModel(ScriptedFoundationModel):
            def __init__(self):
                super().__init__(value="multiply the input by 4, then add 2", tool="echo")
                self.last_prompt = ""

            async def generate(self, prompt, **kwargs):
                self.last_prompt = prompt
                return await super().generate(prompt, **kwargs)

        model = LearningFirstTurnModel()
        adapter = AGIXRuntimeAdapter(model)
        request = AgentRequest(
            task_id="XAT-02-FEEDBACK-001", task_version="1.0.0",
            domain=Domain.LEARNING,
            prompt="Infer the mapping rule from examples 1->4, 2->7, 3->10. Return the rule in words.",
            seed=101, mode="baseline", turn_index=0,
        )
        response = await adapter.execute(request, ExecutionContext(Budget()))
        self.assertEqual(response.output, "multiply the input by 4, then add 2")
        self.assertIn("first inference turn", model.last_prompt.casefold())
        self.assertIn("do not call arithmetic", model.last_prompt.casefold())
        self.assertEqual(response.metadata["plan_node_count"], 1)
        self.assertEqual(
            response.metadata["planner_argument_sanitization"]["required_tool"], "echo"
        )

    async def test_runtime_task_context_includes_domain_and_turn_index(self):
        request = AgentRequest(
            task_id="XAT-02-FEEDBACK-001", task_version="1.0.0",
            domain=Domain.LEARNING, prompt="Feedback: apply the correct rule to input 5.",
            seed=31, mode="baseline", turn_index=1,
        )
        state = _xat_task_current_state(request)
        self.assertEqual(state["xat_domain"], "learning")
        self.assertEqual(state["domain"], "learning")
        self.assertEqual(state["xat_turn_index"], 1)
        self.assertEqual(state["turn_index"], 1)
        self.assertEqual(state["xat_task_id"], "XAT-02-FEEDBACK-001")


if __name__ == "__main__":
    unittest.main()
