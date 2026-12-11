import app as api
from supabase_jobs import SupabaseExperimentManager


class FallbackManager:
    max_workers = 1
    max_outstanding = 5

    def __init__(self):
        self.started = False

    def start(self):
        self.started = True

    def stop(self):
        pass


def test_startup_falls_back_to_sqlite_when_supabase_is_unavailable(monkeypatch):
    supabase = SupabaseExperimentManager(
        execute=lambda start, end: {},
        url="https://example.supabase.co",
        secret_key="not-a-real-secret",
    )
    monkeypatch.setattr(
        supabase, "start",
        lambda: (_ for _ in ()).throw(ValueError("invalid configuration")),
    )
    fallback = FallbackManager()
    monkeypatch.setattr(api, "job_manager", supabase)
    monkeypatch.setattr(api, "_sqlite_job_manager", lambda: fallback)

    api.start_experiment_workers()

    assert api.job_manager is fallback
    assert fallback.started is True
