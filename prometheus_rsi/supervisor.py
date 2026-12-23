"""Bounded continuous supervisor for repository-level PROMETHEUS RSI."""
from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from prometheus_rsi.engine import RepositoryRSI


def git(repo: Path, *args: str) -> str:
    p = subprocess.run(["git", *args], cwd=repo, text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if p.returncode:
        raise RuntimeError(f"git {' '.join(args)} failed: {p.stderr[-2000:]}")
    return p.stdout.strip()


def atomic_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Bounded continuous PROMETHEUS RSI supervisor")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--state-dir", default=".rsi-state")
    parser.add_argument("--model", default=os.getenv("RSI_MODEL", "qwen2.5-coder:7b"))
    parser.add_argument("--ollama-url", default=os.getenv("RSI_OLLAMA_URL", "http://127.0.0.1:11434/api/chat"))
    parser.add_argument("--max-cycles", type=int, default=50)
    parser.add_argument("--max-runtime-seconds", type=int, default=19800)
    parser.add_argument("--idle-seconds", type=int, default=120)
    parser.add_argument("--max-consecutive-errors", type=int, default=3)
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    state = Path(args.state_dir).resolve()
    reports = state / "cycles"
    reports.mkdir(parents=True, exist_ok=True)
    candidate_branch = os.getenv("RSI_CANDIDATE_BRANCH", "rsi/prometheus-autonomy")
    engine = RepositoryRSI(repo, state, args.model, args.ollama_url)
    stop = {"requested": False}

    def request_stop(_signum: int, _frame: Any) -> None:
        stop["requested"] = True

    signal.signal(signal.SIGINT, request_stop)
    signal.signal(signal.SIGTERM, request_stop)

    started = time.time()
    consecutive_errors = 0
    counts: dict[str, int] = {}
    final_reason = "cycle_limit"
    print(json.dumps({
        "event": "supervisor_started", "branch": git(repo, "branch", "--show-current"),
        "candidate_branch": candidate_branch,
        "head": git(repo, "rev-parse", "HEAD"),
        "research_model": os.getenv("RSI_RESEARCH_MODEL", ""),
        "coder_model": os.getenv("RSI_CODER_MODEL", args.model),
        "max_cycles": args.max_cycles, "max_runtime_seconds": args.max_runtime_seconds,
    }), flush=True)

    for index in range(1, args.max_cycles + 1):
        if stop["requested"]:
            final_reason = "graceful_stop_requested"
            break
        if time.time() - started >= args.max_runtime_seconds:
            final_reason = "runtime_budget_reached"
            break

        cycle_id = str(uuid.uuid4())
        cycle_started = time.time()
        record: dict[str, Any] = {
            "cycle_id": cycle_id, "sequence": index,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "research_model": os.getenv("RSI_RESEARCH_MODEL", ""),
            "coder_model": os.getenv("RSI_CODER_MODEL", args.model),
        }
        try:
            branch = git(repo, "branch", "--show-current")
            if branch != candidate_branch:
                raise RuntimeError(f"Refusing to operate on unexpected branch: {branch}; expected {candidate_branch}")
            git(repo, "fetch", "origin", candidate_branch)
            git(repo, "reset", "--hard", f"origin/{candidate_branch}")
            base_sha = git(repo, "rev-parse", "HEAD")
            record["base_sha"] = base_sha

            # Baseline is checked before model proposal, including no-patch cycles.
            baseline = engine.sandbox_tests(repo)
            record["baseline_tests"] = baseline
            if baseline["returncode"] != 0:
                record["status"] = "baseline_failed"
                record["blocker_evidence"] = "Immutable baseline regression suite failed before proposal."
                engine.memory.record(base_sha=base_sha, hypothesis="Baseline health gate",
                                     baseline_tests=json.dumps(baseline), verdict="BASELINE_FAILED",
                                     critique="Supervisor halted this cycle before proposal.")
                consecutive_errors += 1
            else:
                result = engine.cycle(baseline=baseline)
                record["result"] = result
                record["status"] = result.get("status", "unknown")
                consecutive_errors = 0 if record["status"] in {
                    "candidate_pushed", "no_patch", "critic_rejected", "test_failed"
                } else consecutive_errors + 1

            record["ending_sha"] = git(repo, "rev-parse", "HEAD")
        except Exception as exc:
            record["status"] = "execution_error"
            record["error"] = f"{type(exc).__name__}: {exc}"
            consecutive_errors += 1

        record["duration_seconds"] = round(time.time() - cycle_started, 3)
        record["finished_at"] = datetime.now(timezone.utc).isoformat()
        counts[record["status"]] = counts.get(record["status"], 0) + 1
        atomic_json(reports / f"cycle-{index:04d}-{cycle_id}.json", record)
        atomic_json(state / "latest-cycle.json", record)
        print(json.dumps({"event": "cycle_finished", **record}, ensure_ascii=False), flush=True)

        if consecutive_errors >= args.max_consecutive_errors:
            final_reason = "repeated_baseline_or_execution_failure"
            break
        if index < args.max_cycles and not stop["requested"]:
            remaining = args.max_runtime_seconds - (time.time() - started)
            if remaining > 0:
                time.sleep(min(args.idle_seconds, remaining))

    summary = {
        "event": "supervisor_finished",
        "reason": final_reason,
        "cycles_completed": sum(counts.values()),
        "status_counts": counts,
        "elapsed_seconds": round(time.time() - started, 3),
        "ending_sha": git(repo, "rev-parse", "HEAD"),
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }
    atomic_json(state / "supervisor-summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    return 0 if final_reason in {"cycle_limit", "runtime_budget_reached", "graceful_stop_requested"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
