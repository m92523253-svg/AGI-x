# Main-branch packaging and licensing forensic audit

**Checked:** 2026-12-15 UTC  
**Repository:** https://github.com/m92523253-svg/AGI-x  
**Inspected ref:** `main` at `ca6423ff13e5ac567b3147021a389890026cec49`  
**Campaign branch:** `campaign/global-visibility-2026-12`  
**Disposition:** BLOCKED — do not publish an installable package claim or submit the project as an open-source package yet.

## Executive finding

The packaging blocker is not just a setuptools search-path typo. The tracked `main` Git tree does not contain the unpacked package modules referenced by its root packaging metadata, root import, or console entry points. However, `main` does contain the 17,561,496-byte Stage 8.14.4.7 cumulative source ZIP. The separate Stage 8.14.4.7 validation report records a successful wheel build and 262 passing tests from the extracted release source. Thus the validated release archive exists; the defect is that the repository-root checkout and its quickstart instructions imply that the package is unpacked there. A metadata-only fix to the Git checkout would still leave missing runtime modules.

The licensing blocker is also not solved by adding a generic license file. The repository contains many historical ZIP archives and imported materials. Rights and provenance need to be established before a blanket license can truthfully cover the entire repository.

## Reproducible repository evidence

### 1. Packaging metadata

At the inspected main commit, `pyproject.toml` declares:

- Distribution name: `agi-x`
- Version: `2.5.6`
- Build backend: `setuptools.build_meta`
- Package discovery: `where = ["src"]`
- Console scripts:
  - `agix = agix.cli:main`
  - `agix-recovery-chaos = agix.infrastructure.recovery_chaos:main`
  - `agix-node = agix.agir.node_cli:main`
  - `agix-peer = agix.agir.peer_cli:main`

### 2. Actual main tree

A complete recursive Git tree query returned 144 entries and `truncated=false`. The tree contains:

- No `src/` directory.
- No `agix/` package directory.
- No `agix_xat/` package directory.
- No `LICENSE`, `LICENCE`, or `COPYING` file.
- A root `__init__.py`, `angelina_engine.py`, `RSI_ENGINE.py`, several root-level scripts, documentation, tests, and historical archives.

The root `__init__.py` imports `agix.continuity`, which is absent from the main tree. This makes the root module import path inconsistent with the tracked source.

### 3. README install promise

The main README (before draft PR #21) told users to run:

```bash
python -m pip install -e '.[dev]'
PYTHONPATH=src pytest -q
```

It also describes `src/agix/` as the package layout. That path is absent from the inspected tree. The install and CLI commands are therefore not verified and must not be advertised as working.

### 4. Branch comparison does not supply a safe drop-in repair

The Stage 3 AGI-XAT research branch contains a separate root-level `agix_xat/` package and a modified `pyproject.toml` that searches both `.` and `src`. Its root `__init__.py` was also made tolerant of the absent optional `agix` package. However:

- This is a distinct research branch, not the main-branch release source.
- It does not provide the missing `agix/` modules referenced by the console entry points.
- Copying research-branch code into main would cross the existing branch boundary and alter the intended development line.

Therefore this branch comparison is diagnostic evidence, not authorization to merge or copy the research implementation.

## Safe repair decision

Do **not**:
- Change `where = ["src"]` to `where = ["."]` and declare the problem solved.
- Add empty or stub `agix` modules just to make wheel metadata pass.
- Remove CLI commands without confirming the intended supported interface.
- Copy AGI-XAT research-branch code into main as an unreviewed packaging workaround.
- Claim that a wheel, editable install, or clean quickstart has passed without executing it against the actual intended source tree.

A safe repository repair can either restore the exact canonical runtime source tree into a reviewed main-branch layout or make the documented install path explicitly extract the validated release archive. A draft PR (#21) now implements the latter documentation path and adds CI to repeat extraction, installation, compilation, test-suite and CLI checks. The new CI run is pending; the existing archive validation report is prior evidence, not a pass for this new workflow. Historical releases and frozen benchmark baselines remain unchanged.

## Licensing / provenance decision

GitHub repository metadata and the tracked tree show no declared license file. A public repository is not automatically licensed for reuse or redistribution.

The release archive itself was scanned in CI: 322 entries; no LICENSE/LICENCE/COPYING/NOTICE/AUTHORS/COPYRIGHT/PATENTS path was found in the outer archive; 171 package-source/metadata files had no SPDX/copyright/license header marker; and 23 nested historical release ZIPs inspected one level deep had no matching license-named paths. The package metadata has no license field or license classifiers. This is not proof of authorship or third-party status, and the nested archives were not recursively unpacked beyond one level. Before adding a top-level license, the repository owner needs to confirm:
1. Which files and directories are original work owned or controlled by the project owner.
2. Which archives contain third-party code, assets, datasets, or license notices.
3. Whether any files have incompatible, missing, or unknown licensing terms.
4. Whether the intended license should apply to all original source, documentation, benchmark assets, and future contributions, or only a clearly scoped subset.

Until this inventory is complete and the owner explicitly selects the license, the repository must be described as **public, but currently unlicensed**—not as open source. Do not add a license on the owner's behalf.

## External submission consequences

- No external target is cleared to receive a claim that AGI-X is a verified installable/open-source package.
- `Git-Deoloper/Awesome-AI-Agents` has a clear one-entry Markdown PR format and explicitly distinguishes open-source, source-available, and commercial entries; its contribution guide requires an official link, accurate status, and correct category. A factual draft is prepared separately, but no PR was submitted.
- `korchasa/awesome-ai-agents` says project PRs are welcome, but its repository currently exposes only a generated README and license at the root, with no contribution guide or structured data source. A one-line draft is prepared separately; no PR was submitted.
- The GitHub connector exposes no fork-creation operation. Do not create a branch directly in a third-party repository or claim a PR was submitted. A fork owned by the project account is required before a normal contribution PR can be opened.
- The campaign did not modify main, the public project website, historical release artifacts, or frozen benchmark baselines.

## Verification status

| Check | Result |
|---|---|
| Main recursive tree inspected | PASS; 144 entries, not truncated |
| `src/` package path present | FAIL; absent |
| `agix/` package present | FAIL; absent |
| Declared CLI target modules present | FAIL; absent from main tree |
| Root import consistent with tree | FAIL; imports absent `agix.continuity` |
| LICENSE file present | FAIL; absent |
| Clean wheel build/install from main checkout root | NOT VALID; unpacked `src/agix` is absent |
| Wheel build from extracted Stage 8.14.4.7 release archive | PASS in existing validation report; 262 tests passed |
| Reproduced archive install / compile / tests / CLI on Python 3.11 | PASS in draft PR #21 CI; 263 passed, 1 warning |
| New archive-install CI run on draft PR #21 | PASS; run 49543718999; 263 passed, 1 warning; CLI help passed |
| External PRs | 0 submitted |
| Main branch modified | NO |

This audit records observed repository state; it does not claim the packaging or licensing blocker has been fixed.


## Archive-backed release evidence clarification

The source archive is present in the main repository as `AGI-X-Stage8.14.4.7-Cumulative-Source-20261205-r2.zip` (17,561,496 bytes). The main-branch report `STAGE_8_14_4_7_VALIDATION.md` records that the extracted release source passed 262 tests and built `agi_x-2.5.6-py3-none-any.whl`; it also verifies that `agix-peer` is included. Therefore, do not describe Stage 8.14.4.7 itself as unbuildable. The specific defect is the mismatch between the repository-root checkout (which omits the unpacked source tree) and the root README's previous clone-then-install instructions.

Draft PR [#21](https://github.com/m92523253-svg/AGI-x/pull/21) now directs users to the validated source archive and adds a CI workflow to repeat extraction, install, compile, pytest, and CLI checks. Its run [49543229424](https://github.com/m92523253-svg/AGI-x/actions/runs/49543229424) was observed in progress; no result is claimed yet.


## Reproduced archive install and test result

Draft PR [#21](https://github.com/m92523253-svg/AGI-x/pull/21) now has a successful archive-install workflow: [run 49543718999](https://github.com/m92523253-svg/AGI-x/actions/runs/49543718999). On Python 3.11 it extracted the exact cumulative source archive, installed `.[dev]` with FastAPI constrained to 0.115.x, compiled `src/agix`, ran **263 tests successfully with 1 warning**, and verified `agix-peer --help`. The documentation-quality workflow also passed: [run 49543719015](https://github.com/m92523253-svg/AGI-x/actions/runs/49543719015).

The first unconstrained CI attempt exposed a compatibility failure: one legacy route-registration test assumes every object in `app.routes` has a `.path` attribute; newer FastAPI 0.168.1 uses an internal `_IncludedRouter` object without that attribute. The PR now documents and tests with `fastapi>=0.115,<0.116`. The release archive's package metadata still allows later FastAPI versions; that legacy test should be modernized before removing the test-environment pin.

## Archive provenance scan

The CI inventory artifact found no license-named paths in the outer archive, no matching license paths in the 23 nested release archives inspected one level deep, no SPDX/copyright/license markers in 171 package source/metadata files, and no license field/classifiers in `pyproject.toml`. The inventory report is committed separately as `AGIX_ARCHIVE_LICENSE_PROVENANCE_SCAN_2026-12-15.md`. This is a reproducible file inventory, not proof of ownership or a legal opinion.

## Final licensing disposition — 2026-12-15

The owner has explicitly authorized Apache-2.0 for original AGI-X work and confirmed sole ownership. PR #22 merged the canonical LICENSE, scope schedule, NOTICE, and third-party inventory. PR #25 merged the README correction, package metadata, and reproducible licensed-archive build pipeline as commit `2d430dd0badf03ef96891286b13b9807bb34c577`.

The final CI run [49547823357](https://github.com/m92523253-svg/AGI-x/actions/runs/49547823357) passed: 263 tests, 1 warning; install, compile, CLI, license overlay, package metadata validation, archive contents, and size gate all passed. The generated self-contained source ZIP is 18,484,089 bytes and includes LICENSE, LICENSE-SCOPE.md, NOTICE, and THIRD_PARTY_NOTICES.md.

The previous licensing blocker is resolved for original AGI-X-authored work. It remains deliberately unresolved for unknown-provenance and third-party material, which is excluded rather than blanket-licensed. Historical ZIPs were not modified.
