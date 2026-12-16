import hashlib
import json

from agix_xat.prometheus.genomes import SQLiteGenomeRegistry
from agix_xat.prometheus.recombination_experiment import run_composition_pair


def test_two_verified_genomes_compose_and_outperform_individual_controls(tmp_path):
    registry = SQLiteGenomeRegistry(tmp_path / "composition.sqlite3")
    try:
        report = run_composition_pair(431, 503, registry)
        assert report["composition"]["valid"] is True
        assert report["case_count"] == 6
        assert report["passed_cases"] == 6
        assert report["first_only_control_passes"] == 0
        assert report["second_only_control_passes"] == 0
        assert all(item["passed"] for item in report["cases"])
        assert all(item["status"] == "verified" for item in report["source_genomes"])
    finally:
        registry.close()


def test_composition_report_is_hash_sealed(tmp_path):
    registry = SQLiteGenomeRegistry(tmp_path / "composition-hash.sqlite3")
    try:
        report = run_composition_pair(503, 719, registry)
        digest = report.pop("artifact_sha256")
        canonical = json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        assert hashlib.sha256(canonical.encode("utf-8")).hexdigest() == digest
    finally:
        registry.close()
