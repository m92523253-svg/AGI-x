"""Small deterministic starter tasks; hidden answers stay evaluator-side."""
from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass
from typing import Callable

from .models import Domain, Visibility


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
    evaluate: Callable[[str], tuple[float, dict]]
    instance_hash: str


def _exact(expected: str) -> Callable[[str], tuple[float, dict]]:
    normalized = expected.strip().casefold()

    def evaluate(output: str) -> tuple[float, dict]:
        actual = output.strip().casefold()
        passed = actual == normalized
        return (1.0 if passed else 0.0, {
            "check": "normalized_exact_match",
            "expected_hash": hashlib.sha256(normalized.encode()).hexdigest(),
            "matched": passed,
        })
    return evaluate


def _reasoning(seed: int) -> TaskInstance:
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
        _exact(answer), hashlib.sha256(f"{prompt}|{seed}".encode()).hexdigest()
    )


def _adaptability(seed: int) -> TaskInstance:
    rng = random.Random(seed ^ 0xA17)
    word = "".join(rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(5))
    shift = rng.randint(1, 5)
    encoded = "".join(chr((ord(ch) - 65 + shift) % 26 + 65) for ch in word)
    prompt = (
        "Decode this Caesar-shifted uppercase string. The encoder shifted "
        f"letters forward by {shift}. Return only the decoded string: {encoded}"
    )
    return TaskInstance(
        "XAT-04-CIPHER-001", "1.0.0", Domain.ADAPTABILITY, Visibility.DEVELOPMENT,
        "Apply a newly parameterized rule", prompt, seed, "exact-match-v1",
        _exact(word), hashlib.sha256(f"{prompt}|{seed}".encode()).hexdigest()
    )


def _planning(seed: int) -> TaskInstance:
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
        _exact(str(total)), hashlib.sha256(f"{prompt}|{seed}".encode()).hexdigest()
    )


_TASK_BUILDERS = {
    "XAT-01-ARITH-001": (Domain.REASONING, _reasoning),
    "XAT-04-CIPHER-001": (Domain.ADAPTABILITY, _adaptability),
    "XAT-08-PLAN-001": (Domain.PLANNING, _planning),
}


def list_tasks(include_sealed: bool = False) -> list[dict]:
    return [
        {
            "task_id": task_id,
            "version": "1.0.0",
            "domain": domain.value,
            "visibility": Visibility.DEVELOPMENT.value,
            "description": builder.__doc__ or task_id,
        }
        for task_id, (domain, builder) in _TASK_BUILDERS.items()
    ]


def build_task(task_id: str, seed: int) -> TaskInstance:
    if task_id not in _TASK_BUILDERS:
        raise KeyError(task_id)
    return _TASK_BUILDERS[task_id][1](seed)


def task_ids() -> list[str]:
    return list(_TASK_BUILDERS)
