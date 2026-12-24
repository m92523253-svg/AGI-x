"""Repository-level RSI driver for PROMETHEUS.

One bounded cycle proposes a patch, applies it in a detached worktree, runs the
baseline and candidate suites in a network-disabled Docker sandbox, requests a
separate adversarial critique, and pushes accepted changes only to the RSI
candidate branch. It never merges or deploys candidate code.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from prometheus_rsi.swarm import run_specialist_swarm
from prometheus_rsi.providers import create_client

ALLOWED_FILES = {
    "RSI_ENGINE.py", "async_jobs.py", "prometheus_engine/app.py",
    "prometheus_engine/math_api.py", "prometheus_engine/router.py",
    "prometheus_math/__init__.py", "prometheus_math/exact.py",
    "prometheus_math/linear_algebra.py", "prometheus_math/symbolic.py", "prometheus_math/bruteforce.py",
    "prometheus_learning/__init__.py", "prometheus_learning/api.py",
    "prometheus_learning/compat.py", "prometheus_learning/mechanisms.py",
    "prometheus_learning/registry.py", "prometheus_learning/synthesis.py",
    "prometheus_learning/csg_bridge.py", "prometheus_learning/smt.py",
    "prometheus_loop/__init__.py", "prometheus_loop/durable.py",
    "prometheus_loop/swarm.py", "prometheus_loop/rsi_executor.py",
    "agix_xat/__init__.py", "agix_xat/adapter.py", "agix_xat/models.py",
    "agix_xat/prometheus/__init__.py", "agix_xat/prometheus/adversarial.py",
    "agix_xat/prometheus/composition.py", "agix_xat/prometheus/discovery.py",
    "agix_xat/prometheus/experimentalist.py", "agix_xat/prometheus/falsifier.py",
    "agix_xat/prometheus/genomes.py", "agix_xat/prometheus/identifiability.py",
    "agix_xat/prometheus/mechanisms.py", "agix_xat/prometheus/recombination_experiment.py",
    "agix_xat/prometheus/swarm.py", "agix_xat/prometheus/transfer.py",
    "agix_xat/prometheus/worlds.py",
}
TEST_COMMAND = [
    "python", "-m", "pytest", "-q", "-p", "no:cacheprovider",
    "prometheus_engine/test_engine.py", "test_async_jobs.py", "prometheus_rsi/test_engine.py", "prometheus_rsi/generated_tests",
    "tests/test_prometheus_math_exact.py", "tests/test_prometheus_math_smt.py", "tests/test_prometheus_bruteforce.py",
    "tests/test_prometheus_math_symbolic.py", "tests/test_prometheus_math_linear_algebra.py",
    "tests/test_prometheus_router.py", "tests/test_prometheus_learning.py",
    "prometheus_learning/test_api.py", "tests/test_prometheus_csg_bridge.py", "tests/test_prometheus_rsi_executor.py", "tests/test_prometheus_rsi_swarm.py", "tests/test_prometheus_rsi_providers.py", "tests/test_prometheus_loop.py", "tests/test_prometheus_loop_properties.py",
    "tests/test_prometheus_swarm.py",
    "tests/test_xat_prometheus_adversarial.py", "tests/test_xat_prometheus_composition.py",
    "tests/test_xat_prometheus_discovery.py", "tests/test_xat_prometheus_end_to_end.py",
    "tests/test_xat_prometheus_experimentalist.py", "tests/test_xat_prometheus_falsifier.py",
    "tests/test_xat_prometheus_genomes.py", "tests/test_xat_prometheus_identifiability.py",
    "tests/test_xat_prometheus_mechanisms.py", "tests/test_xat_prometheus_recombination.py",
    "tests/test_xat_prometheus_swarm.py", "tests/test_xat_prometheus_transfer.py",
    "tests/test_xat_prometheus_worlds.py",
]
MAX_CONTEXT_CHARS = 14000
MAX_PATCH_CHARS = 8000
CONTEXT_FILES = [
    "agix_xat/prometheus/mechanisms.py", "agix_xat/prometheus/genomes.py",
    "agix_xat/prometheus/composition.py", "agix_xat/prometheus/identifiability.py",
    "agix_xat/prometheus/discovery.py", "agix_xat/prometheus/falsifier.py",
    "agix_xat/prometheus/transfer.py", "agix_xat/prometheus/swarm.py",
    "prometheus_learning/csg_bridge.py", "prometheus_learning/smt.py", "prometheus_learning/api.py",
    "prometheus_learning/mechanisms.py", "prometheus_learning/registry.py",
    "prometheus_learning/synthesis.py", "prometheus_engine/app.py",
    "prometheus_engine/math_api.py", "prometheus_engine/router.py",
    "prometheus_math/exact.py", "prometheus_math/symbolic.py",
    "prometheus_loop/durable.py", "prometheus_loop/swarm.py", "prometheus_loop/rsi_executor.py",
    "prometheus_rsi/swarm.py", "prometheus_rsi/providers.py", "PrometheusFormal.lean",
    "prometheus_engine/test_engine.py", "test_async_jobs.py",
    "tests/test_prometheus_learning.py", "RSI_ENGINE.py",
]
SANDBOX_IMAGE = os.getenv("RSI_SANDBOX_IMAGE", "prometheus-rsi-sandbox:latest")


def run(cmd: list[str], cwd: Path | None = None, timeout: int = 1200) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd, cwd=str(cwd) if cwd else None, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout,
        check=False,
    )


class CycleMemory:
    def __init__(self, path: Path, max_swarm_rows: int | None = None):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=NORMAL")
        self.max_swarm_rows = max(15, int(max_swarm_rows if max_swarm_rows is not None else os.getenv("RSI_SWARM_REPORT_RETENTION", "150000")))
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS cycles(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                base_sha TEXT NOT NULL,
                candidate_sha TEXT,
                hypothesis TEXT NOT NULL,
                patch_sha256 TEXT,
                baseline_tests TEXT,
                candidate_tests TEXT,
                critique TEXT,
                verdict TEXT NOT NULL,
                created_at REAL NOT NULL
            )
        """)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS swarm_reports(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                base_sha TEXT NOT NULL,
                role TEXT NOT NULL,
                report_json TEXT NOT NULL,
                failure TEXT,
                created_at REAL NOT NULL
            )
        """)
        self.db.commit()

    def record_swarm(self, *, base_sha: str, reports: dict[str, Any]) -> None:
        outputs = reports.get("outputs", {})
        failures = reports.get("failures", {})
        for role in sorted(set(outputs) | set(failures)):
            self.db.execute(
                "INSERT INTO swarm_reports(base_sha,role,report_json,failure,created_at) VALUES(?,?,?,?,?)",
                (base_sha, role, json.dumps(outputs.get(role, {}), ensure_ascii=False, sort_keys=True),
                 str(failures[role])[:1000] if role in failures else None, time.time()),
            )
        count = self.db.execute("SELECT COUNT(*) FROM swarm_reports").fetchone()[0]
        if count > self.max_swarm_rows:
            cutoff = self.db.execute(
                "SELECT id FROM swarm_reports ORDER BY id DESC LIMIT 1 OFFSET ?",
                (self.max_swarm_rows - 1,),
            ).fetchone()
            if cutoff is not None:
                self.db.execute("DELETE FROM swarm_reports WHERE id < ?", (cutoff[0],))
        self.db.commit()

    def swarm_reports(self, base_sha: str) -> list[dict[str, Any]]:
        self.db.row_factory = sqlite3.Row
        rows = self.db.execute(
            "SELECT base_sha,role,report_json,failure,created_at FROM swarm_reports WHERE base_sha=? ORDER BY role",
            (base_sha,),
        ).fetchall()
        return [dict(row) for row in rows]

    def record(self, **values: Any) -> None:
        self.db.execute("""
            INSERT INTO cycles(
                base_sha,candidate_sha,hypothesis,patch_sha256,
                baseline_tests,candidate_tests,critique,verdict,created_at
            ) VALUES(?,?,?,?,?,?,?,?,?)
        """, (
            values.get("base_sha", ""), values.get("candidate_sha"),
            values.get("hypothesis", ""), values.get("patch_sha256"),
            values.get("baseline_tests", ""), values.get("candidate_tests", ""),
            values.get("critique", ""), values.get("verdict", ""),
            time.time(),
        ))
        self.db.commit()

    def recent(self, limit: int = 6) -> list[dict[str, Any]]:
        self.db.row_factory = sqlite3.Row
        rows = self.db.execute(
            "SELECT base_sha,hypothesis,verdict,critique FROM cycles ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(x) for x in rows]


class RepositoryRSI:
    def __init__(self, repo: Path, state_dir: Path, model: str, endpoint: str):
        self.repo = repo.resolve()
        self.state = state_dir.resolve()
        self.state.mkdir(parents=True, exist_ok=True)
        self.memory = CycleMemory(self.state / "rsi_cycles.sqlite3")
        self.llm = create_client(model, endpoint)
        self.math_corpus: dict[str, Any] = {}
        corpus_path = self.state / "math-corpus-index.json"
        if corpus_path.is_file():
            try:
                self.math_corpus = json.loads(corpus_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                self.math_corpus = {}

    def git(self, *args: str, cwd: Path | None = None) -> str:
        result = run(["git", *args], cwd=cwd or self.repo)
        if result.returncode:
            raise RuntimeError(f"git {' '.join(args)} failed: {result.stderr[-2000:]}")
        return result.stdout.strip()

    def source_context(self) -> str:
        sections: list[str] = []
        total = 0
        generated_tests = sorted(
            p.relative_to(self.repo).as_posix()
            for p in (self.repo / "prometheus_rsi/generated_tests").glob("test_*.py")
        )
        for name in [*CONTEXT_FILES, *generated_tests]:
            path = self.repo / name
            if not path.is_file():
                continue
            content = path.read_text(encoding="utf-8", errors="replace")
            block = f"\n\n===== FILE: {name} =====\n{content}"
            if total + len(block) > MAX_CONTEXT_CHARS - 2200:
                block = block[: max(0, MAX_CONTEXT_CHARS - 2200 - total)]
            sections.append(block)
            total += len(block)
            if total >= MAX_CONTEXT_CHARS - 2200:
                break
        corpus = self.math_corpus
        if corpus:
            try:
                problems = corpus.get("problems", [])
                if problems:
                    cycle_no = self.memory.db.execute("SELECT COUNT(*) FROM cycles").fetchone()[0]
                    task = problems[cycle_no % len(problems)]
                    sections.append(
                        "\n\n===== ROTATING OPEN MATH CORPUS TASK =====\n"
                        + json.dumps({
                            "corpus_totals": corpus.get("totals", {}),
                            "source": task.get("source"),
                            "label": task.get("label"),
                            "problem": task.get("name"),
                            "upstream_path": task.get("path"),
                            "statement_or_proof_snippet": task.get("snippet", "")[:1500],
                            "source_sha256": task.get("sha256"),
                        }, ensure_ascii=False)
                        + "\nUse this item as a mathematical stress-test case. Derive a small deterministic regression/property test or a verifiable improvement to PROMETHEUS math tooling. Do not claim to solve an open conjecture; do not copy benchmark solutions into held-out tests.\n"
                    )
            except (OSError, json.JSONDecodeError, TypeError, IndexError):
                sections.append("\nMath corpus index unavailable or invalid; do not infer benchmark coverage.\n")
        return "".join(sections)

    def sandbox_tests(self, worktree: Path) -> dict[str, Any]:
        # Never mount the Git worktree itself: actions/checkout stores its
        # credential-bearing extraheader in .git/config. Test a clean snapshot.
        with tempfile.TemporaryDirectory(prefix="prometheus-rsi-sandbox-") as temp:
            snapshot = Path(temp) / "workspace"
            shutil.copytree(
                worktree, snapshot,
                ignore=shutil.ignore_patterns(
                    ".git", ".rsi-state", "__pycache__", ".pytest_cache", ".venv"
                ),
            )
            cmd = [
                "docker", "run", "--rm",
                "--network", "none",
                "--memory", "3g", "--cpus", "2.0", "--pids-limit", "128",
                "--read-only", "--cap-drop", "ALL", "--user", "65532:65532",
                "--security-opt", "no-new-privileges",
                "--tmpfs", "/tmp:rw,noexec,nosuid,size=256m,uid=65532,gid=65532",
                "-e", "PYTHONDONTWRITEBYTECODE=1",
                "-v", f"{snapshot}:/workspace:ro",
                "-w", "/workspace", SANDBOX_IMAGE, *TEST_COMMAND,
            ]
            result = run(cmd, timeout=900)
            return {
                "returncode": result.returncode,
                "stdout": result.stdout[-2500:],
                "stderr": result.stderr[-2500:],
            }

    @staticmethod
    def changed_paths(patch: str) -> set[str]:
        paths = set()
        for line in patch.splitlines():
            if line.startswith("+++ b/"):
                paths.add(line[6:].split("\t", 1)[0].strip())
        return paths

    def propose(self, context: str, history: list[dict[str, Any]], base_sha: str, swarm_reports: dict[str, Any]) -> dict[str, Any]:
        prompt = f"""
MISSION: Improve the actual PROMETHEUS/AGI-X implementation through one
small, falsifiable repository change. This is a research engineering task,
not a request to claim AGI.

BASE COMMIT: {base_sha}
RECENT RSI HISTORY: {json.dumps(history, ensure_ascii=False)}
FIFTEEN-ROLE SPECIALIST SWARM (all role summaries; hypotheses only):\n{swarm_reports.get("summary", "")[:4500]}
SOURCE CONTEXT:
{context}

Choose ONE highest-value correctness, security, recovery, or reproducibility
flaw. Do not change public websites, credentials, deployment configuration,
the immutable AGI-XAT baseline, or unrelated files.

Return JSON with:
- hypothesis: concise testable claim
- rationale: concrete observed weakness
- risk: likely regressions
- unified_diff: complete git unified diff with a/ and b/ paths
- falsification_focus: what could prove this patch wrong

The patch may change ONLY these existing source paths:
{sorted(ALLOWED_FILES)}
It may ADD (but never edit or delete) a new test file under
prometheus_rsi/generated_tests/ with a unique filename. Existing test files
are immutable and cannot be changed.
Do not include markdown fences. If no safe, worthwhile change exists,
return an empty unified_diff and explain why. Do not claim tests passed.
"""
        return self.llm.generate_json(
            "You are the PROMETHEUS RSI implementation agent. Be conservative, exact, and evidence-driven.",
            prompt,
        )

    def critique(self, hypothesis: str, patch: str, baseline: dict[str, Any], candidate: dict[str, Any], swarm_reports: dict[str, Any]) -> dict[str, Any]:
        prompt = f"""
Act as an adversarial reviewer. Assume the proposed patch is wrong until
shown otherwise. Identify bypasses, untested edge cases, regressions,
unsafe assumptions, and whether the tests actually exercise the claim.

HYPOTHESIS: {hypothesis}
PATCH:
{patch[:MAX_PATCH_CHARS]}
BASELINE TEST RESULT:
{json.dumps(baseline)}
CANDIDATE TEST RESULT:
{json.dumps(candidate)}
SPECIALIST SWARM REPORTS (all role summaries; unverified hypotheses):\n{swarm_reports.get("summary", "")[:4500]}

Return JSON:
- verdict: "REJECT" or "CONDITIONAL"
- critical_flaws: list of concrete flaws (empty only if none found)
- missing_tests: list of tests that should be added
- critique: detailed concise explanation
- confidence_basis: explain why this is not independent verification

Never say the change is independently verified. A passing suite is necessary,
not sufficient.
"""
        return self.llm.generate_json(
            "You are a hostile, skeptical software assurance reviewer. Find reasons to reject.",
            prompt,
        )

    def cycle(self) -> dict[str, Any]:
        base_sha = self.git("rev-parse", "HEAD")
        branch = self.git("branch", "--show-current")
        if branch != "research/prometheus-math-first":
            raise RuntimeError(f"Refusing to push from unexpected branch: {branch}")
        if run(["docker", "info"]).returncode:
            raise RuntimeError("Docker daemon unavailable; refusing unsandboxed execution.")
        context = self.source_context()
        workers = int(os.getenv("RSI_SWARM_WORKERS", "3"))
        if not 1 <= workers <= 4:
            raise ValueError("RSI_SWARM_WORKERS must be between 1 and 4")
        swarm_reports = run_specialist_swarm(self.llm, context, base_sha, repo=self.repo, max_workers=workers)
        self.memory.record_swarm(base_sha=base_sha, reports=swarm_reports)
        proposal = self.propose(context, self.memory.recent(), base_sha, swarm_reports)
        patch = proposal.get("unified_diff", "")
        hypothesis = str(proposal.get("hypothesis", ""))
        if not isinstance(patch, str) or not patch.strip():
            self.memory.record(base_sha=base_sha, hypothesis=hypothesis,
                               verdict="NO_PATCH", critique=str(proposal.get("rationale", "")))
            return {"status": "no_patch", "base_sha": base_sha, "hypothesis": hypothesis, "swarm": {"roles_completed": swarm_reports["roles_completed"], "roles_total": swarm_reports["roles_total"], "failures": swarm_reports["failures"]}}

        if len(patch) > MAX_PATCH_CHARS:
            raise RuntimeError("Model patch exceeded the configured size limit.")
        paths = self.changed_paths(patch)
        if not paths:
            raise RuntimeError("Patch did not identify any changed files.")
        for path in paths:
            is_new_test = (
                path.startswith("prometheus_rsi/generated_tests/")
                and path.endswith(".py")
                and not (self.repo / path).exists()
            )
            if path not in ALLOWED_FILES and not is_new_test:
                raise RuntimeError(f"Patch touches disallowed or existing test path: {path}")

        baseline = self.sandbox_tests(self.repo)
        if baseline["returncode"] != 0:
            self.memory.record(base_sha=base_sha, hypothesis=hypothesis,
                               baseline_tests=json.dumps(baseline), verdict="BASELINE_FAILED",
                               critique="Baseline failed; candidate evaluation halted.")
            return {"status": "baseline_failed", "base_sha": base_sha, "baseline": baseline}

        worktree = Path(tempfile.mkdtemp(prefix="prometheus-rsi-"))
        shutil.rmtree(worktree)
        try:
            self.git("worktree", "add", "--detach", str(worktree), base_sha)
            # Validate the patch before applying it; candidate code cannot alter the test suite.
            apply_check = subprocess.run(
                ["git", "apply", "--check", "-"], cwd=worktree, input=patch,
                text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            if apply_check.returncode:
                raise RuntimeError(f"Patch does not apply cleanly: {apply_check.stderr[-2000:]}")
            applied = subprocess.run(
                ["git", "apply", "-"], cwd=worktree, input=patch,
                text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            if applied.returncode:
                raise RuntimeError(f"Patch application failed: {applied.stderr[-2000:]}")

            candidate = self.sandbox_tests(worktree)
            if candidate["returncode"] != 0:
                self.memory.record(
                    base_sha=base_sha, hypothesis=hypothesis,
                    patch_sha256=hashlib.sha256(patch.encode()).hexdigest(),
                    baseline_tests=json.dumps(baseline), candidate_tests=json.dumps(candidate),
                    verdict="TEST_FAILED", critique=candidate["stderr"],
                )
                return {"status": "test_failed", "base_sha": base_sha,
                        "baseline": baseline, "candidate": candidate}

            review = self.critique(hypothesis, patch, baseline, candidate, swarm_reports)
            flaws = review.get("critical_flaws", [])
            if review.get("verdict") != "CONDITIONAL" or flaws:
                self.memory.record(
                    base_sha=base_sha, hypothesis=hypothesis,
                    patch_sha256=hashlib.sha256(patch.encode()).hexdigest(),
                    baseline_tests=json.dumps(baseline), candidate_tests=json.dumps(candidate),
                    critique=json.dumps(review), verdict="CRITIC_REJECTED",
                )
                return {"status": "critic_rejected", "base_sha": base_sha,
                        "baseline": baseline, "candidate": candidate, "review": review}

            self.git("config", "user.name", "PROMETHEUS RSI", cwd=worktree)
            self.git("config", "user.email", "prometheus-rsi@users.noreply.github.com", cwd=worktree)
            self.git("add", *sorted(paths), cwd=worktree)
            diff_check = run(["git", "diff", "--cached", "--quiet"], cwd=worktree)
            if diff_check.returncode == 0:
                return {"status": "no_change", "base_sha": base_sha}
            self.git("commit", "-m", f"rsi(prometheus): {hypothesis[:72]}", cwd=worktree)
            candidate_sha = self.git("rev-parse", "HEAD", cwd=worktree)
            pushed = run(["git", "push", "origin", f"HEAD:refs/heads/research/prometheus-math-first"], cwd=worktree, timeout=300)
            if pushed.returncode:
                raise RuntimeError(f"Candidate push failed: {pushed.stderr[-2000:]}")
            self.memory.record(
                base_sha=base_sha, candidate_sha=candidate_sha, hypothesis=hypothesis,
                patch_sha256=hashlib.sha256(patch.encode()).hexdigest(),
                baseline_tests=json.dumps(baseline), candidate_tests=json.dumps(candidate),
                critique=json.dumps(review), verdict="PUSHED_CANDIDATE",
            )
            return {
                "status": "candidate_pushed", "base_sha": base_sha,
                "candidate_sha": candidate_sha, "hypothesis": hypothesis,
                "baseline": baseline, "candidate": candidate, "review": review,
                "changed_paths": sorted(paths),
                "swarm": {"roles_completed": swarm_reports["roles_completed"], "roles_total": swarm_reports["roles_total"], "failures": swarm_reports["failures"]},
            }
        finally:
            run(["git", "worktree", "remove", "--force", str(worktree)], cwd=self.repo)
            shutil.rmtree(worktree, ignore_errors=True)

    def write_report(self, result: dict[str, Any]) -> None:
        report = self.state / "latest-cycle.json"
        report.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=".")
    parser.add_argument("--state-dir", default=".rsi-state")
    parser.add_argument("--model", default=os.getenv("RSI_MODEL", "qwen2.5-coder:7b"))
    parser.add_argument("--ollama-url", default=os.getenv("RSI_OLLAMA_URL", "http://127.0.0.1:11434/api/chat"))
    args = parser.parse_args()
    engine = RepositoryRSI(Path(args.repo), Path(args.state_dir), args.model, args.ollama_url)
    result = engine.cycle()
    engine.write_report(result)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result.get("status") in {"candidate_pushed", "no_patch", "critic_rejected", "test_failed"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
