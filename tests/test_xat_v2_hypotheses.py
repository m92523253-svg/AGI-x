import pytest

from agix_xat.models import HypothesisStatus, ResearchHypothesis
from agix_xat.storage import XATStore


def test_hypothesis_state_and_transition_history_survive_restart(tmp_path):
    path = tmp_path / "research-state.sqlite3"
    first_store = XATStore(str(path))
    created = ResearchHypothesis(
        hypothesis_id="hypothesis-1",
        workspace="workspace-a",
        title="Retrieval improves transfer",
        statement="A replacement model can apply a verified stored strategy to a related task.",
        next_action="Design a paired transfer experiment.",
    )
    first_store.create_hypothesis(created, actor="research-planner", note="initial_proposal")

    active = first_store.update_hypothesis(
        "hypothesis-1", "workspace-a", expected_revision=1,
        status=HypothesisStatus.ACTIVE,
        next_action="Freeze the related task and evaluator.",
        actor="planner", note="accepted_for_testing",
    )
    assert active.revision == 2
    testing = first_store.update_hypothesis(
        "hypothesis-1", "workspace-a", expected_revision=2,
        status=HypothesisStatus.TESTING,
        related_run_ids=["run-123"],
        related_task_ids=["XAT-03-MEMORY-001"],
        actor="experiment-runner", note="experiment_started",
    )
    assert testing.revision == 3

    with pytest.raises(ValueError, match="requires evidence_refs"):
        first_store.update_hypothesis(
            "hypothesis-1", "workspace-a", expected_revision=3,
            status=HypothesisStatus.SUPPORTED,
            actor="verifier", note="cannot_close_without_evidence",
        )
    with pytest.raises(ValueError, match="stale hypothesis revision"):
        first_store.update_hypothesis(
            "hypothesis-1", "workspace-a", expected_revision=2,
            status=HypothesisStatus.BLOCKED,
        )

    supported = first_store.update_hypothesis(
        "hypothesis-1", "workspace-a", expected_revision=3,
        status=HypothesisStatus.SUPPORTED,
        confidence=0.93,
        evidence_refs=["run://123/scorecard", "replay://123"],
        actor="independent-evaluator", note="paired_replay_passed",
    )
    assert supported.revision == 4

    restarted_store = XATStore(str(path))
    restored = restarted_store.get_hypothesis("hypothesis-1", workspace="workspace-a")
    assert restored is not None
    assert restored.status == HypothesisStatus.SUPPORTED
    assert restored.revision == 4
    assert restored.related_run_ids == ["run-123"]
    assert restored.related_task_ids == ["XAT-03-MEMORY-001"]
    assert restored.evidence_refs == ["run://123/scorecard", "replay://123"]
    assert restarted_store.get_hypothesis("hypothesis-1", workspace="workspace-b") is None
    events = restarted_store.list_hypothesis_events(
        "hypothesis-1", workspace="workspace-a"
    )
    assert len(events) == 4
    assert events[-1]["from_status"] == "testing"
    assert events[-1]["to_status"] == "supported"
    assert events[-1]["actor"] == "independent-evaluator"
    assert events[-1]["evidence_refs"] == ["run://123/scorecard", "replay://123"]


def test_hypothesis_listing_filters_workspace_and_status(tmp_path):
    store = XATStore(str(tmp_path / "hypotheses.sqlite3"))
    store.create_hypothesis(ResearchHypothesis(
        hypothesis_id="active-1", workspace="alpha", title="Active",
        statement="An active hypothesis.",
    ))
    store.create_hypothesis(ResearchHypothesis(
        hypothesis_id="other-1", workspace="beta", title="Other",
        statement="A different workspace hypothesis.",
    ))
    store.update_hypothesis(
        "active-1", "alpha", expected_revision=1,
        status=HypothesisStatus.ACTIVE, next_action="run the experiment",
    )
    active = store.list_hypotheses("alpha", statuses=[HypothesisStatus.ACTIVE])
    assert [item.hypothesis_id for item in active] == ["active-1"]
    assert store.list_hypotheses("alpha", statuses=[HypothesisStatus.PROPOSED]) == []
