# Draft third-party notices inventory

**Status:** Inventory draft; verify upstream provenance and exact license scope before release.

## HAGI bundle

- Bundled archive: `HAGI.zip`
- Internal license path: `HAGI/LICENSE`
- Detected license: Apache License 2.0
- Copyright owner: not established by the automated scan
- Scope: applies only as stated in the bundled work's own license; do not assume it covers AGI-X or other repository files.

## Grok workspace skill bundle

- Bundled archive: `grok-workspace-1.zip` (byte-identical duplicate: `grok-workspace.zip`)
- Detected internal license paths:
  - `.grok/skills/generate2dmap/LICENSE`
  - `.grok/skills/generate2dsprite/LICENSE`
  - `.grok/skills/video2dsprite/LICENSE`
- Detected license: MIT License
- Copyright notice: `Copyright (c) 2026 0x0funky`
- Required handling: preserve each license and copyright notice in redistributions of the corresponding skill code. Do not claim those skills as AGI-X original work or replace their license.

## Unknown-provenance archive set

The repository contains numerous other ZIP archives without detected license-named paths. Absence of a LICENSE file does not establish ownership or public-domain status. Do not include these files under a new AGI-X license until their source, author, and redistribution rights are established.

## Release packaging rule

A future AGI-X distribution should either:
1. exclude bundled archives and imported work not required for the runtime; or
2. retain them as separately licensed components with complete license texts, attribution, and provenance metadata.

Do not flatten all bundled contents under one root license.
