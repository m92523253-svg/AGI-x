from datetime import date
import time

import pytest

from async_jobs import AsyncExperimentManager, QueueFullError


def test_job_is_persisted_and_result_survives_manager_restart(tmp_path):
    db_path = str(tmp_path / "jobs.sqlite3")
    calls = []

    def execute(start, end):
        calls.append((start, end))
        return {"finra_row_count": 7, "source_hashes": ["a" * 64]}

    first = AsyncExperimentManager(execute, db_path=db_path, max_workers=1)
    first.start()
    try:
        submitted = first.submit(date(2026, 12, 8), date(2026, 12, 10))
        assert submitted["status"] == "queued"
        deadline = time.time() + 5
        current = first.get(submitted["job_id"])
        while current["status"] not in ("completed", "failed") and time.time() < deadline:
            time.sleep(0.02)
            current = first.get(submitted["job_id"])
        assert current["status"] == "completed"
        assert current["result"]["finra_row_count"] == 7
    finally:
        first.stop()

    second = AsyncExperimentManager(execute, db_path=db_path, max_workers=1)
    persisted = second.get(submitted["job_id"])
    assert persisted["status"] == "completed"
    assert persisted["result"]["source_hashes"] == ["a" * 64]
    assert len(calls) == 1


def test_outstanding_job_limit_is_enforced(tmp_path):
    manager = AsyncExperimentManager(
        lambda start, end: {}, db_path=str(tmp_path / "bounded.sqlite3"),
        max_workers=1, max_outstanding=1,
    )
    first = manager.submit(date(2026, 12, 8), date(2026, 12, 8))
    assert first["status"] == "queued"
    with pytest.raises(QueueFullError):
        manager.submit(date(2026, 12, 9), date(2026, 12, 9))


def test_running_job_is_requeued_after_restart(tmp_path):
    db_path = str(tmp_path / "recovery.sqlite3")
    manager = AsyncExperimentManager(lambda start, end: {}, db_path=db_path)
    job = manager.submit(date(2026, 12, 8), date(2026, 12, 8))
    with manager._connect() as db:
        db.execute(
            "UPDATE experiment_jobs SET status='running', started_at='crashed' "
            "WHERE job_id=?", (job["job_id"],)
        )
    manager.initialize(recover_running=True)
    recovered = manager.get(job["job_id"])
    assert recovered["status"] == "queued"
    assert recovered["started_at"] is None


def test_async_http_api_returns_job_id_then_persisted_result(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    import app as api

    manager = AsyncExperimentManager(
        lambda start, end: {
            "date_range": {"start": start.isoformat(), "end": end.isoformat()},
            "finra_row_count": 12,
        },
        db_path=str(tmp_path / "api-jobs.sqlite3"),
        max_workers=1,
    )
    monkeypatch.setattr(api, "job_manager", manager)
    today = date.today().isoformat()

    with TestClient(api.app) as client:
        submitted = client.post(
            "/api/research/experiment-002/jobs",
            json={"start_date": today, "end_date": today},
        )
        assert submitted.status_code == 202
        body = submitted.json()
        assert body["job_id"]
        assert body["status_url"].endswith(body["job_id"])

        deadline = time.time() + 5
        status = client.get(body["status_url"])
        while status.json()["status"] not in ("completed", "failed") and time.time() < deadline:
            time.sleep(0.02)
            status = client.get(body["status_url"])
        assert status.json()["status"] == "completed"

        result = client.get(body["result_url"])
        assert result.status_code == 200
        assert result.json()["result"]["finra_row_count"] == 12
