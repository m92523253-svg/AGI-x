"""Run AGI-XAT from a local or CI environment."""
from __future__ import annotations

import argparse
import asyncio
import json
import os

from .api import configure_adapter_from_environment, get_adapter, get_memory_manager
from .kernel import CognitiveKernel
from .models import Budget
from .report import build_report
from .storage import XATStore


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the AGI-X Awakening Test baseline suite.")
    parser.add_argument("--seed", type=int, action="append", dest="seeds")
    parser.add_argument("--task-id", action="append", dest="task_ids")
    parser.add_argument("--wall-time", type=float, default=60.0)
    parser.add_argument("--model-calls", type=int, default=8)
    parser.add_argument("--tool-calls", type=int, default=8)
    parser.add_argument("--tokens", type=int, default=12000)
    parser.add_argument("--max-concurrency", type=int, default=1)
    args = parser.parse_args()

    if not configure_adapter_from_environment():
        raise SystemExit(
            "AGI-XAT live adapter is not configured. Set AGIX_XAT_MODEL_PROVIDER, "
            "AGIX_XAT_MODEL and the selected provider's credentials, or use Ollama."
        )
    adapter = get_adapter()
    if adapter is None:
        raise SystemExit("AGI-XAT adapter configuration failed; inspect service logs.")

    budget = Budget(
        wall_time_seconds=args.wall_time,
        max_model_calls=args.model_calls,
        max_tool_calls=args.tool_calls,
        max_tokens=args.tokens,
    )
    store = XATStore(os.getenv("AGIX_XAT_DB_PATH", "./data/agix_xat.sqlite3"))
    kernel = CognitiveKernel(
        store,
        memory_manager=get_memory_manager(),
        max_concurrency=args.max_concurrency,
    )
    result = asyncio.run(kernel.run(
        adapter,
        seeds=args.seeds or [11],
        budget=budget,
        selected_task_ids=args.task_ids,
    ))
    record = result.run
    report = build_report(record)
    print(json.dumps({
        "run": record.model_dump(mode="json"),
        "report": report.model_dump(mode="json"),
    }, indent=2, sort_keys=True))
    return 0 if record.status.value == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
