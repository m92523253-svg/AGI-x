import pytest
from prometheus_loop.swarm import SwarmTask, run_swarm

def test_independent_specialist_lanes_run_and_dependency_receives_output():
    def math_lane(ctx): return {"proof":"exact"}
    def csg_lane(ctx): return {"genome":"candidate"}
    def audit_lane(ctx): return {"reviewed":ctx["dependencies"]["math"]["proof"]=="exact"}
    result=run_swarm([
        SwarmTask("math",math_lane), SwarmTask("csg",csg_lane),
        SwarmTask("audit",audit_lane,("math",))
    ],max_workers=3)
    assert result.status=="COMPLETED"
    assert result.outputs["audit"]["reviewed"] is True

def test_failed_lane_does_not_cancel_unrelated_specialists():
    def fail(_): raise RuntimeError("counterexample found")
    result=run_swarm([
        SwarmTask("falsification",fail),
        SwarmTask("transfer",lambda _:{"status":"tested"}),
        SwarmTask("promotion",lambda c:{"promote":True},("falsification",))
    ])
    assert result.status=="FAILED"
    assert "falsification" in result.failures
    assert result.outputs["transfer"]["status"]=="tested"
    assert result.blocked==("promotion",)

def test_cycles_rejected_before_any_task_runs():
    touched=[]
    with pytest.raises(ValueError,match="cycle"):
        run_swarm([
            SwarmTask("a",lambda _:touched.append("a"),("b",)),
            SwarmTask("b",lambda _:touched.append("b"),("a",))
        ])
    assert touched==[]

def test_worker_limit_is_hard_bounded():
    with pytest.raises(ValueError,match="max_workers"):
        run_swarm([SwarmTask("a",lambda _:{"ok":True})],max_workers=33)
