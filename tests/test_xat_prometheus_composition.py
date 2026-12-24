import pytest

from agix_xat.prometheus.composition import (
    CompositionCompiler,
    CompositionLimits,
    CompositionPlan,
    CompositionStep,
    SourceRef,
)
from agix_xat.prometheus.mechanisms import Expression, MechanismProgram


def _first_program():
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
        input_types={"x": "integer:count"},
        output_types={"y": "integer:count"},
        context_id="integer-math",
    )


def _second_program(input_type="integer:count", context="integer-math"):
    return MechanismProgram(
        program_id="double_value",
        inputs=("value",),
        outputs={
            "result": Expression.binary(
                "mul", Expression.constant(2), Expression.input("value")
            )
        },
        input_types={"value": input_type},
        output_types={"result": "integer:count"},
        context_id=context,
    )


def _plan(second_input_type="integer:count", second_context="integer-math"):
    first = _first_program()
    second = _second_program(second_input_type, second_context)
    return CompositionPlan(
        plan_id="compose_two_rules",
        context_id="integer-math",
        external_inputs={"x": "integer:count"},
        steps=(
            CompositionStep(
                "step_one", first,
                {"x": SourceRef.external("x")},
            ),
            CompositionStep(
                "step_two", second,
                {"value": SourceRef.step_output("step_one", "y")},
            ),
        ),
        outputs={"answer": SourceRef.step_output("step_two", "result")},
        output_types={"answer": "integer:count"},
    )


def test_composition_executes_only_after_semantic_contract_validation():
    compiler = CompositionCompiler()
    plan = _plan()
    validation = compiler.validate(plan)
    assert validation.valid is True, validation.errors
    result = compiler.execute(plan, {"x": 4})
    assert result.step_outputs["step_one"] == {"y": 14}
    assert result.step_outputs["step_two"] == {"result": 28}
    assert result.outputs == {"answer": 28}
    assert result.fuel_used == 8
    assert len(result.composition_sha256) == 64


def test_composition_rejects_semantic_type_mismatch():
    plan = _plan(second_input_type="integer:seconds")
    validation = CompositionCompiler().validate(plan)
    assert validation.valid is False
    assert any("semantic type mismatch" in error for error in validation.errors)


def test_composition_rejects_context_mismatch():
    plan = _plan(second_context="different-world")
    validation = CompositionCompiler().validate(plan)
    assert validation.valid is False
    assert any("incompatible semantic context" in error for error in validation.errors)


def test_composition_rejects_forward_dependencies():
    first = _first_program()
    second = _second_program()
    plan = CompositionPlan(
        plan_id="forward_reference",
        context_id="integer-math",
        external_inputs={"x": "integer:count"},
        steps=(
            CompositionStep(
                "step_one", first,
                {"x": SourceRef.step_output("step_two", "result")},
            ),
            CompositionStep(
                "step_two", second,
                {"value": SourceRef.external("x")},
            ),
        ),
        outputs={"answer": SourceRef.step_output("step_one", "y")},
        output_types={"answer": "integer:count"},
    )
    validation = CompositionCompiler().validate(plan)
    assert validation.valid is False
    assert any("forward or unknown dependency" in error for error in validation.errors)


def test_composition_requires_explicit_semantic_port_types():
    program = MechanismProgram(
        "untyped",
        ("x",),
        {"y": Expression.input("x")},
        context_id="integer-math",
    )
    plan = CompositionPlan(
        plan_id="untyped_plan",
        context_id="integer-math",
        external_inputs={"x": "integer:count"},
        steps=(CompositionStep("only_step", program, {"x": SourceRef.external("x")}),),
        outputs={"answer": SourceRef.step_output("only_step", "y")},
        output_types={"answer": "integer:count"},
    )
    validation = CompositionCompiler().validate(plan)
    assert validation.valid is False
    assert any("no declared semantic type" in error for error in validation.errors)


def test_composition_rejects_wrong_external_inputs_at_execution():
    with pytest.raises(ValueError, match="input interface"):
        CompositionCompiler().execute(_plan(), {"wrong": 4})


def test_composition_rejects_duplicate_step_identifiers():
    plan = _plan()
    duplicate = CompositionPlan(
        plan_id=plan.plan_id,
        context_id=plan.context_id,
        external_inputs=plan.external_inputs,
        steps=(plan.steps[0], plan.steps[0]),
        outputs={"answer": SourceRef.step_output("step_one", "y")},
        output_types={"answer": "integer:count"},
    )
    validation = CompositionCompiler().validate(duplicate)
    assert validation.valid is False
    assert any("unique" in error for error in validation.errors)


def test_composition_enforces_total_ast_fuel_across_all_steps():
    plan = _plan()
    compiler = CompositionCompiler(limits=CompositionLimits(
        max_steps=4, max_total_nodes=7
    ))
    validation = compiler.validate(plan)
    assert validation.valid is False
    assert any("total AST node budget" in error for error in validation.errors)


def test_composition_enforces_maximum_step_count():
    first = _first_program()
    second = _second_program()
    third = _second_program()
    plan = CompositionPlan(
        plan_id="three_steps",
        context_id="integer-math",
        external_inputs={"x": "integer:count"},
        steps=(
            CompositionStep("step_one", first, {"x": SourceRef.external("x")}),
            CompositionStep("step_two", second, {"value": SourceRef.step_output("step_one", "y")}),
            CompositionStep("step_three", third, {"value": SourceRef.step_output("step_two", "result")}),
        ),
        outputs={"answer": SourceRef.step_output("step_three", "result")},
        output_types={"answer": "integer:count"},
    )
    compiler = CompositionCompiler(limits=CompositionLimits(max_steps=2, max_total_nodes=32))
    validation = compiler.validate(plan)
    assert validation.valid is False
    assert any("maximum step count" in error for error in validation.errors)


def test_composition_bounds_unused_external_inputs_too():
    plan = _plan()
    with pytest.raises(ValueError, match="numeric limit"):
        CompositionCompiler().execute(plan, {"x": 10**9})


def test_composition_limits_reject_non_positive_values():
    with pytest.raises(ValueError, match="positive integers"):
        CompositionLimits(max_steps=0)
