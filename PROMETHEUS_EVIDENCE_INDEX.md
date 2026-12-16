# PROMETHEUS Evidence Index

## Full campaign

- [Workflow #49761837716 — SUCCESS](https://github.com/m92523253-svg/AGI-x/actions/runs/49761837716)
- Executed commit: `79df9f3e86e7d42ff5d4850288cf8ab5dbe8cb75`
- Evidence archive commit: [`2c7a3b2`](https://github.com/m92523253-svg/AGI-x/commit/2c7a3b249420eb2ae4a18ba26a54d1903c543269)
- Archive: `experiments/results/prometheus-full-campaign-20261216.zip`
- ZIP SHA-256: `a155d47b367fbce8956293a0c41dc173c3c1deec11d8b6cec2fff6b4014270d7`
- Unknown Universe JSON SHA-256: `87f7fb0870def2bf4a765828d5dd803fee8f7c93d82d0827a8c8c3252fb9c50f`
- Rule-drift JSON SHA-256: `ec310769a9258ea78dcc1f32cdd81c7a6d2095aa39e81092d53fb5edb3226c6e`
- Composition JSON SHA-256: `cc7be55414a946113d9e17ac5be6152ea12d227363cfce0c3acfd4005c0e721c`

## Unknown Universe

- [Workflow #49759194981](https://github.com/m92523253-svg/AGI-x/actions/runs/49759194981)
- 3/3 discovery; 18/18 holdout; 12/12 fresh-session replay; 3/3 verified genome recovery.
- Earlier standalone archive: `experiments/results/prometheus-unknown-universe-20261216.zip`.

## Rule-drift falsification

- [Workflow #49760548882](https://github.com/m92523253-svg/AGI-x/actions/runs/49760548882)
- 3 controlled drift seeds; 9 counterexamples; 3/3 genomes quarantined.
- Earlier standalone archive: `experiments/results/prometheus-counterfactual-20261216.zip`.

## Knowledge recombination

- Three pairs: (431,503), (503,719), (719,431).
- Six source CSGs verified.
- Composite outputs 18/18.
- First-only control 0/18.
- Second-only control 0/18.
- Independent mathematical replay recomputed all 18 outputs and verified the source-genome statuses.

## CI validation

Run #49761837716:
- Compilation passed.
- Ruff passed.
- Full regression suite: 404 passed, 33 warnings.
- All three campaign scripts passed.
- Evidence upload passed.

## Failure history

- #49758037789: malformed import syntax; repaired.
- #49758295008: malformed export list; repaired.
- #49758629026: 398 passed, 2 failed; provenance defect repaired.
- #49758895250: 400 passed; campaign import-path defect repaired.
- #49759194981: discovery campaign passed.
- #49760548882: rule-drift campaign passed.
- #49761837716: discovery, drift and composition campaigns all passed.

## Interpretation boundary

These are controlled deterministic algorithmic experiments over finite affine mechanisms. The rule-drift evaluator is orchestrator-constructed. The composition plan is generated from a known sequential task structure. These results do not establish live-model learning, cross-model transfer, open-ended scientific discovery or AGI. The evaluator is logically separate from discovery but not a hardened external service.
