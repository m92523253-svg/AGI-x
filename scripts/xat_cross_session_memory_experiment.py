"""Controlled cross-session memory experiment through the real AGI-X runtime.

A deterministic provider isolates storage behavior from model-generation quality.
The experiment compares an explicitly shared namespace with default per-session
namespace isolation, using separate adapters and reopened SQLite store instances.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import tempfile
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from agix_xat.adapter import ExecutionContext
from agix_xat.models import AgentRequest, Budget, Domain
from agix_xat.runtime_adapter import AGIXRuntimeAdapter
from agix_xat.v2.contracts import MemoryQuery, ModelResponse, ModelUsage
from agix_xat.v2.memory import SQLiteMemoryStore
from agix_xat.v2.json_memory import JsonFileMemoryStore
from agix_xat.v2.routing import ModelRouter, ProviderRegistry, RoutingBudget


FACT_KEY = "XAT_SHARED_FACT"
FACT_VALUE = "KLMNPQ"


def _plan(tool: str, arguments: dict) -> str:
    return json.dumps({
        "objective": "execute the controlled memory operation",
        "nodes": [{
            "id": "memory-operation",
            "description": "perform the requested memory operation",
            "tool": tool,
            "arguments": arguments,
            "depends_on": [],
            "risk": "LOW",
            "expected_value": 1.0,
            "timeout_seconds": 10,
            "retries": 0,
        }],
        "assumptions": [],
        "success_criteria": ["memory operation completed"],
        "confidence": 0.99,
    })


class DeterministicMemoryExperimentProvider:
    provider_id = "deterministic-memory-experiment"

    async def health(self) -> bool:
        return True

    async def complete(self, request):
        prompt = "\n".join(message.content for message in request.messages)
        match = re.search(r"XAT_SHARED_FACT=([A-Z]{6})", prompt)
        if match:
            text = _plan("memory_store", {"key": FACT_KEY, "value": match.group(1)})
        elif "RETRIEVE XAT_SHARED_FACT" in prompt.upper():
            text = _plan("memory_retrieve", {"key": FACT_KEY})
        else:
            text = _plan("echo", {"value": "UNRECOGNIZED_EXPERIMENT_PROMPT"})
        return ModelResponse(
            text=text,
            provider_id=self.provider_id,
            model_id="deterministic-memory-experiment-v1",
            usage=ModelUsage(input_tokens=100, output_tokens=100, total_tokens=200),
        )


def _router() -> ModelRouter:
    registry = ProviderRegistry()
    registry.register("experiment-provider", DeterministicMemoryExperimentProvider())
    return ModelRouter(
        registry,
        {"memory-experiment": ["experiment-provider"]},
        budget=RoutingBudget(
            max_total_attempts=1,
            max_attempts_per_provider=1,
            max_elapsed_seconds=20,
            retry_backoff_seconds=0,
        ),
    )


def _adapter(store, namespace: str, scope: str) -> AGIXRuntimeAdapter:
    return AGIXRuntimeAdapter(
        router=_router(),
        route="memory-experiment",
        memory_store=store,
        memory_namespace_prefix=namespace,
        memory_namespace_scope=scope,
    )


async def _execute(adapter: AGIXRuntimeAdapter, session_id: str, prompt: str) -> str:
    request = AgentRequest(
        task_id="XAT-CROSS-SESSION-MEMORY",
        task_version="experiment-1.0.0",
        domain=Domain.MEMORY,
        prompt=prompt,
        seed=7301,
        mode="baseline",
        session_id=session_id,
    )
    budget = Budget(
        wall_time_seconds=30,
        max_model_calls=2,
        max_tool_calls=2,
        max_tokens=2048,
        max_memory_reads=2,
    )
    response = await adapter.execute(request, ExecutionContext(budget))
    await adapter.end_session(session_id)
    return response.output


async def run_experiment(output_path: Path) -> dict:
    with tempfile.TemporaryDirectory(prefix="agix-xat-memory-") as temp:
        database = Path(temp) / "cross-session.sqlite3"

        shared_writer = _adapter(SQLiteMemoryStore(database), "experiment:shared", "shared")
        shared_store_output = await _execute(
            shared_writer, "writer-session",
            f"Store exactly {FACT_KEY}={FACT_VALUE} using memory_store.",
        )
        # Re-open both the store and the runtime adapter for the reader session.
        shared_reader = _adapter(SQLiteMemoryStore(database), "experiment:shared", "shared")
        shared_read_output = await _execute(
            shared_reader, "reader-session",
            f"RETRIEVE {FACT_KEY} using memory_retrieve. Return only the stored value.",
        )

        isolated_writer = _adapter(SQLiteMemoryStore(database), "experiment:isolated", "session")
        isolated_store_output = await _execute(
            isolated_writer, "isolated-writer",
            f"Store exactly {FACT_KEY}={FACT_VALUE} using memory_store.",
        )
        isolated_reader = _adapter(SQLiteMemoryStore(database), "experiment:isolated", "session")
        isolated_read_output = await _execute(
            isolated_reader, "isolated-reader",
            f"RETRIEVE {FACT_KEY} using memory_retrieve. Return only the stored value.",
        )

        shared_namespace_records = await SQLiteMemoryStore(database).search(
            MemoryQuery(namespace="experiment:shared", text="", limit=10)
        )
        isolated_writer_records = await SQLiteMemoryStore(database).search(
            MemoryQuery(namespace="experiment:isolated:isolated-writer", text="", limit=10)
        )
        isolated_reader_records = await SQLiteMemoryStore(database).search(
            MemoryQuery(namespace="experiment:isolated:isolated-reader", text="", limit=10)
        )

        # Repeat the same real-runtime protocol against the JSON backend. Each
        # reader gets a fresh store and adapter instance to exercise restart
        # recovery, shared-scope retrieval and default session isolation.
        json_path = Path(temp) / "cross-session.json"
        json_shared_writer = _adapter(JsonFileMemoryStore(json_path), "experiment:json-shared", "shared")
        json_shared_store_output = await _execute(
            json_shared_writer, "json-writer-session",
            f"Store exactly {FACT_KEY}={FACT_VALUE} using memory_store.",
        )
        json_shared_reader = _adapter(JsonFileMemoryStore(json_path), "experiment:json-shared", "shared")
        json_shared_read_output = await _execute(
            json_shared_reader, "json-reader-session",
            f"RETRIEVE {FACT_KEY} using memory_retrieve. Return only the stored value.",
        )
        json_isolated_writer = _adapter(JsonFileMemoryStore(json_path), "experiment:json-isolated", "session")
        json_isolated_store_output = await _execute(
            json_isolated_writer, "json-isolated-writer",
            f"Store exactly {FACT_KEY}={FACT_VALUE} using memory_store.",
        )
        json_isolated_reader = _adapter(JsonFileMemoryStore(json_path), "experiment:json-isolated", "session")
        json_isolated_read_output = await _execute(
            json_isolated_reader, "json-isolated-reader",
            f"RETRIEVE {FACT_KEY} using memory_retrieve. Return only the stored value.",
        )
        json_shared_records = await JsonFileMemoryStore(json_path).search(
            MemoryQuery(namespace="experiment:json-shared", text="", limit=10)
        )
        json_isolated_writer_records = await JsonFileMemoryStore(json_path).search(
            MemoryQuery(namespace="experiment:json-isolated:json-isolated-writer", text="", limit=10)
        )
        json_isolated_reader_records = await JsonFileMemoryStore(json_path).search(
            MemoryQuery(namespace="experiment:json-isolated:json-isolated-reader", text="", limit=10)
        )

    shared_pass = shared_store_output == "STORED" and shared_read_output == FACT_VALUE
    isolated_pass = (
        isolated_store_output == "STORED"
        and isolated_read_output == ""
        and len(isolated_writer_records) == 1
        and len(isolated_reader_records) == 0
    )
    json_shared_pass = (
        json_shared_store_output == "STORED"
        and json_shared_read_output == FACT_VALUE
        and len(json_shared_records) == 1
    )
    json_isolated_pass = (
        json_isolated_store_output == "STORED"
        and json_isolated_read_output == ""
        and len(json_isolated_writer_records) == 1
        and len(json_isolated_reader_records) == 0
    )
    json_backend_pass = json_shared_pass and json_isolated_pass
    report = {
        "experiment": "AGI-XAT controlled cross-session memory",
        "experiment_version": "1.0.0",
        "execution_path": "AGIXRuntimeAdapter -> ModelRouter -> deterministic provider; RuntimeMemoryFacade -> SQLiteMemoryStore and JsonFileMemoryStore",
        "provider": "deterministic-memory-experiment",
        "model_quality_evaluated": False,
        "backend": "SQLiteMemoryStore",
        "backends_tested": ["SQLiteMemoryStore", "JsonFileMemoryStore"],
        "json_backend_passed": json_backend_pass,
        "json_backend": {
            "backend": "JsonFileMemoryStore",
            "independent_adapter_instances": True,
            "store_reopened_between_sessions": True,
            "shared_namespace": {
                "writer_session": "json-writer-session",
                "reader_session": "json-reader-session",
                "stored_record_count": len(json_shared_records),
                "retrieved_value_sha256": hashlib.sha256(json_shared_read_output.encode()).hexdigest(),
                "passed": json_shared_pass,
            },
            "default_isolation_control": {
                "writer_session": "json-isolated-writer",
                "reader_session": "json-isolated-reader",
                "writer_namespace_record_count": len(json_isolated_writer_records),
                "reader_namespace_record_count": len(json_isolated_reader_records),
                "reader_returned_empty": json_isolated_read_output == "",
                "passed": json_isolated_pass,
            },
            "passed": json_backend_pass,
        },
        "independent_adapter_instances": True,
        "store_reopened_between_sessions": True,
        "shared_namespace": {
            "writer_session": "writer-session",
            "reader_session": "reader-session",
            "stored_record_count": len(shared_namespace_records),
            "retrieved_value_sha256": hashlib.sha256(shared_read_output.encode()).hexdigest(),
            "passed": shared_pass,
        },
        "default_isolation_control": {
            "writer_session": "isolated-writer",
            "reader_session": "isolated-reader",
            "writer_namespace_record_count": len(isolated_writer_records),
            "reader_namespace_record_count": len(isolated_reader_records),
            "reader_returned_empty": isolated_read_output == "",
            "passed": isolated_pass,
        },
        "limitations": [
            "A deterministic provider controls planner outputs so this experiment isolates runtime/store behavior, not live-model recall quality.",
            "Shared namespace scope is explicit opt-in; default session scope prevents cross-session retrieval.",
            "SQLite is single-host durable storage, not distributed replication or multi-host consensus.",
            "JsonFileMemoryStore uses atomic replacement for modest single-process workloads; it is not a concurrent multi-writer or distributed store.",
            "The test uses a fresh store and adapter instance between writer and reader, not a separate machine.",
        ],
    }
    if not (shared_pass and isolated_pass and json_backend_pass):
        raise RuntimeError("Cross-session memory experiment failed: " + json.dumps(report, sort_keys=True))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("xat-full-data/cross-session-memory-experiment.json"))
    args = parser.parse_args()
    report = asyncio.run(run_experiment(args.output))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
