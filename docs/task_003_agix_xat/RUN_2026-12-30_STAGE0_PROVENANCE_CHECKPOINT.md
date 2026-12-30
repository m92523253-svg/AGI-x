# AGI-XAT 2.0 — 2026-12-30 Stage 0 provenance checkpoint

## Repository state inspected

- Repository: `m92523253-svg/AGI-x`
- Active branch: `research/agix-xat-generalization-v1.2`
- Latest commit created in this run: `e3cc808b829ec7715b1421767cc8960535265e9e`
- Parent: `1f7385c7562986ca3507d93bf543d55d2610da49`
- PR #9: open, draft, unmerged. No PR state changed.
- Frozen baseline was not written to. Historical task 1.1.0 was not changed.
- No deployment, publication, merge, Render action, or website update.

## Work completed

Changed only:

- `tests/test_agix_xat_generalization_v1_2.py`

Added three tests:

1. `test_independent_replay_rejects_coordinated_model_identity_rewrite_when_bound_externally`: rewrites artifact-level, attempt-level, and agent metadata identity fields together, then confirms an independently supplied expected identity rejects the forgery.
2. `test_independent_replay_rejects_source_commit_mismatch`: verifies the verifier rejects an artifact whose source commit differs from the externally supplied executing commit.
3. `test_replay_without_external_binding_is_consistency_not_authenticity`: explicitly documents and locks in the security boundary: a fully coordinated rewrite of a self-contained artifact can remain internally replay-consistent if no external trust binding is supplied.

The third test is intentionally not a security pass. It makes the limitation executable and prevents internal replay agreement from being misrepresented as authenticity.

## CI

- New test commit: `e3cc808b829ec7715b1421767cc8960535265e9e`
- Commit timestamp reported by GitHub: 2026-12-30T13:37:35Z.
- At inspection, no Actions run had yet appeared for this commit. The latest confirmed run is [52311861280](https://github.com/m92523253-svg/AGI-x/actions/runs/52311861280), head `dd2966e057bc71388c4fe95d06b0c278ce4e962b`, success; its test job ran 324 tests with 33 warnings, and the live baseline job completed.
- Therefore the three newly added tests are **committed but not yet CI-verified**. Do not attribute the 324-test result to `e3cc808`.

## Existing verifier boundary confirmed by source inspection

The replay verifier already supports external expected model identity and source commit arguments. Its CLI reads:

- `AGIX_XAT_EXPECTED_MODEL_PROVIDER`
- `AGIX_XAT_EXPECTED_MODEL`
- `AGIX_XAT_MODEL_DIGEST`
- `GITHUB_SHA`

The live workflow sets the expected provider/model and captures the model digest; GitHub Actions supplies `GITHUB_SHA`. This binds the live CI replay to runtime values independently of duplicated artifact fields. However, this does not provide a portable archival signature. A separately protected signature/attestation or immutable external evidence store remains necessary for authenticity beyond the CI execution boundary.

## Latest measured baseline (unchanged)

Run [52311861280](https://github.com/m92523253-svg/AGI-x/actions/runs/52311861280), artifact [18056738513](https://github.com/m92523253-svg/AGI-x/actions/runs/52311861280/artifacts/18056738513):

- Ollama `qwen2.5:3b`, digest `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`.
- Six attempts, seeds 101/211/307, two repetitions each.
- Strict successes: 0/6; mean score: 0.10416666666666667; repeat stability: false.
- Independent replay: six attempts replayed, zero replay errors.
- ZIP SHA-256: `23bfbedf0665efbf289540584dc86032be5c407dc464069c9e7dcdc28a9b6c0c`.
- Raw JSON SHA-256: `fce5c902a450d7edf6bebbbf9c6848652ba7b7c75f1375f5aaabd2b28cd19660`.

This is a no-memory baseline, not a learning or transfer experiment.

## Public research checked on 2026-12-30

- [When Agent Evaluation Becomes Unreliable](https://arxiv.org/abs/2610.16067), 2026-10-12: motivates known-answer controls and injected oracle faults; reports that replay correction materially changed benchmark pass labels.
- [ContractBench](https://www.microsoft.com/en-us/research/publication/contractbench-can-llm-agents-preserve-observation-contracts/), NeurIPS 2026 (May 2026): uses deterministic validators and SHA-256 checks for intermediate artifact integrity, while emphasizing that capability and contract preservation are distinct.
- [AgentSuite / COBA](https://proceedings.mlr.press/v306/suh26a.html), ICML 2026: audits user, environment, ground truth, and evaluation components separately.

These sources inform test design only; they are not AGI-XAT evidence.

## Acceptance

| Area | Status | Decision |
|---|---|---|
| Replay score recomputation | TESTED, NOT EXPERIMENTALLY VALIDATED | Existing CI and six-attempt replay passed |
| External model/source binding | IMPLEMENTED, NOT VERIFIED | Three new regression tests await CI |
| Self-contained coordinated-tamper boundary | IMPLEMENTED, NOT VERIFIED | Explicit limitation test awaits CI |
| Stage 0 evidence integrity | IN PROGRESS | External CI binding exists; protected archival attestation still missing |
| Stage 1 reasoning/generalization | TESTED, NOT EXPERIMENTALLY VALIDATED | 0/6 strict successes; repeat stability false |
| Persistent learning | NOT STARTED | No preregistered paired treatment/control |
| Cross-model transfer | NOT STARTED | No qualifying receiving-model experiment |
| Overall acceptance | NOT ACCEPTED | No promotion justified |

## Next action

Inspect the Actions run for `e3cc808` as soon as it appears and read the actual job logs. If CI passes, proceed with raw-response/hash/score coordinated tampering and duplicate/missing attempt cases. Keep protected signature/attestation design separate; do not call a sidecar checksum a signature. If CI fails, fix the specific defect without weakening the tests.
