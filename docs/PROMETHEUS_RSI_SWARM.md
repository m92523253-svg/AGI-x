# PROMETHEUS RSI specialist swarm

Each RSI cycle now runs 15 role-conditioned specialist prompts before the patch proposer and adversarial critic. Roles cover orchestration, research, architecture, hidden worlds, experimental design, mechanism compilation, genome lifecycle, falsification, recombination, transfer, evolution, metacognition, benchmarking, safety and integration.

## Execution

- All specialists use the configured local Ollama model; the default is Qwen2.5-Coder 7B.
- Up to three role prompts execute concurrently by default. RSI_SWARM_WORKERS can be set from 1 to 4.
- Each role receives a focused source slice from its ROLE_FILES mapping, capped at 7,000 characters.
- Structured reports are sanitized and size-bounded, then persisted in CycleMemory.swarm_reports by base commit and role.
- Failed roles are isolated; remaining specialists still run. The proposer receives a bounded report summary, and the critic receives a separate summary.
- The code proposer still emits one unified diff, and the existing path allowlist, baseline tests, network-disabled Docker candidate tests, and critic gate remain mandatory.

## Evidence semantics

These are role-conditioned prompts against one shared model, not 15 independent models. Their outputs are hypotheses and code-review leads, not independent verification, evidence attestation or scientific proof. A failed role is recorded, not hidden. The separate critic is also the same model family and must not be described as an independent verifier.

The persistent CSG swarm ledger in agix_xat.prometheus.swarm is a separate durable task-control plane with worker/reviewer/integrator/approver gates and per-actor API tokens. The RSI specialist swarm is a per-cycle analysis fan-out that feeds the patch proposer.


## Persistent storage bounds

Raw per-role reports are retained for the latest 150,000 role rows by default (about 10,000 complete 15-role cycles). Older raw role payloads are pruned while the separate RSI cycle outcome/history table remains intact. Override with `RSI_SWARM_REPORT_RETENTION`. The CSG genome registry and durable loop journal have separate retention and audit policies; this setting does not prune them.
