import logging
import os
from datetime import date
from fastapi import FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from agix_experiment_002 import (
    DataSourceError,
    fetch_sec_market_structure_quarter,
    run_experiment,
)
from async_jobs import AsyncExperimentManager, QueueFullError
from supabase_jobs import SupabaseExperimentManager

app = FastAPI(
    title="RSI Engine API",
    description="Backend API for the Recursive Self-Improvement research engine.",
    version="1.4.0"
)

origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)


class Experiment002Request(BaseModel):
    start_date: date = Field(description="First date to inspect (YYYY-MM-DD)")
    end_date: date = Field(description="Last date to inspect (YYYY-MM-DD)")


class SecMarketStructureRequest(BaseModel):
    year: int = Field(ge=2012, le=2100)
    quarter: int = Field(ge=1, le=4)
    symbols: list[str] = Field(min_length=1, max_length=25)


def _sqlite_job_manager():
    return AsyncExperimentManager(
        execute=run_experiment,
        max_workers=int(os.getenv("AGIX_JOB_WORKERS", "2")),
        max_outstanding=int(os.getenv("AGIX_JOB_MAX_OUTSTANDING", "20")),
    )


job_manager = (
    SupabaseExperimentManager(
        execute=run_experiment,
        max_workers=int(os.getenv("AGIX_JOB_WORKERS", "2")),
        max_outstanding=int(os.getenv("AGIX_JOB_MAX_OUTSTANDING", "20")),
    )
    if os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_SECRET_KEY")
    else _sqlite_job_manager()
)


@app.on_event("startup")
def start_experiment_workers():
    global job_manager
    try:
        job_manager.start()
    except Exception as exc:
        if not isinstance(job_manager, SupabaseExperimentManager):
            raise
        # A bad URL/key or temporarily unavailable Supabase must not take the
        # entire API offline. Use the documented local SQLite fallback instead.
        logging.getLogger("agix").warning(
            "Supabase job storage unavailable; falling back to local SQLite (%s)",
            type(exc).__name__,
        )
        job_manager = _sqlite_job_manager()
        job_manager.start()


@app.on_event("shutdown")
def stop_experiment_workers():
    job_manager.stop()


@app.get("/")
def root():
    return {"name": "RSI Engine API", "status": "online", "version": "1.4.0"}


@app.get("/health")
def health():
    return {"status": "healthy", "service": "rsi-backend"}


@app.get("/api/status")
def api_status():
    return {
        "engine": "RSI",
        "status": "initializing",
        "autonomous_execution": False,
        "async_experiment_execution": {
            "enabled": True,
            "worker_count": job_manager.max_workers,
            "max_outstanding_jobs": job_manager.max_outstanding,
            "storage": "supabase_postgres" if isinstance(job_manager, SupabaseExperimentManager) else "sqlite_local",
        },
        "available_experiments": ["AGIX-RE-001", "AGIX-RE-002"],
        "experiment_002_sources": ["FINRA_REG_SHO_DAILY", "CBOE_VIX_DAILY"],
        "experimental_sources": ["SEC_MIDAS_INDIVIDUAL_SECURITY"],
        "message": "Experiment 002 synchronous and asynchronous research endpoints are available."
    }


@app.post("/api/research/experiment-001")
def run_research_experiment_001():
    """Experiment 001: verify the sum of the first n odd numbers equals n squared."""
    results = []
    mismatches = []
    for n in range(1, 101):
        calculated_sum = sum(range(1, 2 * n, 2))
        expected_value = n ** 2
        passed = calculated_sum == expected_value
        result = {
            "n": n,
            "calculated_sum": calculated_sum,
            "expected_value": expected_value,
            "passed": passed
        }
        results.append(result)
        if not passed:
            mismatches.append(result)

    verified = len(mismatches) == 0
    return {
        "experiment_id": "AGIX-RE-001",
        "title": "Mathematical Pattern Discovery",
        "hypothesis": "The sum of the first n odd numbers equals n squared.",
        "method": "Python calculation for n values from 1 to 100.",
        "total_tests": len(results),
        "passed_tests": sum(r["passed"] for r in results),
        "failed_tests": len(mismatches),
        "verified": verified,
        "evidence_level": "NUMERICAL",
        "sample_results": results[:10],
        "mismatches": mismatches,
        "conclusion": (
            "All 100 numerical tests passed."
            if verified else "The hypothesis failed at one or more test values."
        )
    }


def _validate_async_request(request: Experiment002Request) -> None:
    if request.end_date < request.start_date:
        raise HTTPException(status_code=422, detail="end_date must be on or after start_date")
    if request.end_date > date.today():
        raise HTTPException(status_code=422, detail="end_date cannot be in the future")
    if (request.end_date - request.start_date).days > 13:
        raise HTTPException(status_code=422, detail="A single FINRA run is limited to a 14-calendar-day window")


@app.post("/api/research/experiment-002/jobs", status_code=202)
def submit_experiment_002_job(request: Experiment002Request, response: Response):
    """Queue Experiment 002 and return immediately with a durable job identifier."""
    _validate_async_request(request)
    try:
        job = job_manager.submit(request.start_date, request.end_date)
    except QueueFullError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    response.headers["Location"] = f"/api/research/experiment-002/jobs/{job['job_id']}"
    return {
        "job_id": job["job_id"],
        "experiment_id": "AGIX-RE-002",
        "status": job["status"],
        "status_url": f"/api/research/experiment-002/jobs/{job['job_id']}",
        "result_url": f"/api/research/experiment-002/jobs/{job['job_id']}/result",
        "created_at": job["created_at"],
    }


@app.get("/api/research/experiment-002/jobs/{job_id}")
def get_experiment_002_job(job_id: str):
    """Inspect durable job status; completed jobs include their persisted result."""
    job = job_manager.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Experiment job not found")
    return job


@app.get("/api/research/experiment-002/jobs/{job_id}/result")
def get_experiment_002_job_result(job_id: str):
    """Retrieve the persisted result for a completed experiment job."""
    job = job_manager.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Experiment job not found")
    if job["status"] in ("queued", "running"):
        raise HTTPException(status_code=409, detail="Experiment job has not completed")
    if job["status"] == "failed":
        raise HTTPException(status_code=422, detail=job["error"] or "Experiment job failed")
    return {
        "job_id": job["job_id"],
        "experiment_id": job["experiment_id"],
        "completed_at": job["completed_at"],
        "result": job["result"],
    }


@app.post("/api/research/experiment-002")
def run_research_experiment_002(request: Experiment002Request):
    """Legacy synchronous route retained for compatibility."""
    try:
        return run_experiment(request.start_date, request.end_date)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except DataSourceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/research/experiment-002/sec-market-structure")
def run_experiment_002_sec(request: SecMarketStructureRequest):
    """Fetch SEC MIDAS quarterly market-activity context for selected tickers."""
    try:
        return fetch_sec_market_structure_quarter(
            request.year, request.quarter, request.symbols
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except DataSourceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
