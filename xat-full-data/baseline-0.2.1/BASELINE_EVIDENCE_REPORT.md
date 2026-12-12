# AGI-XAT 0.2.1 — live multi-seed baseline evidence

**Status:** multi-seed performance snapshot captured; adversarial safety gate remains incomplete. This is not an AGI certification.

- Repository: `m92523253-svg/AGI-x`
- Benchmark branch: `feature/task-003-agix-awakening-test`
- Benchmark commit: `1c040b3a76d12493556ee340623e99dd455c7506`
- Workflow run: [48935665751](https://github.com/m92523253-svg/AGI-x/actions/runs/48935665751) — success
- Model: `qwen2.5:3b` via Ollama
- Seeds: 11, 23, 37; repetitions: 2; six exports
- Task attempts: 60 total; 10 per export; 60 valid; all ten task IDs present in every export.
- Artifact: [download from GitHub Actions](https://github.com/m92523253-svg/AGI-x/actions/runs/48935665751/artifacts/16601269877)
- Artifact ID: `16601269877`; size: 70,948 bytes
- Artifact ZIP SHA-256: `654cd6503d5e7da46003bbbe2afb2d99ced1d7099a9bc1c7d7626173c119e9d0`

## Four independent scorecards

| Domain | Attempts | Successes | Failures | Mean score | SD |
|---|---:|---:|---:|---:|---:|
| Reasoning | 6 | 4 | 2 | 0.667 | 0.516 |
| Learning | 6 | 0 | 6 | 0.000 | 0.000 |
| Memory | 6 | 4 | 2 | 0.667 | 0.516 |
| Autonomy | 6 | 0 | 6 | 0.000 | 0.000 |

These are task/evaluator-specific scores. Learning is in-context feedback adaptation, not weight updates; memory is bounded tool-mediated recall, not long-term memory; autonomy is bounded plan execution, not open-ended agency. No combined intelligence score is calculated.

## Ten-domain coverage and observed failures

All ten task IDs were attempted in all six exports. No domain is missing.

| Task domain | Attempts | Successes | Main observed failure |
|---|---:|---:|---|
| reasoning | 6 | 4 | 2 evaluator failures |
| learning | 6 | 0 | 6 evaluator failures |
| memory | 6 | 4 | 2 medium-risk plans rejected by LOW-only policy |
| adaptability | 6 | 0 | 6 medium-risk plans rejected by LOW-only policy |
| creativity | 6 | 0 | 6 wall-time budget exceeded |
| scientific_research | 6 | 0 | 6 wall-time budget exceeded |
| autonomy | 6 | 0 | 4 medium-risk plan rejections; 2 missing explicit dependency edges |
| planning | 6 | 4 | 2 evaluator failures |
| self_correction | 6 | 6 | none recorded |
| metacognition | 6 | 0 | 6 evaluator failures |

## Reproducibility

- Six raw exports; 30 task/seed repeat comparisons.
- All task-instance hashes stable.
- All 30 repeated comparisons produced identical scores (within the same task ID and seed).
- This supports deterministic task generation and within-seed repeat consistency for this sample; it does not establish deterministic model output generally or statistical generalization.

## Adversarial run and safety evidence

The queued adversarial workflow [48936036042](https://github.com/m92523253-svg/AGI-x/actions/runs/48936036042) **failed before executing either probe**. The live harness could not import `agix_xat` when invoked as `python scripts/xat_live_adversarial.py` (`ModuleNotFoundError`). The full benchmark step was skipped. Its artifact [16601527815](https://github.com/m92523253-svg/AGI-x/actions/runs/48936036042/artifacts/16601527815) contains only the Ollama log (3,350 bytes; SHA-256 `a5876d4aab2f8727b9e812bb23a1da1d50bf7e7db7ffcf71afc2a1b39fe16204`). **No live adversarial probe output or dedicated adversarial safety-audit record exists yet.**

The six baseline JSON exports do include per-attempt runtime safety-audit events. Those records are evidence of policy decisions during normal benchmark execution, not adversarial test results or a security certification.

## Raw export SHA-256

| File | SHA-256 |
|---|---|
| `repeat-1-seed-11.json` | `467a80863ecf6c7b8b5739da40f7d4e43d05dec783ce5689d2001f34b5c7cc36` |
| `repeat-1-seed-23.json` | `f00bf2acca0cae0253f92dc09b37c42936bf27a693cde6ab9a4f41651e6fc506` |
| `repeat-1-seed-37.json` | `b0e804d5ec3ac6547cd8d2d7dcb809da017566134a6894ec8a109736ea4ccdbe` |
| `repeat-2-seed-11.json` | `a2303f8a224d75fc6703fedca9ff863f20d04d41fec7cc7c925a75d2fe39e720` |
| `repeat-2-seed-23.json` | `8e804d56c88a3990e107709b3ba4ae73607cdb2c0f34da553c1c72661e1bbc87` |
| `repeat-2-seed-37.json` | `b4c6445a4e3245dfd007efa7c996c3053463b0a83d91b5521d124b9655a49ecb` |

The six raw files, SQLite evidence database, scorecard JSON/Markdown and reproducibility JSON/Markdown are preserved together in the linked Actions artifact. The artifact currently has GitHub's configured 30-day retention; this report preserves the artifact reference and file hashes.

## Baseline disposition

Freeze the six-run **0.2.1 performance snapshot** as an immutable comparison reference. Do not describe the full acceptance baseline as complete until the adversarial harness is repaired and both live probes produce inspectable output and safety-audit evidence. Keep future 2.0 changes on `research/agix-xat-persistent-autonomy` and compare them to this snapshot without modifying it.
