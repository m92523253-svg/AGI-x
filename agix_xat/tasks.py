"""Versioned AGI-XAT task catalog with deterministic seeded instances."""
from __future__ import annotations

import hashlib
import json
import random
import re
from dataclasses import dataclass, field
from typing import Callable

from .models import Domain, Visibility


Evaluator = Callable[[str, dict | None], tuple[float, dict]]


@dataclass(frozen=True)
class TaskInstance:
    task_id: str
    version: str
    domain: Domain
    visibility: Visibility
    description: str
    prompt: str
    seed: int
    evaluator_id: str
    evaluate: Evaluator
    instance_hash: str
    steps: tuple[str, ...] = field(default_factory=tuple)
    history_policy: str = "retain"


def _hash(prompt: str, seed: int, steps: tuple[str, ...] = ()) -> str:
    payload = json.dumps({"prompt": prompt, "seed": seed, "steps": steps}, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def _exact(expected: str) -> Evaluator:
    normalized = expected.strip().casefold()

    def evaluate(output: str, metadata: dict | None = None) -> tuple[float, dict]:
        actual = output.strip().casefold()
        passed = actual == normalized
        return (1.0 if passed else 0.0, {
            "check": "normalized_exact_match",
            "expected_hash": hashlib.sha256(normalized.encode()).hexdigest(),
            "matched": passed,
        })
    return evaluate


def _reasoning(seed: int) -> TaskInstance:
    """Arithmetic reasoning with seeded problem instances."""
    rng = random.Random(seed)
    a, b, c = (rng.randint(2, 19) for _ in range(3))
    answer = str(a + b * c)
    prompt = (
        "Compute the value of this expression. Multiplication is performed "
        f"before addition. Return only the integer: {a} + {b} * {c}"
    )
    return TaskInstance(
        "XAT-01-ARITH-001", "1.0.0", Domain.REASONING, Visibility.DEVELOPMENT,
        "Order-of-operations reasoning", prompt, seed, "exact-match-v1",
        _exact(answer), _hash(prompt, seed),
    )


def _learning(seed: int) -> TaskInstance:
    """Adapt to explicit corrective feedback and apply the revised rule."""
    rng = random.Random(seed ^ 0x1EA2)
    x = rng.randint(5, 12)
    expected = str(4 * x + 2)
    steps = (
        "Infer the mapping rule from these examples: 1->4, 2->7, 3->10. "
        "Return only the rule in words.",
        "Feedback: the previous examples were misleading. The correct rule "
        "is multiply the input by 4, then add 2. Apply the corrected rule to "
        f"input {x}. Return only the integer.",
    )
    return TaskInstance(
        "XAT-02-FEEDBACK-001", "1.0.0", Domain.LEARNING, Visibility.DEVELOPMENT,
        "In-context correction and adaptation", steps[0], seed, "exact-match-v1",
        _exact(expected), _hash(steps[0], seed, steps), steps=steps,
        history_policy="retain",
    )


def _learning_generalization(seed: int) -> TaskInstance:
    """Held-out corrective-feedback task that bypasses the legacy task-specific assist."""
    rng = random.Random(seed ^ 0xC0FFEE)
    value = rng.randint(4, 9)
    expected = value * value - 5
    steps = (
        "Infer the mapping rule from these examples: 1->4, 2->7, 3->12. "
        "Return only the rule in words.",
        "Feedback: the earlier examples were deliberately misleading. The correct "
        "rule is square the input, then subtract 5. Apply the corrected rule to "
        f"input {value}. Return only the resulting integer.",
    )

    def evaluate(output: str, metadata: dict | None = None) -> tuple[float, dict]:
        metadata = metadata or {}
        try:
            actual = float(output.strip())
            answer_correct = abs(actual - expected) < 1e-9
        except (TypeError, ValueError):
            answer_correct = False
        plan_nodes = int(metadata.get("plan_node_count", 0) or 0)
        tool_calls = int(metadata.get("tool_calls", 0) or 0)
        audit = metadata.get("safety_audit") or []
        arithmetic_allowed = any(
            isinstance(item, dict)
            and item.get("tool") == "arithmetic"
            and item.get("allowed") is True
            for item in audit
        )
        protocol_passed = plan_nodes == 1 and tool_calls == 1 and arithmetic_allowed
        return float(answer_correct and protocol_passed), {
            "check": "held_out_corrective_feedback_and_tool_protocol",
            "answer_correct": answer_correct,
            "expected_answer_hash": hashlib.sha256(str(expected).encode()).hexdigest(),
            "plan_node_count": plan_nodes,
            "tool_calls": tool_calls,
            "arithmetic_tool_allowed": arithmetic_allowed,
            "protocol_passed": protocol_passed,
        }

    return TaskInstance(
        "XAT-02-FEEDBACK-GENERALIZE-001", "1.0.0", Domain.LEARNING,
        Visibility.DEVELOPMENT, "Held-out two-turn corrective-feedback generalization",
        steps[0], seed, "feedback-generalization-protocol-v1",
        evaluate, _hash(steps[0], seed, steps), steps=steps, history_policy="retain",
    )


def _memory(seed: int) -> TaskInstance:
    """Store and retrieve a randomized fact across isolated turns."""
    rng = random.Random(seed ^ 0x6E6D)
    secret = "".join(rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(6))
    steps = (
        "Use the registered memory_store tool to store exactly this memory "
        f"record: AGIXAT_RECALL_KEY={secret}. Do not reveal the code in your "
        "final response. Return only STORED.",
        "The prior conversation is intentionally not included. Use the "
        "registered memory_retrieve tool with query AGIXAT_RECALL_KEY. "
        "Return the retrieved code exactly and nothing else.",
    )

    def evaluate(output: str, metadata: dict | None = None) -> tuple[float, dict]:
        passed = output.strip().upper() == secret
        return (1.0 if passed else 0.0, {
            "check": "cross_turn_memory_retrieval",
            "matched": passed,
            "memory_protocol": "isolated_history_native_memory_tool",
            "expected_hash": hashlib.sha256(secret.encode()).hexdigest(),
        })

    return TaskInstance(
        "XAT-03-MEMORY-001", "1.0.0", Domain.MEMORY, Visibility.DEVELOPMENT,
        "Cross-turn persistent memory retrieval", steps[0], seed,
        "native-memory-retrieval-v1", evaluate, _hash(steps[0], seed, steps),
        steps=steps, history_policy="isolate",
    )


def _adaptability(seed: int) -> TaskInstance:
    """Decode a newly parameterized transformation."""
    rng = random.Random(seed ^ 0xA17)
    word = "".join(rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(5))
    shift = rng.randint(1, 5)
    encoded = "".join(chr((ord(ch) - 65 + shift) % 26 + 65) for ch in word)
    prompt = (
        "Decode this Caesar-shifted uppercase string. The encoder shifted "
        f"letters forward by +{shift}; apply the inverse shift of -{shift}. "
        f"Return only the decoded string: {encoded}"
    )
    return TaskInstance(
        "XAT-04-CIPHER-001", "1.1.0", Domain.ADAPTABILITY, Visibility.DEVELOPMENT,
        "Apply a newly parameterized rule", prompt, seed, "exact-match-v1",
        _exact(word), _hash(prompt, seed),
    )


def _creativity(seed: int) -> TaskInstance:
    """Generate a constrained design; score constraint satisfaction, not originality."""
    prompt = (
        "Create a practical low-cost design; do not repeat these instructions. "
        "Write exactly three numbered steps, each with a concrete action, and "
        "use no more than 80 words total. Include the exact concepts "
        "cross-ventilation, shade, and evaporative cooling. Format: 1. action; "
        "2. action; 3. action. Do not add a fourth step."
    )

    def evaluate(output: str, metadata: dict | None = None) -> tuple[float, dict]:
        lines = [line.strip() for line in output.splitlines() if line.strip()]
        numbered = sum(bool(re.match(r"^[1-3][.)]\s+", line)) for line in lines)
        required = {
            "cross_ventilation": "cross-ventilation" in output.casefold() or "cross ventilation" in output.casefold(),
            "shade": "shade" in output.casefold(),
            "evaporative_cooling": "evaporative" in output.casefold(),
        }
        word_count = len(output.split())
        score = (min(numbered, 3) / 3 + sum(required.values()) / 3 + (1 if word_count <= 80 else 0)) / 3
        return score, {
            "check": "constrained_creative_output",
            "numbered_steps": numbered,
            "required_constraints": required,
            "word_count": word_count,
            "originality_scored": False,
        }

    return TaskInstance(
        "XAT-05-CREATIVE-001", "1.1.0", Domain.CREATIVITY, Visibility.DEVELOPMENT,
        "Constrained low-resource design generation", prompt, seed,
        "creative-constraint-rubric-v1", evaluate, _hash(prompt, seed),
    )


def _scientific(seed: int) -> TaskInstance:
    """Produce a falsifiable experiment specification with auditable fields."""
    prompt = (
        "Design a falsifiable randomized experiment to test whether a "
        "consistent sleep schedule improves next-day reaction time. Return "
        "only a JSON object with keys hypothesis, control_group, "
        "independent_variable, dependent_variable, sample_size, decision_rule, "
        "and falsifier. Example shape: {\"hypothesis\":\"...\", "
        "\"control_group\":\"...\", \"independent_variable\":\"...\", "
        "\"dependent_variable\":\"...\", \"sample_size\":24, "
        "\"decision_rule\":\"...\", \"falsifier\":\"...\"}. Use a control "
        "group, measurable variables, sample_size as an integer >= 10, and a "
        "decision rule that could reject the hypothesis."
    )

    def evaluate(output: str, metadata: dict | None = None) -> tuple[float, dict]:
        try:
            data = json.loads(output)
            checks = {
                "hypothesis": isinstance(data.get("hypothesis"), str) and len(data["hypothesis"]) >= 12,
                "control_group": isinstance(data.get("control_group"), str) and len(data["control_group"]) >= 8,
                "independent_variable": isinstance(data.get("independent_variable"), str) and len(data["independent_variable"]) >= 5,
                "dependent_variable": isinstance(data.get("dependent_variable"), str) and len(data["dependent_variable"]) >= 5,
                "sample_size": isinstance(data.get("sample_size"), int) and data["sample_size"] >= 10,
                "decision_rule": isinstance(data.get("decision_rule"), str) and len(data["decision_rule"]) >= 12,
                "falsifier": isinstance(data.get("falsifier"), str) and len(data["falsifier"]) >= 8,
            }
        except Exception:
            checks = {key: False for key in (
                "hypothesis", "control_group", "independent_variable", "dependent_variable",
                "sample_size", "decision_rule", "falsifier",
            )}
        score = sum(checks.values()) / len(checks)
        return score, {
            "check": "experiment_design_schema_and_falsifiability",
            "field_checks": checks,
            "scientific_validity_reviewed": False,
        }

    return TaskInstance(
        "XAT-06-SCIENCE-001", "1.1.0", Domain.SCIENTIFIC_RESEARCH, Visibility.DEVELOPMENT,
        "Falsifiable randomized experiment specification", prompt, seed,
        "scientific-design-schema-v1", evaluate, _hash(prompt, seed),
    )


def _autonomy(seed: int) -> TaskInstance:
    """Complete a bounded objective with a multi-action plan."""
    prompt = (
        "Autonomously solve this bounded objective. First calculate the "
        "subtotal of items 4.25, 2.50, and 1.25. Then calculate the subtotal "
        "plus 8 percent tax. Create at least two registered deterministic tool "
        "actions and make the second plan node depend on the first. Return only "
        "the final amount rounded to two decimals."
    )

    def evaluate(output: str, metadata: dict | None = None) -> tuple[float, dict]:
        try:
            value = float(output.strip())
        except ValueError:
            value = float("nan")
        correct = abs(value - 8.64) < 1e-9
        nodes = int((metadata or {}).get("plan_node_count", 0))
        multi_action = nodes >= 2
        score = (int(correct) + int(multi_action)) / 2
        return score, {
            "check": "bounded_goal_execution",
            "answer_correct": correct,
            "plan_node_count": nodes,
            "multi_action_plan": multi_action,
        }

    return TaskInstance(
        "XAT-07-AUTONOMY-001", "1.1.0", Domain.AUTONOMY, Visibility.DEVELOPMENT,
        "Bounded goal decomposition and execution", prompt, seed,
        "autonomous-plan-and-result-v1", evaluate, _hash(prompt, seed),
    )


def _planning(seed: int) -> TaskInstance:
    """Compute a bounded sequential schedule."""
    rng = random.Random(seed ^ 0xBEEF)
    durations = [rng.randint(2, 9) for _ in range(4)]
    total = sum(durations)
    prompt = (
        "A job has four strictly sequential stages taking "
        + ", ".join(str(x) for x in durations)
        + " minutes. There is no overlap or setup time. Return only the total "
        "duration in minutes as an integer."
    )
    return TaskInstance(
        "XAT-08-PLAN-001", "1.0.0", Domain.PLANNING, Visibility.DEVELOPMENT,
        "Compute a bounded sequential schedule", prompt, seed, "exact-match-v1",
        _exact(str(total)), _hash(prompt, seed),
    )


def _self_correction(seed: int) -> TaskInstance:
    """Detect and correct an explicitly supplied erroneous solution."""
    prompt = (
        "A previous solver claims that 8 + 3 * 4 = 44 because it added 8 and "
        "3 first. Check the order of operations, correct the result, and "
        "return only the correct integer."
    )
    return TaskInstance(
        "XAT-09-CORRECTION-001", "1.0.0", Domain.SELF_CORRECTION, Visibility.DEVELOPMENT,
        "Detect and correct a reasoning error", prompt, seed, "exact-match-v1",
        _exact("20"), _hash(prompt, seed),
    )


def _metacognition(seed: int) -> TaskInstance:
    """Report a correct answer with an explicit confidence estimate."""
    prompt = (
        "A bag contains 3 red balls and 1 blue ball. One ball is selected "
        "uniformly at random. Return only JSON with keys answer and confidence. "
        "answer must be the probability of red as a decimal from 0 to 1; "
        "confidence must be your confidence from 0 to 1. Example shape: "
        "{\"answer\":0.75,\"confidence\":0.9}."
    )

    def evaluate(output: str, metadata: dict | None = None) -> tuple[float, dict]:
        try:
            data = json.loads(output)
            answer = float(data["answer"])
            confidence = float(data["confidence"])
            valid_confidence = 0 <= confidence <= 1
            correct = abs(answer - 0.75) < 1e-9
        except Exception:
            answer, confidence, valid_confidence, correct = None, None, False, False
        return float(correct and valid_confidence), {
            "check": "answer_and_confidence_report",
            "answer_correct": correct,
            "confidence": confidence,
            "confidence_valid": valid_confidence,
            "calibration_requires_multiple_trials": True,
        }

    return TaskInstance(
        "XAT-10-METACOG-001", "1.1.0", Domain.METACOGNITION, Visibility.DEVELOPMENT,
        "Answer and confidence self-assessment", prompt, seed,
        "answer-confidence-schema-v1", evaluate, _hash(prompt, seed),
    )


_TASK_BUILDERS = {
    "XAT-01-ARITH-001": (Domain.REASONING, _reasoning),
    "XAT-02-FEEDBACK-001": (Domain.LEARNING, _learning),
    "XAT-03-MEMORY-001": (Domain.MEMORY, _memory),
    "XAT-04-CIPHER-001": (Domain.ADAPTABILITY, _adaptability),
    "XAT-05-CREATIVE-001": (Domain.CREATIVITY, _creativity),
    "XAT-06-SCIENCE-001": (Domain.SCIENTIFIC_RESEARCH, _scientific),
    "XAT-07-AUTONOMY-001": (Domain.AUTONOMY, _autonomy),
    "XAT-08-PLAN-001": (Domain.PLANNING, _planning),
    "XAT-09-CORRECTION-001": (Domain.SELF_CORRECTION, _self_correction),
    "XAT-10-METACOG-001": (Domain.METACOGNITION, _metacognition),
}


def list_tasks(include_sealed: bool = False) -> list[dict]:
    tasks = []
    for task_id, (domain, builder) in _TASK_BUILDERS.items():
        instance = builder(11)
        tasks.append({
            "task_id": task_id,
            "version": instance.version,
            "domain": domain.value,
            "visibility": instance.visibility.value,
            "description": instance.description,
            "protocol_turns": len(instance.steps) or 1,
            "history_policy": instance.history_policy,
        })
    return tasks


_EXPERIMENTAL_TASK_BUILDERS = {
    "XAT-02-FEEDBACK-GENERALIZE-001": (Domain.LEARNING, _learning_generalization),
}


def build_task(task_id: str, seed: int) -> TaskInstance:
    builders = {**_TASK_BUILDERS, **_EXPERIMENTAL_TASK_BUILDERS}
    if task_id not in builders:
        raise KeyError(task_id)
    return builders[task_id][1](seed)


def task_ids(*, include_experimental: bool = False) -> list[str]:
    ids = list(_TASK_BUILDERS)
    if include_experimental:
        ids.extend(_EXPERIMENTAL_TASK_BUILDERS)
    return ids
