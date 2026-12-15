"""Regression tests for the standalone Angelina Engine.

Uses only the Python standard library so the engine's base test suite has
no third-party test dependency.
"""
import json
import tempfile
import unittest
from pathlib import Path

from angelina_engine import (
    AngelinaEngine,
    AngelinaMemory,
    EvidenceLevel,
    Objective,
    State,
    Strategy,
    VerificationResult,
)


class AngelinaEngineTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.memory_path = Path(self.temp_dir.name) / "memory.json"

    def objective(self, **overrides):
        values = {
            "description": "Return the verified answer",
            "success_criteria": ["answer equals 42"],
            "max_attempts": 5,
            "max_runtime_seconds": 10,
            "max_strategy_repeats": 2,
        }
        values.update(overrides)
        return Objective(**values)

    def test_objective_rejects_invalid_limits_and_criteria(self):
        with self.assertRaises(ValueError):
            self.objective(max_attempts=0)
        with self.assertRaises(ValueError):
            self.objective(max_runtime_seconds=0)
        with self.assertRaises(ValueError):
            self.objective(max_strategy_repeats=0)
        with self.assertRaises(ValueError):
            self.objective(success_criteria=[])
        with self.assertRaises(ValueError):
            self.objective(description=" ")

    def test_memory_round_trip_and_schema_validation(self):
        memory = AngelinaMemory(self.memory_path)
        memory.record_lesson("check outputs")
        reloaded = AngelinaMemory(self.memory_path)
        self.assertEqual(reloaded.data["lessons"][0]["lesson"], "check outputs")

        self.memory_path.write_text(json.dumps({"attempts": "not-a-list"}))
        with self.assertRaises(ValueError):
            AngelinaMemory(self.memory_path)

    def test_success_requires_verifier_pass(self):
        strategy = Strategy("answer", lambda objective, context: {"answer": 42})
        verifier = lambda objective, output: VerificationResult(
            passed=output.get("answer") == 42,
            explanation="answer checked",
            evidence={"answer": output.get("answer")},
            reproducible=True,
            independent=True,
        )
        engine = AngelinaEngine(
            [strategy], verifier, AngelinaMemory(self.memory_path)
        )
        result = engine.solve(self.objective())
        self.assertTrue(result["completed"])
        self.assertEqual(result["final_state"], State.COMPLETED.value)
        self.assertEqual(
            result["evidence_level"], EvidenceLevel.REPRODUCIBLY_VERIFIED.value
        )
        self.assertEqual(result["independently_verified_attempts"], 1)
        self.assertEqual(result["verification_passed_attempts"], 1)

    def test_verifier_must_explicitly_assert_independence(self):
        strategy = Strategy("answer", lambda objective, context: {"answer": 42})
        verifier = lambda objective, output: VerificationResult(
            passed=True, explanation="local check passed", reproducible=True
        )
        engine = AngelinaEngine(
            [strategy], verifier, AngelinaMemory(self.memory_path)
        )
        result = engine.solve(self.objective(max_attempts=1))
        self.assertFalse(result["completed"])
        self.assertEqual(result["final_state"], State.EXHAUSTED.value)
        self.assertEqual(result["evidence_level"], EvidenceLevel.TESTED.value)
        self.assertEqual(result["independently_verified_attempts"], 0)

    def test_failed_verification_does_not_report_completion(self):
        strategy = Strategy("wrong", lambda objective, context: {"answer": 0})
        verifier = lambda objective, output: VerificationResult(
            passed=False, explanation="wrong answer"
        )
        engine = AngelinaEngine(
            [strategy], verifier, AngelinaMemory(self.memory_path)
        )
        result = engine.solve(self.objective(max_attempts=1))
        self.assertFalse(result["completed"])
        self.assertEqual(result["final_state"], State.EXHAUSTED.value)
        self.assertEqual(result["evidence_level"], EvidenceLevel.NONE.value)

    def test_repeat_limit_blocks_instead_of_repeating_forever(self):
        strategy = Strategy("same", lambda objective, context: {"answer": 0})
        verifier = lambda objective, output: VerificationResult(
            passed=False, explanation="not solved"
        )
        engine = AngelinaEngine(
            [strategy], verifier, AngelinaMemory(self.memory_path)
        )
        result = engine.solve(
            self.objective(max_attempts=10, max_strategy_repeats=2)
        )
        self.assertEqual(result["attempts"], 2)
        self.assertEqual(result["final_state"], State.BLOCKED.value)

    def test_invalid_verifier_return_is_a_verification_failure(self):
        strategy = Strategy("answer", lambda objective, context: {"answer": 42})
        engine = AngelinaEngine(
            [strategy], lambda objective, output: True,
            AngelinaMemory(self.memory_path),
        )
        attempt = engine.execute(self.objective(), strategy, {})
        result = engine.verify(self.objective(), attempt)
        self.assertFalse(result.passed)
        self.assertIn("Verification failed", result.explanation)

    def test_second_solve_starts_with_fresh_run_counters(self):
        strategy = Strategy("answer", lambda objective, context: {"answer": 42})
        verifier = lambda objective, output: VerificationResult(
            passed=True, explanation="checked", independent=True
        )
        engine = AngelinaEngine(
            [strategy], verifier, AngelinaMemory(self.memory_path)
        )
        first = engine.solve(self.objective())
        second = engine.solve(self.objective())
        self.assertTrue(first["completed"])
        self.assertTrue(second["completed"])
        self.assertEqual(second["attempts"], 1)
        self.assertEqual(len(engine.attempts), 1)

    def test_resume_restores_checkpoint_in_new_engine_instance(self):
        objective = self.objective(max_attempts=1)
        first_strategy = Strategy(
            "answer", lambda objective, context: {"answer": 0}
        )
        verifier = lambda objective, output: VerificationResult(
            passed=output.get("answer") == 42,
            explanation="answer checked",
            independent=True,
            reproducible=True,
        )
        first_engine = AngelinaEngine(
            [first_strategy], verifier, AngelinaMemory(self.memory_path)
        )
        first = first_engine.solve(objective)
        self.assertFalse(first["completed"])
        self.assertEqual(first["attempts"], 1)

        # Simulate a later process starting with a larger total attempt budget.
        objective.max_attempts = 2
        resumed_strategy = Strategy(
            "answer", lambda objective, context: {"answer": 42}
        )
        resumed_engine = AngelinaEngine(
            [resumed_strategy], verifier, AngelinaMemory(self.memory_path)
        )
        resumed = resumed_engine.solve(objective, resume=True)
        self.assertTrue(resumed["completed"])
        self.assertEqual(resumed["attempts"], 2)
        self.assertEqual(
            resumed["evidence_level"], EvidenceLevel.REPRODUCIBLY_VERIFIED.value
        )

    def test_resume_requires_existing_checkpoint(self):
        engine = AngelinaEngine(
            [], lambda objective, output: VerificationResult(False, "unused"),
            AngelinaMemory(self.memory_path),
        )
        with self.assertRaises(ValueError):
            engine.solve(self.objective(), resume=True)

    def test_no_enabled_strategy_blocks_cleanly(self):
        engine = AngelinaEngine(
            [Strategy("disabled", lambda objective, context: None, enabled=False)],
            lambda objective, output: VerificationResult(False, "unused"),
            AngelinaMemory(self.memory_path),
        )
        result = engine.solve(self.objective())
        self.assertFalse(result["completed"])
        self.assertEqual(result["final_state"], State.BLOCKED.value)


if __name__ == "__main__":
    unittest.main()
