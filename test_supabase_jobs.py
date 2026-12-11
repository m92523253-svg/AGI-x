from datetime import date

from supabase_jobs import SupabaseExperimentManager


def manager():
    return SupabaseExperimentManager(
        execute=lambda start, end: {"days": (end - start).days + 1},
        url="https://example.supabase.co",
        secret_key="test-secret",
        max_workers=1,
        max_outstanding=2,
    )


def test_supabase_manager_counts_exact_outstanding_jobs(monkeypatch):
    item = manager()
    monkeypatch.setattr(item, "_request", lambda *a, **k: (None, {"Content-Range": "0-0/2"}))
    assert item._outstanding_count() == 2


def test_supabase_manager_requires_exact_count():
    item = manager()
    item._request = lambda *a, **k: (None, {})
    try:
        item._outstanding_count()
    except RuntimeError as exc:
        assert "exact outstanding-job count" in str(exc)
    else:
        raise AssertionError("expected a missing count to fail closed")


def test_supabase_manager_maps_persisted_job(monkeypatch):
    item = manager()
    monkeypatch.setattr(item, "_request", lambda *a, **k: ([{
        "job_id": "00000000-0000-0000-0000-000000000001",
        "request": {"start_date": "2026-12-08", "end_date": "2026-12-10"},
        "status": "completed",
        "created_at": "2026-12-11T00:00:00Z",
        "updated_at": "2026-12-11T00:01:00Z",
        "completed_at": "2026-12-11T00:01:00Z",
        "result": {"records": 12},
        "error": None,
        "attempt_count": 1,
    }], {}))
    job = item.get("00000000-0000-0000-0000-000000000001")
    assert job["experiment_id"] == "AGIX-RE-002"
    assert job["status"] == "completed"
    assert job["result"] == {"records": 12}
