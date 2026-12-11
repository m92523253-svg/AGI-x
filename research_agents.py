"""Bounded, deterministic specialist agents for Experiment 002 review.

These agents are deliberately provider-independent: they audit provenance,
recompute published aggregates, inspect VIX context, and challenge claims.
They do not call external models or promote descriptive evidence to causal proof.
"""
from __future__ import annotations

import hashlib
import math
import statistics
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable


def _agent_result(agent_id: str, findings: list[str], metrics: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "agent_id": agent_id,
        "status": "pass" if not findings else "needs_review",
        "findings": findings,
        "metrics": metrics or {},
    }


def provenance_agent(result: dict[str, Any]) -> dict[str, Any]:
    findings: list[str] = []
    manifest = result.get("finra_source_manifest") or []
    retrieved = [item for item in manifest if item.get("status") == "retrieved"]
    for item in retrieved:
        digest = item.get("sha256", "")
        if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest.lower()):
            findings.append(f"Invalid or missing SHA-256 for FINRA source date {item.get('date')}.")
    vix = result.get("volatility_context") or {}
    if vix.get("status") == "retrieved":
        digest = vix.get("sha256", "")
        if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest.lower()):
            findings.append("Cboe VIX source is marked retrieved but has no valid SHA-256.")
    if result.get("finra_row_count", 0) < 0:
        findings.append("FINRA row count is negative.")
    return _agent_result("provenance", findings, {
        "retrieved_finra_files": len(retrieved),
        "unavailable_finra_days": len(result.get("unavailable_finra_days") or []),
        "vix_status": vix.get("status", "missing"),
    })


def statistical_audit_agent(result: dict[str, Any]) -> dict[str, Any]:
    findings: list[str] = []
    summaries = (result.get("analysis") or {}).get("symbol_summaries") or []
    checked = 0
    for summary in summaries:
        observations = summary.get("daily_observations") or []
        ratios = [float(row["short_volume_ratio"]) for row in observations
                  if row.get("short_volume_ratio") is not None]
        if not ratios:
            findings.append(f"{summary.get('symbol', 'unknown')} has no auditable daily ratios.")
            continue
        expected = {
            "median_short_volume_ratio": statistics.median(ratios),
            "mean_short_volume_ratio": statistics.fmean(ratios),
            "min_short_volume_ratio": min(ratios),
            "max_short_volume_ratio": max(ratios),
        }
        for field, value in expected.items():
            actual = summary.get(field)
            if actual is None or not math.isclose(float(actual), value, rel_tol=1e-9, abs_tol=1e-12):
                findings.append(f"{summary.get('symbol', 'unknown')} aggregate mismatch: {field}.")
        checked += 1
    return _agent_result("statistical_audit", findings, {"symbols_recomputed": checked})


def market_context_agent(result: dict[str, Any]) -> dict[str, Any]:
    findings: list[str] = []
    context = result.get("volatility_context") or {}
    start = (result.get("date_range") or {}).get("start")
    end = (result.get("date_range") or {}).get("end")
    rows = context.get("rows") or []
    if context.get("status") == "retrieved":
        if context.get("row_count") != len(rows):
            findings.append("Cboe VIX row_count does not match returned observations.")
        for row in rows:
            day = row.get("date", "")
            if start and day < start or end and day > end:
                findings.append(f"VIX observation {day} falls outside the requested date range.")
            try:
                low, high = float(row["low"]), float(row["high"])
                open_, close = float(row["open"]), float(row["close"])
                if low > min(open_, close, high) or high < max(open_, close, low):
                    findings.append(f"VIX OHLC bounds are inconsistent on {day}.")
            except (KeyError, TypeError, ValueError):
                findings.append(f"VIX observation {day} is missing valid OHLC values.")
    elif context.get("status") in ("unavailable", "no_observations_in_range"):
        findings.append(f"Cboe VIX context status is {context.get('status')}; comparisons are limited.")
    else:
        findings.append("Cboe VIX context status is missing or unrecognized.")
    return _agent_result("market_context", findings, {"vix_observations_checked": len(rows)})


def adversarial_critic_agent(result: dict[str, Any]) -> dict[str, Any]:
    findings: list[str] = []
    limitations = " ".join(result.get("limitations") or []).lower()
    required = ("short interest", "net short", "causal", "manipulation", "vix")
    missing = [term for term in required if term not in limitations]
    if missing:
        findings.append("Research limitations do not explicitly address: " + ", ".join(missing) + ".")
    if result.get("evidence_level") != "DESCRIPTIVE_PUBLIC_DATA":
        findings.append("Evidence level is not explicitly classified as descriptive public data.")
    return _agent_result("adversarial_critic", findings, {
        "limitations_present": len(result.get("limitations") or []),
        "required_caveats_checked": len(required),
    })


class ResearchReviewCoordinator:
    """Run independent deterministic review agents concurrently with a hard worker cap."""

    def __init__(self, max_workers: int = 4) -> None:
        self.max_workers = max(1, min(int(max_workers), 4))
        self._agents: tuple[tuple[str, Callable[[dict[str, Any]], dict[str, Any]]], ...] = (
            ("provenance", provenance_agent),
            ("statistical_audit", statistical_audit_agent),
            ("market_context", market_context_agent),
            ("adversarial_critic", adversarial_critic_agent),
        )

    def review(self, result: dict[str, Any]) -> dict[str, Any]:
        completed: dict[str, dict[str, Any]] = {}
        with ThreadPoolExecutor(max_workers=self.max_workers, thread_name_prefix="agix-review") as pool:
            futures = {pool.submit(agent, result): agent_id for agent_id, agent in self._agents}
            for future in as_completed(futures):
                agent_id = futures[future]
                try:
                    completed[agent_id] = future.result()
                except Exception as exc:  # A failed reviewer must never silently pass.
                    completed[agent_id] = _agent_result(
                        agent_id, [f"Agent execution failed: {type(exc).__name__}: {str(exc)[:300]}"]
                    )
        ordered = [completed[agent_id] for agent_id, _ in self._agents]
        findings = [
            {"agent_id": item["agent_id"], "finding": finding}
            for item in ordered for finding in item["findings"]
        ]
        return {
            "mode": "deterministic_parallel_review",
            "agents_total": len(ordered),
            "agents_passed": sum(item["status"] == "pass" for item in ordered),
            "agents_needing_review": sum(item["status"] != "pass" for item in ordered),
            "review_status": "passed" if not findings else "needs_review",
            "agents": ordered,
            "findings": findings,
            "limitations": [
                "These are deterministic software agents, not independent LLM opinions.",
                "A passed review checks internal consistency and caveat coverage, not truth of external sources or causal validity.",
            ],
        }
