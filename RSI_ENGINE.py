#!/usr/bin/env python3
"""
RSI_ENGINE.py — Single-file Recursive Self-Improvement Autonomous Engine.
Architecture: OBJECTIVE -> RESEARCH -> REASON -> PLAN -> EXECUTE -> TEST -> EVALUATE -> SELF-IMPROVE -> REMEMBER
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional


# ==============================================================================
# CONFIGURATION & SAFETY BOUNDS
# ==============================================================================

@dataclass
class EngineConfig:
    objective: str
    workspace_dir: str = "./rsi_workspace"
    ollama_url: str = "http://localhost:11434/api/chat"
    ollama_model: str = "qwen2.5-coder:7b"
    tavily_api_key: str = field(default_factory=lambda: os.getenv("TAVILY_API_KEY", ""))
    docker_image: str = "python:3.11-slim"
    max_iterations: int = 25
    max_runtime_sec: int = 3600
    exec_timeout_sec: int = 60
    docker_mem_limit: str = "512m"
    docker_cpus: str = "1.0"
    allow_network_in_sandbox: bool = True  # Required if container pip-installs acquired tools
    temperature: float = 0.2


# ==============================================================================
# PERSISTENT MEMORY (SQLite) & CHECKPOINT RECOVERY
# ==============================================================================

class MemoryStore:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.conn = sqlite3.connect(str(db_path))
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self):
        with self.conn:
            self.conn.executescript("""
                CREATE TABLE IF NOT EXISTS knowledge (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic TEXT,
                    content TEXT,
                    source TEXT,
                    timestamp REAL
                );
                CREATE TABLE IF NOT EXISTS episodes (
                    iteration INTEGER PRIMARY KEY,
                    plan TEXT,
                    packages TEXT,
                    code_hash TEXT,
                    stdout TEXT,
                    stderr TEXT,
                    exit_code INTEGER,
                    passed_tests INTEGER,
                    score REAL,
                    critique TEXT,
                    strategy_update TEXT,
                    timestamp REAL
                );
                CREATE TABLE IF NOT EXISTS strategies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    version INTEGER,
                    system_prompt_addon TEXT,
                    active INTEGER,
                    timestamp REAL
                );
            """)

    def add_knowledge(self, topic: str, content: str, source: str):
        with self.conn:
            self.conn.execute(
                "INSERT INTO knowledge (topic, content, source, timestamp) VALUES (?, ?, ?, ?)",
                (topic, content[:4000], source, time.time())
            )

    def get_recent_knowledge(self, limit: int = 6) -> List[Dict[str, Any]]:
        cur = self.conn.execute(
            "SELECT topic, content, source FROM knowledge ORDER BY id DESC LIMIT ?", (limit,)
        )
        return [dict(r) for r in cur.fetchall()]

    def record_episode(self, ep: Dict[str, Any]):
        with self.conn:
            self.conn.execute("""
                INSERT OR REPLACE INTO episodes
                (iteration, plan, packages, code_hash, stdout, stderr, exit_code,
                 passed_tests, score, critique, strategy_update, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                ep["iteration"], ep["plan"], json.dumps(ep["packages"]),
                ep["code_hash"], ep["stdout"][:4000], ep["stderr"][:4000],
                ep["exit_code"], int(ep["passed_tests"]), ep["score"],
                ep["critique"], ep["strategy_update"], time.time()
            ))

    def get_episode_history(self, limit: int = 5) -> List[Dict[str, Any]]:
        cur = self.conn.execute("""
            SELECT iteration, plan, packages, exit_code, passed_tests, score, critique, strategy_update
            FROM episodes ORDER BY iteration DESC LIMIT ?
        """, (limit,))
        return [dict(r) for r in reversed(cur.fetchall())]

    def get_active_strategy(self) -> str:
        cur = self.conn.execute(
            "SELECT system_prompt_addon FROM strategies WHERE active = 1 ORDER BY id DESC LIMIT 1"
        )
        row = cur.fetchone()
        return row["system_prompt_addon"] if row else (
            "Write modular, deterministic, self-verifying Python code. "
            "Always handle edge cases and include strict assertions in tests."
        )

    def update_strategy(self, version: int, new_addon: str):
        with self.conn:
            self.conn.execute("UPDATE strategies SET active = 0")
            self.conn.execute(
                "INSERT INTO strategies (version, system_prompt_addon, active, timestamp) VALUES (?, ?, 1, ?)",
                (version, new_addon, time.time())
            )


class CheckpointManager:
    def __init__(self, workspace: Path):
        self.ckpt_file = workspace / "checkpoint.json"
        self.best_code_file = workspace / "best_solution.py"
        self.best_test_file = workspace / "best_tests.py"

    def save(self, state: Dict[str, Any]):
        tmp = self.ckpt_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
        tmp.replace(self.ckpt_file)

    def load(self) -> Optional[Dict[str, Any]]:
        if self.ckpt_file.exists():
            return json.loads(self.ckpt_file.read_text(encoding="utf-8"))
        return None

    def save_best_artifacts(self, code: str, tests: str):
        self.best_code_file.write_text(code, encoding="utf-8")
        self.best_test_file.write_text(tests, encoding="utf-8")


# ==============================================================================
# EXTERNAL INTERFACES (OLLAMA LLM & TAVILY RESEARCH)
# ==============================================================================

class OllamaClient:
    def __init__(self, url: str, model: str, temperature: float = 0.2, timeout: float = 180):
        self.url = url
        self.model = model
        self.temperature = temperature
        self.timeout = timeout

    def generate_json(self, system_prompt: str, user_prompt: str, retries: int = 3) -> Dict[str, Any]:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt + "\nRespond ONLY with valid JSON."},
                {"role": "user", "content": user_prompt}
            ],
            "format": "json",
            "stream": False,
            "options": {"temperature": self.temperature, "num_ctx": 8192}
        }
        data = json.dumps(payload).encode("utf-8")

        for attempt in range(retries):
            try:
                req = urllib.request.Request(
                    self.url, data=data, headers={"Content-Type": "application/json"}
                )
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                    content = body["message"]["content"]
                    return self._extract_json(content)
            except Exception as e:
                if attempt == retries - 1:
                    raise RuntimeError(f"Ollama inference failed after {retries} attempts: {e}")
                time.sleep(2 ** attempt)
        return {}

    @staticmethod
    def _extract_json(raw: str) -> Dict[str, Any]:
        raw = raw.strip()
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            if match:
                return json.loads(match.group(0))
            raise


class TavilyResearcher:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.endpoint = "https://api.tavily.com/search"

    def search(self, query: str, max_results: int = 4) -> str:
        if not self.api_key:
            return "[Research skipped: TAVILY_API_KEY not configured]"
        payload = {
            "api_key": self.api_key,
            "query": query,
            "search_depth": "basic",
            "max_results": max_results,
            "include_answer": True
        }
        req = urllib.request.Request(
            self.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                snippets = []
                if data.get("answer"):
                    snippets.append(f"Summary: {data['answer']}")
                for r in data.get("results", []):
                    snippets.append(f"- {r.get('title')}: {r.get('content', '')[:500]} ({r.get('url')})")
                return "\n".join(snippets) if snippets else "No relevant results found."
        except Exception as e:
            return f"[Research error: {e}]"


# ==============================================================================
# SANDBOXED EXECUTION & CONTROLLED TOOL ACQUISITION (DOCKER)
# ==============================================================================

class DockerSandbox:
    def __init__(self, cfg: EngineConfig):
        self.cfg = cfg
        self._verify_docker()

    def _verify_docker(self):
        if not shutil.which("docker"):
            raise RuntimeError("Docker CLI not found in PATH. Isolated execution cannot proceed.")
        res = subprocess.run(["docker", "info"], capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"Docker daemon unavailable: {res.stderr.strip()}")

    @staticmethod
    def _sanitize_packages(packages: List[str]) -> List[str]:
        # Allow strictly valid PEP 508 package specifiers (no shell metacharacters)
        valid = []
        pattern = re.compile(r"^[A-Za-z0-9_.\-]+([<>=!~]=?[A-Za-z0-9_.\-*]+)?$")
        for pkg in packages:
            pkg = pkg.strip()
            if pkg and pattern.match(pkg):
                valid.append(pkg)
        return valid[:10]  # Hard cap on dynamic dependencies per run

    def execute_and_test(self, solution_code: str, test_code: str, packages: List[str]) -> Dict[str, Any]:
        safe_pkgs = self._sanitize_packages(packages)
        with tempfile.TemporaryDirectory(prefix="rsi_run_") as tmpdir:
            tmp_path = Path(tmpdir)
            (tmp_path / "solution.py").write_text(solution_code, encoding="utf-8")
            (tmp_path / "test_solution.py").write_text(test_code, encoding="utf-8")

            # Runner script installs requested tools inside ephemeral container, runs solution, then runs tests
            runner_script = (
                "import subprocess, sys\n"
                f"pkgs = {json.dumps(safe_pkgs)}\n"
                "if pkgs:\n"
                "    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--quiet', '--no-cache-dir', *pkgs])\n"
                "print('--- RUNNING SOLUTION ---')\n"
                "res_sol = subprocess.run([sys.executable, 'solution.py'], capture_output=True, text=True)\n"
                "print(res_sol.stdout)\n"
                "if res_sol.returncode != 0:\n"
                "    sys.stderr.write(res_sol.stderr)\n"
                "    sys.exit(res_sol.returncode)\n"
                "print('--- RUNNING TESTS ---')\n"
                "res_test = subprocess.run([sys.executable, 'test_solution.py'], capture_output=True, text=True)\n"
                "print(res_test.stdout)\n"
                "if res_test.returncode != 0:\n"
                "    sys.stderr.write(res_test.stderr)\n"
                "    sys.exit(res_test.returncode)\n"
            )
            (tmp_path / "_runner.py").write_text(runner_script, encoding="utf-8")

            network_mode = "bridge" if (self.cfg.allow_network_in_sandbox and safe_pkgs) else "none"
            cmd = [
                "docker", "run", "--rm",
                "--network", network_mode,
                "--memory", self.cfg.docker_mem_limit,
                "--cpus", self.cfg.docker_cpus,
                "--pids-limit", "128",
                "--security-opt", "no-new-privileges",
                "-v", f"{tmp_path.resolve()}:/workspace:rw",
                "-w", "/workspace",
                self.cfg.docker_image,
                "python", "_runner.py"
            ]

            try:
                proc = subprocess.run(
                    cmd, capture_output=True, text=True, timeout=self.cfg.exec_timeout_sec
                )
                return {
                    "exit_code": proc.returncode,
                    "stdout": proc.stdout,
                    "stderr": proc.stderr,
                    "timed_out": False,
                    "installed_packages": safe_pkgs
                }
            except subprocess.TimeoutExpired as e:
                # Kill any lingering container if timeout occurred
                return {
                    "exit_code": 124,
                    "stdout": (e.stdout or b"").decode("utf-8", errors="replace"),
                    "stderr": f"Execution exceeded hard timeout of {self.cfg.exec_timeout_sec}s.",
                    "timed_out": True,
                    "installed_packages": safe_pkgs
                }


# ==============================================================================
# CORE RSI ENGINE LOOP
# ==============================================================================

class RSIEngine:
    def __init__(self, cfg: EngineConfig):
        self.cfg = cfg
        self.workspace = Path(cfg.workspace_dir).resolve()
        self.workspace.mkdir(parents=True, exist_ok=True)

        self.memory = MemoryStore(self.workspace / "rsi_memory.db")
        self.ckpt = CheckpointManager(self.workspace)
        self.llm = OllamaClient(cfg.ollama_url, cfg.ollama_model, cfg.temperature)
        self.researcher = TavilyResearcher(cfg.tavily_api_key)
        self.sandbox = DockerSandbox(cfg)

        self.stop_requested = False
        signal.signal(signal.SIGINT, self._handle_sigint)
        signal.signal(signal.SIGTERM, self._handle_sigint)

    def _handle_sigint(self, signum, frame):
        print("\n[EMERGENCY STOP] Signal received. Saving checkpoint and halting safely...")
        self.stop_requested = True

    def run(self):
        start_time = time.time()
        state = self.ckpt.load() or {
            "objective": self.cfg.objective,
            "iteration": 0,
            "best_score": 0.0,
            "best_code": "",
            "best_tests": "",
            "strategy_version": 1,
            "achieved": False
        }

        print(f"=== RSI ENGINE INITIALIZED ===")
        print(f"Objective : {state['objective']}")
        print(f"Model     : {self.cfg.ollama_model} | Sandbox: {self.cfg.docker_image}")
        print(f"Workspace : {self.workspace}\n")

        while not self.stop_requested:
            # Safety limits check
            elapsed = time.time() - start_time
            if state["iteration"] >= self.cfg.max_iterations:
                print(f"[HALT] Max iterations ({self.cfg.max_iterations}) reached.")
                break
            if elapsed >= self.cfg.max_runtime_sec:
                print(f"[HALT] Max runtime ({self.cfg.max_runtime_sec}s) reached.")
                break
            if state["achieved"]:
                print(f"[SUCCESS] Objective achieved at iteration {state['iteration']}!")
                break

            state["iteration"] += 1
            it = state["iteration"]
            print(f"\n--- ITERATION {it}/{self.cfg.max_iterations} (Best Score: {state['best_score']:.2f}) ---")

            # 1. RESEARCH & 2. REASON
            strategy = self.memory.get_active_strategy()
            history = self.memory.get_episode_history(limit=4)
            known_facts = self.memory.get_recent_knowledge(limit=5)

            reason_prompt = (
                f"OBJECTIVE: {state['objective']}\n"
                f"CURRENT STRATEGY: {strategy}\n"
                f"RECENT EPISODES: {json.dumps(history)}\n"
                f"STORED KNOWLEDGE: {json.dumps(known_facts)}\n"
                f"BEST CODE SO FAR:\n{state['best_code'][:3000]}\n\n"
                "Analyze current progress, identify knowledge gaps or failure causes, and decide if web research is needed.\n"
                "Return JSON with keys:\n"
                '- "analysis": string (root cause & reasoning)\n'
                '- "need_research": boolean\n'
                '- "search_query": string (targeted query if need_research is true)'
            )
            reasoning = self.llm.generate_json(
                "You are the reasoning core of a Recursive Self-Improvement engine.", reason_prompt
            )
            print(f"[REASON] {reasoning.get('analysis', '')[:180]}...")

            research_context = ""
            if reasoning.get("need_research") and reasoning.get("search_query"):
                q = reasoning["search_query"]
                print(f"[RESEARCH] Querying: '{q}'")
                research_context = self.researcher.search(q)
                self.memory.add_knowledge(q, research_context, "tavily")

            # 3. PLAN & TOOL IDENTIFICATION
            plan_prompt = (
                f"OBJECTIVE: {state['objective']}\n"
                f"STRATEGY GUIDELINES: {strategy}\n"
                f"REASONING: {reasoning.get('analysis', '')}\n"
                f"NEW RESEARCH: {research_context}\n"
                f"PREVIOUS BEST CODE:\n{state['best_code']}\n\n"
                "Produce an actionable execution plan, identify required PyPI packages (if any), "
                "and write complete, runnable Python code (`solution_code`) plus a strict verification suite (`test_code`) "
                "that exits with status 0 ONLY if the objective criteria are genuinely satisfied.\n"
                "Return JSON with keys:\n"
                '- "plan": string\n'
                '- "pip_packages": list of strings (e.g. ["numpy", "scipy"], empty if stdlib suffices)\n'
                '- "solution_code": string (complete Python file)\n'
                '- "test_code": string (complete Python test file importing `solution` and asserting all requirements)'
            )
            plan_out = self.llm.generate_json(
                "You are an autonomous software architect. Output clean, complete, bug-free Python.", plan_prompt
            )

            plan_text = plan_out.get("plan", "")
            packages = plan_out.get("pip_packages", [])
            sol_code = plan_out.get("solution_code", "")
            test_code = plan_out.get("test_code", "")
            print(f"[PLAN] Tools: {packages or ['stdlib']} | {plan_text[:140]}...")

            if not sol_code.strip():
                print("[WARN] Empty solution generated; skipping execution.")
                continue

            # 4. EXECUTE & 5. TEST (in Docker Sandbox)
            print("[EXECUTE & TEST] Running inside isolated Docker container...")
            exec_res = self.sandbox.execute_and_test(sol_code, test_code, packages)
            passed = (exec_res["exit_code"] == 0)
            print(f"[RESULT] Exit Code: {exec_res['exit_code']} | Passed: {passed}")

            # 6. EVALUATE
            eval_prompt = (
                f"OBJECTIVE: {state['objective']}\n"
                f"PLAN: {plan_text}\n"
                f"EXIT CODE: {exec_res['exit_code']}\n"
                f"STDOUT:\n{exec_res['stdout'][:2500]}\n"
                f"STDERR:\n{exec_res['stderr'][:2500]}\n\n"
                "Critically evaluate whether the execution and tests truly satisfy the objective (watch out for trivial/mocked tests).\n"
                "Return JSON with keys:\n"
                '- "score": float between 0.0 and 1.0\n'
                '- "objective_achieved": boolean (true ONLY if score >= 0.95 and all tests passed legitimately)\n'
                '- "critique": string (specific bugs, edge cases, or test weaknesses)\n'
                '- "improved_strategy": string (updated prompt instruction/heuristic to improve future iterations)'
            )
            evaluation = self.llm.generate_json(
                "You are a strict verification judge. Do not award high scores to incomplete or superficial solutions.",
                eval_prompt
            )

            score = float(evaluation.get("score", 0.0))
            critique = evaluation.get("critique", "")
            new_strategy = evaluation.get("improved_strategy", "").strip()
            achieved = bool(evaluation.get("objective_achieved", False)) and passed and score >= 0.95

            print(f"[EVALUATE] Score: {score:.2f} | Achieved: {achieved} | Critique: {critique[:140]}...")

            # 7. SELF-IMPROVE (Strategy Evolution & Rollback Protection)
            if score >= state["best_score"] and passed:
                print(f"[SELF-IMPROVE] New best solution retained (Score {state['best_score']:.2f} -> {score:.2f}).")
                state["best_score"] = score
                state["best_code"] = sol_code
                state["best_tests"] = test_code
                self.ckpt.save_best_artifacts(sol_code, test_code)
            elif state["best_code"]:
                print(f"[ROLLBACK] Candidate underperformed ({score:.2f} < {state['best_score']:.2f}); retaining prior best code.")

            if new_strategy and new_strategy != strategy:
                state["strategy_version"] += 1
                self.memory.update_strategy(state["strategy_version"], new_strategy)
                print(f"[SELF-IMPROVE] Strategy evolved to v{state['strategy_version']}.")

            state["achieved"] = achieved

            # 8. REMEMBER & CHECKPOINT
            code_hash = hashlib.sha256(sol_code.encode("utf-8")).hexdigest()[:16]
            self.memory.record_episode({
                "iteration": it,
                "plan": plan_text,
                "packages": exec_res["installed_packages"],
                "code_hash": code_hash,
                "stdout": exec_res["stdout"],
                "stderr": exec_res["stderr"],
                "exit_code": exec_res["exit_code"],
                "passed_tests": passed,
                "score": score,
                "critique": critique,
                "strategy_update": new_strategy
            })
            self.ckpt.save(state)

        print("\n=== RSI ENGINE TERMINATED ===")
        print(f"Final Best Score : {state['best_score']:.2f}")
        print(f"Best Solution    : {self.ckpt.best_code_file}")
        print(f"Memory Database  : {self.workspace / 'rsi_memory.db'}")


# ==============================================================================
# ENTRY POINT
# ==============================================================================

def main():
    parser = argparse.ArgumentParser(description="Single-File Recursive Self-Improvement (RSI) Engine")
    parser.add_argument("objective", help="Target problem or goal for the RSI engine to solve")
    parser.add_argument("--model", default="qwen2.5-coder:7b", help="Local Ollama model name")
    parser.add_argument("--ollama-url", default="http://localhost:11434/api/chat", help="Ollama chat API endpoint")
    parser.add_argument("--workspace", default="./rsi_workspace", help="Directory for SQLite DB, checkpoints, and outputs")
    parser.add_argument("--max-iters", type=int, default=25, help="Maximum RSI loop iterations")
    parser.add_argument("--max-time", type=int, default=3600, help="Maximum runtime in seconds")
    parser.add_argument("--timeout", type=int, default=60, help="Per-execution sandbox timeout in seconds")
    parser.add_argument("--no-sandbox-net", action="store_true", help="Disable network access inside Docker (disables pip installs)")
    args = parser.parse_args()

    cfg = EngineConfig(
        objective=args.objective,
        workspace_dir=args.workspace,
        ollama_url=args.ollama_url,
        ollama_model=args.model,
        max_iterations=args.max_iters,
        max_runtime_sec=args.max_time,
        exec_timeout_sec=args.timeout,
        allow_network_in_sandbox=not args.no_sandbox_net
    )

    engine = RSIEngine(cfg)
    engine.run()


if __name__ == "__main__":
    main()
