# Stage 8.14.4.7 archive licensing/provenance scan

**Scan date:** 2026-12-15 UTC  
**Archive:** `AGI-X-Stage8.14.4.7-Cumulative-Source-20261205-r2.zip`  
**Archive size:** 17,561,496 bytes (GitHub main tree metadata)  
**Workflow:** [49543718999](https://github.com/m92523253-svg/AGI-x/actions/runs/49543718999)  
**Inventory artifact:** `agix-license-provenance-inventory` (SHA-256: `sha256:c4a937bd5a65aa40de01f14dc7fbefb5de190b68a4e618545c3921fde16bcaef`)

## Observed results

| Check | Result |
|---|---:|
| Outer archive entries | 322 |
| License/provenance-named paths in outer archive | 0 found |
| Package source/metadata files scanned for SPDX/copyright/license headers | 171 |
| Matching source/metadata header markers | 0 found |
| Nested archives inspected one level deep | 23 |
| Matching license-named paths in those nested archives | 0 found |
| `pyproject.toml` license field | Absent |
| `pyproject.toml` license classifiers | Absent |

The 23 nested archives are historical AGI-X release ZIPs under the source archive's `archive/releases/` directory. The scanner inspected their file-name listings one level deep; it did not recursively unpack nested archives inside those archives.

## Interpretation

This scan confirms that the Stage 8.14.4.7 source archive does not carry an obvious top-level LICENSE/COPYING/NOTICE file, a project license field in its package metadata, or source-level SPDX/copyright notices in the 171 inspected package/metadata files. It also confirms that the archive bundles 23 historical release archives without obvious license-named paths in their first-level listings.

This is **not** proof that every file is original, third-party, or unlicensed. File-name/header scans cannot establish authorship, copyright ownership, contributor permissions, or redistribution rights. A legal provenance review still requires the project owner to identify which source and historical archive contents they own or are authorized to license.

## Decision

Do not add a blanket MIT, Apache-2.0, GPL, or other license on the basis of this scan. No license was added. The correct current description remains **public repository, no declared license**. A top-level license requires owner confirmation of rights and the intended scope; third-party or unknown-provenance materials must be excluded or separately attributed/licensed.

The scan artifact is retained by GitHub Actions run 49543718999. The campaign branch records this report as a reproducible inventory result, not a legal opinion.


## Expanded repository-wide ZIP inventory

A second CI scan covered every top-level ZIP asset in the GitHub `main` checkout:

| Check | Result |
|---|---:|
| Root ZIP files found | 65 |
| Duplicate byte-identical ZIP copies | 5 |
| Unique root ZIP archives | 60 |
| Root archives with license-named files | 2 |
| Separate license files discovered | 4 |
| Repository text/source files scanned for copyright/SPDX markers | 53 |
| Matching root source/header markers | 0 |

### Separate licenses discovered inside bundled archives

1. **`HAGI.zip`** contains `HAGI/LICENSE`, whose text is Apache License 2.0. The scan did not establish the copyright owner or prove that this license applies outside the HAGI archive's own work.
2. **`grok-workspace-1.zip`** contains three skill-specific `LICENSE` files:
   - `.grok/skills/generate2dmap/LICENSE`
   - `.grok/skills/generate2dsprite/LICENSE`
   - `.grok/skills/video2dsprite/LICENSE`

   Each is an MIT License notice with `Copyright (c) 2026 0x0funky`. These are separately attributed components. Their notices must be preserved; they must not be represented as AGI-X-authored code or silently relicensed under a new root license.

The other root ZIP archives had no license-named paths detected by this scan. This does not prove that their contents are original or free of third-party rights. The scan also did not recursively inspect archives nested more than one level deep.

## Licensing conclusion

The repository is a mixed archive collection, not a single homogeneous codebase with established ownership. At minimum it contains a separately Apache-2.0 licensed HAGI bundle and MIT-licensed Grok-workspace skills bearing another copyright notice. The Stage 8.14.4.7 runtime archive itself has no visible license file or source-level license/copyright markers in the inspected paths.

A blanket root LICENSE is therefore unsafe. A future project license should be scoped to clearly identified AGI-X-authored source and documentation only, with separate third-party notices and explicit exclusions for bundled archives and components whose provenance is unknown or governed by their own terms. The project owner must confirm rights to the AGI-X-authored subset and authorize the license before it is added.


## Final licensed distribution verification

The original source archive remains unchanged. The final CI workflow creates a separate Apache-2.0 scoped distribution by copying the license and notices into the extracted project, updating its package metadata to reference `LICENSE`, and re-zipping the project. The resulting archive contains 755 entries, is 18,484,089 bytes, and includes `LICENSE`, `LICENSE-SCOPE.md`, `NOTICE`, and `THIRD_PARTY_NOTICES.md`. Its `pyproject.toml` license field is `{ file = "LICENSE" }`. CI run [49547823357](https://github.com/m92523253-svg/AGI-x/actions/runs/49547823357) passed the 263-test suite and all packaging checks. The root license scope excludes nested archives and unknown-provenance materials; it covers only identifiable original AGI-X-authored source within the cumulative distribution.
