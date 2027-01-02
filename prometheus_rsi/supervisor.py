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


class CampaignLedger:
    """Crash-safe, cross-invocation campaign counter stored in the state directory.

    A cycle is counted as completed only after its terminal record is committed.
    Started-but-unfinished cycles are retained as interrupted, never silently
    counted as completed. SQLite serializes concurrent supervisors.
    """
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = __import__("sqlite3").connect(path, timeout=30)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS campaign_cycles(
                sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                cycle_id TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                record_json TEXT NOT NULL
            )
        """)
        self.db.commit()

    def start(self, cycle_id: str, record: dict[str, Any]) -> int:
        with self.db:
            cur = self.db.execute(
                "INSERT INTO campaign_cycles(cycle_id,status,started_at,record_json) VALUES(?,?,?,?)",
                (cycle_id, "running", record["started_at"],
                 json.dumps(record, sort_keys=True, ensure_ascii=False)),
            )
            return int(cur.lastrowid)

    def finish(self, sequence: int, record: dict[str, Any]) -> None:
        with self.db:
            self.db.execute(
                "UPDATE campaign_cycles SET status=?, finished_at=?, record_json=? WHERE sequence=?",
                (str(record.get("status", "unknown")), record.get("finished_at"),
                 json.dumps(record, sort_keys=True, ensure_ascii=False), sequence),
            )

    def totals(self) -> dict[str, Any]:
        rows = self.db.execute(
            "SELECT status, COUNT(*) FROM campaign_cycles GROUP BY status"
        ).fetchall()
        counts = {str(status): int(n) for status, n in rows}
        total = sum(counts.values())
        completed = total - counts.get("running", 0)
        return {
            "global_attempts": total,
            "global_completed": completed,
            "global_interrupted_or_running": counts.get("running", 0),
            "global_status_counts": counts,
        }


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
    engine = RepositoryRSI(repo, state, args.model, args.ollama_url)
    ledger = CampaignLedger(state / "campaign-ledger.sqlite3")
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
        "head": git(repo, "rev-parse", "HEAD"), "model": args.model,
        "max_cycles": args.max_cycles, "max_runtime_seconds": args.max_runtime_seconds,
    }), flush=True)

    for local_index in range(1, args.max_cycles + 1):
        if stop["requested"]:
            final_reason = "graceful_stop_requested"
            break
        if time.time() - started >= args.max_runtime_seconds:
            final_reason = "runtime_budget_reached"
            break

        cycle_id = str(uuid.uuid4())
        cycle_started = time.time()
        record: dict[str, Any] = {
            "cycle_id": cycle_id,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "model": args.model,
        }
        sequence = ledger.start(cycle_id, record)
        record["sequence"] = sequence
        try:
            branch = git(repo, "branch", "--show-current")
            if branch != "research/prometheus-math-first":
                raise RuntimeError(f"Refusing to operate on unexpected branch: {branch}")
            git(repo, "fetch", "origin", "research/prometheus-math-first")
            git(repo, "reset", "--hard", "origin/research/prometheus-math-first")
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
                result = engine.cycle()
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
        ledger.finish(sequence, record)
        atomic_json(reports / f"cycle-{sequence:012d}-{cycle_id}.json", record)
        atomic_json(state / "latest-cycle.json", record)
        print(json.dumps({"event": "cycle_finished", **record}, ensure_ascii=False), flush=True)

        if args.max_consecutive_errors > 0 and consecutive_errors >= args.max_consecutive_errors:
            final_reason = "repeated_baseline_or_execution_failure"
            break
        if local_index < args.max_cycles and not stop["requested"]:
            remaining = args.max_runtime_seconds - (time.time() - started)
            # Recover from persistent failures without terminating the campaign
            # or hammering the same broken baseline every two minutes.
            delay = min(1800, args.idle_seconds * (2 ** min(consecutive_errors, 4)))
            if remaining > 0:
                time.sleep(min(delay, remaining))

    summary = {
        "event": "supervisor_finished",
        "reason": final_reason,
        "cycles_completed_this_invocation": sum(counts.values()),
        "status_counts_this_invocation": counts,
        **ledger.totals(),
        "elapsed_seconds": round(time.time() - started, 3),
        "ending_sha": git(repo, "rev-parse", "HEAD"),
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }
    atomic_json(state / "supervisor-summary.json", summary)
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    return 0 if final_reason in {"cycle_limit", "runtime_budget_reached", "graceful_stop_requested"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
