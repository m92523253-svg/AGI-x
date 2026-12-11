"""Domain-level reporting; uncovered domains remain explicitly unassessed."""
from __future__ import annotations

from collections import Counter, defaultdict

from .models import Domain, DomainReport, OutcomeStatus, RunRecord, RunReport, RunStatus


def build_report(record: RunRecord) -> RunReport:
    grouped = defaultdict(list)
    for attempt in record.attempts:
        grouped[attempt.domain].append(attempt)

    reports = []
    for domain in Domain:
        attempts = grouped.get(domain, [])
        valid = [a for a in attempts if a.status != OutcomeStatus.INVALID]
        failures = Counter(
            a.failure_reason or a.status.value
            for a in attempts if a.status != OutcomeStatus.SUCCESS
        )
        reports.append(DomainReport(
            domain=domain,
            attempted=len(attempts),
            valid=len(valid),
            successes=sum(a.status == OutcomeStatus.SUCCESS for a in valid),
            score=(sum(a.score for a in valid) / len(valid)) if valid else None,
            coverage_status="assessed" if valid else "not_assessed",
            failure_categories=dict(failures),
        ))

    return RunReport(
        run_id=record.run_id,
        status=record.status,
        domain_reports=reports,
        task_attempts=len(record.attempts),
        valid_attempts=sum(a.status != OutcomeStatus.INVALID for a in record.attempts),
        total_wall_time_seconds=float(record.config.get("wall_time_seconds", 0)),
        limitations=[
            "Starter suite currently covers reasoning, adaptability, and planning only.",
            "This report is not an AGI certification or a universal intelligence score.",
            "Only deterministic exact-match evaluators are included in this initial version.",
        ],
    )
