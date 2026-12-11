"""Standalone AGI-XAT service; independent of Task 002 and Render."""
from fastapi import FastAPI
from .api import configure_adapter_from_environment, router, start_job_worker, stop_job_worker

app = FastAPI(
    title="AGI-X Awakening Test",
    description="Reproducible, evidence-based AGI-X capability evaluation service.",
    version="0.2.0",
)
app.include_router(router)

@app.on_event("startup")
async def configure_live_runtime():
    configure_adapter_from_environment()
    await start_job_worker()


@app.on_event("shutdown")
async def stop_runtime_worker():
    await stop_job_worker()

@app.get("/health")
def health():
    return {"status": "healthy", "service": "agix-xat", "version": "0.2.0"}
