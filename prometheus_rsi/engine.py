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

from RSI_ENGINE import OllamaClient
from prometheus_rsi.model_router import client_from_env

ALLOWED_FILES = {
    "RSI_ENGINE.py",
    "async_jobs.py",
    "prometheus_engine/app.py",
}
TEST_COMMAND = [
    "python", "-m", "pytest", "-q", "-p", "no:cacheprovider",
    "prometheus_engine/test_engine.py", "test_async_jobs.py",
    "prometheus_rsi/test_engine.py", "prometheus_rsi/generated_tests",
]
MAX_CONTEXT_CHARS = 22000
MAX_PATCH_CHARS = 45000
CONTEXT_FILES = [
    "prometheus_engine/app.py",
    "async_jobs.py",
    "prometheus_engine/test_engine.py",
    "test_async_jobs.py",
    "RSI_ENGINE.py",
]
SANDBOX_IMAGE = os.getenv("RSI_SANDBOX_IMAGE", "prometheus-rsi-sandbox:latest")


def run(cmd: list[str], cwd: Path | None = None, timeout: int = 1200) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd, cwd=str(cwd) if cwd else None, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout,
        check=False,
    )


class CycleMemory:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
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
        self.db.commit()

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
        research_client = client_from_env("RESEARCH", temperature=0.15)
        coder_client = client_from_env("CODER", temperature=0.15)
        if (research_client is None) != (coder_client is None):
            raise RuntimeError(
                "Configure both RSI_RESEARCH_ENDPOINT/MODEL and "
                "RSI_CODER_ENDPOINT/MODEL, or configure neither to use legacy Ollama."
            )
        self.remote_routing = research_client is not None
        if research_client is None:
            legacy_client = OllamaClient(endpoint, model, temperature=0.15)
            self.research_llm = legacy_client
            self.coder_llm = legacy_client
        else:
            self.research_llm = research_client
            self.coder_llm = coder_client
        # Compatibility alias for existing tests and integrations.
        self.llm = self.coder_llm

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
            if total + len(block) > MAX_CONTEXT_CHARS:
                block = block[: max(0, MAX_CONTEXT_CHARS - total)]
            sections.append(block)
            total += len(block)
            if total >= MAX_CONTEXT_CHARS:
                break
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
                "stdout": result.stdout[-12000:],
                "stderr": result.stderr[-12000:],
            }

    @staticmethod
    def changed_paths(patch: str) -> set[str]:
        paths = set()
        for line in patch.splitlines():
            if line.startswith("+++ b/"):
                paths.add(line[6:].split("\t", 1)[0].strip())
        return paths

    def formulate_hypothesis(
        self, context: str, history: list[dict[str, Any]], base_sha: str
    ) -> dict[str, Any]:
        """Use the research role to select one falsifiable improvement target."""
        prompt = f"""
MISSION: Identify ONE high-value, falsifiable improvement to the actual
PROMETHEUS implementation. Do not write code or claim that an experiment ran.

BASE COMMIT: {base_sha}
RECENT RSI HISTORY: {json.dumps(history, ensure_ascii=False)}
SOURCE CONTEXT:
{context}

Choose a correctness, security, recovery, efficiency, or reproducibility
problem supported by the supplied source. Prefer a small improvement with a
clear measurable outcome. If no worthwhile issue is supported, say so.

Return JSON with:
- hypothesis: concise, testable claim (empty if no justified target)
- rationale: observed evidence in the supplied source
- risk: plausible regressions
- falsification_focus: tests or observations that could disprove the hypothesis
- expected_metric: measurable success criterion
Do not return code or a unified diff.
"""
        client = self.research_llm if self.remote_routing else self.llm
        return client.generate_json(
            "You are PROMETHEUS's scientific research and hypothesis-selection agent. "
            "Distinguish source observations from assumptions.",
            prompt,
        )

    def propose(
        self, context: str, history: list[dict[str, Any]], base_sha: str,
        research_plan: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        prompt = f"""
MISSION: Implement ONE small, falsifiable repository improvement selected by
the research role. Do not claim tests passed or invent evidence.

BASE COMMIT: {base_sha}
RESEARCH PLAN: {json.dumps(research_plan or {}, ensure_ascii=False)}
RECENT RSI HISTORY: {json.dumps(history, ensure_ascii=False)}
SOURCE CONTEXT:
{context}

Implement the supplied research hypothesis rather than selecting a different
problem. Preserve all safety boundaries, credentials, deployment configuration,
the immutable AGI-XAT baseline, and unrelated files.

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
            "You are the PROMETHEUS RSI coding and implementation agent. Be conservative, exact, and evidence-driven.",
            prompt,
        )

    def critique(self, hypothesis: str, patch: str, baseline: dict[str, Any], candidate: dict[str, Any]) -> dict[str, Any]:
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

Return JSON:
- verdict: "REJECT" or "CONDITIONAL"
- critical_flaws: list of concrete flaws (empty only if none found)
- missing_tests: list of tests that should be added
- critique: detailed concise explanation
- confidence_basis: explain why this is not independent verification

Never say the change is independently verified. A passing suite is necessary,
not sufficient.
"""
        return self.research_llm.generate_json(
            "You are a hostile, skeptical research assurance reviewer. Find reasons to reject. "
            "You are a separate model role, but do not claim cryptographic or institutional independence.",
            prompt,
        )

    def cycle(self, baseline: dict[str, Any] | None = None) -> dict[str, Any]:
        base_sha = self.git("rev-parse", "HEAD")
        branch = self.git("branch", "--show-current")
        candidate_branch = os.getenv("RSI_CANDIDATE_BRANCH", "rsi/prometheus-autonomy")
        if branch != candidate_branch:
            raise RuntimeError(f"Refusing to push from unexpected branch: {branch}; expected {candidate_branch}")
        if run(["docker", "info"]).returncode:
            raise RuntimeError("Docker daemon unavailable; refusing unsandboxed execution.")
        context = self.source_context()
        history = self.memory.recent()
        research_plan = self.formulate_hypothesis(context, history, base_sha)
        hypothesis = str(research_plan.get("hypothesis", "")).strip()
        if not hypothesis:
            self.memory.record(
                base_sha=base_sha, hypothesis="", verdict="NO_VALID_HYPOTHESIS",
                critique=str(research_plan.get("rationale", "Research role found no supported improvement target.")),
            )
            return {"status": "no_valid_hypothesis", "base_sha": base_sha}
        # Compatibility with older injected test clients that return an empty diff.
        if "unified_diff" in research_plan and not research_plan.get("unified_diff"):
            self.memory.record(
                base_sha=base_sha, hypothesis=hypothesis, verdict="NO_PATCH",
                critique=str(research_plan.get("rationale", "No safe change proposed.")),
            )
            return {"status": "no_patch", "base_sha": base_sha, "hypothesis": hypothesis}
        proposal = self.propose(context, history, base_sha, research_plan)
        patch = proposal.get("unified_diff", "")
        if not isinstance(patch, str) or not patch.strip():
            self.memory.record(base_sha=base_sha, hypothesis=hypothesis,
                               verdict="NO_PATCH", critique=str(proposal.get("rationale", "")))
            return {"status": "no_patch", "base_sha": base_sha, "hypothesis": hypothesis}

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

        baseline = baseline if baseline is not None else self.sandbox_tests(self.repo)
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

            review = self.critique(hypothesis, patch, baseline, candidate)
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
            pushed = run(["git", "push", "origin", f"HEAD:refs/heads/{candidate_branch}"], cwd=worktree, timeout=300)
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
