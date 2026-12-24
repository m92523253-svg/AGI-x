import asyncio
import sqlite3

import pytest

from agix_xat.prometheus.swarm import (
    AgentRole,
    SQLiteSwarmLedger,
    SwarmOrchestrator,
    SwarmTask,
    TaskOutcome,
    TaskState,
    default_prometheus_tasks,
    seed_default_prometheus_tasks,
)


def _task(task_id="task-a", role=AgentRole.RESEARCH, dependencies=()):
    return SwarmTask(
        task_id=task_id,
        role=role,
        objective=f"Complete {task_id}",
        dependencies=dependencies,
    )


def test_default_swarm_has_fifteen_individual_assignments_and_valid_dependencies():
    tasks = default_prometheus_tasks()
    ids = {task.task_id for task in tasks}
    assert len(tasks) == 15
    assert len(ids) == 15
    assert all(dependency in ids for task in tasks for dependency in task.dependencies)


def test_ledger_persists_tasks_and_append_only_transition_events(tmp_path):
    database = tmp_path / "swarm.sqlite3"
    ledger = SQLiteSwarmLedger(database)
    assert seed_default_prometheus_tasks(ledger) == 15
    assert seed_default_prometheus_tasks(ledger) == 0
    assert len(ledger.list()) == 15
    task = ledger.claim("P00-AUDIT", "orchestrator-1")
    assert task.state is TaskState.RUNNING
    ledger.settle(
        task.task_id,
        TaskOutcome(
            state=TaskState.TESTED,
            worker_id="orchestrator-1",
            evidence_refs=("audit://repository-state",),
        ),
    )
    ledger.close()

    reopened = SQLiteSwarmLedger(database)
    restored = reopened.get("P00-AUDIT")
    assert restored.state is TaskState.TESTED
    events = reopened.events("P00-AUDIT")
    assert [item["to_state"] for item in events] == [
        "pending", "running", "tested"
    ]
    reopened.close()


def test_dependencies_require_independent_verification_and_acceptance(tmp_path):
    ledger = SQLiteSwarmLedger(tmp_path / "dependencies.sqlite3")
    ledger.add(_task("parent"))
    ledger.add(_task("child", dependencies=("parent",)))
    assert [item.task_id for item in ledger.ready()] == ["parent"]

    with pytest.raises(Exception, match="dependencies"):
        ledger.claim("child", "worker-child")

    ledger.claim("parent", "builder")
    ledger.settle(
        "parent",
        TaskOutcome(
            state=TaskState.TESTED,
            worker_id="builder",
            evidence_refs=("tests://parent",),
        ),
    )
    with pytest.raises(Exception, match="distinct"):
        ledger.verify(
            "parent", reviewer_id="builder",
            evidence_refs=("review://self",), passed=True,
        )
    verified = ledger.verify(
        "parent", reviewer_id="independent-reviewer",
        evidence_refs=("review://parent",), passed=True,
    )
    assert verified.state is TaskState.VERIFIED
    with pytest.raises(Exception, match="independent"):
        ledger.accept(
            "parent", approver_id="independent-reviewer",
            approval_ref="approval://same-person",
        )
    accepted = ledger.accept(
        "parent", approver_id="release-approver",
        approval_ref="approval://parent",
    )
    assert accepted.state is TaskState.ACCEPTED
    assert [item.task_id for item in ledger.ready()] == ["child"]
    ledger.close()


def test_worker_cannot_self_assign_verified_integrated_or_accepted_state(tmp_path):
    ledger = SQLiteSwarmLedger(tmp_path / "self-approval.sqlite3")
    ledger.add(_task())
    ledger.claim("task-a", "worker-a")
    with pytest.raises(ValueError, match="cannot self-verify"):
        ledger.settle(
            "task-a",
            TaskOutcome(state=TaskState.ACCEPTED, worker_id="worker-a"),
        )
    ledger.settle(
        "task-a",
        TaskOutcome(
            state=TaskState.FAILED,
            worker_id="worker-a",
            error="self-approval rejected",
        ),
    )
    ledger.close()


def test_interrupted_running_task_is_recovered_after_restart(tmp_path):
    database = tmp_path / "recovery.sqlite3"
    ledger = SQLiteSwarmLedger(database)
    ledger.add(_task())
    ledger.claim("task-a", "worker-a")
    ledger.close()

    reopened = SQLiteSwarmLedger(database)
    assert reopened.recover_interrupted() == 1
    task = reopened.get("task-a")
    assert task.state is TaskState.PENDING
    assert task.error == "recovered after interrupted worker process"
    assert reopened.events("task-a")[-1]["detail"] == "recovered"
    reopened.close()


class FakeWorker:
    def __init__(self, worker_id, role, outcome=None, fail_once=False):
        self.worker_id = worker_id
        self.role = role
        self.outcome = outcome or TaskState.TESTED
        self.fail_once = fail_once
        self.calls = 0

    async def run(self, task):
        self.calls += 1
        await asyncio.sleep(0)
        if self.fail_once and self.calls == 1:
            return TaskOutcome(
                state=TaskState.FAILED,
                worker_id=self.worker_id,
                error="transient",
                retryable=True,
            )
        return TaskOutcome(
            state=self.outcome,
            worker_id=self.worker_id,
            evidence_refs=("worker://result",) if self.outcome is TaskState.TESTED else (),
            result={"task_id": task.task_id},
        )


@pytest.mark.asyncio
async def test_orchestrator_runs_independent_role_tasks_and_persists_results(tmp_path):
    ledger = SQLiteSwarmLedger(tmp_path / "orchestrator.sqlite3")
    ledger.add(_task("research", AgentRole.RESEARCH))
    ledger.add(_task("architecture", AgentRole.ARCHITECTURE))
    research = FakeWorker("research-agent", AgentRole.RESEARCH)
    architecture = FakeWorker("architecture-agent", AgentRole.ARCHITECTURE)
    orchestrator = SwarmOrchestrator(
        ledger,
        {
            AgentRole.RESEARCH: research,
            AgentRole.ARCHITECTURE: architecture,
        },
        max_concurrency=2,
    )
    summary = await orchestrator.run_until_blocked()
    assert summary["tested"] == 2
    assert research.calls == 1
    assert architecture.calls == 1
    assert ledger.get("research").state is TaskState.TESTED
    assert ledger.get("architecture").state is TaskState.TESTED
    ledger.close()


@pytest.mark.asyncio
async def test_orchestrator_retries_transient_worker_failure_with_bounded_attempts(tmp_path):
    ledger = SQLiteSwarmLedger(tmp_path / "retry.sqlite3")
    ledger.add(SwarmTask(
        task_id="retry-task",
        role=AgentRole.RESEARCH,
        objective="Retry one transient failure",
        max_attempts=2,
    ))
    worker = FakeWorker(
        "retry-worker", AgentRole.RESEARCH,
        outcome=TaskState.IMPLEMENTED, fail_once=True,
    )
    orchestrator = SwarmOrchestrator(
        ledger, {AgentRole.RESEARCH: worker}, max_concurrency=1
    )
    summary = await orchestrator.run_until_blocked()
    assert worker.calls == 2
    assert summary["implemented"] == 1
    task = ledger.get("retry-task")
    assert task.state is TaskState.IMPLEMENTED
    assert task.attempts == 2
    ledger.close()


def test_swarm_ledger_rejects_invalid_task_attempt_budgets(tmp_path):
    ledger = SQLiteSwarmLedger(tmp_path / "invalid.sqlite3")
    with pytest.raises(ValueError, match="max_attempts"):
        ledger.add(SwarmTask(
            task_id="invalid",
            role=AgentRole.RESEARCH,
            objective="Invalid retry budget",
            max_attempts=0,
        ))
    ledger.close()


def test_swarm_event_history_is_append_only(tmp_path):
    database = tmp_path / "append-only-events.sqlite3"
    ledger = SQLiteSwarmLedger(database)
    ledger.add(_task())
    ledger.close()
    connection = sqlite3.connect(database)
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        connection.execute("UPDATE swarm_events SET detail = 'rewritten'")
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        connection.execute("DELETE FROM swarm_events")
    connection.close()
