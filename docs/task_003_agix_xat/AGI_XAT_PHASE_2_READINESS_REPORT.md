# AGI-XAT Phase 2 readiness — interim evidence report

**Phase 2 status:** NOT OPEN  
**Acceptance specification:** [Frozen Phase 2 criteria](AGI_XAT_PHASE_2_FROZEN_ACCEPTANCE_CRITERIA.md)  
**Branch:** `research/agix-xat-persistent-autonomy`  
**Frozen baseline:** `baseline/agix-xat-0.2.1-live` (unchanged)

This is an interim evidence report. It does not declare Phase 2 open or complete.

## 1. Persistent recovery and worker evidence

The latest Task 003 CI run [#48970071042](https://github.com/m92523253-svg/AGI-x/actions/runs/48970071042) passed on commit `0cb9513a47f3c8d28e4884a11d9cfbd9079948ca`:

- 76 pytest tests passed.
- 7 unittest checks passed.
- Includes tests for explicit activation, lease contention/expiry, fencing, pause revocation, completed sub-operation replay without a second provider call, process-kill recovery, and a process kill after a provider result is held in worker memory but before its journal commit.
- Model-transfer pairing tests also require matching task hashes and distinct immutable model digests.
- The strict memory-transfer acceptance helper requires a verified procedure and all six memory attempts per model to pass.

Runtime integration workflow [#48969292056](https://github.com/m92523253-svg/AGI-x/actions/runs/48969292056) passed, including the independent runtime container build, Compose validation and controlled cross-session memory experiment.

### Controlled cross-session storage artifact

Artifact ID: `16615095291`  
SHA-256: `0e3819f4aca217fcc55aee7181786177e34a0d52e2745cbd42955c96a4cbc670`

The experiment passed both:
- explicit shared-namespace retrieval after reopening the SQLite store and constructing a fresh adapter; and
- the default per-session isolation control, where the second session correctly retrieved nothing.

**Limitation:** The provider was deterministic and its planner outputs were controlled. This validates the runtime/storage path, not live-model recall or cross-model application. It is single-host SQLite, not multi-host replication.

## 2. Procedural learning promotion — security correction

An audit found that public memory methods could previously mark a procedural record verified by supplying verifier metadata. That bypass is now closed in the feature branch:

- `record_procedure` always creates an unverified candidate, even if callers supply verifier-looking metadata.
- Generic `remember` normalizes procedural records to unverified.
- `verify` rejects procedural records; it remains available for semantic fact verification.
- Promotion is routed through the private capability used by the independent raw-attempt replay verifier.
- The verifier requires complete paired raw attempts, frozen task/evaluator/instance identity, evaluator replay, matching attempt-level model identity and digest, repeat stability, no paired regressions, full candidate success, and strict mean improvement.

Positive and negative tests exercise real raw-run replay fixtures and attempts to forge verified status through public memory methods.

The 75-test run above passed these changes, including the negative tests for forged procedural verification and the positive raw-run promotion path.

## 3. Historical learning retest artifact inspection

The archived affected-domain retest artifacts were downloaded and inspected:

- Run #7 artifact `16610156321`, SHA-256 `36a559c585de3f6bcd42ded6d9451248f14d41b2600aad1604b943f7769aab32`.
- Run #8 artifact `16609944606`, SHA-256 `8dc665bba652567f8749dee95d967cb4582873ad919bd9fc1fffd73859726091`.
- Original 42-attempt baseline artifact `16605267899`, SHA-256 `852919b27bcde536968e0d93a291a619abee2faf8850704e140b53d83a1a11e8`.

Learning scored 6/6 full successes in both retests, compared with 0/6 in the original baseline. However, the baseline's learning attempts do not contain attempt-level immutable model digests, and half of those baseline learning attempts lack attempt-level model identity entirely. Therefore these historical runs are useful comparative evidence, but **they do not qualify for verified procedural promotion under the frozen Phase 2 gate**.

## 4. Live unseen-task/model-transfer experiment

Workflow [#48967691027](https://github.com/m92523253-svg/AGI-x/actions/runs/48967691027) was still running at the last status check. No artifact had been published, so its raw attempts cannot yet be inspected.

Important limitation of that run: its command explicitly permits no verified procedure. When the memory store starts empty, the cross-session memory holdout is omitted. Even if the three non-memory holdout domains complete successfully, that run cannot establish cross-session procedural learning.

The initial live run uses two Ollama model versions (`qwen2.5:3b` and `qwen2.5:1.5b`). It is a same-provider model-version comparison, not cross-provider transfer. A dedicated second workflow [#48970120245](https://github.com/m92523253-svg/AGI-x/actions/runs/48970120245) is now running the live paired-strategy promotion first, then will run the same two models against a fresh-session verified-memory holdout. It is configured to fail closed if promotion fails or if any of the six memory-transfer attempts per model fail.

## 5. Phase 2 entry decision

**Not ready to open Phase 2 yet.**

Remaining blockers:
1. Complete and inspect the live holdout artifact; verify every expected attempt, paired prompt hash, model identity/digest, failure and evaluator replay.
2. Run a live paired strategy experiment that passes the independent promotion gate and persists a verified procedure. The old learning retests cannot substitute because of missing attempt-level model provenance.
3. Run a fresh-session, two-model transfer experiment with that genuinely promoted procedure. The memory-transfer task must be present and pass; it must not be skipped.
4. Obtain green CI for the latest process-kill test refinement and current transfer-digest pairing checks.
5. Publish a final readiness decision with links to the raw artifacts and checksums.

Until all entry-gate conditions in the frozen acceptance specification pass, Phase 2 remains pre-registered but unopened.
