"""FastAPI routes for AGI-XAT. No adapter is enabled by default."""
from __future__ import annotations

import os
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .models import Budget
from .report import build_report
from .runner import XATRunner
from .storage import XATStore
from .tasks import list_tasks


router = APIRouter(prefix="/api/xat", tags=["AGI-XAT"])
_store = XATStore(os.getenv("AGIX_XAT_DB_PATH", "./data/agix_xat.sqlite3"))
_adapter = None


class RunRequest(BaseModel):
    seeds: list[int] = Field(default_factory=lambda: [11], min_length=1, max_length=20)
    mode: str = Field(default="baseline", pattern="^(baseline|learning|memory|tool_assisted|autonomous|adversarial|longitudinal)$")
    task_ids: list[str] | None = Field(default=None, max_length=100)
    budget: Budget = Field(default_factory=Budget)


def configure_adapter(adapter) -> None:
    """Install the real AGI-X runtime adapter during application composition."""
    global _adapter
    _adapter = adapter


@router.get("/tasks")
def get_tasks():
    return {"benchmark_id": "AGI-XAT", "version": "0.1.0", "tasks": list_tasks()}


@router.post("/runs", status_code=201)
async def create_run(request: RunRequest):
    if _adapter is None:
        raise HTTPException(
            status_code=503,
            detail="No AGI-XAT runtime adapter is configured; no capability test has been run.",
        )
    try:
        runner = XATRunner(_adapter, store=_store)
        record = await runner.run(
            seeds=request.seeds, mode=request.mode,
            budget=request.budget, selected_task_ids=request.task_ids,
        )
        return record.model_dump(mode="json")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/runs")
def list_runs(limit: int = 50):
    _store.initialize()
    return {"runs": _store.list(limit=limit)}


@router.get("/runs/{run_id}")
def get_run(run_id: str):
    record = _store.get(run_id)
    if record is None:
        raise HTTPException(status_code=404, detail="AGI-XAT run not found")
    return record.model_dump(mode="json")


@router.get("/runs/{run_id}/report")
def get_run_report(run_id: str):
    record = _store.get(run_id)
    if record is None:
        raise HTTPException(status_code=404, detail="AGI-XAT run not found")
    return build_report(record).model_dump(mode="json")
