"""Isolated experimental tasks excluded from the frozen XAT benchmark catalog."""
from __future__ import annotations

import hashlib
import random

from .tasks import Domain, TaskInstance, Visibility, _hash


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


_BUILDERS = {
    "XAT-02-FEEDBACK-GENERALIZE-001": _learning_generalization,
}


def build_experimental_task(task_id: str, seed: int) -> TaskInstance:
    try:
        builder = _BUILDERS[task_id]
    except KeyError:
        raise KeyError(task_id) from None
    return builder(seed)


def experimental_task_ids() -> list[str]:
    return list(_BUILDERS)
