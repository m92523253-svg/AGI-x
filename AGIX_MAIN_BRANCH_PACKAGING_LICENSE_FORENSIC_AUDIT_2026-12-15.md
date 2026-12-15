# Main-branch packaging and licensing forensic audit

**Checked:** 2026-12-15 UTC  
**Repository:** https://github.com/m92523253-svg/AGI-x  
**Inspected ref:** `main` at `ca6423ff13e5ac567b3147021a389890026cec49`  
**Campaign branch:** `campaign/global-visibility-2026-12`  
**Disposition:** BLOCKED — do not publish an installable package claim or submit the project as an open-source package yet.

## Executive finding

The packaging blocker is not just a setuptools search-path typo. The tracked `main` tree does not contain the package modules referenced by the packaging metadata, root import, or console entry points. A metadata-only fix would create a wheel with missing runtime modules or broken commands. No source reconstruction or placeholder modules should be invented.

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

The main README tells users to run:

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

A valid packaging repair requires the canonical runtime source tree to be restored or explicitly identified, then a clean isolated build/install, import checks, console-script checks, and the documented test suite. Historical releases and frozen benchmark baselines must remain unchanged.

## Licensing / provenance decision

GitHub repository metadata and the tracked tree show no declared license file. A public repository is not automatically licensed for reuse or redistribution.

The repository includes numerous ZIP archives and imported project materials. Before adding a top-level license, the repository owner needs to confirm:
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
| Clean wheel build/install | NOT RUN; source/package mismatch makes result non-diagnostic until canonical source is restored |
| External PRs | 0 submitted |
| Main branch modified | NO |

This audit records observed repository state; it does not claim the packaging or licensing blocker has been fixed.
