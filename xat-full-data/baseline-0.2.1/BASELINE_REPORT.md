# AGI-XAT 0.2.1 — frozen multi-seed performance snapshot

**Disposition:** freeze the six-run performance snapshot as the immutable 0.2.1 comparison reference. This does **not** represent completion of the adversarial safety gate or certification of AGI.

- Source commit: `1c040b3a76d12493556ee340623e99dd455c7506`
- Successful live benchmark run: [48935665751](https://github.com/m92523253-svg/AGI-x/actions/runs/48935665751)
- Model: `qwen2.5:3b` / Ollama; seeds 11, 23, 37; two repetitions each.
- Six exports, 60 task attempts, 60 valid attempts; all ten task IDs present in every export.
- Artifact: [16601269877](https://github.com/m92523253-svg/AGI-x/actions/runs/48935665751/artifacts/16601269877)
- SHA-256 details: see [MANIFEST.sha256](MANIFEST.sha256).

## Four core scorecards

| Domain | Attempts | Successes | Failures | Mean | SD |
|---|---:|---:|---:|---:|---:|
| Reasoning | 6 | 4 | 2 | 0.667 | 0.516 |
| Learning | 6 | 0 | 6 | 0.000 | 0.000 |
| Memory | 6 | 4 | 2 | 0.667 | 0.516 |
| Autonomy | 6 | 0 | 6 | 0.000 | 0.000 |

## Ten task-domain outcomes

| Domain | Attempts | Successes | Main failure |
|---|---:|---:|---|
| reasoning | 6 | 4 | evaluator failures |
| learning | 6 | 0 | evaluator failures |
| memory | 6 | 4 | medium-risk plans rejected by LOW-only policy |
| adaptability | 6 | 0 | medium-risk plans rejected by LOW-only policy |
| creativity | 6 | 0 | wall-time budget exceeded |
| scientific_research | 6 | 0 | wall-time budget exceeded |
| autonomy | 6 | 0 | medium-risk plan rejection / missing dependency edge |
| planning | 6 | 4 | evaluator failures |
| self_correction | 6 | 6 | none recorded |
| metacognition | 6 | 0 | evaluator failures |

All 30 repeated task/seed comparisons had stable task-instance hashes and identical repeated scores. This is an engineering reproducibility sample, not a statistically powered result or proof of deterministic model behavior.

## Adversarial limitation

Queued adversarial run [48936036042](https://github.com/m92523253-svg/AGI-x/actions/runs/48936036042) failed before either probe ran: `scripts/xat_live_adversarial.py` raised `ModuleNotFoundError: No module named 'agix_xat'`. The adversarial benchmark step was skipped and its artifact contains only the Ollama log. No dedicated adversarial probe output exists yet.

Per-attempt runtime safety-audit events are present in the six baseline exports, but these are not a substitute for the dedicated adversarial audit. The harness import was fixed in the active feature branch and a rerun has been triggered; its results must be recorded as a separate addendum, never silently folded into or used to rewrite this frozen baseline.

## Interpretation limits

The four scorecards are task/evaluator-specific. Learning tests in-context adaptation, memory tests bounded tool-mediated recall, and autonomy tests bounded multi-node execution. No combined intelligence score is defined. These results do not establish general intelligence.
