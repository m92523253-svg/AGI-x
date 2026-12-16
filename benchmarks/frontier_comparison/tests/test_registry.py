"""Structural tests for the frontier benchmark registry and run schema."""
import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "benchmark_registry" / "registry.csv"
SCHEMA = ROOT / "schemas" / "run_record.schema.json"
ALLOWED = {
    "REPRODUCIBLE",
    "PARTIALLY REPRODUCIBLE",
    "RESULTS-ONLY",
    "UNAVAILABLE",
}


class RegistryTests(unittest.TestCase):
    def test_registry_has_unique_ids_and_complete_fields(self):
        with REGISTRY.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            rows = list(reader)
            self.assertEqual(
                set(reader.fieldnames or []),
                {
                    "benchmark_id", "official_name", "version", "owner_or_steward",
                    "model_publication_source", "task_access", "scoring_access",
                    "initial_classification", "access_or_reproduction_notes",
                },
            )
        self.assertGreaterEqual(len(rows), 40)
        ids = [row["benchmark_id"] for row in rows]
        self.assertEqual(len(ids), len(set(ids)))
        for row in rows:
            for value in row.values():
                self.assertTrue(value and value.strip())
            self.assertIn(row["initial_classification"], ALLOWED)

    def test_run_schema_is_json_and_requires_provenance(self):
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        self.assertEqual(schema["type"], "object")
        required = set(schema["required"])
        self.assertTrue({
            "experiment_id", "timestamp_utc", "git_commit", "branch",
            "benchmark_id", "task_manifest_version", "evaluator_version",
            "system", "seed", "status", "artifacts",
        }.issubset(required))
        self.assertFalse(schema.get("additionalProperties", True))


if __name__ == "__main__":
    unittest.main()
