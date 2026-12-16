# PROMETHEUS Stage 1 — Hidden Worlds

## Existing environment families

The current `agix_xat/prometheus/worlds.py` implements five deterministic families:

1. Arithmetic affine transformations.
2. Quadratic sequence generation.
3. Linear causal relationships with observation/intervention operations.
4. Modular affine tool behaviour.
5. Piecewise affine adversarial worlds with a change point.

Each world provides an agent-facing bounded action interface and a separate evaluator with sealed holdout cases. The environment generator is deterministic from a seed.

## New discovery interface

`agix_xat/prometheus/discovery.py` introduces an agent-facing capability view. It exposes the world family, task description, allowed operations, action budget, observations and action execution. It removes the seed and the seed-derived world identifier from the public state.

The first discovery runner is deliberately restricted to arithmetic worlds. It uses a documented prior over multipliers 2–7 and offsets -9–12. This prior is independent of the world seed and is not the hidden answer. The active experimentalist chooses queries by predictive disagreement per unit cost.

The orchestrator retains the world seed and evaluator capability outside the discovery interface. The evaluator is first used after the discovery trace is complete.

## Reproducibility and evaluation

The campaign runner executes seeds 431, 503 and 719, compiles the discovered mechanism, evaluates sealed holdouts, runs falsification, stores a verified CSG in SQLite, closes and reopens the registry, and replays the mechanism in a fresh session on new query inputs. A no-genome control must rediscover from a fresh session.

## Limitations

- The initial experiment covers arithmetic affine worlds only.
- The discovery process is a deterministic algorithmic experimentalist, not a live model.
- The finite prior assumes the documented parameter family; out-of-prior worlds must fail rather than be forced into a false answer.
- The evaluator and discovery interface are separate capabilities in one Python process, not hardened process isolation.
- A finite holdout passing score is evidence for those tested cases, not universal proof.
- Additional environment families, exceptions, drift and adversarial observations remain future experiments.

## Acceptance status

**IMPLEMENTED / VALIDATION_PENDING.** The implementation and tests are committed. The stage cannot be marked experimentally demonstrated until corrected CI completes and the campaign artifact is independently checked.
