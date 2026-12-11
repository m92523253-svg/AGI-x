"""Standalone AGI-XAT service; independent of Task 002 and Render."""
from fastapi import FastAPI
from .api import configure_adapter_from_environment, router

app = FastAPI(
    title="AGI-X Awakening Test",
    description="Reproducible, evidence-based AGI-X capability evaluation service.",
    version="0.2.0",
)
app.include_router(router)

@app.on_event("startup")
def configure_live_runtime():
    configure_adapter_from_environment()

@app.get("/health")
def health():
    return {"status": "healthy", "service": "agix-xat", "version": "0.2.0"}
