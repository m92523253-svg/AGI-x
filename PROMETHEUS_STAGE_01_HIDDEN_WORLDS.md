# PROMETHEUS Stage 1 — Hidden Worlds and First Discovery Results

## Environment families implemented

The current `agix_xat/prometheus/worlds.py` implements five deterministic families:

1. Arithmetic affine transformations.
2. Quadratic sequence generation.
3. Linear causal relationships with observation/intervention operations.
4. Modular affine tool behaviour.
5. Piecewise affine adversarial worlds with a change point.

The world session exposes a bounded action interface and observations. The evaluator owns the hidden answer key and sealed holdouts. The new discovery view removes the environment seed and the seed-derived world identifier from agent-visible state.

## Completed arithmetic discovery campaign

The Unknown Universe campaign completed in [GitHub Actions run #49759194981](https://github.com/m92523253-svg/AGI-x/actions/runs/49759194981).

Three seeds (431, 503, 719) were tested. Each started with 132 candidate affine hypotheses from a documented prior independent of the environment seed. The active experimentalist selected informative queries, eliminated incompatible hypotheses and retained exactly one mechanism after two observations.

All three discovered mechanisms compiled and passed six sealed holdout cases. Each produced a verified CSG, survived the sampled falsification suite, was recovered after closing/reopening SQLite and replayed successfully on four new inputs in a fresh session.

The no-genome control rediscovered each rule from scratch using two queries. The stored-genome condition reused the verified mechanism without repeating discovery queries.

## Evidence and hashes

The raw campaign archive is preserved in:
- `experiments/results/prometheus-unknown-universe-20261216.zip`
- `experiments/results/prometheus-unknown-universe-20261216.zip.sha256`

Archive SHA-256: `631de5574cdf40dffb21ff2a3677b8bd9ddc52be23979f00e884b543a3b6a1ea`.

Inner JSON SHA-256: `87f7fb0870def2bf4a765828d5dd803fee8f7c93d82d0827a8c8c3252fb9c50f`.

## Limitations

- Only arithmetic affine worlds were used in the completed discovery campaign.
- The discovery process is a deterministic algorithmic experimentalist, not a live language model.
- The finite prior assumes the documented parameter family; out-of-prior worlds must fail rather than be forced into an answer.
- The evaluator is a separate capability in the same Python process, not hardened process isolation.
- The finite sealed holdout does not establish universal correctness.
- Sequence, causal, tool and adversarial worlds still require their own autonomous discovery experiments.

## Acceptance status

**Stage 1: EXPERIMENTALLY_DEMONSTRATED for the arithmetic pilot only.** Broader hidden-world coverage and independent process isolation remain open.
