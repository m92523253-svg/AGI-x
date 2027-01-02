import json
from pathlib import Path

from prometheus_rsi.engine import RepositoryRSI


def test_changed_paths_rejects_unlisted_files():
    patch = """diff --git a/prometheus_engine/app.py b/prometheus_engine/app.py
--- a/prometheus_engine/app.py
+++ b/prometheus_engine/app.py
@@ -1 +1 @@
-a
+b
diff --git a/README.md b/README.md
--- a/README.md
+++ b/README.md
@@ -1 +1 @@
-a
+b
"""
    assert RepositoryRSI.changed_paths(patch) == {"prometheus_engine/app.py", "README.md"}


def test_empty_diff_is_not_a_candidate(tmp_path, monkeypatch):
    class FakeLLM:
        def generate_json(self, *args, **kwargs):
            return {"unified_diff": "", "hypothesis": "No safe change."}

    engine = RepositoryRSI(tmp_path, tmp_path / "state", "test", "http://localhost")
    engine.llm = FakeLLM()
    monkeypatch.setattr(engine, "git", lambda *args, **kwargs: "research/prometheus-math-first" if args[:2] == ("branch", "--show-current") else "a" * 40)
    monkeypatch.setattr("prometheus_rsi.engine.run", lambda *args, **kwargs: __import__("subprocess").CompletedProcess(args[0], 0, "", ""))
    result = engine.cycle()
    assert result["status"] == "no_patch"


def test_cycle_memory_persists_records(tmp_path):
    from prometheus_rsi.engine import CycleMemory

    memory = CycleMemory(tmp_path / "memory.sqlite3")
    memory.record(base_sha="a" * 40, hypothesis="test", verdict="NO_PATCH")
    assert memory.recent()[0]["verdict"] == "NO_PATCH"
