from research_agents import (
    ResearchReviewCoordinator,
    adversarial_critic_agent,
    provenance_agent,
    statistical_audit_agent,
)


def sample_result():
    return {
        "date_range": {"start": "2026-12-08", "end": "2026-12-10"},
        "finra_row_count": 2,
        "finra_source_manifest": [{
            "date": "2026-12-08", "status": "retrieved", "sha256": "a" * 64, "rows": 2,
        }],
        "unavailable_finra_days": [],
        "analysis": {"symbol_summaries": [{
            "symbol": "ABC",
            "median_short_volume_ratio": 0.5,
            "mean_short_volume_ratio": 0.5,
            "min_short_volume_ratio": 0.4,
            "max_short_volume_ratio": 0.6,
            "daily_observations": [
                {"date": "2026-12-08", "short_volume_ratio": 0.4},
                {"date": "2026-12-09", "short_volume_ratio": 0.6},
            ],
        }]},
        "volatility_context": {
            "status": "retrieved", "sha256": "b" * 64, "row_count": 1,
            "rows": [{"date": "2026-12-09", "open": 20, "high": 22, "low": 19, "close": 21}],
        },
        "evidence_level": "DESCRIPTIVE_PUBLIC_DATA",
        "limitations": [
            "FINRA short volume is not short interest or net short positioning.",
            "VIX is context, not a direct measure of liquidity.",
            "No causal inference or proof of manipulation is made.",
        ],
    }


def test_parallel_research_review_passes_consistent_result():
    review = ResearchReviewCoordinator(max_workers=99).review(sample_result())
    assert review["mode"] == "deterministic_parallel_review"
    assert review["agents_total"] == 4
    assert review["agents_passed"] == 4
    assert review["review_status"] == "passed"


def test_statistical_agent_detects_modified_aggregate():
    result = sample_result()
    result["analysis"]["symbol_summaries"][0]["mean_short_volume_ratio"] = 0.9
    audit = statistical_audit_agent(result)
    assert audit["status"] == "needs_review"
    assert any("mean_short_volume_ratio" in item for item in audit["findings"])


def test_provenance_agent_detects_bad_hash():
    result = sample_result()
    result["finra_source_manifest"][0]["sha256"] = "not-a-hash"
    audit = provenance_agent(result)
    assert audit["status"] == "needs_review"


def test_critic_requires_explicit_limitations():
    result = sample_result()
    result["limitations"] = ["Data was retrieved."]
    audit = adversarial_critic_agent(result)
    assert audit["status"] == "needs_review"
