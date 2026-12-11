"""Append-only SQLite ledger for AGI-XAT run records."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from .models import RunRecord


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
