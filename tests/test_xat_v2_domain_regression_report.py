import json

from scripts.xat_domain_regression_report import (
    DEFAULT_REPETITIONS,
    DEFAULT_SEEDS,
    DEFAULT_TASKS,
    build_report,
    load_attempts,
)


def write_fixture_runs(directory):
    domains = {
        "XAT-02-FEEDBACK-001": "learning",
        "XAT-05-CREATIVE-001": "creativity",
        "XAT-06-SCIENCE-001": "scientific_research",
        "XAT-07-AUTONOMY-001": "autonomy",
    }
    for repetition in DEFAULT_REPETITIONS:
        for seed in DEFAULT_SEEDS:
            attempts = []
            for task_id in DEFAULT_TASKS:
                score = 0.5 if task_id == "XAT-05-CREATIVE-001" else 1.0
                status = "partial" if score < 1 else "success"
                attempts.append({
                    "task_id": task_id,
                    "task_version": "1.0.0",
                    "domain": domains[task_id],
                    "status": status,
                    "score": score,
                    "seed": seed,
                    "evaluator_id": f"eval-{task_id}",
                    "failure_reason": None,
                    "evidence": {
                        "instance_hash": f"sha256:{task_id}:{seed}",
                        "agent_metadata": {
                            "model_provider": "ollama",
                            "model": "qwen2.5:3b",
                            "model_digest": "fixture-model-digest",
                            "planner_argument_sanitization": {
                                "sanitized_nodes": 1,
                                "dropped_argument_keys": ["risk"],
                            },
                        },
                    },
                })
            payload = {
                "run": {
                    "run_id": f"run-{repetition}-{seed}",
                    "config": {"model_identities": ["ollama/qwen2.5:3b"]},
                    "attempts": attempts,
                }
            }
            (directory / f"repeat-{repetition}-seed-{seed}.json").write_text(
                json.dumps(payload)
            )


def test_domain_regression_report_checks_integrity_and_performance_separately(tmp_path):
    write_fixture_runs(tmp_path)
    run_files, attempts = load_attempts(tmp_path)
    report = build_report(
        attempts, run_files, DEFAULT_TASKS, DEFAULT_SEEDS, DEFAULT_REPETITIONS
    )
    assert report["attempts"] == 24
    assert report["integrity"]["passed"] is True
    assert report["performance"]["all_attempts_full_success"] is False
    assert report["performance"]["model_identity_consistent"] is True
    assert report["task_scorecards"]["XAT-05-CREATIVE-001"]["mean_score"] == 0.5
    assert report["planner_argument_sanitization"]["dropped_argument_keys"] == {"risk": 24}


def test_domain_regression_report_rejects_missing_attempt_pair(tmp_path):
    write_fixture_runs(tmp_path)
    path = tmp_path / "repeat-2-seed-37.json"
    payload = json.loads(path.read_text())
    payload["run"]["attempts"].pop()
    path.write_text(json.dumps(payload))
    run_files, attempts = load_attempts(tmp_path)
    report = build_report(
        attempts, run_files, DEFAULT_TASKS, DEFAULT_SEEDS, DEFAULT_REPETITIONS
    )
    assert report["attempts"] == 23
    assert report["integrity"]["passed"] is False
    assert report["missing_pairs"]
