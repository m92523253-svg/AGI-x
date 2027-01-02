import pytest

from agix_xat.prometheus.mechanisms import (
    ExecutionLimits,
    Expression,
    InputBound,
    MechanismCompiler,
    MechanismProgram,
    MechanismValidationError,
    program_sha256,
)


def _triple_plus_two():
    return MechanismProgram(
        program_id="triple_plus_two",
        inputs=("x",),
        outputs={
            "y": Expression.binary(
                "add",
                Expression.binary(
                    "mul", Expression.constant(3), Expression.input("x")
                ),
                Expression.constant(2),
            )
        },
        preconditions=(InputBound("x", 0, 100),),
    )


def test_typed_mechanism_executes_deterministically():
    compiler = MechanismCompiler()
    program = _triple_plus_two()
    assert compiler.validate(program).valid is True
    assert compiler.execute(program, {"x": 7}) == {"y": 23}
    assert compiler.execute(program, {"x": 7}) == {"y": 23}
    assert len(program_sha256(program)) == 64


def test_mechanism_rejects_untrusted_or_unsupported_operations():
    compiler = MechanismCompiler()
    program = MechanismProgram(
        program_id="unsafe",
        inputs=("x",),
        outputs={"y": Expression("python_eval", value="__import__('os')")},
    )
    result = compiler.validate(program)
    assert result.valid is False
    assert any("unsupported" in error for error in result.errors)
    with pytest.raises(MechanismValidationError):
        compiler.execute(program, {"x": 1})


def test_mechanism_rejects_undeclared_input_references():
    compiler = MechanismCompiler()
    program = MechanismProgram(
        program_id="bad_input",
        inputs=("x",),
        outputs={"y": Expression.input("secret")},
    )
    assert compiler.validate(program).valid is False


def test_mechanism_enforces_exact_input_interface_and_preconditions():
    compiler = MechanismCompiler()
    program = _triple_plus_two()
    with pytest.raises(MechanismValidationError, match="interface"):
        compiler.execute(program, {"x": 7, "extra": 1})
    with pytest.raises(MechanismValidationError, match="precondition"):
        compiler.execute(program, {"x": 101})
    with pytest.raises(MechanismValidationError, match="integers"):
        compiler.execute(program, {"x": True})


def test_mechanism_rejects_division_like_modulo_by_zero():
    compiler = MechanismCompiler()
    program = MechanismProgram(
        program_id="mod_zero",
        inputs=("x",),
        outputs={
            "y": Expression.binary(
                "mod", Expression.input("x"), Expression.constant(0)
            )
        },
    )
    with pytest.raises(MechanismValidationError, match="modulo by zero"):
        compiler.execute(program, {"x": 3})


def test_mechanism_enforces_node_and_depth_limits():
    compiler = MechanismCompiler(ExecutionLimits(max_nodes=2, max_depth=2))
    program = MechanismProgram(
        program_id="too_deep",
        inputs=("x",),
        outputs={
            "y": Expression.binary(
                "add",
                Expression.binary(
                    "mul", Expression.input("x"), Expression.constant(2)
                ),
                Expression.constant(1),
            )
        },
    )
    result = compiler.validate(program)
    assert result.valid is False
    assert any("limit" in error for error in result.errors)


def test_mechanism_rejects_malformed_ast_objects():
    compiler = MechanismCompiler()
    program = MechanismProgram(
        program_id="malformed",
        inputs=("x",),
        outputs={"y": "not-an-expression"},
    )
    result = compiler.validate(program)
    assert result.valid is False
    assert "expression node has an invalid type" in result.errors


def test_execution_limits_must_be_positive():
    with pytest.raises(ValueError, match="positive"):
        ExecutionLimits(max_nodes=0)
