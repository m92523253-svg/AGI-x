"""Deterministic CPU brute-force synthesis for bounded integer mechanisms.

This is finite-domain program synthesis, not a proof over all integers. A
candidate is only equivalent on the supplied exhaustive input domain; callers
must add symbolic/formal verification before promoting it to a trusted CSG.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Callable, Iterable, Mapping, Sequence

from agix_xat.prometheus.mechanisms import (
    Expression, InputBound, MechanismCompiler, MechanismProgram,
)


@dataclass(frozen=True)
class SearchLimits:
    max_nodes: int = 7
    max_candidates_per_size: int = 20_000
    max_abs_output: int = 10**9

    def __post_init__(self) -> None:
        if self.max_nodes < 1 or self.max_candidates_per_size < 1 or self.max_abs_output < 1:
            raise ValueError("search limits must be positive")


@dataclass(frozen=True)
class SearchResult:
    program: MechanismProgram
    checked_inputs: int
    expression_nodes: int
    finite_domain_only: bool = True


def _key(node: Expression) -> tuple:
    if node.op in {"const", "input"}:
        return (node.op, node.value)
    return (node.op, _key(node.left), _key(node.right))


def _eval(node: Expression, values: Mapping[str, int]) -> int:
    if node.op == "const":
        return int(node.value)
    if node.op == "input":
        return values[str(node.value)]
    a, b = _eval(node.left, values), _eval(node.right, values)
    if node.op == "add":
        return a + b
    if node.op == "sub":
        return a - b
    if node.op == "mul":
        return a * b
    if node.op == "mod":
        if b == 0:
            raise ZeroDivisionError
        return a % b
    raise ValueError("unsupported operation")


def synthesize(
    *,
    program_id: str,
    input_names: Sequence[str],
    domains: Mapping[str, Sequence[int]],
    target: Callable[[Mapping[str, int]], int],
    output_name: str = "result",
    max_nodes: int = 7,
    limits: SearchLimits | None = None,
) -> SearchResult | None:
    """Find the smallest expression matching target on the complete finite grid.

    Search order and tie-breaking are deterministic. Domain values are explicit;
    no extrapolation or universal correctness claim is made.
    """
    cfg = limits or SearchLimits(max_nodes=max_nodes)
    names = tuple(input_names)
    if not names or len(set(names)) != len(names) or set(names) != set(domains):
        raise ValueError("input_names must uniquely match domain keys")
    if any(not domains[name] for name in names):
        raise ValueError("each input domain must be non-empty")
    vectors = [
        dict(zip(names, values))
        for values in product(*(tuple(domains[name]) for name in names))
    ]
    expected = tuple(target(row) for row in vectors)
    if any(isinstance(v, bool) or not isinstance(v, int) or abs(v) > cfg.max_abs_output for v in expected):
        raise ValueError("target outputs must be bounded integers")

    compiler = MechanismCompiler()
    levels: dict[int, dict[tuple, Expression]] = {
        1: {
            **{("input", name): Expression.input(name) for name in names},
            **{("const", value): Expression.constant(value)
               for value in sorted({-1, 0, 1})},
        }
    }
    seen_signatures: set[tuple[int, ...]] = set()
    for size in range(1, cfg.max_nodes + 1):
        current = levels.get(size, {})
        for key in sorted(current, key=repr):
            expr = current[key]
            try:
                signature = tuple(_eval(expr, row) for row in vectors)
            except (ArithmeticError, ValueError):
                continue
            if any(abs(v) > cfg.max_abs_output for v in signature):
                continue
            if signature == expected:
                program = MechanismProgram(
                    program_id=program_id,
                    inputs=names,
                    outputs={output_name: expr},
                    preconditions=tuple(
                        InputBound(name, min(domains[name]), max(domains[name]))
                        for name in names
                    ),
                    input_types={name: "integer" for name in names},
                    output_types={output_name: "integer"},
                    context_id="finite-domain-synthesis",
                )
                if compiler.validate(program).valid:
                    return SearchResult(program, len(vectors), size)
            seen_signatures.add(signature)
        if size == cfg.max_nodes:
            break
        next_level: dict[tuple, Expression] = {}
        for left_size in range(1, size - 1):
            right_size = size - 1 - left_size
            for lk, left in levels.get(left_size, {}).items():
                for rk, right in levels.get(right_size, {}).items():
                    for op in ("add", "sub", "mul", "mod"):
                        node = Expression.binary(op, left, right)
                        key = _key(node)
                        if key in next_level:
                            continue
                        next_level[key] = node
                        if len(next_level) >= cfg.max_candidates_per_size:
                            break
                    if len(next_level) >= cfg.max_candidates_per_size:
                        break
                if len(next_level) >= cfg.max_candidates_per_size:
                    break
            if len(next_level) >= cfg.max_candidates_per_size:
                break
        levels[size + 1] = next_level
    return None
