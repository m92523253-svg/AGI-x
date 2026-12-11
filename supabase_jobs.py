"""Supabase-backed durable job storage for AGI-X.

Uses the Supabase Data REST API with a server-only secret key. Never place
AGIX_SUPABASE_SECRET_KEY in source control or a client-side application.
"""
from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import date, datetime, timezone
from typing import Any, Callable


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class QueueFullError(RuntimeError):
    """Raised when the configured outstanding-job limit has been reached."""


class SupabaseExperimentManager:
    def __init__(
        self,
        execute: Callable[[Any, Any], dict[str, Any]],
        url: str | None = None,
        secret_key: str | None = None,
        max_workers: int = 2,
        max_outstanding: int = 20,
        poll_interval: float = 0.5,
    ) -> None:
        self.execute = execute
        self.url = (url or os.getenv("SUPABASE_URL", "")).rstrip("/")
        self.secret_key = secret_key or os.getenv("SUPABASE_SECRET_KEY", "")
        if not self.url or not self.secret_key:
            raise ValueError("SUPABASE_URL and SUPABASE_SECRET_KEY are required")
        self.max_workers = max(1, min(int(max_workers), 4))
        self.max_outstanding = max(1, min(int(max_outstanding), 100))
        self.poll_interval = max(0.1, poll_interval)
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []
        self._start_lock = threading.Lock()

    def _request(self, method: str, path: str, payload: Any = None,
                 extra_headers: dict[str, str] | None = None) -> tuple[Any, dict[str, str]]:
        url = f"{self.url}/rest/v1/{path.lstrip('/')}"
        data = None if payload is None else json.dumps(payload, allow_nan=False).encode()
        headers = {
            "apikey": self.secret_key,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        if extra_headers:
            headers.update(extra_headers)
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                raw = response.read()
                return (json.loads(raw.decode()) if raw else None), dict(response.headers)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")[:500]
            raise RuntimeError(f"Supabase job storage HTTP {exc.code}: {detail}") from exc

    def initialize(self, recover_running: bool = False) -> None:
        # The API uses a single Render instance. Recover interrupted jobs on
        # process startup; workers claim jobs atomically with SKIP LOCKED.
        if recover_running:
            self._request(
                "PATCH",
                "agix_experiment_jobs?status=eq.running",
                {"status": "queued", "started_at": None, "updated_at": _now()},
                {"Prefer": "return=minimal"},
            )

    def start(self) -> None:
        with self._start_lock:
            if any(t.is_alive() for t in self._threads):
                return
            self.initialize(recover_running=True)
            self._stop.clear()
            self._threads = [
                threading.Thread(target=self._worker, name=f"agix-supabase-worker-{i+1}", daemon=True)
                for i in range(self.max_workers)
            ]
            for thread in self._threads:
                thread.start()

    def stop(self) -> None:
        self._stop.set()
        for thread in self._threads:
            thread.join(timeout=2)

    def _outstanding_count(self) -> int:
        _, headers = self._request(
            "GET",
            "agix_experiment_jobs?select=job_id&status=in.(queued,running)",
            extra_headers={"Prefer": "count=exact", "Range": "0-0"},
        )
        content_range = next((v for k, v in headers.items() if k.lower() == "content-range"), "")
        try:
            return int(content_range.rsplit("/", 1)[1])
        except (IndexError, ValueError):
            raise RuntimeError("Supabase did not return an exact outstanding-job count")

    def submit(self, start_date: Any, end_date: Any) -> dict[str, Any]:
        if self._outstanding_count() >= self.max_outstanding:
            raise QueueFullError(f"Experiment queue is full ({self.max_outstanding} outstanding jobs)")
        job_id = str(uuid.uuid4())
        now = _now()
        row = {
            "job_id": job_id,
            "experiment_type": "experiment-002",
            "status": "queued",
            "request": {"start_date": start_date.isoformat(), "end_date": end_date.isoformat()},
            "created_at": now,
            "updated_at": now,
        }
        rows, _ = self._request(
            "POST", "agix_experiment_jobs", row, {"Prefer": "return=representation"}
        )
        if not rows:
            raise RuntimeError("Supabase did not confirm job insertion")
        return self.get(job_id) or {}

    def get(self, job_id: str) -> dict[str, Any] | None:
        query = urllib.parse.urlencode({"job_id": f"eq.{job_id}", "select": "*", "limit": "1"})
        rows, _ = self._request("GET", f"agix_experiment_jobs?{query}")
        if not rows:
            return None
        row = rows[0]
        return {
            "job_id": row["job_id"],
            "experiment_id": "AGIX-RE-002",
            "request": row["request"],
            "status": row["status"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "started_at": row.get("started_at"),
            "completed_at": row.get("completed_at"),
            "result": row.get("result"),
            "error": row.get("error"),
            "attempt_count": row.get("attempt_count", 0),
        }

    def _claim_next(self) -> dict[str, Any] | None:
        rows, _ = self._request("POST", "rpc/claim_next_agix_experiment_job", {})
        return rows[0] if rows else None

    def _finish(self, job_id: str, status: str,
                result: dict[str, Any] | None = None, error: str | None = None) -> None:
        payload = {"status": status, "updated_at": _now(), "completed_at": _now(),
                   "result": result, "error": error}
        self._request(
            "PATCH",
            f"agix_experiment_jobs?job_id=eq.{urllib.parse.quote(job_id)}",
            payload,
            {"Prefer": "return=minimal"},
        )

    def _worker(self) -> None:
        while not self._stop.is_set():
            try:
                row = self._claim_next()
                if row is None:
                    self._stop.wait(self.poll_interval)
                    continue
                req = row["request"]
                try:
                    result = self.execute(
                        date.fromisoformat(req["start_date"]),
                        date.fromisoformat(req["end_date"]),
                    )
                    self._finish(row["job_id"], "completed", result=result)
                except Exception as exc:
                    self._finish(row["job_id"], "failed",
                                 error=f"{type(exc).__name__}: {str(exc)[:1000]}")
            except Exception:
                self._stop.wait(min(self.poll_interval * 4, 3.0))
