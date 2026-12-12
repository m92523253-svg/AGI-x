# AGI-X

<p align="center">
  <img src="assets/agix-mark.svg" alt="AGI-X project mark" width="150" />
</p>

<p align="center">
  <strong>An experimental platform for autonomous intelligence research.</strong>
  <br />
  <sub>Measure capabilities through reproducible experiments—not architectural claims.</sub>
</p>

<p align="center">
  <a href="https://github.com/m92523253-svg/AGI-x"><img src="https://img.shields.io/badge/status-research%20platform-blue" alt="Research platform" /></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/version-2.5.6-informational" alt="Version 2.5.6" />
</p>

AGI-X is a modular research platform for building, testing, and evaluating autonomous AI systems. It brings together model interfaces, orchestration, persistent state, scientific workflows, independent verification, and safety controls.

**Scientific status:** AGI-X is an experimental research platform. This repository does not claim that artificial general intelligence has been achieved.

## Contents

- [Documentation hub](docs/README.md)
- [Project overview](#project-overview)
- [Current research](#current-research)
- [Platform capabilities](#platform-capabilities)
- [Architecture](#architecture)
- [Experiments and evidence](#experiments-and-evidence)
- [Safety and limitations](#safety-and-limitations)
- [Getting started](#getting-started)
- [Project documentation](#project-documentation)
- [Development](#development)
- [Roadmap](#roadmap)

## Project overview

The guiding principle is simple: **demonstrate intelligence through measurable, reproducible capabilities rather than architectural claims.**

AGI-X is developed as a modular codebase rather than a single-agent script. The platform is intended to support different model providers, bounded tool use, persistent research state, inspectable experiments, and independently checkable results.

The project has two closely related research tracks:

- **AGI-X platform:** the underlying runtime, research infrastructure, evidence handling, and node interoperability.
- **AGI-XAT (AGI-X Awakening Test):** a benchmark and experimental framework for measuring reasoning, learning, memory, adaptability, creativity, scientific research, autonomy, planning, self-correction, and metacognition.

## Current research

### AGI-X platform — Stage 8.14.4.7

The current root release candidate focuses on independent-node implementation, peer discovery, authenticated document exchange, and remote recovery.

Implemented in this candidate:

- Independently provisioned node identities and TLS certificate authorities.
- Signed, expiring peer cards and explicit fingerprint confirmation.
- Mutual-TLS protected peer communication.
- A persistent SQLite outbox with idempotency, delivery leases, bounded retries, and dead-letter handling.
- Operator-controlled grant renewal and replay.
- Document-only remote exchange; remote task execution and arbitrary tool invocation are not exposed.

See the [Stage 8.14.4.7 release notes](RELEASE_NOTES_STAGE_8_14_4_7.md).

### AGI-XAT 2.0 — Autonomous Learning and Persistent Intelligence

AGI-XAT 2.0 is being developed on a research branch and remains under experimental validation. Its Stage 3 work covers:

- Capability remediation for planning, execution, scientific task output, and constrained generation.
- Episodic, semantic, procedural, strategy, and working memory.
- Experience retrieval and verification-gated learning.
- Competing strategy generation and paired evaluation.
- Bounded scientific research campaigns.
- Metacognitive monitoring and capability-gap reporting.

Follow the [AGI-XAT 2.0 development pull request](https://github.com/m92523253-svg/AGI-x/pull/9) for the current implementation and evidence. The research branch is not represented as merged or production-ready.

## Platform capabilities

- **Model interfaces:** provider-independent interfaces and configurable model routing.
- **Orchestration:** bounded planning, task execution, retries, and resource budgets.
- **Persistent state:** storage interfaces and recovery-oriented persistence.
- **Research workflows:** hypotheses, experiment designs, evidence references, and research campaigns.
- **Verification:** reproducible task instances, evaluator-driven results, and evidence provenance.
- **Node interoperability:** authenticated peer identity and restricted document exchange.
- **Safety controls:** explicit permissions, bounded tools, operator approval, and audit trails.

Capabilities listed here describe implemented platform components; they do not imply that every end-to-end research or intelligence objective has passed acceptance.

## Architecture

The repository is organized as a modular Python project:

- `src/agix/` — core platform packages, orchestration, models, research, evidence, and AGIR node functionality.
- `tests/` — automated unit and integration tests.
- `docs/` — project documentation and operational guidance.
- `archive/` — historical release and source-document material.
- `configs/` — configuration examples.
- `lean/` — formalization workspace.
- `pyproject.toml` — package metadata, dependencies, and command-line entry points.

The package exposes the `agix`, `agix-recovery-chaos`, `agix-node`, and `agix-peer` command-line entry points.

## Experiments and evidence

AGI-X distinguishes implementation, test, and research evidence. A passing unit test does not establish a general capability, and a generated research plan is not a completed experiment.

For AGI-XAT, results are reported by task and evaluator. Raw attempts, frozen task instances, model provenance, repetitions, and known limitations should be inspected before making improvement claims.

Important current evidence boundaries:

- The Stage 8.14.4.7 two-node interoperability test uses separately provisioned identities and certificate authorities, but both services run on one machine.
- Actual deployment on two independently administered hosts has not been completed.
- Real cross-host partition and recovery have not been demonstrated.
- External trusted timestamping and independent third-party attestation are not implemented.
- AGI-XAT 2.0 capability improvements remain task-specific and must not be generalized into an AGI claim.

## Safety and limitations

- Remote node operations are restricted to signed document exchange.
- Peer trust requires explicit fingerprint verification.
- Private keys are not exchanged between peers.
- Tool permissions and execution budgets remain bounded.
- Research campaigns require explicit operator activation.
- Numerical, symbolic, formal, and independently attested evidence must remain distinct.
- No production security audit, comprehensive red-team certification, or AGI certification is claimed.

## Getting started

Requirements: Python 3.11 or newer.

```bash
git clone https://github.com/m92523253-svg/AGI-x.git
cd AGI-x

python -m venv .venv

# Linux/macOS
source .venv/bin/activate

# Windows PowerShell
# .venv\Scripts\Activate.ps1

python -m pip install -e '.[dev]'
PYTHONPATH=src pytest -q
```

For node provisioning and peer operations, begin with the [Stage 8.14.4.7 release notes](RELEASE_NOTES_STAGE_8_14_4_7.md) and the operational guide in the release branch.

## Project documentation

- [Documentation hub](docs/README.md) — architecture, research, benchmarks, roadmap, and contribution standards.
- [Architecture](docs/architecture/README.md) — system boundaries and architecture diagrams.
- [Research](docs/research/README.md) — experiment design and reproducibility requirements.
- [Benchmarks](docs/benchmarks/README.md) — evaluation methodology and evidence standards.
- [Roadmap](docs/roadmap/README.md) — development workstreams and milestone acceptance.
- [Contributing](.github/CONTRIBUTING.md) — engineering and research contribution guidance.
- [Stage 8.14.4.7 release notes](RELEASE_NOTES_STAGE_8_14_4_7.md) — delivered functionality, validation, and deployment limitations.
- [Master project archive](README_MASTER.md) — historical continuity reference and project background.
- [AGI-XAT 2.0 implementation](https://github.com/m92523253-svg/AGI-x/tree/research/agix-xat-2.0-stage3) — current Stage 3 research branch.
- [AGI-XAT 2.0 release and acceptance report](https://github.com/m92523253-svg/AGI-x/blob/research/agix-xat-2.0-stage3/docs/task_003_agix_xat/AGI_XAT_2.0_STAGE3_RELEASE.md) — implementation scope and acceptance gates.
- [42-attempt regression report](https://github.com/m92523253-svg/AGI-x/blob/research/agix-x-persistent-autonomy/docs/task_003_agix_xat/AGI_XAT_42_ATTEMPT_REGRESSION_RUN_48946205972.md) — inspected raw benchmark results and limitations.

## Development

Contributions and technical review are welcome. For substantial changes:

1. Explain the problem and the intended behavior.
2. Add or update focused tests.
3. Preserve frozen benchmark tasks and evaluators when testing runtime improvements.
4. Include reproducible evidence for performance or capability claims.
5. Document security implications and limitations.
6. Keep changes on a reviewable branch and use a pull request.

Do not include credentials, private keys, personal data, or unreviewed research claims in commits.

## Roadmap

The research direction is to strengthen persistent learning, cross-session continuity, model-independent cognition, autonomous scientific investigation, and independent verification. Each capability must be evaluated separately and supported by reproducible evidence before being described as achieved.

---

<p align="center">
  <sub>AGI-X · Experimental autonomous intelligence research</sub>
</p>
