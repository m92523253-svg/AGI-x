<div align="center">

<img src="assets/agix-experimental-banner.svg" alt="AGI-X — Experimental Intelligence Research" width="100%" />

### AN EXPERIMENTAL INTELLIGENCE RESEARCH PLATFORM

**Build. Observe. Challenge. Verify. Evolve.**

*An open research platform for investigating autonomous learning, persistent experience, scientific discovery, and measurable capability development.*

[**Explore the Lab**](docs/README.md) · [**Architecture**](docs/architecture/README.md) · [**Research**](docs/research/README.md) · [**Benchmarks**](docs/benchmarks/README.md) · [**Roadmap**](docs/roadmap/README.md)

<br/>

<a href="https://github.com/m92523253-svg/AGI-x"><img src="https://img.shields.io/badge/PROJECT-EXPERIMENTAL-0B1220?style=for-the-badge&labelColor=111C35" alt="Experimental project" /></a>
<img src="https://img.shields.io/badge/PYTHON-3.11%2B-1677C8?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
<img src="https://img.shields.io/badge/VERSION-2.5.6-9B7BFF?style=for-the-badge" alt="Version 2.5.6" />

</div>

> [!IMPORTANT]
> **Research status:** AGI-X is experimental software. It does not claim that artificial general intelligence has been achieved. Capabilities must be demonstrated through reproducible experiments and independent verification.

---

## THE RESEARCH CONSOLE

| RESEARCH TRACK | FOCUS | STATUS |
| :-- | :-- | :-- |
| **AGI-X Platform** | Modular runtime, model interfaces, tools, persistence, verification, and safety | Active platform |
| **AGI-XAT 2.0** | Autonomous learning, persistent experience, capability remediation, and evaluation | Experimental |
| **ECLIPSE** | Causal capability improvement, knowledge provenance, metacognition, and controlled evolution | Proposed research direction |

<details>
<summary><strong>How to read these statuses</strong></summary>

- **Active platform** describes the current platform development line; it is not a claim that every end-to-end capability is validated.
- **Experimental** means implementation or evaluation is still being investigated.
- **Proposed** means the research direction is not yet an implemented subsystem.
- No live telemetry or continuously updating metrics are implied by this table.

</details>

## THE EXPERIMENTAL METHOD

<div align="center">

`HYPOTHESIZE`　→　`IMPLEMENT`　→　`SANDBOX`　→　`MEASURE`　→　`VERIFY`　→　`LEARN`

</div>

AGI-X is built around one principle: **demonstrate intelligence through measurable, reproducible capabilities—not architectural claims.**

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

**Important:** the GitHub `main` checkout is the project index and archive repository; it does not contain the unpacked `src/agix/` runtime tree. Do not run `pip install -e '.[dev]'` from the Git checkout root. The installable Stage 8.14.4.7 source is distributed in the validated source archive below.

1. Download and extract [AGI-X Stage 8.14.4.7 cumulative source (under 25 MB)](https://github.com/m92523253-svg/AGI-x/raw/refs/heads/main/AGI-X-Stage8.14.4.7-Cumulative-Source-20261205-r2.zip).
2. Open a terminal in the extracted directory containing `pyproject.toml` and `src/agix/`.
3. Create and activate a virtual environment, then install and test:

```bash
python -m venv .venv

# Linux/macOS
source .venv/bin/activate

# Windows PowerShell
# .venv\\Scripts\\Activate.ps1

python -m pip install -e '.[dev]' 'fastapi>=0.115,<0.116'
PYTHONPATH=src python -m pytest -q
agix-peer --help
```

The Stage 8.14.4.7 archive validation record reports a successful wheel build and 262 passing tests. See the [implementation and validation report](STAGE_8_14_4_7_VALIDATION.md) for the exact evidence boundary: its two-node integration test is local loopback, not a real independently administered two-host deployment.

The full test suite currently needs the explicit FastAPI 0.115.x constraint above: one legacy route-registration test inspects FastAPI route object internals that changed in later releases. The package metadata still permits newer FastAPI versions; that test must be modernized before the test-suite constraint can safely be removed.

Original AGI-X-authored work identified in [LICENSE-SCOPE.md](LICENSE-SCOPE.md) is licensed under the [Apache License 2.0](LICENSE). The grant is deliberately scoped: third-party components, nested archives, datasets, generated outputs, and files with separate or unknown provenance are excluded. See [NOTICE](NOTICE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md); preserve all component-specific license and attribution notices.

For node provisioning and peer operations, begin with the [Stage 8.14.4.7 release notes](RELEASE_NOTES_STAGE_8_14_4_7.md) and the operational guide in the release archive.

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

## License

Original AGI-X-authored work in the scope defined by [LICENSE-SCOPE.md](LICENSE-SCOPE.md) is licensed under **Apache-2.0**.

- [LICENSE](LICENSE) — full Apache License 2.0 text and scope notice.
- [LICENSE-SCOPE.md](LICENSE-SCOPE.md) — exact covered work and exclusions.
- [NOTICE](NOTICE) — copyright and attribution notices.
- [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) — separately licensed components identified in bundled archives.

The root license does not relicense every repository file or ZIP archive. HAGI, the Grok-workspace skills, third-party code, datasets, generated outputs, and materials with unknown provenance remain under their own terms or excluded from the grant.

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

## Angelina Engine (experimental)

The `angelina_engine.py` module is an experimental, bounded execution framework. It provides pluggable strategies, a caller-supplied verifier, local JSON history, and execution reporting.

Run the demonstration:

```bash
python angelina_engine.py
```

**Important limitations:** the bundled example strategy and verifier are demonstrations, not a general research agent or an independent third-party verification system. A verifier must explicitly set `independent=True` before the engine will label a result independently verified; this remains an assertion by the verifier author, not external attestation. JSON memory stores attempt history and resumable objective checkpoints. To resume after a restart, construct the same objective with its original `objective_id`, use the same memory file, and call `solve(objective, resume=True)`. Resume is checkpoint-based and does not restore arbitrary in-memory objects or external side effects; strategy callbacks must be safe to retry. Strategy callbacks execute in-process and are not sandboxed or forcibly timed out, so the runtime limit is checked between attempts and cannot interrupt a blocked callback. The verifier is responsible for checking the objective's success criteria. Treat outputs and verification claims according to the actual verifier and evidence supplied by the caller.

## License

Original AGI-X source code and project documentation explicitly identified in [LICENSE-SCOPE.md](LICENSE-SCOPE.md) are released under the [Apache License 2.0](LICENSE). This is a **scoped grant**, not a blanket license for every file in this repository. Historical ZIP archives, financial datasets, generated artifacts, imported materials, and third-party components are excluded unless separately licensed. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and preserve the separate HAGI and Grok-workspace notices when redistributing those components.
