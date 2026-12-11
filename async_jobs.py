"""Durable, bounded background execution for AGI-X research experiments.

SQLite is used as the job ledger and result store. Set AGIX_JOB_DB_PATH to a
file on a persistent mounted volume in production (for example /var/data/...).
Workers claim jobs transactionally so concurrent worker threads cannot claim
the same queued row. Execution is at-least-once across process crashes.
"""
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
        self.db_path = db_path or os.getenv(
            "AGIX_JOB_DB_PATH", "./data/agix_jobs.sqlite3"
        )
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
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS experiment_jobs (
                    job_id TEXT PRIMARY KEY,
                    experiment_id TEXT NOT NULL,
                    request_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    started_at TEXT,
                    completed_at TEXT,
                    result_json TEXT,
                    error TEXT
                )
                """
            )
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_experiment_jobs_status_created "
                "ON experiment_jobs(status, created_at)"
            )
            # Recover interrupted work only once at process startup. Never do
            # this on each submission: that could requeue another live worker's job.
            if recover_running:
                db.execute(
                    "UPDATE experiment_jobs SET status='queued', started_at=NULL, "
                    "updated_at=? WHERE status='running'",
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
                    name=f"agix-experiment-worker-{index + 1}",
                    daemon=True,
                )
                for index in range(self.max_workers)
            ]
            for thread in self._threads:
                thread.start()

    def stop(self) -> None:
        self._stop.set()
        for thread in self._threads:
            thread.join(timeout=2)

    def submit(self, start_date: Any, end_date: Any) -> dict[str, Any]:
        self.initialize()
        job_id = str(uuid.uuid4())
        now = _now()
        request_json = json.dumps(
            {"start_date": start_date.isoformat(), "end_date": end_date.isoformat()}
        )
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            outstanding = db.execute(
                "SELECT COUNT(*) FROM experiment_jobs "
                "WHERE status IN ('queued', 'running')"
            ).fetchone()[0]
            if outstanding >= self.max_outstanding:
                db.rollback()
                raise QueueFullError(
                    f"Experiment queue is full ({self.max_outstanding} outstanding jobs)"
                )
            db.execute(
                """
                INSERT INTO experiment_jobs
                    (job_id, experiment_id, request_json, status, created_at, updated_at)
                VALUES (?, 'AGIX-RE-002', ?, 'queued', ?, ?)
                """,
                (job_id, request_json, now, now),
            )
            db.commit()
        return self.get(job_id)

    def get(self, job_id: str) -> dict[str, Any] | None:
        with self._connect() as db:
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

    def _claim_next(self) -> str | None:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT job_id FROM experiment_jobs WHERE status='queued' "
                "ORDER BY created_at, job_id LIMIT 1"
            ).fetchone()
            if row is None:
                db.commit()
                return None
            job_id = row["job_id"]
            now = _now()
            changed = db.execute(
                "UPDATE experiment_jobs SET status='running', started_at=?, "
                "updated_at=?, error=NULL WHERE job_id=? AND status='queued'",
                (now, now, job_id),
            ).rowcount
            db.commit()
            return job_id if changed == 1 else None

    def _finish(
        self, job_id: str, status: str, result: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> None:
        result_json = (
            json.dumps(result, separators=(",", ":"), allow_nan=False)
            if result is not None else None
        )
        now = _now()
        with self._connect() as db:
            db.execute(
                """
                UPDATE experiment_jobs
                SET status=?, updated_at=?, completed_at=?, result_json=?, error=?
                WHERE job_id=?
                """,
                (status, now, now, result_json, error, job_id),
            )

    def _worker(self) -> None:
        while not self._stop.is_set():
            try:
                job_id = self._claim_next()
                if job_id is None:
                    self._stop.wait(self.poll_interval)
                    continue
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
                    self._finish(job_id, "completed", result=result)
                except Exception as exc:
                    self._finish(
                        job_id, "failed",
                        error=f"{type(exc).__name__}: {str(exc)[:1000]}",
                    )
            except Exception:
                # A transient SQLite failure must not permanently kill a worker.
                self._stop.wait(min(self.poll_interval * 4, 2.0))
