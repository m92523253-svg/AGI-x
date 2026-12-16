import hashlib
import json

from agix_xat.prometheus.adversarial import run_rule_drift_falsification


def test_rule_drift_falsifies_and_quarantines_previously_verified_genome(tmp_path):
    report = run_rule_drift_falsification(431, tmp_path / "drift.sqlite3")
    assert report["pre_drift_genome"]["status_before"] == "verified"
    assert report["falsification"]["total_cases"] == 6
    assert report["falsification"]["passed_cases"] == 3
    assert report["falsification"]["survived_sampled_tests"] is False
    assert len(report["falsification"]["counterexamples"]) == 3
    assert report["genome_after_falsification"]["status"] == "quarantined"
    assert any(
        item.startswith("QUARANTINED:")
        for item in report["genome_after_falsification"]["failure_boundaries"]
    )


def test_rule_drift_report_is_hash_sealed(tmp_path):
    report = run_rule_drift_falsification(503, tmp_path / "drift-hash.sqlite3")
    digest = report.pop("artifact_sha256")
    canonical = json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    assert hashlib.sha256(canonical.encode("utf-8")).hexdigest() == digest
