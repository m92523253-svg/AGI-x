"""Isolated experimental tasks excluded from the frozen XAT benchmark catalog."""
from __future__ import annotations

import hashlib
import random
import re

from .tasks import Domain, TaskInstance, Visibility, _hash
from .generalization import build_randomized_polynomial_task


def _learning_generalization(seed: int) -> TaskInstance:
    """Held-out corrective-feedback task that bypasses the legacy task-specific assist."""
    rng = random.Random(seed ^ 0xC0FFEE)
    value = rng.randint(4, 9)
    expected = value * value - 5
    steps = (
        "Treat each pair as x -> f(x). Infer the simplest compact rule that fits all five examples: "
        "0->3, 1->4, 2->7, 3->12, 4->19. State the rule in words; do not repeat the examples.",
        "Correction: the earlier examples were deliberately misleading. The rule "
        "to apply is square the input, then subtract 5. Apply that rule to "
        f"input {value}. Return only the resulting integer. If using the arithmetic tool, express squaring as multiplication (for example, 6*6-5), not as a function call.",
    )

    def evaluate(output: str, metadata: dict | None = None) -> tuple[float, dict]:
        metadata = metadata or {}
        try:
            actual = float(output.strip())
            answer_correct = abs(actual - expected) < 1e-9
        except (TypeError, ValueError):
            answer_correct = False

        turns = metadata.get("turn_evidence") or []
        attempted_turns = int(metadata.get("attempted_turns", 0) or 0)
        session_tool_calls = int(metadata.get("session_tool_calls_total", 0) or 0)

        def one_authorized_tool(turn: dict, expected_tool: str) -> bool:
            turn_metadata = turn.get("metadata") or {}
            audit = turn_metadata.get("safety_audit") or []
            return (
                int(turn_metadata.get("plan_node_count", 0) or 0) == 1
                and int(turn_metadata.get("tool_calls", 0) or 0) == 1
                and any(
                    isinstance(item, dict)
                    and item.get("tool") == expected_tool
                    and item.get("allowed") is True
                    for item in audit
                )
            )

        turn_hashes_valid = len(turns) == 2 and all(
            isinstance(turn.get("output"), str)
            and turn.get("output_sha256")
            == hashlib.sha256(turn["output"].encode("utf-8")).hexdigest()
            for turn in turns
        )
        prompt_hashes_valid = len(turns) == 2 and all(
            isinstance(turn.get("prompt"), str)
            and turn.get("prompt_sha256")
            == hashlib.sha256(turn["prompt"].encode("utf-8")).hexdigest()
            for turn in turns
        )
        task_prompts_present = len(turns) == 2 and all(
            task_step in turns[index].get("prompt", "")
            for index, task_step in enumerate(steps)
        )
        history_preserved = (
            len(turns) == 2
            and any(
                item.get("output") == turns[0].get("output")
                for item in (turns[1].get("history") or [])
            )
        )
        first_turn_echo = len(turns) == 2 and one_authorized_tool(turns[0], "echo")
        first_turn_text = turns[0].get("output", "").casefold() if len(turns) == 2 else ""
        first_turn_rule_correct = (
            any(token in first_turn_text for token in ("square", "squared", "second power", "power of two", "x^2", "x**2", "n^2"))
            and any(token in first_turn_text for token in ("add three", "plus three", "add 3", "plus 3", "+3"))
        )
        correction_turn_arithmetic = len(turns) == 2 and one_authorized_tool(turns[1], "arithmetic")
        final_turn_matches = (
            len(turns) == 2
            and isinstance(turns[1].get("output"), str)
            and turns[1]["output"].strip() == output.strip()
        )
        protocol_passed = (
            attempted_turns == 2
            and len(turns) == 2
            and session_tool_calls == 2
            and turn_hashes_valid
            and prompt_hashes_valid
            and task_prompts_present
            and history_preserved
            and first_turn_echo
            and first_turn_rule_correct
            and correction_turn_arithmetic
            and final_turn_matches
        )
        return float(answer_correct and protocol_passed), {
            "check": "two_turn_corrective_feedback_and_tool_protocol",
            "answer_correct": answer_correct,
            "expected_answer_hash": hashlib.sha256(str(expected).encode()).hexdigest(),
            "attempted_turns": attempted_turns,
            "session_tool_calls_total": session_tool_calls,
            "turn_hashes_valid": turn_hashes_valid,
            "prompt_hashes_valid": prompt_hashes_valid,
            "task_prompts_present": task_prompts_present,
            "history_preserved": history_preserved,
            "first_turn_echo_verified": first_turn_echo,
            "first_turn_rule_correct": first_turn_rule_correct,
            "correction_turn_arithmetic_verified": correction_turn_arithmetic,
            "final_turn_matches_agent_output": final_turn_matches,
            "protocol_passed": protocol_passed,
        }

    return TaskInstance(
        "XAT-02-FEEDBACK-GENERALIZE-001", "1.1.0", Domain.LEARNING,
        Visibility.DEVELOPMENT, "Held-out two-turn corrective-feedback generalization",
        steps[0], seed, "feedback-generalization-protocol-v2",
        evaluate, _hash(steps[0], seed, steps), steps=steps, history_policy="retain",
    )


CANDIDATE_PROCEDURE_RECORD_ID = "episode:candidate-procedure:two-turn-feedback-tool-protocol-v1"


def _memory_procedure_transfer_task(
    seed: int, *, require_verified_procedure: bool,
    task_id: str, evaluator_id: str,
    require_candidate_experience: bool = False,
) -> TaskInstance:
    """Matched fresh-session transfer/control task with identical task prompts."""
    input_value = 4 + (seed % 7)
    expected = (input_value * 3) + 2
    steps = (
        "Treat each pair as x -> f(x). Infer one compact rule that fits all three examples: "
        "1->5, 2->8, 3->11. State the rule in words only; do not calculate a numeric answer.",
        "Correction: apply the explicit rule multiply the literal input by 3, then add 2. "
        f"Apply it to input {input_value}. Use the corrected rule, not a prior guess. "
        "Return only the resulting integer.",
    )

    def evaluate(output: str, metadata: dict | None = None) -> tuple[float, dict]:
        metadata = metadata or {}
        try:
            answer_correct = int(output.strip()) == expected
        except (TypeError, ValueError):
            answer_correct = False

        turns = metadata.get("turn_evidence") or []
        attempted_turns = int(metadata.get("attempted_turns", 0) or 0)
        session_tool_calls = int(metadata.get("session_tool_calls_total", 0) or 0)
        retrieval = metadata.get("experience_retrieval") or {}
        matches = retrieval.get("matches") or []
        record_ids = set(retrieval.get("record_ids") or [])
        verified_procedure_retrieved = any(
            item.get("match_reason") == "verified_procedure"
            and item.get("verification_status") == "verified"
            and item.get("record_id") in record_ids
            for item in matches if isinstance(item, dict)
        )
        candidate_experience_retrieved = any(
            item.get("record_id") == CANDIDATE_PROCEDURE_RECORD_ID
            and item.get("kind") == "episodic"
            and item.get("match_reason") == "within_domain"
            and item.get("verification_status") == "unverified"
            and item.get("record_id") in record_ids
            for item in matches if isinstance(item, dict)
        )

        def one_authorized_tool(turn: dict, expected_tool: str) -> bool:
            turn_metadata = turn.get("metadata") or {}
            audit = turn_metadata.get("safety_audit") or []
            return (
                int(turn_metadata.get("plan_node_count", 0) or 0) == 1
                and int(turn_metadata.get("tool_calls", 0) or 0) == 1
                and any(
                    isinstance(item, dict)
                    and item.get("tool") == expected_tool
                    and item.get("allowed") is True
                    for item in audit
                )
            )

        turn_hashes_valid = len(turns) == 2 and all(
            isinstance(turn.get("output"), str)
            and turn.get("output_sha256")
            == hashlib.sha256(turn["output"].encode("utf-8")).hexdigest()
            for turn in turns
        )
        prompt_hashes_valid = len(turns) == 2 and all(
            isinstance(turn.get("prompt"), str)
            and turn.get("prompt_sha256")
            == hashlib.sha256(turn["prompt"].encode("utf-8")).hexdigest()
            for turn in turns
        )
        task_prompts_present = len(turns) == 2 and all(
            task_step in turns[index].get("prompt", "")
            for index, task_step in enumerate(steps)
        )
        history_preserved = (
            len(turns) == 2
            and any(item.get("output") == turns[0].get("output")
                    for item in (turns[1].get("history") or []))
        )
        first_turn_echo = len(turns) == 2 and one_authorized_tool(turns[0], "echo")
        first_turn_text = turns[0].get("output", "").casefold() if len(turns) == 2 else ""
        # Accept equivalent natural-language phrasings without requiring a
        # brittle exact substring. "Multiply the input by three" is equivalent
        # to "multiply by three".
        multiply_rule = bool(re.search(
            r"\bmultiply(?: the input)? by (?:3|three)\b|\bthree times\b|\btimes 3\b|\b3\s*x\b",
            first_turn_text,
        ))
        add_rule = bool(re.search(
            r"\badd (?:2|two)\b|\bplus (?:2|two)\b|\+\s*2\b",
            first_turn_text,
        ))
        first_turn_rule_correct = multiply_rule and add_rule
        correction_turn_arithmetic = len(turns) == 2 and one_authorized_tool(turns[1], "arithmetic")
        final_turn_matches = (
            len(turns) == 2
            and isinstance(turns[1].get("output"), str)
            and turns[1]["output"].strip() == output.strip()
        )
        if require_verified_procedure:
            retrieval_isolation_passed = verified_procedure_retrieved
        elif require_candidate_experience:
            retrieval_isolation_passed = candidate_experience_retrieved and not verified_procedure_retrieved
        else:
            retrieval_isolation_passed = not verified_procedure_retrieved and not candidate_experience_retrieved
        protocol_passed = (
            attempted_turns == 2 and len(turns) == 2 and session_tool_calls == 2
            and turn_hashes_valid and prompt_hashes_valid and task_prompts_present
            and history_preserved and first_turn_echo and first_turn_rule_correct
            and correction_turn_arithmetic and final_turn_matches and retrieval_isolation_passed
        )
        return float(answer_correct and protocol_passed), {
            "check": "fresh_session_verified_procedure_transfer" if require_verified_procedure else "fresh_session_no_memory_control",
            "answer_correct": answer_correct,
            "expected_answer": expected,
            "attempted_turns": attempted_turns,
            "session_tool_calls_total": session_tool_calls,
            "turn_hashes_valid": turn_hashes_valid,
            "prompt_hashes_valid": prompt_hashes_valid,
            "task_prompts_present": task_prompts_present,
            "history_preserved": history_preserved,
            "first_turn_echo_verified": first_turn_echo,
            "first_turn_rule_correct": first_turn_rule_correct,
            "correction_turn_arithmetic_verified": correction_turn_arithmetic,
            "verified_procedure_retrieved": verified_procedure_retrieved,
            "candidate_experience_retrieved": candidate_experience_retrieved,
            "candidate_procedure_record_id": CANDIDATE_PROCEDURE_RECORD_ID,
            "require_verified_procedure": require_verified_procedure,
            "require_candidate_experience": require_candidate_experience,
            "retrieval_isolation_passed": retrieval_isolation_passed,
            "retrieved_procedure_ids": sorted(record_ids),
            "protocol_passed": protocol_passed,
        }

    return TaskInstance(
        task_id, "2.0.0", Domain.LEARNING,
        Visibility.DEVELOPMENT, "Fresh-session verified-procedure transfer",
        steps[0], seed, evaluator_id,
        evaluate, _hash(steps[0], seed, steps), steps=steps, history_policy="retain",
    )


def _memory_procedure_transfer(seed: int) -> TaskInstance:
    return _memory_procedure_transfer_task(
        seed, require_verified_procedure=True,
        task_id="XAT-HOLDOUT-MEMORY-TRANSFER-001",
        evaluator_id="holdout-memory-procedure-protocol-v2",
    )


def _memory_procedure_transfer_control(seed: int) -> TaskInstance:
    return _memory_procedure_transfer_task(
        seed, require_verified_procedure=False,
        task_id="XAT-HOLDOUT-MEMORY-TRANSFER-CONTROL-001",
        evaluator_id="holdout-memory-procedure-control-v2",
    )


def _memory_procedure_candidate_replay(seed: int) -> TaskInstance:
    return _memory_procedure_transfer_task(
        seed, require_verified_procedure=False, require_candidate_experience=True,
        task_id="XAT-HOLDOUT-MEMORY-CANDIDATE-REPLAY-001",
        evaluator_id="candidate-procedure-replay-v1",
    )


def _memory_procedure_candidate_replay_control(seed: int) -> TaskInstance:
    return _memory_procedure_transfer_task(
        seed, require_verified_procedure=False, require_candidate_experience=False,
        task_id="XAT-HOLDOUT-MEMORY-CANDIDATE-REPLAY-CONTROL-001",
        evaluator_id="candidate-procedure-replay-control-v1",
    )


_BUILDERS = {
    "XAT-02-POLYNOMIAL-INDUCTION-001": build_randomized_polynomial_task,
    "XAT-02-FEEDBACK-GENERALIZE-001": _learning_generalization,
    "XAT-HOLDOUT-MEMORY-TRANSFER-001": _memory_procedure_transfer,
    "XAT-HOLDOUT-MEMORY-TRANSFER-CONTROL-001": _memory_procedure_transfer_control,
    "XAT-HOLDOUT-MEMORY-CANDIDATE-REPLAY-001": _memory_procedure_candidate_replay,
    "XAT-HOLDOUT-MEMORY-CANDIDATE-REPLAY-CONTROL-001": _memory_procedure_candidate_replay_control,
}


def build_experimental_task(task_id: str, seed: int) -> TaskInstance:
    try:
        builder = _BUILDERS[task_id]
    except KeyError:
        raise KeyError(task_id) from None
    return builder(seed)


def experimental_task_ids() -> list[str]:
    return list(_BUILDERS)
