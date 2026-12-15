"""
ANGELINA ENGINE
Autonomous Persistent Intelligence Framework
Version: 1.0.0

Principles:
- Maximum legitimate effort
- Persistent execution
- Adaptive problem solving
- Independent verification
- Evidence preservation
- Controlled self-improvement
- Resource-aware execution
- Honest completion reporting

This is a bounded execution framework, not a claim of AGI.
"""

from __future__ import annotations

import json
import time
import uuid
import hashlib

from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Optional


# ============================================================
# 1. SYSTEM STATES
# ============================================================

class State(str, Enum):
    CREATED = "CREATED"
    INVESTIGATING = "INVESTIGATING"
    PLANNING = "PLANNING"
    EXECUTING = "EXECUTING"
    TESTING = "TESTING"
    VERIFYING = "VERIFYING"
    LEARNING = "LEARNING"
    RECOVERING = "RECOVERING"
    COMPLETED = "COMPLETED"
    BLOCKED = "BLOCKED"
    EXHAUSTED = "EXHAUSTED"


class EvidenceLevel(str, Enum):
    NONE = "NONE"
    EXECUTED = "EXECUTED"
    TESTED = "TESTED"
    INDEPENDENTLY_VERIFIED = "INDEPENDENTLY_VERIFIED"
    REPRODUCIBLY_VERIFIED = "REPRODUCIBLY_VERIFIED"


# ============================================================
# 2. OBJECTIVE DEFINITION
# ============================================================

@dataclass
class Objective:

    description: str

    success_criteria: list[str]

    max_attempts: int = 20

    max_runtime_seconds: int = 3600

    max_strategy_repeats: int = 2

    require_independent_verification: bool = True

    def __post_init__(self):
        if not isinstance(self.description, str) or not self.description.strip():
            raise ValueError("Objective description must be a non-empty string.")
        if not self.success_criteria or not all(
            isinstance(item, str) and item.strip() for item in self.success_criteria
        ):
            raise ValueError("At least one non-empty success criterion is required.")
        if self.max_attempts < 1:
            raise ValueError("max_attempts must be at least 1.")
        if self.max_runtime_seconds <= 0:
            raise ValueError("max_runtime_seconds must be positive.")
        if self.max_strategy_repeats < 1:
            raise ValueError("max_strategy_repeats must be at least 1.")

    objective_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )


# ============================================================
# 3. EXECUTION EVIDENCE
# ============================================================

@dataclass
class Attempt:

    attempt_id: str

    strategy: str

    started_at: float

    finished_at: Optional[float] = None

    success: bool = False

    output: Any = None

    error: Optional[str] = None

    verification_passed: bool = False

    evidence_level: EvidenceLevel = EvidenceLevel.NONE

    lessons: list[str] = field(default_factory=list)


# ============================================================
# 4. STRATEGY INTERFACE
# ============================================================

@dataclass
class Strategy:

    name: str

    execute: Callable[[Objective, dict], Any]

    description: str = ""

    priority: float = 1.0

    enabled: bool = True


# ============================================================
# 5. VERIFICATION RESULT
# ============================================================

@dataclass
class VerificationResult:

    passed: bool

    explanation: str

    evidence: Any = None

    reproducible: bool = False

    # This is an explicit assertion by the verifier author, not third-party
    # attestation. Set True only when the verification procedure is genuinely
    # independent of the strategy under evaluation.
    independent: bool = False


# ============================================================
# 6. PERSISTENT MEMORY
# ============================================================

class AngelinaMemory:

    def __init__(self, path="angelina_memory.json"):

        self.path = Path(path)

        self.data = {
            "objectives": {},
            "attempts": [],
            "lessons": [],
            "successful_strategies": {},
            "failed_strategies": {},
            "checkpoints": []
        }

        self.load()

    def load(self):

        if self.path.exists():
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
            required = {
                "objectives": dict,
                "attempts": list,
                "lessons": list,
                "successful_strategies": dict,
                "failed_strategies": dict,
                "checkpoints": list,
            }
            if not isinstance(loaded, dict) or any(
                key not in loaded or not isinstance(loaded[key], kind)
                for key, kind in required.items()
            ):
                raise ValueError(
                    f"Memory file has an invalid schema: {self.path}. "
                    "Back it up and repair it before running the engine."
                )
            self.data = loaded

    def save(self):

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temporary = self.path.with_suffix(".tmp")

        payload = json.dumps(self.data, indent=2, default=str)
        with temporary.open("w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
        temporary.replace(self.path)

    def record_attempt(self, attempt: Attempt):

        self.data["attempts"].append(
            asdict(attempt)
        )

        self.save()

    def record_lesson(self, lesson: str):

        self.data["lessons"].append({
            "lesson": lesson,
            "timestamp": time.time()
        })

        self.save()

    def record_strategy_result(
        self,
        strategy: str,
        success: bool
    ):

        category = (
            "successful_strategies"
            if success
            else "failed_strategies"
        )

        self.data[category][strategy] = (
            self.data[category].get(strategy, 0) + 1
        )

        self.save()

    def checkpoint(self, state: dict):

        self.data["checkpoints"].append(state)

        self.save()


# ============================================================
# 7. ANGELINA ENGINE
# ============================================================

class AngelinaEngine:

    def __init__(
        self,
        strategies: list[Strategy],
        verifier: Callable[
            [Objective, Any],
            VerificationResult
        ],
        memory: Optional[AngelinaMemory] = None
    ):

        self.strategies = strategies

        self.verifier = verifier

        self.memory = memory or AngelinaMemory()

        self.state = State.CREATED

        self.attempts: list[Attempt] = []

        self.lessons: list[str] = []

        self.start_time = None

        self.latest_failure: Optional[str] = None

    # --------------------------------------------------------
    # PILLAR 1: MAXIMUM LEGITIMATE EFFORT
    # --------------------------------------------------------

    def investigate(self, objective: Objective):

        self.state = State.INVESTIGATING

        history = self.memory.data["attempts"]

        previous_lessons = self.memory.data["lessons"]

        return {
            "objective": objective.description,
            "criteria": objective.success_criteria,
            "previous_attempts": history[-20:],
            "previous_lessons": previous_lessons[-50:]
        }

    # --------------------------------------------------------
    # PILLAR 2: ADAPTIVE STRATEGY SELECTION
    # --------------------------------------------------------

    def select_strategy(
        self,
        objective: Objective,
        context: dict
    ) -> Optional[Strategy]:

        self.state = State.PLANNING

        enabled = [
            strategy
            for strategy in self.strategies
            if strategy.enabled
        ]

        if not enabled:
            return None

        failed = self.memory.data["failed_strategies"]

        successful = self.memory.data[
            "successful_strategies"
        ]

        def score(strategy):

            failures = failed.get(strategy.name, 0)

            successes = successful.get(strategy.name, 0)

            # Simple heuristic, not a learned intelligence model.
            history_score = (
                (successes + 1) / (successes + failures + 2)
            )

            return strategy.priority * history_score

        ranked = sorted(
            enabled,
            key=score,
            reverse=True
        )

        previous = [
            attempt.strategy
            for attempt in self.attempts[-objective.max_strategy_repeats:]
        ]

        # Enforce the configured repeat ceiling. If every enabled strategy
        # has reached the ceiling within the recent window, stop rather than
        # silently repeating the top-ranked strategy forever.
        eligible = [
            strategy for strategy in ranked
            if previous.count(strategy.name) < objective.max_strategy_repeats
        ]
        return eligible[0] if eligible else None

    # --------------------------------------------------------
    # PILLAR 3: EXECUTION
    # --------------------------------------------------------

    def execute(
        self,
        objective: Objective,
        strategy: Strategy,
        context: dict
    ) -> Attempt:

        self.state = State.EXECUTING

        attempt = Attempt(
            attempt_id=str(uuid.uuid4()),
            strategy=strategy.name,
            started_at=time.time()
        )

        try:

            attempt.output = strategy.execute(
                objective,
                context
            )

            attempt.success = True

            attempt.evidence_level = EvidenceLevel.EXECUTED

        except Exception as exc:

            attempt.error = repr(exc)

            attempt.success = False

        attempt.finished_at = time.time()

        return attempt

    # --------------------------------------------------------
    # PILLAR 4: INDEPENDENT VERIFICATION
    # --------------------------------------------------------

    def verify(
        self,
        objective: Objective,
        attempt: Attempt
    ) -> VerificationResult:

        self.state = State.VERIFYING

        if not attempt.success:

            return VerificationResult(
                passed=False,
                explanation="Execution failed."
            )

        try:

            result = self.verifier(objective, attempt.output)
            if not isinstance(result, VerificationResult):
                raise TypeError(
                    "verifier must return a VerificationResult instance"
                )

            attempt.verification_passed = bool(result.passed)

            if result.passed:
                attempt.evidence_level = EvidenceLevel.TESTED
                if result.independent:
                    attempt.evidence_level = EvidenceLevel.INDEPENDENTLY_VERIFIED
                    if result.reproducible:
                        attempt.evidence_level = EvidenceLevel.REPRODUCIBLY_VERIFIED

            return result

        except Exception as exc:

            return VerificationResult(
                passed=False,
                explanation=f"Verification failed: {exc}"
            )

    # --------------------------------------------------------
    # PILLAR 5: CONTINUOUS LEARNING
    # --------------------------------------------------------

    def learn(
        self,
        strategy: Strategy,
        attempt: Attempt,
        verification: VerificationResult
    ):

        self.state = State.LEARNING

        self.memory.record_strategy_result(
            strategy.name,
            verification.passed
        )

        if verification.passed:

            lesson = (
                f"Strategy {strategy.name} produced "
                "independently verified evidence."
            )

        elif attempt.error:

            lesson = (
                f"Strategy {strategy.name} failed: "
                f"{attempt.error}"
            )

        else:

            lesson = (
                f"Strategy {strategy.name} produced "
                "an output that did not pass verification: "
                f"{verification.explanation}"
            )

        self.lessons.append(lesson)

        attempt.lessons.append(lesson)

        self.memory.record_lesson(lesson)

        self.memory.record_attempt(attempt)

    # --------------------------------------------------------
    # PILLAR 6: RESOURCE MANAGEMENT
    # --------------------------------------------------------

    def within_limits(
        self,
        objective: Objective
    ) -> bool:

        if len(self.attempts) >= objective.max_attempts:
            return False

        if (
            time.time() - self.start_time
            >= objective.max_runtime_seconds
        ):
            return False

        return True

    # --------------------------------------------------------
    # PILLAR 7: PERSISTENT CHECKPOINTING
    # --------------------------------------------------------

    def save_checkpoint(self, objective: Objective):
        """Persist a resumable objective snapshot and an audit checkpoint."""
        now = time.time()
        elapsed = max(0.0, now - self.start_time) if self.start_time else 0.0
        self.memory.data["objectives"][objective.objective_id] = {
            "objective_id": objective.objective_id,
            "description": objective.description,
            "state": self.state.value,
            "started_at": self.start_time,
            "updated_at": now,
            "elapsed_seconds": elapsed,
            "attempts": [asdict(attempt) for attempt in self.attempts],
            "lessons": list(self.lessons),
            "latest_failure": self.latest_failure,
        }
        self.memory.checkpoint({
            "objective_id": objective.objective_id,
            "state": self.state.value,
            "attempt_count": len(self.attempts),
            "timestamp": now,
            "lessons": list(self.lessons),
        })

    @staticmethod
    def _restore_attempts(records: list[dict]) -> list[Attempt]:
        restored = []
        for record in records:
            item = dict(record)
            item["evidence_level"] = EvidenceLevel(
                item.get("evidence_level", EvidenceLevel.NONE.value)
            )
            restored.append(Attempt(**item))
        return restored

    # --------------------------------------------------------
    # PILLAR 8: MAIN PERSISTENT EXECUTION LOOP
    # --------------------------------------------------------

    def solve(self, objective: Objective, resume: bool = False):
        """Run an objective, optionally resuming its last durable checkpoint.

        To resume in a new process, reuse the same objective_id and memory file.
        """
        self.attempts = []
        self.lessons = []
        self.latest_failure = None

        saved = self.memory.data["objectives"].get(objective.objective_id)
        if resume:
            if saved is None:
                raise ValueError(
                    f"No saved checkpoint exists for objective {objective.objective_id}"
                )
            if saved.get("description") != objective.description:
                raise ValueError("Saved checkpoint objective does not match.")
            self.attempts = self._restore_attempts(saved.get("attempts", []))
            self.lessons = list(saved.get("lessons", []))
            self.latest_failure = saved.get("latest_failure")
            elapsed = max(0.0, float(saved.get("elapsed_seconds", 0.0)))
            self.start_time = time.time() - elapsed
            self.state = State(saved.get("state", State.RECOVERING.value))
            if self.state == State.COMPLETED:
                return self.report(objective)
        else:
            self.start_time = time.time()

        context = self.investigate(objective)
        if self.latest_failure:
            context["latest_failure"] = self.latest_failure
        context["lessons"] = self.lessons[-20:]

        while self.within_limits(objective):

            strategy = self.select_strategy(
                objective,
                context
            )

            if strategy is None:
                self.state = State.BLOCKED
                self.save_checkpoint(objective)
                break

            attempt = self.execute(
                objective,
                strategy,
                context
            )

            self.attempts.append(attempt)

            verification = self.verify(
                objective,
                attempt
            )

            self.learn(strategy, attempt, verification)

            # Completion requires the configured evidence threshold.
            if verification.passed and (
                not objective.require_independent_verification
                or attempt.evidence_level in (
                    EvidenceLevel.INDEPENDENTLY_VERIFIED,
                    EvidenceLevel.REPRODUCIBLY_VERIFIED,
                )
            ):
                self.state = State.COMPLETED
                self.save_checkpoint(objective)
                return self.report(objective)

            self.state = State.RECOVERING
            if verification.passed:
                self.latest_failure = (
                    "Verifier passed but did not assert independent verification."
                )
            else:
                self.latest_failure = verification.explanation

            # Preserve failure and revise context for the next strategy.
            context["latest_failure"] = self.latest_failure
            context["lessons"] = self.lessons[-20:]
            self.save_checkpoint(objective)

        if self.state != State.BLOCKED:
            self.state = State.EXHAUSTED

        self.save_checkpoint(objective)
        return self.report(objective)

    # --------------------------------------------------------
    # PILLAR 9: HONEST REPORTING
    # --------------------------------------------------------

    def report(self, objective: Objective):

        verified = [
            attempt
            for attempt in self.attempts
            if attempt.verification_passed
        ]

        return {

            "engine": "ANGELINA",

            "version": "1.0.0",

            "objective_id": objective.objective_id,

            "objective": objective.description,

            "final_state": self.state.value,

            "attempts": len(self.attempts),

            "verification_passed_attempts": len(verified),

            "independently_verified_attempts": sum(
                attempt.evidence_level in (
                    EvidenceLevel.INDEPENDENTLY_VERIFIED,
                    EvidenceLevel.REPRODUCIBLY_VERIFIED,
                )
                for attempt in verified
            ),

            "lessons": self.lessons,

            "evidence_level": max(
                (attempt.evidence_level for attempt in verified),
                key=lambda level: list(EvidenceLevel).index(level),
                default=EvidenceLevel.NONE,
            ).value,

            "completed": self.state == State.COMPLETED,

            "elapsed_seconds": (
                time.time() - self.start_time
                if self.start_time
                else 0
            )

        }


# ============================================================
# 8. EXAMPLE STRATEGY
# ============================================================

def example_strategy(objective, context):

    # Replace with an actual research/model/tool implementation.
    return {
        "result": 42,
        "objective": objective.description
    }


# ============================================================
# 9. EXAMPLE INDEPENDENT VERIFIER
# ============================================================

def example_verifier(objective, output):

    passed = (
        isinstance(output, dict)
        and output.get("result") == 42
    )

    return VerificationResult(
        passed=passed,
        explanation=(
            "Local demonstration check passed."
            if passed
            else "Expected result was not obtained."
        ),
        evidence={"checked_value": output},
        reproducible=passed,
        independent=False,
    )


# ============================================================
# 10. EXAMPLE INITIALIZATION
# ============================================================

if __name__ == "__main__":

    engine = AngelinaEngine(

        strategies=[
            Strategy(
                name="primary_strategy",
                execute=example_strategy,
                priority=1.0
            )
        ],

        verifier=example_verifier

    )

    objective = Objective(

        description="Demonstrate a verified research result.",

        success_criteria=[
            "Produce the expected result.",
            "Pass independent verification."
        ],

        max_attempts=10,

        max_runtime_seconds=300,
        require_independent_verification=False,

    )

    result = engine.solve(objective)

    print(json.dumps(result, indent=2))
