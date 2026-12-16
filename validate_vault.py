#!/usr/bin/env python3
"""Offline integrity checks for the bundled AGI-XAT evidence vault."""
import hashlib, json, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
seed = json.loads((ASSETS / "agi_xat_vault.json").read_text(encoding="utf-8"))
assert seed["format"] == "xat-agixat-vault-v1"
assert len(seed["source_archives"]) == 10
assert len(seed["runs"]) == 30
assert seed["counts"]["attempts"] == 210
assert seed["counts"]["project_memory"] == 4
assert sum(r["attempt_count"] for r in seed["runs"]) == 210
assert len({r["run_id"] for r in seed["runs"]}) == 30

bundle = ASSETS / "agi-xat-evidence-archives.zip"
with zipfile.ZipFile(bundle) as z:
    names = set(z.namelist())
    assert len(names) == 10, names
    for source in seed["source_archives"]:
        name = source["name"]
        assert name in names, name
        data = z.read(name)
        assert len(data) == source["size_bytes"], name
        assert hashlib.sha256(data).hexdigest() == source["sha256"], name
        with zipfile.ZipFile(__import__('io').BytesIO(data)) as nested:
            assert len([i for i in nested.infolist() if not i.is_dir()]) == source["entries"], name

baseline = [r for r in seed["runs"] if any("agix-xat-frozen-baseline-48935665751.zip ::" in s for s in r["source_files"])]
assert len(baseline) == 6, len(baseline)
assert all(r["benchmark_version"] == "0.2.1" for r in baseline)
assert sum(r["attempt_count"] for r in baseline) == 60

for archive_name in ("affected-domain-24-attempt-run-7.zip", "affected-domain-24-attempt-run-8.zip"):
    selected = [r for r in seed["runs"] if any(s.startswith(archive_name + " ::") for s in r["source_files"])]
    assert len(selected) == 6, (archive_name, len(selected))
    assert sum(r["attempt_count"] for r in selected) == 24, (archive_name, sum(r["attempt_count"] for r in selected))

# Every normalized attempt must remain inspectable and retain its task/evaluator fields.
for run in seed["runs"]:
    raw_run = run["raw_json"]["run"]
    assert raw_run.get("run_id") == run["run_id"]
    for attempt in raw_run.get("attempts", []):
        assert attempt.get("task_id")
        assert attempt.get("domain")
        assert attempt.get("evaluator_id")

print("PASS: bundled vault JSON schema")
print("PASS: 10 original ZIPs preserved byte-for-byte (SHA-256)")
print("PASS: 30 unique runs / 210 raw task attempts indexed")
print("PASS: frozen 0.2.1 baseline = 6 runs / 60 attempts")
print("PASS: affected-domain retest #7 = 24 attempts")
print("PASS: affected-domain retest #8 = 24 attempts")
print("PASS: all raw attempts retain task, domain and evaluator metadata")
print("PASS: four AGI-XAT project-memory guardrails are bundled")
