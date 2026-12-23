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
        lambda start, end: {},
        db_path=str(tmp_path / "bounded.sqlite3"),
        max_workers=1,
        max_outstanding=1,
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
            "UPDATE experiment_jobs SET status='running', started_at='crashed' WHERE job_id=?",
            (job["job_id"],),
        )

    manager.initialize(recover_running=True)
    recovered = manager.get(job["job_id"])
    assert recovered["status"] == "queued"
    assert recovered["started_at"] is None
    assert recovered["lease_token"] == 1


def test_stale_worker_cannot_commit_after_recovery(tmp_path):
    manager = AsyncExperimentManager(
        lambda start, end: {},
        db_path=str(tmp_path / "fencing.sqlite3"),
        max_workers=1,
    )
    job = manager.submit(date(2026, 12, 8), date(2026, 12, 8))
    first_claim = manager._claim_next()
    assert first_claim is not None
    job_id, stale_token = first_claim
    assert job_id == job["job_id"]

    # Simulate a restart/recovery while the original worker is still alive.
    manager.initialize(recover_running=True)
    replacement_claim = manager._claim_next()
    assert replacement_claim is not None
    _, current_token = replacement_claim
    assert current_token > stale_token

    assert manager._finish(
        job_id, "completed", stale_token, result={"owner": "stale"}
    ) is False
    current = manager.get(job_id)
    assert current["status"] == "running"
    assert current["result"] is None

    assert manager._finish(
        job_id, "completed", current_token, result={"owner": "current"}
    ) is True
    final = manager.get(job_id)
    assert final["status"] == "completed"
    assert final["result"] == {"owner": "current"}

    with manager._connect() as db:
        events = db.execute(
            "SELECT event_type FROM experiment_job_events WHERE job_id=? ORDER BY created_at",
            (job_id,),
        ).fetchall()
    assert "STALE_FINISH_REJECTED" in [row["event_type"] for row in events]


def test_only_one_worker_can_claim_a_queued_job(tmp_path):
    manager = AsyncExperimentManager(
        lambda start, end: {},
        db_path=str(tmp_path / "claim.sqlite3"),
        max_workers=1,
    )
    manager.submit(date(2026, 12, 8), date(2026, 12, 8))
    first = manager._claim_next()
    second = manager._claim_next()
    assert first is not None
    assert second is None



def test_job_cannot_be_marked_completed_without_valid_result(tmp_path):
    manager = AsyncExperimentManager(
        lambda start, end: None,
        db_path=str(tmp_path / "invalid-result.sqlite3"),
        max_workers=1,
    )
    job = manager.submit(date(2026, 12, 8), date(2026, 12, 8))
    claim = manager._claim_next()
    assert claim is not None
    job_id, lease_token = claim
    with pytest.raises(ValueError, match="requires a JSON object"):
        manager._finish(job_id, "completed", lease_token, result=None)
    assert manager._finish(
        job_id, "failed", lease_token, error="invalid result"
    ) is True
    assert manager.get(job_id)["status"] == "failed"
