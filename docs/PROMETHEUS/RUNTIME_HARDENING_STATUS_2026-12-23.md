# PROMETHEUS runtime hardening — status and evidence

**Date:** 2026-12-23  
**Repository:** `m92523253-svg/AGI-x`  
**Work branch:** `research/prometheus-runtime-hardening`  
**Validated code commit:** `696e9a1bb1be38633eb8ea10e614c5620a24693d`  
**Documentation branch head before this record:** `143c056b1909b5cf7b3f186fdc7f4222ac956374`  
**Protected AGI-XAT baseline commit observed:** `ed38a3884be5e6c3ec5b68f5ce6a80c371b64c74`

This is a bounded engineering checkpoint, not a release declaration, security certification, or claim of AGI.

## 1. Scope inspected

Repository metadata, branch inventory, PR #9, PROMETHEUS runtime workflow, application, CSG implementation, job queue, tests, and recent Actions failure logs were inspected. The default branch is `main`. The baseline branch was observed at the commit above; its artifact checksums were not recomputed in this cycle. No baseline refs or artifacts were modified.

## 2. Engineering changes

All changes are committed to `research/prometheus-runtime-hardening`; no PR was merged.

- Made the root AGIX continuity import optional on focused branches where the AGIX package is absent, without suppressing missing submodules inside an installed package.
- Installed the `pytest-asyncio` plugin required by pytest configuration.
- Protected non-health API routes with `PROMETHEUS_ACCESS_TOKEN`; missing credentials fail closed.
- Separated CSG verifier authentication into `X-PROMETHEUS-VERIFIER-TOKEN`, distinct from the API bearer token.
- Bound CSG verification to the exact immutable genome payload digest; promotion checks the verification digest against the stored CSG digest.
- Added a migration for legacy verification tables. Old unbound verification records cannot promote genomes.
- Added transactional job fencing with monotonically increasing tokens. Recovery increments the token; stale workers cannot commit terminal results.
- Added `experiment_job_events` audit records for stale completion rejection and accepted terminal commits.
- Prevented jobs from being marked completed without a JSON object result.

## 3. Key commits

- `c2c1655824dab985b71e6b1417721be1a23bb965` — optional continuity import.
- `c01477466ccc0ae7b605b2844c270ec2ce4d55e1` — pytest plugin.
- `0feacc9c6342c17622a36c7e4f7b920ec5e2dd13` — worker fencing.
- `b708368b0c8e81a3fec29eb6fb090091c9ee4618` — fencing regression tests.
- `2097fb19d97bb0e64cc64e935b1024d55fa64e39` — CI runs queue recovery tests.
- `a1d91f23982d7982d0d0f7a12929a2c82865ce87` — separate verifier credential header.
- `efaebfec3fdad7b128d909f90544d148acc57c3f` — API/verifier authentication tests.
- `e6cb824b78c5a3310fbcdb141e1d2252414bf08d` — CSG genome digest binding.
- `b2f080b448994e80f5664f8ada6f59d591c6296e` — CSG digest regression coverage.
- `15893d8cc26898d60a94f25c107be699d98c9a3e` — mismatched digest rejection.
- `a46be9f799837619ca6cc90a8343b5c69db61053` — reject success without valid result.
- `696e9a1bb1be38633eb8ea10e614c5620a24693d` — missing-result regression test.

## 4. Verification

GitHub Actions executed:

```bash
python -m pytest -q prometheus_engine/test_engine.py test_async_jobs.py
```

**Successful run:** [51261828191](https://github.com/m92523253-svg/AGI-x/actions/runs/51261828191)

**Result: 14 passed, 3 warnings.**

Coverage includes API authentication, verifier allowlisting, CSG lifecycle and digest binding, session persistence, queue limits, restart recovery, stale-worker fencing, exclusive claims, and invalid-result rejection.

Earlier failed runs were preserved:
- [51261352201](https://github.com/m92523253-svg/AGI-x/actions/runs/51261352201): root import issue fixed; then missing API test credentials exposed.
- [51261594837](https://github.com/m92523253-svg/AGI-x/actions/runs/51261594837): tests did not yet supply API credentials.
- [51261765988](https://github.com/m92523253-svg/AGI-x/actions/runs/51261765988): a test fixture attempted to create the same immutable CSG version twice; corrected in the next test commit.

The successful test run validates code commit `696e9a1bb1be38633eb8ea10e614c5620a24693d`. Subsequent changes to documentation do not change the tested source behavior.

## 5. Security and correctness limits

- API authentication and separate verifier authentication are implemented, but this is not a full deployment security review.
- A verifier allowlist and token are access controls, not proof of scientific independence.
- The CSG API binds verification to the exact genome digest, but does not fetch or independently validate the external artifact represented by `evidence_digest`.
- Worker fencing prevents stale commits. Recovery can re-execute tasks; exactly-once external side effects are not guaranteed.
- Lease expiry, renewal and worker heartbeats are not implemented.
- SQLite queue behavior is single-host; cross-host consensus and distributed recovery are not established.
- No live model-provider experiment or physical Android device acceptance was performed in this cycle.

## 6. AGI-XAT research boundary

Existing AGI-XAT evidence remains unchanged: the recorded experience-learning holdout did not improve over baseline, no verified procedure was promoted, cross-model transfer was not demonstrated, and the autonomous research cycle was inconclusive. These runtime repairs do not change those results.

## 7. Release gates

| Gate | Status | Evidence |
|---|---|---|
| Focused runtime regression | PASS | 14 tests passed |
| Full crash/recovery acceptance | BLOCKED | Lease expiry/renewal and full crash matrix remain |
| Security/adversarial acceptance | PARTIAL | Authentication covered; broader threat suite remains |
| CSG evidence verification | PARTIAL | Exact genome binding; external artifact not independently checked |
| Persistent learning | NOT DEMONSTRATED | Existing holdout result negative |
| Cross-model transfer | NOT DEMONSTRATED | No successful transfer evidence |
| Autonomous research | NOT DEMONSTRATED | Existing cycle inconclusive |
| Android physical-device acceptance | NOT TESTED | No real-device record |
| Publication | NOT APPROVED | No publication performed |

## 8. Next executable milestones

1. Add lease expiry, heartbeat renewal and expired-lease reclamation with fencing.
2. Add crash/restart tests before execution, during execution, after tool execution and during persistence.
3. Add idempotency keys and test duplicate delivery for side-effecting executors.
4. Bind CSG verification to retrievable signed evidence manifests and independently replayable fixtures.
5. Expand adversarial tests for secret access, namespace isolation, resource limits and nested permission escalation.
6. Reconcile this runtime with AGI-XAT Stage 3 without modifying the immutable baseline.
7. Re-run learning and transfer experiments only after P0 gates pass.

No PR merge, website update, Hugging Face publication, public release or deployment was performed.
