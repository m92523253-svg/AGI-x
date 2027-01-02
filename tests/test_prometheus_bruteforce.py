from prometheus_math.bruteforce import SearchLimits, synthesize
from agix_xat.prometheus.mechanisms import MechanismCompiler


def test_bruteforce_recovers_addition_on_exhaustive_finite_domain():
    result = synthesize(
        program_id="sum_two",
        input_names=("x", "y"),
        domains={"x": (-2, -1, 0, 1, 2), "y": (-2, -1, 0, 1, 2)},
        target=lambda row: row["x"] + row["y"],
        max_nodes=3,
    )
    assert result is not None
    assert result.checked_inputs == 25
    assert result.finite_domain_only is True
    compiler = MechanismCompiler()
    for x in range(-2, 3):
        for y in range(-2, 3):
            assert compiler.execute(result.program, {"x": x, "y": y})["result"] == x + y


def test_bruteforce_reports_no_solution_under_tiny_budget():
    result = synthesize(
        program_id="square",
        input_names=("x",),
        domains={"x": (-2, -1, 0, 1, 2)},
        target=lambda row: row["x"] ** 2,
        max_nodes=1,
        limits=SearchLimits(max_nodes=1),
    )
    assert result is None
