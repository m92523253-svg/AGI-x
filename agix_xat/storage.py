"""SQLite ledgers for immutable AGI-XAT run records and recoverable async jobs."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import RunRecord, XATRunRequest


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
