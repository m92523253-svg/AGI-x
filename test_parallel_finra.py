from datetime import date
import threading
import time

import agix_experiment_002 as re002


def test_parallel_finra_fetch_is_bounded_and_preserves_date_order(monkeypatch):
    lock = threading.Lock()
    active = 0
    peak = 0

    def fake_fetch(day):
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
        # Make later dates finish earlier to exercise ordered result assembly.
        time.sleep((5 - day.day) * 0.002)
        with lock:
            active -= 1
        return ([{"date": day.isoformat(), "symbol": "TEST"}],
                f"https://example.invalid/{day.isoformat()}", "a" * 64)

    monkeypatch.setattr(re002, "fetch_finra_day", fake_fetch)
    days = [date(2026, 12, day) for day in (1, 2, 3, 4, 5)]
    results = re002.fetch_finra_days(days, max_workers=2)

    assert [item[0] for item in results] == days
    assert peak <= 2
    assert peak >= 2


def test_parallel_finra_fetch_clamps_worker_limit(monkeypatch):
    calls = []

    def fake_fetch(day):
        calls.append(day)
        return [], "https://example.invalid", "b" * 64

    monkeypatch.setattr(re002, "fetch_finra_day", fake_fetch)
    days = [date(2026, 12, day) for day in range(1, 8)]
    results = re002.fetch_finra_days(days, max_workers=99)

    assert len(results) == len(days)
    assert calls and len(calls) == len(days)
