"""Fifteen role-conditioned specialist agents for each RSI cycle.

All roles use the configured local Ollama model. Their outputs are hypotheses
and implementation leads, never independent verification or approval.
"""
from __future__ import annotations
import re
from pathlib import Path
from typing import Any, Mapping
from prometheus_loop.swarm import SwarmTask, run_swarm

ROLE_INSTRUCTIONS = {
    "orchestrator": "Prioritize the highest-leverage bottleneck and coordinate dependencies.",
    "research": "Find evidence gaps, relevant open-source methods, and falsifiable research hypotheses.",
    "architecture": "Inspect module boundaries, interfaces, persistence, and migration risks.",
    "hidden_worlds": "Construct hidden assumptions, counterexample worlds, and identifiability traps.",
    "experimentalist": "Design controlled experiments with controls, holdouts, and measurable outcomes.",
    "mechanism_compiler": "Find ways to compile discoveries into exact, executable mechanism programs.",
    "genome_manager": "Audit CSG provenance, versioning, lifecycle, integrity, and reuse gates.",
    "falsifier": "Try to disprove the current strongest claims with adversarial counterexamples.",
    "recombination": "Find safe mechanism compositions and specify preconditions/invariants.",
    "transfer": "Design unseen-task and cross-domain transfer tests with sham/no-genome controls.",
    "evolution": "Propose measurable selection and mutation strategies without score inflation.",
    "metacognition": "Identify recurring failure modes, calibration errors, and blind spots in prior cycles.",
    "benchmark": "Audit metrics, baselines, leakage, sample size, and statistical power.",
    "safety": "Review permissions, sandbox boundaries, resource limits, and dangerous side effects.",
    "integration": "Identify the smallest safe integration change and exact regression tests required.",
}

ROLE_FILES = {
    "orchestrator": ("prometheus_rsi/engine.py", "prometheus_rsi/providers.py", "prometheus_rsi/supervisor.py", "prometheus_loop/durable.py"),
    "research": ("docs/PROMETHEUS_OPEN_SOURCE_STACK.md", "docs/PROMETHEUS_CSG_INTEGRATION.md", "PROMETHEUS.md"),
    "architecture": ("prometheus_engine/app.py", "prometheus_engine/router.py", "prometheus_engine/math_api.py"),
    "hidden_worlds": ("agix_xat/prometheus/worlds.py", "agix_xat/prometheus/mechanisms.py", "agix_xat/prometheus/identifiability.py"),
    "experimentalist": ("agix_xat/prometheus/experimentalist.py", "agix_xat/prometheus/discovery.py", "agix_xat/prometheus/falsifier.py"),
    "mechanism_compiler": ("prometheus_math/exact.py", "prometheus_learning/mechanisms.py", "prometheus_learning/compat.py", "prometheus_learning/smt.py", "PrometheusFormal.lean"),
    "genome_manager": ("agix_xat/prometheus/genomes.py", "prometheus_learning/registry.py", "prometheus_learning/csg_bridge.py"),
    "falsifier": ("agix_xat/prometheus/adversarial.py", "agix_xat/prometheus/falsifier.py", "tests/test_prometheus_learning.py"),
    "recombination": ("agix_xat/prometheus/composition.py", "agix_xat/prometheus/recombination_experiment.py"),
    "transfer": ("agix_xat/prometheus/transfer.py", "tests/test_xat_prometheus_transfer.py"),
    "evolution": ("prometheus_learning/synthesis.py", "prometheus_learning/mechanisms.py"),
    "benchmark": ("prometheus_engine/test_engine.py", "tests/test_prometheus_math_exact.py", "tests/test_prometheus_learning.py"),
    "safety": ("prometheus_engine/app.py", "prometheus_loop/durable.py", "prometheus_rsi/engine.py"),
    "integration": ("prometheus_learning/api.py", "prometheus_learning/csg_bridge.py", "prometheus_loop/swarm.py"),
    "metacognition": ("prometheus_rsi/engine.py", "prometheus_rsi/swarm.py", "docs/PROMETHEUS_AUTONOMY_CHECKPOINT_2026-12-24.md"),
}

def _role_context(context: str, role: str, repo: Path | None = None, limit: int = 7000) -> str:
    selected = ROLE_FILES.get(role, ())
    chunks=[]
    if repo is not None:
        for name in selected:
            path=repo / name
            if path.is_file():
                try:
                    chunks.append(f"FILE {name}\n{path.read_text(encoding='utf-8',errors='replace')}")
                except OSError:
                    continue
    if not chunks:
        for name in selected:
            match=re.search(rf"===== FILE: {re.escape(name)} =====\n(.*?)(?=\n===== FILE: |\Z)",context,re.S)
            if match:
                chunks.append(f"FILE {name}\n{match.group(1)}")
    if not chunks:
        chunks=[context[:limit]]
    return "\n\n".join(chunks)[:limit]

def run_specialist_swarm(llm: Any, context: str, base_sha: str, *, repo: Path | None = None, max_workers: int = 3) -> dict[str, Any]:
    """Run all specialist prompts concurrently; one failed role never cancels peers."""
    tasks=[]
    for role,instruction in ROLE_INSTRUCTIONS.items():
        def handler(ctx: Mapping[str, Any], role=role, instruction=instruction):
            system=f"You are PROMETHEUS specialist role {role}. {instruction} Be precise, skeptical, and evidence-bound."
            prompt=f"""BASE COMMIT: {base_sha}
ROLE OBJECTIVE: {instruction}
REPOSITORY CONTEXT:
{_role_context(context,role,repo)}
Return one JSON object with keys: findings (list), hypothesis (string), target_paths (list),
falsification_test (string), risks (list), evidence_refs (list), confidence_basis (string).
Only cite paths and behavior present in the supplied context. Treat all ideas as unverified.
Do not claim tests ran, do not claim a mechanism is verified, and do not fabricate source citations.
Prefer one small actionable issue. If no defensible finding exists, return empty findings and explain why."""
            report=llm.generate_json(system,prompt)
            if not isinstance(report, Mapping):
                raise TypeError("specialist output must be a JSON object")
            compact={}
            for key,value in report.items():
                if isinstance(value,str):
                    compact[str(key)]=value[:700]
                elif isinstance(value,list):
                    compact[str(key)]=[str(item)[:250] for item in value[:5]]
                elif isinstance(value,(int,float,bool)) or value is None:
                    compact[str(key)]=value
                else:
                    compact[str(key)]=str(value)[:300]
            return compact
        tasks.append(SwarmTask(task_id=role,handler=handler))
    result=run_swarm(tasks,context={"base_sha":base_sha},max_workers=max_workers)
    outputs={key:dict(value) for key,value in result.outputs.items()}
    failures=dict(result.failures)
    summary_lines=[]
    for role in ROLE_INSTRUCTIONS:
        report=outputs.get(role)
        if report is None:
            summary_lines.append(f"{role}: FAILED {str(failures.get(role,'no result'))[:100]}")
            continue
        findings=report.get("findings",[])
        hypothesis=str(report.get("hypothesis",""))[:100]
        paths=", ".join(str(item) for item in report.get("target_paths",[])[:2])
        test=str(report.get("falsification_test",""))[:80]
        finding="; ".join(str(item)[:80] for item in findings[:2]) or "no defensible finding"
        summary_lines.append(f"{role}: {finding} | hypothesis={hypothesis} | paths={paths} | test={test}"[:280])
    return {
        "status":result.status,
        "outputs":outputs,
        "failures":failures,
        "blocked":list(result.blocked),
        "roles_total":len(ROLE_INSTRUCTIONS),
        "roles_completed":len(result.outputs),
        "summary":"\n".join(summary_lines),
    }
