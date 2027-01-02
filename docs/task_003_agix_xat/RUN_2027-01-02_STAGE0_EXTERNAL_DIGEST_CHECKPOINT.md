# AGI-XAT 2.0 — 2027-01-02 Stage 0 external digest binding checkpoint

## Repository state
- Repository: `m92523253-svg/AGI-x`
- Active experimental branch: `research/agix-xat-generalization-v1.2`
- Latest implementation commit: `190957a3c8da27c71bbee0ec03a03e7b8d60d136`
- Verifier feature commit: `019a702d1d95ced0179e91ab942f2d6f2fdf765b`
- Prior verified CI source commit: `42c48e21bfbe99869452ed5ec3a61fd3a4510f29`
- Latest prior report commit: `4c750f9dba49d4d77cbb6ad0d23010d271258692`
- PR #9 remains open/draft/unmerged.
- Historical baseline branch and historical task 1.1.0 were not written.
- No merge, deployment, publication, permission change, or Render action.

## Work completed
1. Added optional `expected_artifact_sha256` binding to `verify_artifact_payload`.
2. The verifier hashes canonical JSON (`sort_keys=True`, compact separators, `allow_nan=False`) and rejects a mismatch against an externally supplied 64-character lowercase SHA-256.
3. Added CLI support for `AGIX_XAT_EXPECTED_ARTIFACT_SHA256`.
4. Added a coordinated raw-output rewrite test. It updates the output, local checksum, evaluator evidence, score, status and aggregate fields. Internal replay still accepts this self-consistent record without an external pin; the externally pinned original canonical digest rejects it.
5. Added malformed external digest rejection test.

## Files changed
- `scripts/verify_polynomial_generalization_artifact.py`
- `tests/test_agix_xat_generalization_v1_2.py`

## Commits
- `019a702d1d95ced0179e91ab942f2d6f2fdf765b` — verifier external digest support.
- `190957a3c8da27c71bbee0ec03a03e7b8d60d136` — coordinated tampering regression tests.

## Tests and experiments
- Previous verified CI run `52974706757`: 326 passed, 33 warnings; Ruff and compilation passed.
- The same run's live polynomial job completed with 6 attempts, 0/6 strict successes, mean score 0.0; three timeouts and three completed but incorrect responses.
- Its independent replay reported 6/6 replayed and zero errors.
- Existing artifact ZIP SHA-256: `49e48b1bbbff5f3b39eed44cda469d6eb7772499e6a52113d254c1ce70bc6417`.
- Raw JSON SHA-256: `ddc8950c40534019e956c613f34992c584fddf091ae3dda38702c31dd55db187`.
- Replay JSON SHA-256: `84e6cfbcd28e775019b7ea3a72cacc055651dee38cf14ace78f9e8ffdeaa842d`.
- Model digest: `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`.
- No CI run for commits `019a702` or `190957a` was returned by the connected workflow-run lookup at checkpoint time. New tests are therefore NOT VERIFIED.

## Important trust boundary
The new external digest input is only useful when its expected value is obtained and protected outside the artifact being checked. The workflow does not currently have an independently protected digest source. Setting the environment variable to a value derived from the same mutable artifact would not add authenticity. Do not claim external attestation yet.

## Stage status
| Area | Status | Decision |
|---|---|---|
| Existing CI regression suite | TESTED, NOT EXPERIMENTALLY VALIDATED | 326 passed on prior commit |
| Canonical artifact digest binding | IMPLEMENTED, NOT VERIFIED | New code committed; new tests not yet run |
| Coordinated tampering test | IMPLEMENTED, NOT VERIFIED | Demonstrates why external pinning is required |
| Stage 0 evidence integrity | IN PROGRESS | No protected external digest/attestation configured |
| Stage 1 reasoning/generalization | TESTED, NOT EXPERIMENTALLY VALIDATED | Latest baseline 0/6 strict success |
| Persistent learning | NOT STARTED | No valid paired treatment/control |
| Cross-model transfer | NOT STARTED | No receiving-model experiment |

## Next concrete task
Run the new tests and Ruff on commit `190957a`. Then decide whether the repository can use a pre-existing protected CI secret as an independently provisioned canonical artifact digest for archived verification. Do not add new repository permissions or assume a secret exists. If no independent digest authority exists, document Stage 0's authenticity limitation and retain replay-only status. Only then proceed to broader fault injection and learning preregistration.
