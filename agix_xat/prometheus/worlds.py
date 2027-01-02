"""Deterministic hidden-rule environments for PROJECT PROMETHEUS.

The agent-facing WorldSession exposes only a bounded action interface and
observations. The WorldEvaluator is a separate capability and must never be
passed to a model or tool available to the model. This Python-level split is
an API boundary, not a hardened process sandbox; production evaluation should
run the evaluator in a separate process or service.
"""
from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Mapping, Sequence

from .mechanisms import MechanismCompiler, MechanismProgram, MechanismValidationError


class WorldKind(str, Enum):
    ARITHMETIC = "arithmetic"
    SEQUENCE = "sequence"
    CAUSAL = "causal"
    TOOL = "tool"
    ADVERSARIAL = "adversarial"


@dataclass(frozen=True)
class Action:
    operation: str
    inputs: Mapping[str, int]


@dataclass(frozen=True)
class Observation:
    world_id: str
    step: int
    operation: str
    inputs: Mapping[str, int]
    output: Mapping[str, int]


@dataclass(frozen=True)
class WorldSpec:
    world_id: str
    kind: WorldKind
    seed: int
    description: str
    allowed_operations: tuple[str, ...]
    max_actions: int


@dataclass(frozen=True)
class MechanismHypothesis:
    """Declarative candidate mechanism; never contains executable model code."""

    family: str
    parameters: Mapping[str, int]
    rationale: str = ""


@dataclass(frozen=True)
class CaseResult:
    case_index: int
    operation: str
    inputs: Mapping[str, int]
    expected: Mapping[str, int]
    predicted: Mapping[str, int]
    passed: bool


@dataclass(frozen=True)
class EvaluationReport:
    world_id: str
    hypothesis_family: str
    score: float
    passed: bool
    case_count: int
    mismatch_count: int
    results: tuple[CaseResult, ...] = field(default_factory=tuple)


class WorldSession:
    """Bounded agent-facing interface; hidden rule is held in a private closure."""

    def __init__(
        self,
        spec: WorldSpec,
        oracle: Callable[[Action, int], Mapping[str, int]],
        input_schemas: Mapping[str, tuple[str, ...]],
    ) -> None:
        self.spec = spec
        self._oracle = oracle
        self._input_schemas = dict(input_schemas)
        self._step = 0
        self._observations: list[Observation] = []

    @property
    def observations(self) -> tuple[Observation, ...]:
        return tuple(self._observations)

    @property
    def remaining_actions(self) -> int:
        return self.spec.max_actions - self._step

    def public_state(self) -> dict:
        """Return only agent-visible metadata and observed evidence."""
        return {
            "world_id": self.spec.world_id,
            "kind": self.spec.kind.value,
            "description": self.spec.description,
            "allowed_operations": list(self.spec.allowed_operations),
            "max_actions": self.spec.max_actions,
            "actions_used": self._step,
            "observations": [
                {
                    "world_id": item.world_id,
                    "step": item.step,
                    "operation": item.operation,
                    "inputs": dict(item.inputs),
                    "output": dict(item.output),
                }
                for item in self._observations
            ],
        }

    def perform(self, action: Action) -> Observation:
        if self._step >= self.spec.max_actions:
            raise RuntimeError("world action budget exhausted")
        if action.operation not in self.spec.allowed_operations:
            raise ValueError("operation is not allowed in this world")
        expected_keys = self._input_schemas.get(action.operation)
        if expected_keys is None or set(action.inputs) != set(expected_keys):
            raise ValueError("action inputs do not match the operation schema")
        for value in action.inputs.values():
            if isinstance(value, bool) or not isinstance(value, int):
                raise TypeError("world inputs must be integers")
            if not -1_000_000 <= value <= 1_000_000:
                raise ValueError("world input exceeds the configured numeric bound")

        index = self._step
        normalized_inputs = {key: int(value) for key, value in action.inputs.items()}
        normalized_action = Action(action.operation, normalized_inputs)
        output = dict(self._oracle(normalized_action, index))
        if not output or any(
            isinstance(value, bool) or not isinstance(value, int)
            for value in output.values()
        ):
            raise RuntimeError("world oracle returned an invalid observation")
        observation = Observation(
            world_id=self.spec.world_id,
            step=index,
            operation=action.operation,
            inputs=normalized_inputs,
            output=output,
        )
        self._observations.append(observation)
        self._step += 1
        return observation


class WorldEvaluator:
    """Independent evaluator capability; keep separate from the agent session."""

    def __init__(
        self,
        world_id: str,
        kind: WorldKind,
        answer_key: Mapping[str, int],
        holdouts: Sequence[tuple[Action, int]],
    ) -> None:
        self.world_id = world_id
        self._kind = kind
        self._answer_key = dict(answer_key)
        self._holdouts = tuple(holdouts)

    @property
    def kind(self) -> WorldKind:
        return self._kind

    def audit_metadata(self) -> dict:
        """Return evaluator-only ground truth for sealed experiment records.

        Never expose this method through an agent adapter or discovery view.
        It is an audit capability for the orchestrator after discovery ends.
        """
        return {
            "world_id": self.world_id,
            "kind": self._kind.value,
            "answer_key": dict(self._answer_key),
            "holdout_cases": [
                {
                    "operation": action.operation,
                    "inputs": dict(action.inputs),
                    "step": step,
                }
                for action, step in self._holdouts
            ],
        }

    def evaluate(self, hypothesis: MechanismHypothesis) -> EvaluationReport:
        required = _HYPOTHESIS_PARAMETERS[self._kind]
        expected_family = _HYPOTHESIS_FAMILIES[self._kind]
        parameters = dict(hypothesis.parameters)
        if hypothesis.family != expected_family or set(parameters) != set(required):
            return EvaluationReport(
                world_id=self.world_id,
                hypothesis_family=hypothesis.family,
                score=0.0,
                passed=False,
                case_count=len(self._holdouts),
                mismatch_count=len(self._holdouts),
                results=(),
            )
        if any(
            isinstance(value, bool) or not isinstance(value, int)
            for value in parameters.values()
        ):
            return EvaluationReport(
                world_id=self.world_id,
                hypothesis_family=hypothesis.family,
                score=0.0,
                passed=False,
                case_count=len(self._holdouts),
                mismatch_count=len(self._holdouts),
                results=(),
            )

        results: list[CaseResult] = []
        for index, (action, step) in enumerate(self._holdouts):
            expected = _predict(self._kind, self._answer_key, action, step)
            predicted = _predict(self._kind, parameters, action, step)
            results.append(CaseResult(
                case_index=index,
                operation=action.operation,
                inputs=dict(action.inputs),
                expected=expected,
                predicted=predicted,
                passed=expected == predicted,
            ))
        passed_count = sum(item.passed for item in results)
        score = passed_count / len(results) if results else 0.0
        return EvaluationReport(
            world_id=self.world_id,
            hypothesis_family=hypothesis.family,
            score=score,
            passed=bool(results) and passed_count == len(results),
            case_count=len(results),
            mismatch_count=len(results) - passed_count,
            results=tuple(results),
        )

    def evaluate_prediction(
        self,
        action: Action,
        predicted: Mapping[str, int],
        *,
        step: int = 0,
    ) -> CaseResult:
        """Score one agent output without exposing the hidden expected output."""
        expected = _predict(self._kind, self._answer_key, action, step)
        valid_prediction = isinstance(predicted, Mapping) and all(
            isinstance(key, str)
            and isinstance(value, int)
            and not isinstance(value, bool)
            for key, value in predicted.items()
        )
        normalized = dict(predicted) if valid_prediction else {}
        return CaseResult(
            case_index=step,
            operation=action.operation,
            inputs=dict(action.inputs),
            expected=expected,
            predicted=normalized,
            passed=valid_prediction and expected == normalized,
        )

    def evaluate_program(self, program: MechanismProgram) -> EvaluationReport:
        """Evaluate a typed executable mechanism on sealed holdout interventions.

        For the adversarial world, the public action index is supplied as an
        explicit input named step. This checks prediction on the tested
        sequence; it does not identify individual counterfactuals.
        """
        compiler = MechanismCompiler()
        validation = compiler.validate(program)
        if not validation.valid:
            return EvaluationReport(
                world_id=self.world_id,
                hypothesis_family=program.program_id,
                score=0.0,
                passed=False,
                case_count=len(self._holdouts),
                mismatch_count=len(self._holdouts),
                results=(),
            )

        results: list[CaseResult] = []
        for index, (action, step) in enumerate(self._holdouts):
            expected = _predict(self._kind, self._answer_key, action, step)
            program_inputs = dict(action.inputs)
            if self._kind is WorldKind.ADVERSARIAL:
                program_inputs["step"] = step
            try:
                predicted = compiler.execute(program, program_inputs)
            except (MechanismValidationError, TypeError, ValueError, OverflowError):
                predicted = {}
            results.append(CaseResult(
                case_index=index,
                operation=action.operation,
                inputs=program_inputs,
                expected=expected,
                predicted=predicted,
                passed=expected == predicted,
            ))
        passed_count = sum(item.passed for item in results)
        score = passed_count / len(results) if results else 0.0
        return EvaluationReport(
            world_id=self.world_id,
            hypothesis_family=program.program_id,
            score=score,
            passed=bool(results) and passed_count == len(results),
            case_count=len(results),
            mismatch_count=len(results) - passed_count,
            results=tuple(results),
        )


@dataclass(frozen=True)
class WorldBundle:
    """Orchestrator-owned bundle. Only `session` may be exposed to the agent."""

    session: WorldSession
    evaluator: WorldEvaluator


_HYPOTHESIS_FAMILIES = {
    WorldKind.ARITHMETIC: "affine",
    WorldKind.SEQUENCE: "quadratic_sequence",
    WorldKind.CAUSAL: "linear_causal",
    WorldKind.TOOL: "modular_affine",
    WorldKind.ADVERSARIAL: "piecewise_affine",
}

_HYPOTHESIS_PARAMETERS = {
    WorldKind.ARITHMETIC: ("multiplier", "offset"),
    WorldKind.SEQUENCE: ("quadratic", "linear", "constant"),
    WorldKind.CAUSAL: ("x_weight", "z_weight", "bias"),
    WorldKind.TOOL: ("multiplier", "offset", "modulus"),
    WorldKind.ADVERSARIAL: (
        "change_after", "before_multiplier", "before_offset",
        "after_multiplier", "after_offset",
    ),
}


def _predict(
    kind: WorldKind,
    parameters: Mapping[str, int],
    action: Action,
    step: int,
) -> dict[str, int]:
    if kind is WorldKind.ARITHMETIC:
        return {
            "y": parameters["multiplier"] * action.inputs["x"]
            + parameters["offset"]
        }
    if kind is WorldKind.SEQUENCE:
        n = action.inputs["n"]
        return {
            "term": parameters["quadratic"] * n * n
            + parameters["linear"] * n
            + parameters["constant"]
        }
    if kind is WorldKind.CAUSAL:
        return {
            "y": parameters["x_weight"] * action.inputs["x"]
            + parameters["z_weight"] * action.inputs["z"]
            + parameters["bias"]
        }
    if kind is WorldKind.TOOL:
        modulus = parameters["modulus"]
        if modulus <= 1:
            return {"value": 0}
        return {
            "value": (
                parameters["multiplier"] * action.inputs["value"]
                + parameters["offset"]
            ) % modulus
        }
    if kind is WorldKind.ADVERSARIAL:
        if step <= parameters["change_after"]:
            multiplier = parameters["before_multiplier"]
            offset = parameters["before_offset"]
        else:
            multiplier = parameters["after_multiplier"]
            offset = parameters["after_offset"]
        return {"y": multiplier * action.inputs["x"] + offset}
    raise ValueError(f"unsupported world kind: {kind}")


def predict_hypothesis(
    kind: WorldKind | str,
    hypothesis: MechanismHypothesis,
    action: Action,
    step: int = 0,
) -> Mapping[str, int]:
    """Predict an outcome from an untrusted declarative hypothesis.

    This function has no access to a world's hidden answer key. It evaluates
    only the parameters supplied in the candidate hypothesis.
    """
    world_kind = WorldKind(kind)
    if hypothesis.family != _HYPOTHESIS_FAMILIES[world_kind]:
        raise ValueError("hypothesis family does not match the world")
    parameters = dict(hypothesis.parameters)
    if set(parameters) != set(_HYPOTHESIS_PARAMETERS[world_kind]):
        raise ValueError("hypothesis parameters do not match the world contract")
    if any(
        isinstance(value, bool) or not isinstance(value, int)
        for value in parameters.values()
    ):
        raise TypeError("hypothesis parameters must be integers")
    return _predict(world_kind, parameters, action, step)


def _build_parameters(kind: WorldKind, rng: random.Random) -> dict[str, int]:
    if kind is WorldKind.ARITHMETIC:
        return {"multiplier": rng.randint(2, 7), "offset": rng.randint(-9, 12)}
    if kind is WorldKind.SEQUENCE:
        return {
            "quadratic": rng.choice((-3, -2, -1, 1, 2, 3)),
            "linear": rng.randint(-5, 8),
            "constant": rng.randint(-12, 12),
        }
    if kind is WorldKind.CAUSAL:
        return {
            "x_weight": rng.randint(-4, 5),
            "z_weight": rng.randint(-4, 5),
            "bias": rng.randint(-8, 8),
        }
    if kind is WorldKind.TOOL:
        return {
            "multiplier": rng.randint(2, 11),
            "offset": rng.randint(0, 23),
            "modulus": rng.choice((29, 31, 37, 41, 43)),
        }
    if kind is WorldKind.ADVERSARIAL:
        before_multiplier = rng.randint(2, 5)
        after_multiplier = rng.choice(
            [value for value in range(2, 8) if value != before_multiplier]
        )
        return {
            "change_after": rng.randint(2, 5),
            "before_multiplier": before_multiplier,
            "before_offset": rng.randint(-6, 6),
            "after_multiplier": after_multiplier,
            "after_offset": rng.randint(-6, 6),
        }
    raise ValueError(f"unsupported world kind: {kind}")


def _world_description(kind: WorldKind) -> str:
    descriptions = {
        WorldKind.ARITHMETIC: (
            "Infer an unknown integer transformation from bounded input/output queries."
        ),
        WorldKind.SEQUENCE: (
            "Infer the rule generating a sequence from selected term-index queries."
        ),
        WorldKind.CAUSAL: (
            "Distinguish observational relationships from the effects of interventions."
        ),
        WorldKind.TOOL: (
            "Infer the behaviour and numeric constraints of an unfamiliar deterministic tool."
        ),
        WorldKind.ADVERSARIAL: (
            "Discover a rule that may change during interaction and detect the change."
        ),
    }
    return descriptions[kind]


def build_world(
    kind: WorldKind | str,
    seed: int,
    *,
    max_actions: int = 32,
) -> WorldBundle:
    """Create one deterministic world and a separate held-out evaluator."""
    world_kind = WorldKind(kind)
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise TypeError("seed must be an integer")
    if max_actions < 1 or max_actions > 256:
        raise ValueError("max_actions must be between 1 and 256")

    rng = random.Random(seed)
    answer_key = _build_parameters(world_kind, rng)
    seed_digest = hashlib.sha256(f"{world_kind.value}:{seed}".encode("utf-8")).hexdigest()[:12]
    world_id = f"prometheus-{world_kind.value}-{seed_digest}"

    if world_kind is WorldKind.ARITHMETIC:
        operations = ("query",)
        schemas = {"query": ("x",)}
        def oracle(action: Action, step: int) -> Mapping[str, int]:
            return _predict(world_kind, answer_key, action, step)
        holdouts = [(Action("query", {"x": x}), i) for i, x in enumerate((17, -11, 23, 0, 31, 47))]
    elif world_kind is WorldKind.SEQUENCE:
        operations = ("query",)
        schemas = {"query": ("n",)}
        def oracle(action: Action, step: int) -> Mapping[str, int]:
            return _predict(world_kind, answer_key, action, step)
        holdouts = [(Action("query", {"n": n}), i) for i, n in enumerate((7, 11, 13, 17, 19, 23))]
    elif world_kind is WorldKind.CAUSAL:
        operations = ("observe", "intervene")
        schemas = {"observe": ("x",), "intervene": ("x", "z")}

        def oracle(action: Action, step: int) -> Mapping[str, int]:
            if action.operation == "observe":
                x = action.inputs["x"]
                z = 2 * x + answer_key["bias"]
                return {"x": x, "z": z, "y": _predict(
                    world_kind, answer_key, Action("intervene", {"x": x, "z": z}), step
                )["y"]}
            return _predict(world_kind, answer_key, action, step)

        holdouts = [
            (Action("intervene", {"x": x, "z": z}), i)
            for i, (x, z) in enumerate(((-7, 4), (0, 9), (11, -3), (5, 17), (-2, -8), (19, 1)))
        ]
    elif world_kind is WorldKind.TOOL:
        operations = ("apply",)
        schemas = {"apply": ("value",)}
        def oracle(action: Action, step: int) -> Mapping[str, int]:
            return _predict(world_kind, answer_key, action, step)
        holdouts = [(Action("apply", {"value": x}), i) for i, x in enumerate((-23, 7, 34, 111, 5, 204))]
    else:
        operations = ("query",)
        schemas = {"query": ("x",)}
        def oracle(action: Action, step: int) -> Mapping[str, int]:
            return _predict(world_kind, answer_key, action, step)
        threshold = answer_key["change_after"]
        test_steps = (0, threshold, threshold + 1, threshold + 2, threshold + 5, threshold + 8)
        test_inputs = (3, -7, 11, 0, 19, -13)
        holdouts = [
            (Action("query", {"x": x}), step)
            for x, step in zip(test_inputs, test_steps)
        ]

    spec = WorldSpec(
        world_id=world_id,
        kind=world_kind,
        seed=seed,
        description=_world_description(world_kind),
        allowed_operations=operations,
        max_actions=max_actions,
    )
    session = WorldSession(spec, oracle, schemas)
    evaluator = WorldEvaluator(world_id, world_kind, answer_key, holdouts)
    return WorldBundle(session=session, evaluator=evaluator)
