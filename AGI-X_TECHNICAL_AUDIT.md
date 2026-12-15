# AGI-X technical audit

**Evidence cut:** 2026-12-15 UTC  
**Scope:** Public main branch plus current Task 003 / AGI-XAT research branches. This is a source and evidence review, not a full local execution or security audit.

## Executive finding

The research direction and evidence discipline are stronger than a typical promotional prototype: the repository distinguishes experimental from proposed work, preserves a frozen benchmark branch, records failed attempts, and includes replay verification. However, the public main branch currently has a material packaging/documentation mismatch: README installation instructions and pyproject metadata expect a src-based Python package, while the inspected main tree contains no src/ directory. GitHub also reports no repository license. These issues should be resolved before broad developer outreach.

## Component inventory

| Area | Evidence found | Audit status |
|---|---|---|
| Core platform | README and architecture describe modular runtime, model interfaces, orchestration, persistence, evidence and safety. Main tree does not contain the documented src/agix package. | Documented; main-branch implementation not present at documented paths |
| Model abstraction | AGI-XAT research branch includes ModelProvider/ModelRouter concepts and Ollama/OpenAI-compatible adapters. | Implemented on research branch; validate with current CI and live-provider traces |
| Planning/orchestration | AGI-XAT runner, planner and runtime adapter exist on research branch. | Implemented; observed planner/tool-contract failures and invalid output cases |
| Memory | Episodic/semantic/procedural/strategy/working memory contracts and SQLite/JSON stores are documented and present on research branch. | Implemented components; verified learning and transfer gates not passed |
| Persistence/recovery | Job/storage modules and restart/process-interruption tests exist. Readiness report records worker recovery tests and storage caveats. | Partial; full campaign M1-M6 acceptance not complete |
| Verification | Polynomial expression evaluator and raw-artifact replay verifier reconstruct task instances and rescore attempts. | Implemented in-repository replay; not third-party attestation |
| Safety | Bounded budgets, tool allowlists, explicit operator activation and unverified procedural-memory controls appear in docs and tests. | Some controls implemented; no comprehensive security audit or certification |
| Experiment management | GitHub Actions workflows, task catalogs, seeds, raw artifacts and checksums. | Strong research scaffolding; artifacts and retention need durable indexing |
| API / deployment | Existing static Hugging Face Space and separate RSI/Task 002 deployment are described in readiness report. | AGI-XAT production deployment not verified; do not conflate with Task 002 |
| Angelina engine | 21.5 KB experimental engine, JSON memory/checkpoints, strategy callbacks, verifier interface; 11 named regression tests. | Experimental; not a general research agent and callbacks are not sandboxed |

## Critical reproducibility blockers

### 1. Main-branch packaging mismatch — high severity

- Main README instructs users to run pip install -e '.[dev]' and PYTHONPATH=src pytest -q.
- Main pyproject.toml sets setuptools package discovery to where = ["src"] and declares entry points agix = agix.cli:main, agix-recovery-chaos, agix-node and agix-peer.
- The complete inspected main tree has 144 entries and no src/ directory.
- The README describes src/agix/ as the platform source, but this path is absent from the tree.
- Therefore the documented clean-checkout installation and CLI entry points are not substantiated by the current main tree. A clean build/install test is mandatory before advertising a clone-and-run experience.

### 2. No declared repository license — high severity

GitHub repository metadata reports license=null and no LICENSE file was present in the inspected main tree. A public repository is not automatically open-source licensed. Do not invite external code contributions or describe it as OSI-licensed until the owner chooses and adds a license.

### 3. Research branch discoverability — medium severity

The main README links to PR #9 and the Stage 3 branch, which is useful, but users must cross branch boundaries to find the current implementation. Publish a concise branch/commit-specific research quickstart after clean-install validation. Do not merge research code into main solely for campaign convenience.

### 4. Artifact durability — medium severity

Several benchmark results are GitHub Actions artifacts with finite retention. The repository documentation itself identifies the risk that artifacts are not durable research records. Maintain a checksummed, versioned artifact index and ensure raw artifacts remain accessible for the promised review period.

## Angelina engine review

Observed design:
- Objective schema validates non-empty objectives and criteria plus positive execution limits.
- Attempts retain strategy, timestamps, output, errors and evidence level.
- Strategy callbacks are caller-supplied Python callables.
- VerificationResult includes an explicit independent flag.
- Memory stores objective/attempt/lesson/strategy history and checkpoints in JSON.
- Resume uses the same objective_id and memory file.

Important limitations explicitly documented in main README:
- The bundled strategy and verifier are demonstrations.
- independent=True is an assertion by the verifier author, not external attestation.
- JSON history/checkpoints do not persist arbitrary in-memory objects or external side effects.
- Strategy callbacks run in-process, are not sandboxed, and cannot be forcibly interrupted while blocked.
- Runtime limits are checked between attempts, not during a callback.
- The verifier author remains responsible for checking success criteria.

Angelina is useful as a bounded persistence/execution demonstration. It must not be advertised as unrestricted autonomy, safe self-modification, a production agent runtime, or independent third-party verification.

## Tests and CI

- Main has 11 named Angelina regression tests.
- Angelina Engine CI runs compileall and unittest discovery on Python 3.11, 3.12 and 3.13.
- Latest inspected Angelina CI run: https://github.com/m92523253-svg/AGI-x/actions/runs/49486846542 — success on commit 57c0d960bef959971453ec0b1d0520104ae4a87c.
- Main documentation-quality run: https://github.com/m92523253-svg/AGI-x/actions/runs/49489357510 — success on main head ca6423ff13e5ac567b3147021a389890026cec49.
- Task 003 regression and runtime integration on Stage 3 head: runs 49496050109 and 49496050142 — both success.
- Stage 3 paired live-comparison workflow run 49496041218 completed its paired-live-comparison job and uploaded artifact 16862421889 (257,190 bytes). Job completion is not itself a benchmark improvement result.

A full clean checkout install, full test matrix, offline quickstart and independent developer reproduction were not executed in this audit session.

## Release and archive observations

- Published release metadata contains Stage 8.14.4.6 Under-25MB ZIP at 14,906,062 bytes and Stage 8.14.4.7 cumulative source ZIP at 17,561,496 bytes.
- The release also includes larger 29–35 MB assets. Keep the under-25MB archive rule for future downloadable project bundles.
- The main tree contains many historical ZIP archives. A developer-facing quickstart should point to one canonical source package rather than requiring readers to infer which archive is current.

## Security observations

Positive:
- Documentation calls for bounded tools, explicit permission checks, operator activation, least-privilege workflow permissions and no secrets in public commits.
- The Angelina CI workflow declares contents: read.
- The Stage 3 readiness report describes a fail-closed procedural-memory promotion gate.

Not established:
- No comprehensive security review, external penetration test, or red-team certification was found in the inspected materials.
- No independent audit of sandbox isolation or callback interruption was performed.
- No evidence here establishes production-grade secret handling or distributed trust.

## Recommended remediation order

1. Restore or correct the canonical package source layout and prove clean installation from main.
2. Add a license selected by the project owner.
3. Create a small deterministic offline quickstart with expected output and a smoke test.
4. Create a single AGI-XAT research index linking the exact Stage 3 commit, workflows, raw artifacts and replay verifier.
5. Retain complete negative and positive attempts, including failures and timeouts.
6. Keep all claims task-specific; do not turn a passing CI run into an intelligence claim.
7. Keep Angelina's limitations adjacent to its demo instructions.


## Superseding packaging and licensing result — 2026-12-15

The initial audit's package-install and no-license blockers have been resolved at the user-facing distribution level:

- [PR #21](https://github.com/m92523253-svg/AGI-x/pull/21) corrected the root README to use the actual cumulative source archive and added reproducible archive-install CI. The root Git checkout remains an index/archive repository rather than an unpacked source checkout.
- [PR #25](https://github.com/m92523253-svg/AGI-x/pull/25) merged a scoped Apache-2.0 grant for identified original AGI-X-authored work, added LICENSE-SCOPE.md, NOTICE and THIRD_PARTY_NOTICES.md, and added license metadata.
- Final CI [49547823357](https://github.com/m92523253-svg/AGI-x/actions/runs/49547823357) passed: 263 tests, 1 warning, compileall, CLI, package metadata validation, and licensed archive generation.
- The new source ZIP is 18,484,089 bytes and includes the license/scope/notice documents. The original historical archive was not modified.

The root Apache-2.0 grant is not a blanket license for all repository content. HAGI, Grok-workspace skills, nested archives, third-party materials, datasets, generated outputs, and unknown-provenance content remain excluded as defined in LICENSE-SCOPE.md.
