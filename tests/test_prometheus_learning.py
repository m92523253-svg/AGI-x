from fractions import Fraction
import sqlite3

import pytest

from prometheus_learning import (
    GenomeStatus, RationalExpression as E, RationalGenomeRegistry,
    RationalInputBound, RationalMechanism, RationalMechanismCompiler,
)
from prometheus_learning.mechanisms import MechanismExecutionError


def affine_mechanism():
    x = E.input("x")
    return RationalMechanism(
        mechanism_id="affine_half",
        inputs=("x",),
        outputs={"y": E.binary("add", E.binary("mul", E.constant("3/2"), x), E.constant("1/3"))},
        bounds=(RationalInputBound("x", "-10", "10"),),
        assumptions=("x is rational",),
        invariants=("output is exact rational",),
        failure_boundaries=("x outside [-10,10]",),
        provenance={"origin": "unit-test", "method": "exact symbolic construction"},
    )


def test_exact_rational_mechanism_executes_without_float_rounding():
    mechanism = affine_mechanism()
    result = RationalMechanismCompiler().execute(mechanism, {"x": "2/3"})
    assert result == {"y": "4/3"}


def test_rejects_python_eval_and_unbounded_or_malformed_nodes():
    mechanism = affine_mechanism()
    unsafe = RationalMechanism(
        mechanism_id="unsafe_eval", inputs=("x",),
        outputs={"y": E("python_eval", value="__import__('os')")},
        provenance={"origin": "test"},
    )
    assert any("unsupported" in e for e in RationalMechanismCompiler().validate(unsafe))
    with pytest.raises(MechanismExecutionError):
        RationalMechanismCompiler().execute(mechanism, {"x": 0.5})
    with pytest.raises(MechanismExecutionError):
        RationalMechanismCompiler().execute(mechanism, {"x": True})


def test_division_by_zero_and_input_bounds_are_rejected():
    mechanism = RationalMechanism(
        mechanism_id="safe_div", inputs=("x",),
        outputs={"y": E.binary("div", E.constant(1), E.input("x"))},
        bounds=(RationalInputBound("x", "0", "10"),),
        provenance={"origin": "test"},
    )
    compiler = RationalMechanismCompiler()
    with pytest.raises(MechanismExecutionError, match="division by zero"):
        compiler.execute(mechanism, {"x": 0})
    with pytest.raises(MechanismExecutionError, match="precondition"):
        compiler.execute(mechanism, {"x": 11})


def test_registry_persists_candidates_and_requires_heldout_and_falsification(tmp_path):
    path = tmp_path / "genomes.sqlite3"
    registry = RationalGenomeRegistry(path)
    registry.register(affine_mechanism())
    with pytest.raises(ValueError, match="both required"):
        registry.validate("affine_half", [], [])
    report = registry.validate(
        "affine_half",
        [
            {"inputs": {"x": "0"}, "expected": {"y": "1/3"}},
            {"inputs": {"x": "2/3"}, "expected": {"y": "4/3"}},
        ],
        [{"inputs": {"x": "11"}}],
    )
    assert report.status is GenomeStatus.VALIDATED
    registry.close()

    reopened = RationalGenomeRegistry(path)
    assert reopened.get("affine_half")["status"] == "VALIDATED"
    assert reopened.execute("affine_half", {"x": "4/3"}) == {"y": "7/3"}
    reopened.close()


def test_failed_validation_quarantines_and_never_reuses(tmp_path):
    registry = RationalGenomeRegistry(tmp_path / "failed.sqlite3")
    registry.register(affine_mechanism())
    report = registry.validate(
        "affine_half",
        [{"inputs": {"x": "1"}, "expected": {"y": "999"}}],
        [{"inputs": {"x": "11"}}],
    )
    assert report.status is GenomeStatus.QUARANTINED
    with pytest.raises(ValueError, match="validated"):
        registry.execute("affine_half", {"x": "1"})
    registry.close()


def test_registry_is_append_only_and_checksums_survive_restart(tmp_path):
    path = tmp_path / "append.sqlite3"
    registry = RationalGenomeRegistry(path)
    registry.register(affine_mechanism())
    registry.validate("affine_half", [{"inputs": {"x": "0"}, "expected": {"y": "1/3"}}], [{"inputs": {"x": "11"}}])
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        registry._connection.execute("DELETE FROM rational_genome_versions")
    registry.close()
    reopened = RationalGenomeRegistry(path)
    assert reopened.get("affine_half")["version"] == 2
    reopened.close()


def test_tampered_record_chain_is_detected(tmp_path):
    from prometheus_learning.registry import RegistryIntegrityError

    path = tmp_path / "tamper.sqlite3"
    registry = RationalGenomeRegistry(path)
    registry.register(affine_mechanism())
    registry.close()

    # Simulate an administrator or offline process bypassing the append-only trigger.
    connection = sqlite3.connect(path)
    connection.execute("DROP TRIGGER rational_genome_no_update")
    connection.execute("UPDATE rational_genome_versions SET status='VALIDATED'")
    connection.commit()
    connection.close()

    reopened = RationalGenomeRegistry(path)
    with pytest.raises(RegistryIntegrityError, match="checksum"):
        reopened.get("affine_half")
    reopened.close()


def test_only_validated_mechanisms_can_be_reused_by_default():
    registry = RationalGenomeRegistry(":memory:")
    registry.register(affine_mechanism())
    with pytest.raises(ValueError, match="validated"):
        registry.execute("affine_half", {"x": "1"})
    registry.close()


def test_legacy_integer_csg_adapter_preserves_supported_program_semantics():
    from types import SimpleNamespace
    from prometheus_learning.compat import import_legacy_integer_program

    expr = E.binary("add", E.binary("mul", E.constant(3), E.input("x")), E.constant(2))
    # Use the original CSG AST field contract (op/value/left/right).
    legacy_expr = SimpleNamespace(op="add", value=None,
        left=SimpleNamespace(op="mul", value=None,
            left=SimpleNamespace(op="const", value=3, left=None, right=None),
            right=SimpleNamespace(op="input", value="x", left=None, right=None)),
        right=SimpleNamespace(op="const", value=2, left=None, right=None))
    legacy = SimpleNamespace(
        program_id="legacy_affine", inputs=("x",), outputs={"y": legacy_expr},
        preconditions=(SimpleNamespace(name="x", minimum=0, maximum=100),),
        context_id="integer-affine-test",
    )
    imported = import_legacy_integer_program(legacy, provenance={"migration": "test"})
    assert RationalMechanismCompiler().execute(imported, {"x": 7}) == {"y": "23"}
    assert imported.provenance["source_format"] == "legacy_integer_csg_v1"


def test_legacy_modulo_program_fails_closed_in_rational_adapter():
    from types import SimpleNamespace
    from prometheus_learning.compat import import_legacy_integer_program

    legacy = SimpleNamespace(
        program_id="legacy_mod", inputs=("x",),
        outputs={"y": SimpleNamespace(op="mod", value=None,
            left=SimpleNamespace(op="input", value="x", left=None, right=None),
            right=SimpleNamespace(op="const", value=3, left=None, right=None))},
        preconditions=(), context_id="mod-context",
    )
    with pytest.raises(ValueError, match="no exact-rational adapter"):
        import_legacy_integer_program(legacy, provenance={"migration": "test"})


def test_retirement_is_append_only_and_disables_future_reuse(tmp_path):
    registry = RationalGenomeRegistry(tmp_path / "retire.sqlite3")
    registry.register(affine_mechanism())
    registry.validate("affine_half", [{"inputs": {"x": "0"}, "expected": {"y": "1/3"}}], [{"inputs": {"x": "11"}}])
    retired = registry.retire("affine_half", "superseded by a stronger mechanism")
    assert retired["status"] == "RETIRED"
    assert retired["version"] == 3
    with pytest.raises(ValueError, match="validated"):
        registry.execute("affine_half", {"x": "1"})
    with pytest.raises(ValueError, match="only candidate mechanisms"):
        registry.validate("affine_half", [{"inputs": {"x": "0"}, "expected": {"y": "1/3"}}], [{"inputs": {"x": "11"}}])
    registry.close()


def test_compiler_limits_must_be_positive_integers():
    from prometheus_learning.mechanisms import CompilerLimits
    with pytest.raises(ValueError, match="positive integers"):
        CompilerLimits(max_nodes=0)
    with pytest.raises(ValueError, match="positive integers"):
        CompilerLimits(max_depth=True)


def test_exact_affine_induction_discovers_candidate_without_model():
    from prometheus_learning.synthesis import SynthesisError, synthesize_affine_mechanism

    result = synthesize_affine_mechanism(
        "learned_affine",
        [
            {"x": "0", "y": "1/3"},
            {"x": "2/3", "y": "4/3"},
            {"x": "2", "y": "10/3"},
        ],
        provenance={"source": "synthetic-observations"},
    )
    assert result.slope == "3/2"
    assert result.intercept == "1/3"
    assert result.sample_count == 3
    assert len(result.sample_digest) == 64
    assert RationalMechanismCompiler().execute(result.mechanism, {"x": "4/3"}) == {"y": "7/3"}
    with pytest.raises(SynthesisError, match="not exactly affine"):
        synthesize_affine_mechanism(
            "inconsistent_affine",
            [{"x": 0, "y": 0}, {"x": 1, "y": 1}, {"x": 2, "y": 9}],
        )


def test_rational_execution_preflights_intermediate_bit_growth():
    from prometheus_learning.mechanisms import CompilerLimits

    expression = E.input("x")
    for _ in range(4):
        expression = E.binary("mul", expression, expression)
    mechanism = RationalMechanism(
        mechanism_id="bounded_growth", inputs=("x",), outputs={"y": expression},
        provenance={"source": "resource-limit-test"},
    )
    compiler = RationalMechanismCompiler(CompilerLimits(max_nodes=64, max_depth=16, max_abs_value_bits=64))
    with pytest.raises(MechanismExecutionError, match="bit limit"):
        compiler.execute(mechanism, {"x": 65536})


def test_discovered_mechanism_survives_restart_and_reuses_in_fresh_registry(tmp_path):
    from prometheus_learning.synthesis import synthesize_affine_mechanism

    database = tmp_path / "persistent-discovery.sqlite3"
    discovered = synthesize_affine_mechanism(
        "persistent_affine",
        [
            {"x": "0", "y": "1/3"},
            {"x": "2/3", "y": "4/3"},
            {"x": "2", "y": "10/3"},
        ],
        provenance={"experiment": "fresh-session-transfer-control"},
    )
    first = RationalGenomeRegistry(database)
    first.register(discovered.mechanism)
    first.validate(
        "persistent_affine",
        [
            {"inputs": {"x": "4/3"}, "expected": {"y": "7/3"}},
            {"inputs": {"x": "4"}, "expected": {"y": "19/3"}},
        ],
        [{"inputs": {"x": "8/3", "unexpected": "1"}}],
    )
    first.close()

    # New registry instance models a fresh process/session with no discovery context.
    second = RationalGenomeRegistry(database)
    assert second.execute("persistent_affine", {"x": "8/3"}) == {"y": "13/3"}
    record = second.get("persistent_affine")
    assert record["status"] == "VALIDATED"
    assert record["mechanism"]["provenance"]["discovery_method"] == "exact_affine_interpolation_v1"
    second.close()

def test_affine_synthesis_honors_custom_input_and_output_names():
    from prometheus_learning.synthesis import synthesize_affine_mechanism

    result = synthesize_affine_mechanism(
        "custom_ports",
        [
            {"temperature": "0", "kelvin": "273"},
            {"temperature": "10", "kelvin": "283"},
            {"temperature": "25", "kelvin": "298"},
        ],
        input_name="temperature",
        output_name="kelvin",
        provenance={"source": "custom-port-regression"},
    )
    assert result.slope == "1"
    assert result.intercept == "273"
    assert result.mechanism.inputs == ("temperature",)
    assert set(result.mechanism.outputs) == {"kelvin"}
    assert RationalMechanismCompiler().execute(
        result.mechanism, {"temperature": "40"}
    ) == {"kelvin": "313"}


def test_affine_synthesis_rejects_duplicate_port_names_and_wrong_sample_keys():
    from prometheus_learning.synthesis import SynthesisError, synthesize_affine_mechanism

    with pytest.raises(SynthesisError, match="must be distinct"):
        synthesize_affine_mechanism(
            "same_ports",
            [{"x": 0, "y": 1}, {"x": 1, "y": 2}, {"x": 2, "y": 3}],
            input_name="x",
            output_name="x",
        )
    with pytest.raises(SynthesisError, match="temperature and kelvin"):
        synthesize_affine_mechanism(
            "wrong_keys",
            [{"x": 0, "y": 273}, {"x": 10, "y": 283}, {"x": 25, "y": 298}],
            input_name="temperature",
            output_name="kelvin",
        )

