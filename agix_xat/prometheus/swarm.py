"""Persistent, bounded multi-agent task orchestration for PROMETHEUS.

Workers are injected through a narrow protocol. The scheduler does not invent
agents or execute model-generated code. A worker can only complete a task to
the level supported by its returned evidence; independent acceptance requires
a distinct reviewer identity and evidence references.
"""
from __future__ import annotations

import asyncio
import json
import sqlite3
import threading
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Mapping, Protocol, Sequence


class AgentRole(str, Enum):
    ORCHESTRATOR = "orchestrator"
    RESEARCH = "research"
    ARCHITECTURE = "architecture"
    WORLDS = "worlds"
    EXPERIMENTALIST = "experimentalist"
    COMPILER = "compiler"
    GENOME = "genome"
    FALSIFIER = "falsifier"
    COMPOSITION = "composition"
    TRANSFER = "transfer"
    EVOLUTION = "evolution"
    METACOGNITION = "metacognition"
    EVALUATOR = "evaluator"
    SECURITY = "security"
    INTEGRATION = "integration"


class TaskState(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    BLOCKED = "blocked"
    IMPLEMENTED = "implemented"
    TESTED = "tested"
    VERIFIED = "verified"
    INTEGRATED = "integrated"
    ACCEPTED = "accepted"
    FAILED = "failed"


@dataclass(frozen=True)
class SwarmTask:
    task_id: str
    role: AgentRole
    objective: str
    dependencies: tuple[str, ...] = ()
    payload: Mapping[str, object] = field(default_factory=dict)
    state: TaskState = TaskState.PENDING
    attempts: int = 0
    max_attempts: int = 3
    assigned_worker: str | None = None
    result: Mapping[str, object] = field(default_factory=dict)
    evidence_refs: tuple[str, ...] = ()
    error: str | None = None


@dataclass(frozen=True)
class TaskOutcome:
    state: TaskState
    worker_id: str
    result: Mapping[str, object] = field(default_factory=dict)
    evidence_refs: tuple[str, ...] = ()
    reviewer_id: str | None = None
    error: str | None = None
    retryable: bool = False


class AgentWorker(Protocol):
    worker_id: str
    role: AgentRole

    async def run(self, task: SwarmTask) -> TaskOutcome:
        """Execute one bounded assignment and return inspectable evidence."""
        ...


class SwarmLedgerError(RuntimeError):
    pass


def _task_payload(task: SwarmTask) -> str:
    return json.dumps({
        "task_id": task.task_id,
        "role": task.role.value,
        "objective": task.objective,
        "dependencies": list(task.dependencies),
        "payload": dict(task.payload),
        "state": task.state.value,
        "attempts": task.attempts,
        "max_attempts": task.max_attempts,
        "assigned_worker": task.assigned_worker,
        "result": dict(task.result),
        "evidence_refs": list(task.evidence_refs),
        "error": task.error,
    }, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _task_from_payload(value: str) -> SwarmTask:
    payload = json.loads(value)
    return SwarmTask(
        task_id=payload["task_id"],
        role=AgentRole(payload["role"]),
        objective=payload["objective"],
        dependencies=tuple(payload.get("dependencies", [])),
        payload=dict(payload.get("payload", {})),
        state=TaskState(payload["state"]),
        attempts=payload["attempts"],
        max_attempts=payload["max_attempts"],
        assigned_worker=payload.get("assigned_worker"),
        result=dict(payload.get("result", {})),
        evidence_refs=tuple(payload.get("evidence_refs", [])),
        error=payload.get("error"),
    )


class SQLiteSwarmLedger:
    """Persistent task state plus append-only transition events."""

    def __init__(self, database: str | Path) -> None:
        self.database = str(database)
        if self.database != ":memory:":
            Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._db = sqlite3.connect(
            self.database, check_same_thread=False, isolation_level=None
        )
        self._db.row_factory = sqlite3.Row
        self._db.enable_load_extension(False)
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.execute("PRAGMA trusted_schema = OFF")
        self._db.execute("PRAGMA synchronous = FULL")
        if self.database != ":memory:":
            self._db.execute("PRAGMA journal_mode = WAL")
        self._db.execute(
            """CREATE TABLE IF NOT EXISTS swarm_tasks (
                task_id TEXT PRIMARY KEY,
                payload TEXT NOT NULL,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        self._db.execute(
            """CREATE TABLE IF NOT EXISTS swarm_events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                from_state TEXT,
                to_state TEXT NOT NULL,
                worker_id TEXT,
                detail TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        self._db.executescript(
            """
            CREATE TRIGGER IF NOT EXISTS swarm_events_no_update
            BEFORE UPDATE ON swarm_events
            BEGIN
                SELECT RAISE(ABORT, 'swarm_events is append-only');
            END;
            CREATE TRIGGER IF NOT EXISTS swarm_events_no_delete
            BEFORE DELETE ON swarm_events
            BEGIN
                SELECT RAISE(ABORT, 'swarm_events is append-only');
            END;
            """
        )

    def close(self) -> None:
        with self._lock:
            self._db.close()

    def add(self, task: SwarmTask) -> None:
        if not task.task_id.strip() or not task.objective.strip():
            raise ValueError("task_id and objective are required")
        if task.attempts != 0 or task.state is not TaskState.PENDING:
            raise ValueError("new tasks must start pending with zero attempts")
        if task.max_attempts < 1 or task.max_attempts > 20:
            raise ValueError("max_attempts must be between 1 and 20")
        if task.task_id in task.dependencies:
            raise ValueError("task cannot depend on itself")
        payload = _task_payload(task)
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                self._db.execute(
                    "INSERT INTO swarm_tasks (task_id, payload) VALUES (?, ?)",
                    (task.task_id, payload),
                )
                self._event(task.task_id, None, TaskState.PENDING, None, "created")
                self._db.execute("COMMIT")
            except sqlite3.IntegrityError as exc:
                self._db.execute("ROLLBACK")
                raise ValueError("task already exists") from exc
            except Exception:
                self._db.execute("ROLLBACK")
                raise

    def get(self, task_id: str) -> SwarmTask | None:
        with self._lock:
            row = self._db.execute(
                "SELECT payload FROM swarm_tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
            return _task_from_payload(row["payload"]) if row else None

    def list(self) -> tuple[SwarmTask, ...]:
        with self._lock:
            rows = self._db.execute(
                "SELECT payload FROM swarm_tasks ORDER BY task_id"
            ).fetchall()
            return tuple(_task_from_payload(row["payload"]) for row in rows)

    def events(self, task_id: str | None = None) -> tuple[dict, ...]:
        with self._lock:
            if task_id is None:
                rows = self._db.execute(
                    "SELECT * FROM swarm_events ORDER BY event_id"
                ).fetchall()
            else:
                rows = self._db.execute(
                    "SELECT * FROM swarm_events WHERE task_id = ? ORDER BY event_id",
                    (task_id,),
                ).fetchall()
            return tuple(dict(row) for row in rows)

    def recover_interrupted(self) -> int:
        """Return RUNNING tasks to PENDING after process restart."""
        recovered = 0
        with self._lock:
            running = [
                task for task in self.list() if task.state is TaskState.RUNNING
            ]
            for task in running:
                updated = SwarmTask(
                    task_id=task.task_id, role=task.role, objective=task.objective,
                    dependencies=task.dependencies, payload=task.payload,
                    state=TaskState.PENDING, attempts=task.attempts,
                    max_attempts=task.max_attempts, assigned_worker=None,
                    result=task.result, evidence_refs=task.evidence_refs,
                    error="recovered after interrupted worker process",
                )
                self._save(updated, TaskState.RUNNING, None, "recovered")
                recovered += 1
        return recovered

    def ready(self, role: AgentRole | None = None) -> tuple[SwarmTask, ...]:
        tasks = self.list()
        by_id = {task.task_id: task for task in tasks}
        result = []
        for task in tasks:
            if task.state is not TaskState.PENDING:
                continue
            if role is not None and task.role is not role:
                continue
            dependencies = [by_id.get(item) for item in task.dependencies]
            if any(item is None for item in dependencies):
                continue
            if all(item.state is TaskState.ACCEPTED for item in dependencies):
                result.append(task)
        return tuple(result)

    def claim(self, task_id: str, worker_id: str) -> SwarmTask:
        with self._lock:
            task = self.get(task_id)
            if task is None:
                raise KeyError(task_id)
            if task.state is not TaskState.PENDING:
                raise SwarmLedgerError("only pending tasks can be claimed")
            for dependency_id in task.dependencies:
                dependency = self.get(dependency_id)
                if dependency is None or dependency.state is not TaskState.ACCEPTED:
                    raise SwarmLedgerError("task dependencies are not independently accepted")
            if not worker_id.strip():
                raise ValueError("worker_id is required")
            updated = SwarmTask(
                task_id=task.task_id, role=task.role, objective=task.objective,
                dependencies=task.dependencies, payload=task.payload,
                state=TaskState.RUNNING, attempts=task.attempts + 1,
                max_attempts=task.max_attempts, assigned_worker=worker_id,
                result=task.result, evidence_refs=task.evidence_refs, error=None,
            )
            self._save(updated, TaskState.PENDING, worker_id, "claimed")
            return updated

    def settle(self, task_id: str, outcome: TaskOutcome) -> SwarmTask:
        with self._lock:
            task = self.get(task_id)
            if task is None:
                raise KeyError(task_id)
            if task.state is not TaskState.RUNNING:
                raise SwarmLedgerError("only running tasks can be settled")
            if task.assigned_worker != outcome.worker_id:
                raise SwarmLedgerError("outcome worker does not own the task")
            if outcome.state not in {
                TaskState.IMPLEMENTED, TaskState.TESTED, TaskState.BLOCKED, TaskState.FAILED
            }:
                raise ValueError("workers cannot self-verify, integrate or accept tasks")
            if outcome.state is TaskState.TESTED and not outcome.evidence_refs:
                raise ValueError("tested outcomes require evidence references")
            next_state = outcome.state
            if outcome.state is TaskState.FAILED and outcome.retryable and task.attempts < task.max_attempts:
                next_state = TaskState.PENDING
            updated = SwarmTask(
                task_id=task.task_id, role=task.role, objective=task.objective,
                dependencies=task.dependencies, payload=task.payload,
                state=next_state, attempts=task.attempts,
                max_attempts=task.max_attempts,
                assigned_worker=None if next_state is not TaskState.RUNNING else task.assigned_worker,
                result=dict(outcome.result), evidence_refs=tuple(outcome.evidence_refs),
                error=outcome.error,
            )
            self._save(updated, TaskState.RUNNING, outcome.worker_id, outcome.error or outcome.state.value)
            return updated

    def verify(
        self,
        task_id: str,
        *,
        reviewer_id: str,
        evidence_refs: Sequence[str],
        passed: bool,
        detail: str = "",
    ) -> SwarmTask:
        """Independent reviewer verifies or rejects a tested implementation."""
        with self._lock:
            task = self.get(task_id)
            if task is None:
                raise KeyError(task_id)
            if task.state not in {TaskState.IMPLEMENTED, TaskState.TESTED}:
                raise SwarmLedgerError("only implemented or tested tasks can be reviewed")
            if not reviewer_id.strip() or reviewer_id == task.assigned_worker:
                raise SwarmLedgerError("reviewer must be distinct from the implementing worker")
            if not evidence_refs:
                raise ValueError("independent review requires evidence references")
            state = TaskState.VERIFIED if passed else TaskState.FAILED
            result = dict(task.result)
            result["independent_review"] = {
                "reviewer_id": reviewer_id,
                "passed": passed,
                "detail": detail,
            }
            updated = SwarmTask(
                task_id=task.task_id, role=task.role, objective=task.objective,
                dependencies=task.dependencies, payload=task.payload,
                state=state, attempts=task.attempts, max_attempts=task.max_attempts,
                assigned_worker=task.assigned_worker, result=result,
                evidence_refs=tuple(task.evidence_refs) + tuple(evidence_refs),
                error=None if passed else (detail or "independent review rejected task"),
            )
            self._save(updated, task.state, reviewer_id, "independent review")
            return updated

    def mark_integrated(
        self,
        task_id: str,
        *,
        integrator_id: str,
        evidence_refs: Sequence[str],
    ) -> SwarmTask:
        with self._lock:
            task = self.get(task_id)
            if task is None:
                raise KeyError(task_id)
            if task.state is not TaskState.VERIFIED:
                raise SwarmLedgerError("only verified tasks can be integrated")
            if not integrator_id.strip() or integrator_id == task.assigned_worker:
                raise SwarmLedgerError("integrator must be distinct from implementing worker")
            if not evidence_refs:
                raise ValueError("integration requires evidence references")
            result = dict(task.result)
            result["integrator_id"] = integrator_id
            updated = SwarmTask(
                task_id=task.task_id, role=task.role, objective=task.objective,
                dependencies=task.dependencies, payload=task.payload,
                state=TaskState.INTEGRATED, attempts=task.attempts,
                max_attempts=task.max_attempts, assigned_worker=task.assigned_worker,
                result=result, evidence_refs=tuple(task.evidence_refs) + tuple(evidence_refs),
                error=None,
            )
            self._save(updated, task.state, integrator_id, "integrated")
            return updated

    def accept(
        self,
        task_id: str,
        *,
        approver_id: str,
        approval_ref: str,
    ) -> SwarmTask:
        """Accept only after independent review and a separate approval record."""
        with self._lock:
            task = self.get(task_id)
            if task is None:
                raise KeyError(task_id)
            if task.state not in {TaskState.VERIFIED, TaskState.INTEGRATED}:
                raise SwarmLedgerError("only independently verified tasks can be accepted")
            review = task.result.get("independent_review", {})
            reviewer_id = review.get("reviewer_id")
            if not review.get("passed") or not reviewer_id:
                raise SwarmLedgerError("independent review record is missing")
            if not approver_id.strip() or approver_id in {task.assigned_worker, reviewer_id}:
                raise SwarmLedgerError("approver must be independent of implementer and reviewer")
            if not approval_ref.strip():
                raise ValueError("approval_ref is required")
            result = dict(task.result)
            result["acceptance"] = {"approver_id": approver_id, "approval_ref": approval_ref}
            updated = SwarmTask(
                task_id=task.task_id, role=task.role, objective=task.objective,
                dependencies=task.dependencies, payload=task.payload,
                state=TaskState.ACCEPTED, attempts=task.attempts,
                max_attempts=task.max_attempts, assigned_worker=task.assigned_worker,
                result=result, evidence_refs=task.evidence_refs + (approval_ref,),
                error=None,
            )
            self._save(updated, task.state, approver_id, "accepted")
            return updated

    def _event(self, task_id, from_state, to_state, worker_id, detail) -> None:
        self._db.execute(
            "INSERT INTO swarm_events (task_id, from_state, to_state, worker_id, detail) VALUES (?, ?, ?, ?, ?)",
            (task_id, from_state.value if from_state else None, to_state.value, worker_id, detail),
        )

    def _save(self, task: SwarmTask, previous: TaskState | None, worker_id: str | None, detail: str) -> None:
        self._db.execute("BEGIN IMMEDIATE")
        try:
            self._db.execute(
                "UPDATE swarm_tasks SET payload = ?, updated_at = CURRENT_TIMESTAMP WHERE task_id = ?",
                (_task_payload(task), task.task_id),
            )
            self._event(task.task_id, previous, task.state, worker_id, detail)
            self._db.execute("COMMIT")
        except Exception:
            self._db.execute("ROLLBACK")
            raise


class SwarmOrchestrator:
    """Bounded dependency-aware concurrent worker scheduler."""

    def __init__(
        self,
        ledger: SQLiteSwarmLedger,
        workers: Mapping[AgentRole, AgentWorker],
        *,
        max_concurrency: int = 4,
        max_cycles: int = 32,
    ) -> None:
        if max_concurrency < 1 or max_concurrency > 32:
            raise ValueError("max_concurrency must be between 1 and 32")
        if max_cycles < 1 or max_cycles > 256:
            raise ValueError("max_cycles must be between 1 and 256")
        self.ledger = ledger
        self.workers = dict(workers)
        if any(worker.role is not role for role, worker in self.workers.items()):
            raise ValueError("worker role does not match its swarm assignment")
        self.max_concurrency = max_concurrency
        self.max_cycles = max_cycles

    async def run_until_blocked(self) -> dict[str, int]:
        """Run ready work in bounded waves; return when no assigned work is ready."""
        semaphore = asyncio.Semaphore(self.max_concurrency)
        summary = {"implemented": 0, "tested": 0, "verified": 0, "accepted": 0, "failed": 0, "blocked": 0}

        async def execute(task: SwarmTask, worker: AgentWorker):
            async with semaphore:
                claimed = self.ledger.claim(task.task_id, worker.worker_id)
                try:
                    outcome = await worker.run(claimed)
                    settled = self.ledger.settle(task.task_id, outcome)
                except Exception as exc:
                    settled = self.ledger.settle(
                        task.task_id,
                        TaskOutcome(
                            state=TaskState.FAILED,
                            worker_id=worker.worker_id,
                            error=f"{type(exc).__name__}: {str(exc)[:1000]}",
                            retryable=True,
                        ),
                    )
                return settled

        cycles = 0
        while cycles < self.max_cycles:
            cycles += 1
            ready = [
                task for task in self.ledger.ready()
                if task.role in self.workers
            ]
            if not ready:
                break
            results = await asyncio.gather(*[
                execute(task, self.workers[task.role]) for task in ready
            ])
            for task in results:
                if task.state is TaskState.IMPLEMENTED:
                    summary["implemented"] += 1
                elif task.state is TaskState.TESTED:
                    summary["tested"] += 1
                elif task.state is TaskState.VERIFIED:
                    summary["verified"] += 1
                elif task.state is TaskState.ACCEPTED:
                    summary["accepted"] += 1
                elif task.state is TaskState.BLOCKED:
                    summary["blocked"] += 1
                elif task.state is TaskState.FAILED:
                    summary["failed"] += 1
        return summary


def default_prometheus_tasks() -> tuple[SwarmTask, ...]:
    """Create individually owned work packages for the 15 specialist roles."""
    rows = [
        ("P00-AUDIT", AgentRole.ORCHESTRATOR, "Audit repository, branches, immutable baseline and evidence ledger.", ()),
        ("P01-RESEARCH", AgentRole.RESEARCH, "Review prior art, methods, datasets and scientific failure modes.", ()),
        ("P02-ARCHITECTURE", AgentRole.ARCHITECTURE, "Define interfaces, data contracts, dependencies and integration plan.", ("P00-AUDIT", "P01-RESEARCH")),
        ("P03-WORLDS", AgentRole.WORLDS, "Build hidden-rule environments and isolated evaluator contracts.", ("P02-ARCHITECTURE",)),
        ("P04-EXPERIMENTALIST", AgentRole.EXPERIMENTALIST, "Build prediction-first active experiment selection and belief updates.", ("P03-WORLDS",)),
        ("P05-COMPILER", AgentRole.COMPILER, "Build and test restricted typed mechanism DSL and bounded interpreter.", ("P02-ARCHITECTURE",)),
        ("P06-GENOME", AgentRole.GENOME, "Build append-only CSG persistence, provenance and promotion lifecycle.", ("P05-COMPILER",)),
        ("P07-FALSIFIER", AgentRole.FALSIFIER, "Build independent falsification and counterexample evidence pipeline.", ("P03-WORLDS", "P05-COMPILER")),
        ("P08-COMPOSITION", AgentRole.COMPOSITION, "Build type/effect-aware mechanism composition and novel-task tests.", ("P05-COMPILER", "P06-GENOME", "P07-FALSIFIER")),
        ("P09-TRANSFER", AgentRole.TRANSFER, "Build fresh-session cross-model transfer and sham/no-genome controls.", ("P06-GENOME", "P07-FALSIFIER")),
        ("P10-EVOLUTION", AgentRole.EVOLUTION, "Evaluate controlled genome mutation, specialization and retirement.", ("P06-GENOME", "P08-COMPOSITION", "P09-TRANSFER")),
        ("P11-METACOGNITION", AgentRole.METACOGNITION, "Build persistent capability graph, uncertainty and bounded research planning.", ("P06-GENOME", "P09-TRANSFER")),
        ("P12-EVALUATION", AgentRole.EVALUATOR, "Run frozen multi-seed baselines, ablations and independent score replay.", ("P03-WORLDS", "P04-EXPERIMENTALIST", "P05-COMPILER", "P06-GENOME", "P07-FALSIFIER")),
        ("P13-SECURITY", AgentRole.SECURITY, "Audit DSL, sandbox, persistence, poisoning, permissions and release gates.", ("P05-COMPILER", "P06-GENOME")),
        ("P14-INTEGRATION", AgentRole.INTEGRATION, "Integrate accepted modules, reproduce tests and prepare release artifacts.", ("P12-EVALUATION", "P13-SECURITY")),
    ]
    return tuple(
        SwarmTask(
            task_id=task_id,
            role=role,
            objective=objective,
            dependencies=dependencies,
            payload={"stage": task_id.split("-")[0], "acceptance": "evidence_required"},
        )
        for task_id, role, objective, dependencies in rows
    )


def seed_default_prometheus_tasks(ledger: SQLiteSwarmLedger) -> int:
    created = 0
    for task in default_prometheus_tasks():
        if ledger.get(task.task_id) is None:
            ledger.add(task)
            created += 1
    return created
