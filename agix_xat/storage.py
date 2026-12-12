"""SQLite ledgers for immutable AGI-XAT run records and recoverable async jobs."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import (
    AttemptResult, HypothesisStatus, ResearchHypothesis, RunRecord, XATRunRequest, utc_now,
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class XATStore:
    def __init__(self, db_path: str = "./data/agix_xat.sqlite3") -> None:
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        path = Path(self.db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(str(path), timeout=30)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout=30000")
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA foreign_keys=ON")
        return db

    def initialize(self) -> None:
        with self._connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS xat_runs (
                    run_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    completed_at TEXT,
                    record_json TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_xat_runs_created
                ON xat_runs(created_at DESC)
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS xat_jobs (
                    job_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    request_json TEXT NOT NULL,
                    run_id TEXT,
                    error TEXT,
                    FOREIGN KEY(run_id) REFERENCES xat_runs(run_id)
                )
            """)
            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_xat_jobs_queue
                ON xat_jobs(status, created_at)
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS xat_attempt_checkpoints (
                    run_id TEXT NOT NULL,
                    task_id TEXT NOT NULL,
                    seed INTEGER NOT NULL,
                    task_version TEXT NOT NULL,
                    instance_hash TEXT NOT NULL,
                    attempt_json TEXT NOT NULL,
                    attempt_sha256 TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY(run_id, task_id, seed)
                )
            """)
            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_xat_checkpoints_run
                ON xat_attempt_checkpoints(run_id, updated_at)
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS xat_research_hypotheses (
                    hypothesis_id TEXT PRIMARY KEY,
                    workspace TEXT NOT NULL,
                    status TEXT NOT NULL,
                    revision INTEGER NOT NULL,
                    record_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_xat_hypotheses_workspace
                ON xat_research_hypotheses(workspace, status, updated_at DESC)
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS xat_hypothesis_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    hypothesis_id TEXT NOT NULL,
                    workspace TEXT NOT NULL,
                    revision INTEGER NOT NULL,
                    from_status TEXT,
                    to_status TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    note TEXT NOT NULL,
                    evidence_refs_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_xat_hypothesis_events
                ON xat_hypothesis_events(workspace, hypothesis_id, event_id)
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS xat_improvement_experiments (
                    experiment_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    result_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_xat_improvement_created
                ON xat_improvement_experiments(updated_at DESC)
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS xat_metacognitive_reports (
                    run_id TEXT PRIMARY KEY,
                    report_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_xat_metacognition_updated
                ON xat_metacognitive_reports(updated_at DESC)
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS xat_research_campaigns (
                    campaign_id TEXT PRIMARY KEY,
                    workspace TEXT NOT NULL,
                    status TEXT NOT NULL,
                    revision INTEGER NOT NULL,
                    record_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_xat_campaigns_workspace
                ON xat_research_campaigns(workspace, status, updated_at DESC)
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS xat_campaign_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    campaign_id TEXT NOT NULL,
                    workspace TEXT NOT NULL,
                    revision INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    note TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_xat_campaign_events
                ON xat_campaign_events(workspace, campaign_id, event_id)
            """)

    def save(self, record: RunRecord) -> None:
        payload = record.model_dump_json()
        with self._connect() as db:
            db.execute(
                "INSERT INTO xat_runs(run_id,status,created_at,completed_at,record_json) "
                "VALUES(?,?,?,?,?)",
                (
                    record.run_id, record.status.value, record.created_at.isoformat(),
                    record.completed_at.isoformat() if record.completed_at else None,
                    payload,
                ),
            )

    def get(self, run_id: str) -> RunRecord | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT record_json FROM xat_runs WHERE run_id=?", (run_id,)
            ).fetchone()
        return RunRecord.model_validate_json(row["record_json"]) if row else None

    def list(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT run_id,status,created_at,completed_at FROM xat_runs "
                "ORDER BY created_at DESC LIMIT ?", (max(1, min(limit, 200)),)
            ).fetchall()
        return [dict(row) for row in rows]

    def save_checkpoint(
        self, run_id: str, attempt: AttemptResult, instance_hash: str,
    ) -> None:
        """Atomically persist one completed task attempt for resumable runs."""
        if not run_id.strip() or not instance_hash.strip():
            raise ValueError("run_id and instance_hash must be non-empty")
        self.initialize()
        payload = attempt.model_dump_json()
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        with self._connect() as db:
            db.execute(
                """
                INSERT INTO xat_attempt_checkpoints (
                    run_id, task_id, seed, task_version, instance_hash,
                    attempt_json, attempt_sha256, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(run_id, task_id, seed) DO UPDATE SET
                    task_version=excluded.task_version,
                    instance_hash=excluded.instance_hash,
                    attempt_json=excluded.attempt_json,
                    attempt_sha256=excluded.attempt_sha256,
                    updated_at=excluded.updated_at
                """,
                (
                    run_id, attempt.task_id, attempt.seed, attempt.task_version,
                    instance_hash, payload, digest, _now(),
                ),
            )

    def get_checkpoint(self, run_id: str, task_id: str, seed: int) -> dict[str, Any] | None:
        self.initialize()
        with self._connect() as db:
            row = db.execute(
                """
                SELECT run_id, task_id, seed, task_version, instance_hash,
                       attempt_json, attempt_sha256, updated_at
                FROM xat_attempt_checkpoints
                WHERE run_id=? AND task_id=? AND seed=?
                """,
                (run_id, task_id, seed),
            ).fetchone()
        if row is None:
            return None
        payload = row["attempt_json"]
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        if digest != row["attempt_sha256"]:
            raise RuntimeError("AGI-XAT checkpoint integrity check failed")
        result = dict(row)
        result["attempt"] = AttemptResult.model_validate_json(payload)
        result.pop("attempt_json")
        return result

    def list_checkpoints(self, run_id: str) -> list[dict[str, Any]]:
        self.initialize()
        with self._connect() as db:
            rows = db.execute(
                """
                SELECT task_id, seed, task_version, instance_hash,
                       attempt_sha256, updated_at
                FROM xat_attempt_checkpoints
                WHERE run_id=? ORDER BY task_id, seed
                """,
                (run_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def create_hypothesis(
        self, hypothesis: ResearchHypothesis, *, actor: str = "system",
        note: str = "hypothesis_created",
    ) -> ResearchHypothesis:
        self.initialize()
        if not actor.strip():
            raise ValueError("hypothesis event actor must be non-empty")
        payload = hypothesis.model_dump_json()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT 1 FROM xat_research_hypotheses WHERE hypothesis_id=?",
                (hypothesis.hypothesis_id,),
            ).fetchone()
            if existing is not None:
                db.execute("ROLLBACK")
                raise ValueError(f"hypothesis already exists: {hypothesis.hypothesis_id}")
            db.execute(
                """
                INSERT INTO xat_research_hypotheses (
                    hypothesis_id, workspace, status, revision,
                    record_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    hypothesis.hypothesis_id, hypothesis.workspace,
                    hypothesis.status.value, hypothesis.revision, payload,
                    hypothesis.created_at.isoformat(), hypothesis.updated_at.isoformat(),
                ),
            )
            db.execute(
                """
                INSERT INTO xat_hypothesis_events (
                    hypothesis_id, workspace, revision, from_status, to_status,
                    actor, note, evidence_refs_json, created_at
                ) VALUES (?, ?, ?, NULL, ?, ?, ?, ?, ?)
                """,
                (
                    hypothesis.hypothesis_id, hypothesis.workspace, hypothesis.revision,
                    hypothesis.status.value, actor, note, json.dumps(hypothesis.evidence_refs),
                    _now(),
                ),
            )
            db.execute("COMMIT")
        return hypothesis

    def get_hypothesis(
        self, hypothesis_id: str, *, workspace: str | None = None,
    ) -> ResearchHypothesis | None:
        self.initialize()
        query = "SELECT record_json FROM xat_research_hypotheses WHERE hypothesis_id=?"
        params: tuple[Any, ...] = (hypothesis_id,)
        if workspace is not None:
            query += " AND workspace=?"
            params += (workspace,)
        with self._connect() as db:
            row = db.execute(query, params).fetchone()
        return ResearchHypothesis.model_validate_json(row["record_json"]) if row else None

    def list_hypotheses(
        self, workspace: str, *,
        statuses: list[HypothesisStatus] | None = None, limit: int = 100,
    ) -> list[ResearchHypothesis]:
        self.initialize()
        query = "SELECT record_json FROM xat_research_hypotheses WHERE workspace=?"
        params: list[Any] = [workspace]
        if statuses:
            values = [item.value if isinstance(item, HypothesisStatus) else str(item) for item in statuses]
            query += " AND status IN (" + ",".join("?" for _ in values) + ")"
            params.extend(values)
        query += " ORDER BY updated_at DESC LIMIT ?"
        params.append(max(1, min(int(limit), 500)))
        with self._connect() as db:
            rows = db.execute(query, tuple(params)).fetchall()
        return [ResearchHypothesis.model_validate_json(row["record_json"]) for row in rows]

    def update_hypothesis(
        self, hypothesis_id: str, workspace: str, *, expected_revision: int,
        status: HypothesisStatus | str | None = None,
        confidence: float | None = None, next_action: str | None = None,
        evidence_refs: list[str] | None = None,
        related_run_ids: list[str] | None = None,
        related_task_ids: list[str] | None = None,
        actor: str = "system", note: str = "",
    ) -> ResearchHypothesis:
        self.initialize()
        if not actor.strip():
            raise ValueError("hypothesis event actor must be non-empty")
        if confidence is not None and not 0.0 <= confidence <= 1.0:
            raise ValueError("hypothesis confidence must be between 0 and 1")
        new_status = (
            status if isinstance(status, HypothesisStatus)
            else HypothesisStatus(status) if status is not None else None
        )
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                """
                SELECT record_json FROM xat_research_hypotheses
                WHERE hypothesis_id=? AND workspace=?
                """,
                (hypothesis_id, workspace),
            ).fetchone()
            if row is None:
                db.execute("ROLLBACK")
                raise KeyError(hypothesis_id)
            current = ResearchHypothesis.model_validate_json(row["record_json"])
            if current.revision != expected_revision:
                db.execute("ROLLBACK")
                raise ValueError(
                    f"stale hypothesis revision: expected {expected_revision}, current {current.revision}"
                )
            next_status = new_status or current.status
            merged_evidence = list(dict.fromkeys(
                current.evidence_refs + list(evidence_refs or [])
            ))
            if next_status in {
                HypothesisStatus.SUPPORTED, HypothesisStatus.REFUTED,
                HypothesisStatus.INCONCLUSIVE,
            } and not merged_evidence:
                db.execute("ROLLBACK")
                raise ValueError("terminal hypothesis status requires evidence_refs")
            merged_runs = list(dict.fromkeys(
                current.related_run_ids + list(related_run_ids or [])
            ))
            merged_tasks = list(dict.fromkeys(
                current.related_task_ids + list(related_task_ids or [])
            ))
            updated = current.model_copy(update={
                "status": next_status,
                "confidence": current.confidence if confidence is None else confidence,
                "next_action": current.next_action if next_action is None else next_action,
                "evidence_refs": merged_evidence,
                "related_run_ids": merged_runs,
                "related_task_ids": merged_tasks,
                "updated_at": utc_now(),
                "revision": current.revision + 1,
            })
            db.execute(
                """
                UPDATE xat_research_hypotheses
                SET status=?, revision=?, record_json=?, updated_at=?
                WHERE hypothesis_id=? AND workspace=? AND revision=?
                """,
                (
                    updated.status.value, updated.revision, updated.model_dump_json(),
                    updated.updated_at.isoformat(), hypothesis_id, workspace, expected_revision,
                ),
            )
            db.execute(
                """
                INSERT INTO xat_hypothesis_events (
                    hypothesis_id, workspace, revision, from_status, to_status,
                    actor, note, evidence_refs_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    hypothesis_id, workspace, updated.revision, current.status.value,
                    updated.status.value, actor, note, json.dumps(list(evidence_refs or [])),
                    updated.updated_at.isoformat(),
                ),
            )
            db.execute("COMMIT")
        return updated

    def list_hypothesis_events(
        self, hypothesis_id: str, *, workspace: str,
    ) -> list[dict[str, Any]]:
        self.initialize()
        with self._connect() as db:
            rows = db.execute(
                """
                SELECT event_id, revision, from_status, to_status, actor, note,
                       evidence_refs_json, created_at
                FROM xat_hypothesis_events
                WHERE hypothesis_id=? AND workspace=? ORDER BY event_id
                """,
                (hypothesis_id, workspace),
            ).fetchall()
        events = []
        for row in rows:
            item = dict(row)
            item["evidence_refs"] = json.loads(item.pop("evidence_refs_json"))
            events.append(item)
        return events

    def save_improvement_experiment(
        self, experiment_id: str, status: str, result_json: str,
    ) -> None:
        if not experiment_id.strip() or status not in {"accepted", "rejected"}:
            raise ValueError("invalid improvement experiment identity or status")
        # Validate JSON before writing the durable audit record.
        json.loads(result_json)
        now = _now()
        self.initialize()
        with self._connect() as db:
            db.execute(
                """
                INSERT INTO xat_improvement_experiments (
                    experiment_id, status, result_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(experiment_id) DO UPDATE SET
                    status=excluded.status,
                    result_json=excluded.result_json,
                    updated_at=excluded.updated_at
                """,
                (experiment_id, status, result_json, now, now),
            )

    def get_improvement_experiment(self, experiment_id: str) -> dict[str, Any] | None:
        self.initialize()
        with self._connect() as db:
            row = db.execute(
                """
                SELECT experiment_id, status, result_json, created_at, updated_at
                FROM xat_improvement_experiments WHERE experiment_id=?
                """,
                (experiment_id,),
            ).fetchone()
        if row is None:
            return None
        result = dict(row)
        result["result"] = json.loads(result.pop("result_json"))
        return result

    def list_improvement_experiments(self, limit: int = 50) -> list[dict[str, Any]]:
        self.initialize()
        with self._connect() as db:
            rows = db.execute(
                """
                SELECT experiment_id, status, created_at, updated_at
                FROM xat_improvement_experiments
                ORDER BY updated_at DESC LIMIT ?
                """,
                (max(1, min(int(limit), 200)),),
            ).fetchall()
        return [dict(row) for row in rows]

    def save_metacognitive_report(self, run_id: str, report_json: str) -> None:
        if not run_id.strip():
            raise ValueError("metacognitive report run_id must be non-empty")
        json.loads(report_json)
        now = _now()
        self.initialize()
        with self._connect() as db:
            db.execute(
                """
                INSERT INTO xat_metacognitive_reports (
                    run_id, report_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?)
                ON CONFLICT(run_id) DO UPDATE SET
                    report_json=excluded.report_json,
                    updated_at=excluded.updated_at
                """,
                (run_id, report_json, now, now),
            )

    def get_metacognitive_report(self, run_id: str) -> dict[str, Any] | None:
        self.initialize()
        with self._connect() as db:
            row = db.execute(
                """
                SELECT run_id, report_json, created_at, updated_at
                FROM xat_metacognitive_reports WHERE run_id=?
                """,
                (run_id,),
            ).fetchone()
        if row is None:
            return None
        result = dict(row)
        result["report"] = json.loads(result.pop("report_json"))
        return result

    def create_campaign(
        self, campaign, *, actor: str = "system", note: str = "campaign_created",
    ) -> None:
        self.initialize()
        if not actor.strip():
            raise ValueError("campaign event actor must be non-empty")
        payload = campaign.model_dump_json()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT 1 FROM xat_research_campaigns WHERE campaign_id=?",
                (campaign.campaign_id,),
            ).fetchone()
            if existing is not None:
                db.execute("ROLLBACK")
                raise ValueError(f"campaign already exists: {campaign.campaign_id}")
            db.execute(
                """
                INSERT INTO xat_research_campaigns (
                    campaign_id, workspace, status, revision, record_json,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    campaign.campaign_id, campaign.workspace, campaign.status.value,
                    campaign.revision, payload, campaign.created_at.isoformat(),
                    campaign.updated_at.isoformat(),
                ),
            )
            db.execute(
                """
                INSERT INTO xat_campaign_events (
                    campaign_id, workspace, revision, status, actor, note, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    campaign.campaign_id, campaign.workspace, campaign.revision,
                    campaign.status.value, actor, note, _now(),
                ),
            )
            db.execute("COMMIT")

    def get_campaign(self, campaign_id: str, *, workspace: str) -> dict[str, Any] | None:
        self.initialize()
        with self._connect() as db:
            row = db.execute(
                """
                SELECT record_json FROM xat_research_campaigns
                WHERE campaign_id=? AND workspace=?
                """,
                (campaign_id, workspace),
            ).fetchone()
        return json.loads(row["record_json"]) if row else None

    def list_campaigns(self, workspace: str, limit: int = 50) -> list[dict[str, Any]]:
        self.initialize()
        with self._connect() as db:
            rows = db.execute(
                """
                SELECT record_json FROM xat_research_campaigns
                WHERE workspace=? ORDER BY updated_at DESC LIMIT ?
                """,
                (workspace, max(1, min(int(limit), 100))),
            ).fetchall()
        return [json.loads(row["record_json"]) for row in rows]

    def update_campaign(
        self, campaign, *, expected_revision: int,
        actor: str = "system", note: str = "campaign_updated",
    ) -> None:
        self.initialize()
        if not actor.strip():
            raise ValueError("campaign event actor must be non-empty")
        if campaign.revision != expected_revision + 1:
            raise ValueError("campaign revision must increment exactly once")
        payload = campaign.model_dump_json()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                """
                SELECT revision FROM xat_research_campaigns
                WHERE campaign_id=? AND workspace=?
                """,
                (campaign.campaign_id, campaign.workspace),
            ).fetchone()
            if row is None:
                db.execute("ROLLBACK")
                raise KeyError(campaign.campaign_id)
            if int(row["revision"]) != expected_revision:
                db.execute("ROLLBACK")
                raise ValueError("stale campaign revision")
            db.execute(
                """
                UPDATE xat_research_campaigns
                SET status=?, revision=?, record_json=?, updated_at=?
                WHERE campaign_id=? AND workspace=? AND revision=?
                """,
                (
                    campaign.status.value, campaign.revision, payload,
                    campaign.updated_at.isoformat(), campaign.campaign_id,
                    campaign.workspace, expected_revision,
                ),
            )
            db.execute(
                """
                INSERT INTO xat_campaign_events (
                    campaign_id, workspace, revision, status, actor, note, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    campaign.campaign_id, campaign.workspace, campaign.revision,
                    campaign.status.value, actor, note, _now(),
                ),
            )
            db.execute("COMMIT")

    def list_campaign_events(
        self, campaign_id: str, *, workspace: str,
    ) -> list[dict[str, Any]]:
        self.initialize()
        with self._connect() as db:
            rows = db.execute(
                """
                SELECT event_id, revision, status, actor, note, created_at
                FROM xat_campaign_events
                WHERE campaign_id=? AND workspace=? ORDER BY event_id
                """,
                (campaign_id, workspace),
            ).fetchall()
        return [dict(row) for row in rows]

    def enqueue_job(self, job_id: str, request: XATRunRequest, max_pending: int = 20) -> None:
        now = _now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            pending = db.execute(
                "SELECT COUNT(*) AS n FROM xat_jobs WHERE status IN ('queued','running')"
            ).fetchone()["n"]
            if pending >= max_pending:
                db.execute("ROLLBACK")
                raise OverflowError("AGI-XAT job queue is full")
            db.execute(
                "INSERT INTO xat_jobs(job_id,status,created_at,updated_at,request_json) "
                "VALUES(?,?,?,?,?)",
                (job_id, "queued", now, now, request.model_dump_json()),
            )
            db.execute("COMMIT")

    def claim_next_job(self, max_attempts: int = 2) -> dict[str, Any] | None:
        now = _now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT * FROM xat_jobs WHERE status='queued' AND attempts < ? "
                "ORDER BY created_at ASC LIMIT 1", (max_attempts,)
            ).fetchone()
            if row is None:
                db.execute("COMMIT")
                return None
            db.execute(
                "UPDATE xat_jobs SET status='running', attempts=attempts+1, updated_at=? "
                "WHERE job_id=? AND status='queued'",
                (now, row["job_id"]),
            )
            claimed = db.execute(
                "SELECT * FROM xat_jobs WHERE job_id=?", (row["job_id"],)
            ).fetchone()
            db.execute("COMMIT")
        return dict(claimed)

    def recover_interrupted_jobs(self, max_attempts: int = 2) -> dict[str, int]:
        now = _now()
        with self._connect() as db:
            requeued = db.execute(
                "UPDATE xat_jobs SET status='queued', updated_at=?, error='worker_interrupted_requeued' "
                "WHERE status='running' AND attempts < ?",
                (now, max_attempts),
            ).rowcount
            failed = db.execute(
                "UPDATE xat_jobs SET status='failed', updated_at=?, error='worker_interrupted_retry_limit' "
                "WHERE status='running' AND attempts >= ?",
                (now, max_attempts),
            ).rowcount
        return {"requeued": requeued, "failed": failed}

    def complete_job(self, job_id: str, run_id: str) -> None:
        with self._connect() as db:
            db.execute(
                "UPDATE xat_jobs SET status='completed', run_id=?, error=NULL, updated_at=? "
                "WHERE job_id=?",
                (run_id, _now(), job_id),
            )

    def fail_job(self, job_id: str, error: str) -> None:
        with self._connect() as db:
            db.execute(
                "UPDATE xat_jobs SET status='failed', error=?, updated_at=? WHERE job_id=?",
                (error[:1000], _now(), job_id),
            )

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT job_id,status,created_at,updated_at,attempts,request_json,run_id,error "
                "FROM xat_jobs WHERE job_id=?", (job_id,)
            ).fetchone()
        if row is None:
            return None
        result = dict(row)
        result["request"] = json.loads(result.pop("request_json"))
        return result

    def list_jobs(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT job_id,status,created_at,updated_at,attempts,run_id,error "
                "FROM xat_jobs ORDER BY created_at DESC LIMIT ?",
                (max(1, min(limit, 200)),),
            ).fetchall()
        return [dict(row) for row in rows]
