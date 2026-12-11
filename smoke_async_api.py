"""End-to-end acceptance test for the deployed asynchronous Experiment 002 API."""
from __future__ import annotations

import json
import os
import socket
import sys
import time
import urllib.error
import urllib.request

BASE = os.getenv("AGIX_API_BASE_URL", "https://agix-rsi-backend.onrender.com").rstrip("/")
START_DATE = os.getenv("AGIX_TEST_START_DATE", "2026-12-08")
END_DATE = os.getenv("AGIX_TEST_END_DATE", "2026-12-10")


def request(path: str, method: str = "GET", payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        BASE + path,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                body = response.read().decode()
                return json.loads(body) if body else {}
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")
            raise RuntimeError(f"{method} {path} returned HTTP {exc.code}: {detail}") from exc
        except (TimeoutError, socket.timeout, urllib.error.URLError) as exc:
            if attempt == 2:
                raise RuntimeError(f"{method} {path} failed after 3 network attempts: {exc}") from exc
            time.sleep(2 * (attempt + 1))


def main() -> int:
    health = request("/health")
    assert health.get("status") == "healthy", health
    status = request("/api/status")
    async_status = status.get("async_experiment_execution", {})
    assert async_status.get("enabled") is True, status
    assert async_status.get("storage") == "sqlite_local", async_status

    submitted = request(
        "/api/research/experiment-002/jobs",
        method="POST",
        payload={"start_date": START_DATE, "end_date": END_DATE},
    )
    job_id = submitted.get("job_id")
    assert job_id, submitted
    status_path = submitted.get("status_url")
    result_path = submitted.get("result_url")
    assert status_path and result_path, submitted
    print(f"Submitted Experiment 002 job: {job_id}", flush=True)

    deadline = time.time() + 300
    current = {}
    while time.time() < deadline:
        current = request(status_path)
        state = current.get("status")
        print(f"Job state: {state}", flush=True)
        if state in ("completed", "failed"):
            break
        time.sleep(3)
    else:
        raise TimeoutError(f"Job did not finish within 300 seconds: {current}")

    assert current.get("status") == "completed", current
    result_response = request(result_path)
    result = result_response.get("result", {})
    assert result_response.get("job_id") == job_id, result_response
    assert result.get("experiment_id") == "AGIX-RE-002", result
    assert result.get("finra_row_count", 0) > 0, result
    assert result.get("retrieved_finra_days", 0) >= 1, result
    assert result.get("evidence_level") == "DESCRIPTIVE_PUBLIC_DATA", result
    print(json.dumps({
        "job_id": job_id,
        "status": current["status"],
        "date_range": result.get("date_range"),
        "finra_row_count": result.get("finra_row_count"),
        "retrieved_finra_days": result.get("retrieved_finra_days"),
        "vix_status": result.get("volatility_context", {}).get("status"),
        "evidence_level": result.get("evidence_level"),
    }, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
