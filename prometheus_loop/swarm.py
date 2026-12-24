"""Bounded parallel specialist-lane scheduler for one durable research cycle."""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Any, Callable, Mapping

@dataclass(frozen=True)
class SwarmTask:
    task_id: str
    handler: Callable[[Mapping[str, Any]], Mapping[str, Any]]
    depends_on: tuple[str, ...] = ()

@dataclass(frozen=True)
class SwarmResult:
    status: str
    outputs: Mapping[str, Mapping[str, Any]]
    failures: Mapping[str, str]
    blocked: tuple[str, ...]

def run_swarm(tasks: tuple[SwarmTask, ...] | list[SwarmTask], *, context: Mapping[str, Any] | None = None,
              max_workers: int = 4) -> SwarmResult:
    """Run independent lanes concurrently; failed dependencies block descendants only."""
    if not 1 <= max_workers <= 32:
        raise ValueError("max_workers must be between 1 and 32")
    by_id = {task.task_id: task for task in tasks}
    if len(by_id) != len(tasks) or any(not key or len(key) > 100 for key in by_id):
        raise ValueError("task IDs must be unique non-empty strings")
    for task in tasks:
        if set(task.depends_on) - set(by_id) or task.task_id in task.depends_on:
            raise ValueError(f"invalid dependencies for task {task.task_id}")
    # Validate acyclicity before any handler is allowed to execute.
    remaining = {key: set(task.depends_on) for key, task in by_id.items()}
    visited = set()
    while remaining:
        ready = sorted(key for key, deps in remaining.items() if deps <= visited)
        if not ready:
            raise ValueError("swarm task graph contains a dependency cycle")
        visited.update(ready)
        for key in ready:
            del remaining[key]
    outputs: dict[str, Mapping[str, Any]] = {}
    failures: dict[str, str] = {}
    blocked: set[str] = set()
    pending = set(by_id)
    base = dict(context or {})
    with ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="prometheus-swarm") as pool:
        while pending:
            # Block descendants of failed or blocked tasks, without stopping unrelated lanes.
            newly_blocked = {key for key in pending if any(dep in failures or dep in blocked for dep in by_id[key].depends_on)}
            blocked.update(newly_blocked)
            pending.difference_update(newly_blocked)
            ready = sorted(key for key in pending if all(dep in outputs for dep in by_id[key].depends_on))
            if not ready:
                if pending:
                    raise RuntimeError("swarm scheduler made no progress")
                break
            futures = {pool.submit(by_id[key].handler, {**base, "dependencies": {d: outputs[d] for d in by_id[key].depends_on}}): key for key in ready}
            for future in as_completed(futures):
                key = futures[future]
                try:
                    value = future.result()
                    if not isinstance(value, Mapping):
                        raise TypeError("specialist handler must return a mapping")
                    outputs[key] = dict(value)
                except Exception as exc:
                    failures[key] = f"{type(exc).__name__}: {str(exc)[:1000]}"
            pending.difference_update(ready)
    status = "COMPLETED" if not failures and not blocked else ("FAILED" if failures else "PARTIAL")
    return SwarmResult(status, outputs, failures, tuple(sorted(blocked)))
