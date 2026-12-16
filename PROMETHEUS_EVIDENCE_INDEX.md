# PROMETHEUS Evidence Index

## Verified Unknown Universe campaign

- Workflow run: [#49759194981 — SUCCESS](https://github.com/m92523253-svg/AGI-x/actions/runs/49759194981)
- Executed commit: `1cae0a0af16eaa72d17eabf85ab0ae5a5dafc664`
- Evidence archive commit: [`da2a3f3`](https://github.com/m92523253-svg/AGI-x/commit/da2a3f3d132844cde074fa752830a01940eebaf7)
- Archive path: `experiments/results/prometheus-unknown-universe-20261216.zip`
- Sidecar path: `experiments/results/prometheus-unknown-universe-20261216.zip.sha256`
- Archive SHA-256: `631de5574cdf40dffb21ff2a3677b8bd9ddc52be23979f00e884b543a3b6a1ea`
- Inner JSON SHA-256: `87f7fb0870def2bf4a765828d5dd803fee8f7c93d82d0827a8c8c3252fb9c50f`

### Independently replayed results

| Seed | Discovery | Queries | Holdout | Fresh session | CSG recovery |
|---:|---|---:|---:|---:|---|
| 431 | y = 4x − 9 | 2 | 6/6 | 4/4 | VERIFIED |
| 503 | y = 3x − 5 | 2 | 6/6 | 4/4 | VERIFIED |
| 719 | y = 4x − 6 | 2 | 6/6 | 4/4 | VERIFIED |

Independent artifact replay verified:
- Artifact and internal JSON checksums.
- Discovered parameters against evaluator-only ground truth.
- All 6 discovery observations.
- All 18 sealed holdout cases.
- All 12 fresh-session replay cases.
- Three verified genomes recovered after registry restart.
- Three no-genome controls rediscovered the mechanism.

### CI validation

- Compilation: passed.
- Ruff: passed.
- Full regression suite: 400 passed, 33 warnings.
- Three-seed campaign: passed.
- Artifact upload: passed.

## Historical and failed runs

- [#49741537616](https://github.com/m92523253-svg/AGI-x/actions/runs/49741537616): original audited transfer baseline CI passed.
- [#49758037789](https://github.com/m92523253-svg/AGI-x/actions/runs/49758037789): malformed import syntax; preserved as failure evidence.
- [#49758295008](https://github.com/m92523253-svg/AGI-x/actions/runs/49758295008): malformed package export list; preserved as failure evidence.
- [#49758629026](https://github.com/m92523253-svg/AGI-x/actions/runs/49758629026): stale agent-view world identifier in genome provenance; 398 passed and 2 failed; corrected.
- [#49758895250](https://github.com/m92523253-svg/AGI-x/actions/runs/49758895250): all 400 tests passed, but campaign runner lacked repository-root import bootstrap; corrected.

## Interpretation boundary

This is a deterministic algorithmic discovery pilot over a finite affine hypothesis class. It is not a live-model experiment, cross-model transfer, open-ended scientific discovery or evidence of AGI. The evaluator is separate from the discovery interface but not a hardened external service. Finite holdout survival is not proof of universal correctness.
