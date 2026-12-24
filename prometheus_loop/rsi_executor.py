"""Adapter that runs one repository RSI cycle inside the durable loop supervisor."""
from __future__ import annotations
import os
from pathlib import Path
from typing import Any
from .durable import CycleLease
from prometheus_rsi.engine import RepositoryRSI

def run_cycle(lease: CycleLease) -> dict[str, Any]:
    repo=Path(os.getenv("PROMETHEUS_RSI_REPO", ".")).resolve()
    state=Path(os.getenv("PROMETHEUS_RSI_STATE_DIR", "data/rsi-state")).resolve()
    model=os.getenv("RSI_MODEL", "qwen2.5-coder:7b")
    provider=os.getenv("RSI_PROVIDER","ollama").strip().lower()
    if provider in {"openai_compatible","openai-compatible","llama.cpp","llamacpp"}:
        endpoint=os.getenv("RSI_API_BASE","http://127.0.0.1:8080/v1")
    else:
        endpoint=os.getenv("RSI_OLLAMA_URL", os.getenv("RSI_OLLAMA_HOST", os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")))
        if not endpoint.rstrip("/").endswith("/api/chat"):
            endpoint=endpoint.rstrip("/") + "/api/chat"
    engine=RepositoryRSI(repo,state,model,endpoint)
    try:
        result=engine.cycle()
        return {
            "loop_cycle_id": lease.cycle_id,
            "loop_sequence": lease.sequence,
            "rsi_status": result.get("status", "unknown"),
            "base_sha": result.get("base_sha"),
            "candidate_sha": result.get("candidate_sha"),
            "hypothesis": result.get("hypothesis"),
            "result": result,
        }
    finally:
        engine.memory.db.close()
