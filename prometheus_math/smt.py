"""SMT-backed equivalence checks for bounded exact-rational mechanisms.

A PROVED_EQUIVALENT result means Z3 found no differing output over the
shared declared rational domain and explicit nonzero-divisor constraints.
It does not prove unstated assumptions or scientific validity.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any
import z3
from .mechanisms import RationalExpression, RationalMechanism, RationalMechanismCompiler, _fraction

@dataclass(frozen=True)
class EquivalenceResult:
    status: str
    backend: str
    counterexample: dict[str, str]
    reason: str

def _translate(node: RationalExpression, variables: dict[str, Any], denominators: list[Any]):
    if node.op == "const":
        return z3.RealVal(node.value)
    if node.op == "input":
        if node.value not in variables:
            raise ValueError(f"undeclared input: {node.value}")
        return variables[node.value]
    if node.op == "neg":
        return -_translate(node.left, variables, denominators)
    left = _translate(node.left, variables, denominators)
    right = _translate(node.right, variables, denominators)
    if node.op == "add":
        return left + right
    if node.op == "sub":
        return left - right
    if node.op == "mul":
        return left * right
    if node.op == "div":
        denominators.append(right)
        return left / right
    raise ValueError(f"unsupported rational operator: {node.op}")

def verify_equivalent(left: RationalMechanism, right: RationalMechanism) -> EquivalenceResult:
    """Prove equality of all outputs on the same declared bounded rational domain."""
    compiler=RationalMechanismCompiler()
    left_errors=compiler.validate(left)
    right_errors=compiler.validate(right)
    if left_errors or right_errors:
        return EquivalenceResult("INVALID","Z3",{},f"invalid mechanism(s): {left_errors}; {right_errors}")
    if (left.inputs != right.inputs or set(left.outputs) != set(right.outputs)
        or left.bounds != right.bounds or left.assumptions != right.assumptions
        or left.invariants != right.invariants or left.failure_boundaries != right.failure_boundaries):
        return EquivalenceResult("INVALID","Z3",{},"mechanism interfaces, bounds or declared semantics differ")
    variables={name:z3.Real(name) for name in left.inputs}
    domain=[]
    for bound in left.bounds:
        variable=variables[bound.name]
        domain.extend((variable >= z3.RealVal(bound.minimum), variable <= z3.RealVal(bound.maximum)))
    denominators=[]
    left_expr={name:_translate(expr,variables,denominators) for name,expr in left.outputs.items()}
    right_denominators=[]
    right_expr={name:_translate(expr,variables,right_denominators) for name,expr in right.outputs.items()}
    domain.extend(value != 0 for value in denominators + right_denominators)
    domain_solver=z3.Solver()
    domain_solver.add(*domain)
    domain_status=domain_solver.check()
    if domain_status == z3.unsat:
        return EquivalenceResult("INVALID","Z3",{},"declared domain is empty or all cases divide by zero")
    if domain_status == z3.unknown:
        return EquivalenceResult("UNKNOWN","Z3",{},domain_solver.reason_unknown())
    solver=z3.Solver()
    solver.add(*domain)
    solver.add(z3.Or(*[left_expr[name] != right_expr[name] for name in sorted(left.outputs)]))
    status=solver.check()
    if status == z3.unsat:
        return EquivalenceResult("PROVED_EQUIVALENT","Z3",{},"no differing output exists on the declared rational domain")
    if status == z3.sat:
        model=solver.model()
        counterexample={name:str(model.eval(variable,model_completion=True)) for name,variable in variables.items()}
        return EquivalenceResult("COUNTEREXAMPLE","Z3",counterexample,"a differing output exists on the declared rational domain")
    return EquivalenceResult("UNKNOWN","Z3",{},solver.reason_unknown())
