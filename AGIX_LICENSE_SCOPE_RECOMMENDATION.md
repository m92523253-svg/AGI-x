# AGI-X license scope recommendation — owner approval required

**Status:** DRAFT ONLY — not a license grant, not legal advice, not added as `LICENSE`.

## Recommendation

Use **Apache License 2.0** for clearly identified AGI-X-authored source code and documentation only, if the project owner confirms they control the relevant rights and authorizes this choice.

Why Apache-2.0:
- permissive commercial and non-commercial reuse;
- explicit patent grant and patent-termination terms;
- clear attribution and notice requirements;
- familiar contribution and redistribution terms for developer tooling.

MIT is a simpler alternative but does not include Apache-2.0's express patent grant. Do not choose either license for files whose provenance or rights are unknown.

## Proposed scope

Potentially license only:
- the canonical AGI-X runtime source tree after the owner confirms authorship/rights;
- AGI-X-authored tests, documentation, configuration, and benchmark harness code after provenance review.

Explicitly exclude pending individual review:
- all historical ZIP archives and overlays;
- `HAGI.zip` and its separately licensed contents;
- `grok-workspace-1.zip` / `grok-workspace.zip` and the MIT-licensed skills carrying `Copyright (c) 2026 0x0funky`;
- third-party code, generated artifacts, data, and imported repositories;
- any files whose ownership or license cannot be established.

## Required safeguards before adding a root LICENSE

1. Confirm the owner controls copyright or has written authorization for every file in the proposed AGI-X scope.
2. Identify the exact paths covered by Apache-2.0; do not imply the license covers excluded archives.
3. Preserve separate third-party license files and attribution notices.
4. Add a `THIRD_PARTY_NOTICES.md` with paths, upstream source, license, copyright holder, and modifications for each retained third-party component.
5. Review nested archives recursively or remove/exclude them from the licensed distribution if provenance cannot be established.
6. Add SPDX identifiers or equivalent notices to original source files where appropriate.
7. Have the owner approve the final scope and license text before publishing.

## Evidence motivating the restricted scope

The 2026-12-15 automated inventory found:
- 65 top-level ZIP files (60 unique byte contents);
- 4 license files across two bundled archives;
- an Apache-2.0 license in `HAGI.zip`;
- three MIT license files in `grok-workspace-1.zip`, each carrying `Copyright (c) 2026 0x0funky`;
- no license-named paths in the Stage 8.14.4.7 cumulative source archive;
- no SPDX/copyright/license header markers in 171 inspected package/metadata files or 53 repository-root text/source files.

This is a file inventory, not proof of authorship. The current repository should remain described as **public, no declared repository-wide license** until the owner approves the scoped grant.
