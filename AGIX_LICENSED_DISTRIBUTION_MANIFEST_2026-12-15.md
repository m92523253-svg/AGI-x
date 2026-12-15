# AGI-X licensed source distribution manifest

**Generated:** 2026-12-15 UTC  
**Distribution:** `AGI-X-Stage8.14.4.7-Cumulative-Source-20261215-Apache2.zip`  
**Workflow run:** [49548713438](https://github.com/m92523253-svg/AGI-x/actions/runs/49548713438)  
**Actions artifact:** [16882604267 — agix-stage8.14.4.7-apache2-source](https://github.com/m92523253-svg/AGI-x/actions/runs/49548713438/artifacts/16882604267)  
**Artifact retention expires:** 2027-03-15 13:15 UTC (GitHub Actions artifact retention; not a permanent release asset)

## Distribution integrity

| Field | Verified value |
|---|---:|
| Compressed source ZIP size | 18,484,092 bytes |
| ZIP entries | 755 |
| SHA-256 | `f32c991c4d6627c677f5adb99bda5136a0cdacfd1fec336f38ca9302b3606377` |
| `src/agix/` package tree | Present |
| `pyproject.toml` project name | `agi-x` |
| `pyproject.toml` license metadata | `{ file = "LICENSE" }` |

## Included license and attribution documents

- `LICENSE` — Apache License 2.0 text with scope notice.
- `LICENSE-SCOPE.md` — covered AGI-X-authored files and explicit exclusions.
- `NOTICE` — AGI-X copyright and attribution notice.
- `THIRD_PARTY_NOTICES.md` — HAGI Apache-2.0 and Grok-workspace MIT component notices.

## CI verification

Workflow run 49548713438 completed successfully:
- archive extraction and size gate: PASS;
- license and provenance inventory: PASS;
- package installation: PASS;
- `compileall src/agix`: PASS;
- full tests: **263 passed, 1 warning**;
- `agix-peer --help`: PASS;
- licensed source ZIP generation and four-document presence checks: PASS;
- 25 MB maximum archive size: PASS.

Documentation quality also passed in run 49548713401.

## Scope and limitations

The archive includes only the license grant described in `LICENSE-SCOPE.md`. It does not relicense nested archives, third-party components, data, generated artifacts, or unknown-provenance material. The historical Stage 8.14.4.7 source ZIP remains unchanged. The new distribution is a verified Actions artifact, not a permanent GitHub Release asset; its artifact retention is time-limited.
