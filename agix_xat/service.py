"""Standalone FastAPI service for AGI-XAT; independent of the RSI backend."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from .api import (
    configure_adapter_from_environment,
    router,
    start_job_worker,
    stop_job_worker,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_adapter_from_environment()
    await start_job_worker()
    try:
        yield
    finally:
        await stop_job_worker()


app = FastAPI(title="AGI-X Awakening Test", version="0.2.1", lifespan=lifespan)
app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "agix-xat", "version": "0.2.1"}


if __name__ == "__main__":
    import os
    import uvicorn

    uvicorn.run(
        "agix_xat.service:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=False,
    )
