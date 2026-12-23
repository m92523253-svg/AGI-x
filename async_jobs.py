"""Durable, bounded background execution for AGI-X research experiments."""
from __future__ import annotations

import json
import os
import sqlite3
import threading
from contextlib import contextmanager
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class QueueFullError(RuntimeError):
    """Raised when the configured outstanding-job limit has been reached."""


class AsyncExperimentManager:
    def __init__(
        self,
        execute: Callable[[Any, Any], dict[str, Any]],
        db_path: str | None = None,
        max_workers: int = 2,
        max_outstanding: int = 20,
        poll_interval: float = 0.25,
    ) -> None:
        self.execute = execute
        self.db_path = db_path or os.getenv("AGIX_JOB_DB_PATH", "./data/agix_jobs.sqlite3")
        self.max_workers = max(1, min(int(max_workers), 4))
        self.max_outstanding = max(1, min(int(max_outstanding), 100))
        self.poll_interval = max(0.05, poll_interval)
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []
        self._start_lock = threading.Lock()

    def _connect(self) -> sqlite3.Connection:
        path = Path(self.db_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(str(path), timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout = 30000")
        connection.execute("PRAGMA journal_mode = WAL")
        return connection

    @contextmanager
    def _db(self):
        db = self._connect()
        try:
            with db:
                yield db
        finally:
            db.close()

    def initialize(self, recover_running: bool = False) -> None:
        with self._db() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS experiment_jobs (
                    job_id TEXT PRIMARY KEY, experiment_id TEXT NOT NULL,
                    request_json TEXT NOT NULL, status TEXT NOT NULL,
                    created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
                    started_at TEXT, completed_at TEXT, result_json TEXT, error TEXT,
                    lease_token INTEGER NOT NULL DEFAULT 0
                )
            """)
            columns = {
                row["name"] for row in db.execute("PRAGMA table_info(experiment_jobs)")
            }
            if "lease_token" not in columns:
                db.execute(
                    "ALTER TABLE experiment_jobs "
                    "ADD COLUMN lease_token INTEGER NOT NULL DEFAULT 0"
                )
            db.execute("""
                CREATE TABLE IF NOT EXISTS experiment_job_events (
                    event_id TEXT PRIMARY KEY,
                    job_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    lease_token INTEGER NOT NULL,
                    details TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_experiment_jobs_status_created "
                "ON experiment_jobs(status, created_at)"
            )
            if recover_running:
                # Increment the fencing token in the same transaction as recovery.
                # Any worker holding the previous token is permanently stale.
                db.execute(
                    "UPDATE experiment_jobs SET status='queued', started_at=NULL, "
                    "lease_token=lease_token+1, updated_at=? WHERE status='running'",
                    (_now(),),
                )

    def start(self) -> None:
        with self._start_lock:
            if any(thread.is_alive() for thread in self._threads):
                return
            self.initialize(recover_running=True)
            self._stop.clear()
            self._threads = [
                threading.Thread(
                    target=self._worker,
                    name=f"agix-experiment-worker-{i+1}",
                    daemon=True,
                )
                for i in range(self.max_workers)
            ]
            for thread in self._threads:
                thread.start()

    def stop(self) -> None:
        self._stop.set()
        for thread in self._threads:
            thread.join(timeout=2)

    def submit(self, start_date: Any, end_date: Any) -> dict[str, Any]:
        self.initialize()
        job_id, now = str(uuid.uuid4()), _now()
        request_json = json.dumps({
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
        })
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            outstanding = db.execute(
                "SELECT COUNT(*) FROM experiment_jobs WHERE status IN ('queued','running')"
            ).fetchone()[0]
            if outstanding >= self.max_outstanding:
                db.rollback()
                raise QueueFullError(
                    f"Experiment queue is full ({self.max_outstanding} outstanding jobs)"
                )
            db.execute("""
                INSERT INTO experiment_jobs
                    (job_id, experiment_id, request_json, status, created_at, updated_at)
                VALUES (?, 'AGIX-RE-002', ?, 'queued', ?, ?)
            """, (job_id, request_json, now, now))
            db.commit()
        return self.get(job_id)

    def get(self, job_id: str) -> dict[str, Any] | None:
        with self._db() as db:
            row = db.execute(
                "SELECT * FROM experiment_jobs WHERE job_id=?", (job_id,)
            ).fetchone()
        if row is None:
            return None
        item = dict(row)
        item["request"] = json.loads(item.pop("request_json"))
        result_json = item.pop("result_json")
        item["result"] = json.loads(result_json) if result_json else None
        return item

    def _claim_next(self) -> tuple[str, int] | None:
        """Atomically claim a queued job and issue a monotonically increasing fence."""
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT job_id, lease_token FROM experiment_jobs WHERE status='queued' "
                "ORDER BY created_at, job_id LIMIT 1"
            ).fetchone()
            if row is None:
                db.commit()
                return None
            job_id = row["job_id"]
            previous_token = int(row["lease_token"])
            lease_token = previous_token + 1
            now = _now()
            changed = db.execute(
                "UPDATE experiment_jobs SET status='running', started_at=?, "
                "updated_at=?, error=NULL, lease_token=? "
                "WHERE job_id=? AND status='queued' AND lease_token=?",
                (now, now, lease_token, job_id, previous_token),
            ).rowcount
            db.commit()
            return (job_id, lease_token) if changed == 1 else None

    def _finish(
        self,
        job_id: str,
        status: str,
        lease_token: int,
        result: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> bool:
        """Commit only if this worker still owns the exact fencing token."""
        if status not in {"completed", "failed"}:
            raise ValueError(f"Invalid terminal job status: {status}")
        if status == "completed" and not isinstance(result, dict):
            raise ValueError("A completed job requires a JSON object result.")
        if status == "failed" and result is not None:
            raise ValueError("A failed job cannot persist a success result.")
        result_json = (
            json.dumps(result, separators=(",", ":"), allow_nan=False)
            if result is not None else None
        )
        now = _now()
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            changed = db.execute("""
                UPDATE experiment_jobs
                SET status=?, updated_at=?, completed_at=?, result_json=?, error=?
                WHERE job_id=? AND status='running' AND lease_token=?
            """, (status, now, now, result_json, error, job_id, lease_token)).rowcount
            if changed != 1:
                db.execute(
                    "INSERT INTO experiment_job_events "
                    "(event_id, job_id, event_type, lease_token, details, created_at) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        str(uuid.uuid4()), job_id, "STALE_FINISH_REJECTED",
                        lease_token, "Worker no longer owns the active job fencing token.",
                        now,
                    ),
                )
                db.commit()
                return False
            db.execute(
                "INSERT INTO experiment_job_events "
                "(event_id, job_id, event_type, lease_token, details, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    str(uuid.uuid4()), job_id, f"JOB_{status.upper()}",
                    lease_token, "Terminal result committed by current lease owner.", now,
                ),
            )
            db.commit()
            return True

    def _worker(self) -> None:
        while not self._stop.is_set():
            try:
                claim = self._claim_next()
                if claim is None:
                    self._stop.wait(self.poll_interval)
                    continue
                job_id, lease_token = claim
                job = self.get(job_id)
                if job is None:
                    continue
                request = job["request"]
                from datetime import date
                try:
                    result = self.execute(
                        date.fromisoformat(request["start_date"]),
                        date.fromisoformat(request["end_date"]),
                    )
                    self._finish(job_id, "completed", lease_token, result=result)
                except Exception as exc:
                    self._finish(
                        job_id, "failed", lease_token,
                        error=f"{type(exc).__name__}: {str(exc)[:1000]}",
                    )
            except Exception:
                self._stop.wait(min(self.poll_interval * 4, 2.0))
