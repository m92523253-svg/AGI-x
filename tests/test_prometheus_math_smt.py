from fractions import Fraction
from prometheus_learning.mechanisms import RationalExpression as E, RationalInputBound, RationalMechanism
from prometheus_learning.smt import verify_equivalent

def mechanism(mid, expr, bounds=(RationalInputBound("x","-3","5"),)):
    return RationalMechanism(
        mechanism_id=mid, inputs=("x",), outputs={"y":expr}, bounds=bounds,
        provenance={"test":"z3-equivalence"},
    )

def test_z3_proves_equivalent_affine_mechanisms_over_rational_domain():
    left=mechanism("affine_left",E.binary("add",E.binary("mul",E.constant(2),E.input("x")),E.constant(1)))
    right=mechanism("affine_right",E.binary("add",E.binary("add",E.input("x"),E.input("x")),E.constant(1)))
    result=verify_equivalent(left,right)
    assert result.status=="PROVED_EQUIVALENT"
    assert result.backend=="Z3"
    assert len(result.left_digest)==64 and len(result.right_digest)==64
    assert result.solver_version

def test_z3_returns_counterexample_for_non_equivalent_mechanisms():
    left=mechanism("affine_left",E.binary("add",E.binary("mul",E.constant(2),E.input("x")),E.constant(1)))
    right=mechanism("affine_right",E.binary("add",E.binary("mul",E.constant(2),E.input("x")),E.constant(2)))
    result=verify_equivalent(left,right)
    assert result.status=="COUNTEREXAMPLE"
    assert "x" in result.counterexample

def test_z3_refuses_empty_domain_caused_by_division_by_zero():
    zero_bound=(RationalInputBound("x","0","0"),)
    left=mechanism("division_left",E.binary("div",E.input("x"),E.input("x")),zero_bound)
    right=mechanism("division_right",E.constant(1),zero_bound)
    result=verify_equivalent(left,right)
    assert result.status=="INVALID"
    assert "empty" in result.reason

def test_z3_refuses_mismatched_declared_domains():
    left=mechanism("bounded_left",E.input("x"),(RationalInputBound("x","0","1"),))
    right=mechanism("bounded_right",E.input("x"),(RationalInputBound("x","0","2"),))
    assert verify_equivalent(left,right).status=="INVALID"
