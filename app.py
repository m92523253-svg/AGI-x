import os
from datetime import date
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from agix_experiment_002 import DataSourceError, run_experiment

app = FastAPI(
    title="RSI Engine API",
    description="Backend API for the Recursive Self-Improvement research engine.",
    version="1.1.0"
)

# Configure permitted frontend origins through an environment variable.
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


@app.get("/")
def root():
    return {
        "name": "RSI Engine API",
        "status": "online",
        "version": "1.1.0"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "rsi-backend"
    }


@app.get("/api/status")
def api_status():
    return {
        "engine": "RSI",
        "status": "initializing",
        "autonomous_execution": False,
        "available_experiments": ["AGIX-RE-001", "AGIX-RE-002"],
        "message": "Experiment 002 public-data research endpoint is available."
    }


@app.post("/api/research/experiment-001")
def run_research_experiment_001():
    """
    Research Experiment 001:
    Verify that the sum of the first n odd numbers equals n squared.
    """
    results = []
    mismatches = []

    for n in range(1, 101):
        odd_numbers = list(range(1, 2 * n, 2))
        calculated_sum = sum(odd_numbers)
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
            if verified
            else "The hypothesis failed at one or more test values."
        )
    }


@app.post("/api/research/experiment-002")
def run_research_experiment_002(request: Experiment002Request):
    """Run the bounded, read-only FINRA public-data study."""
    try:
        return run_experiment(request.start_date, request.end_date)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except DataSourceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
