# AGI-X license scope

**License:** Apache License 2.0 (SPDX: Apache-2.0)  
**Copyright notice:** Copyright 2026 m92523253-svg  
**Authorization:** On 2026-12-15, the project owner confirmed sole ownership of original AGI-X work and authorized Apache-2.0 for that work.

## What is licensed

The Apache-2.0 grant in the repository-root `LICENSE` applies only to original AGI-X-authored work owned by the AGI-X project owner, including the following identified source, tests, configuration, CI, and documentation paths:

### Runtime and test source

- `RSI_ENGINE.py`
- `agir_stage81446_local_pilot.py`
- `angelina_engine.py`
- `independent.py`
- `node.py`
- `peer_cli.py`
- `__init__.py`
- `test_stage81447_independent_hosts.py`
- `tests/test_angelina_engine.py`
- `pyproject.toml`
- `requirements.txt`

### Project CI and contribution templates

- `.github/CONTRIBUTING.md`
- `.github/ISSUE_TEMPLATE/**`
- `.github/PULL_REQUEST_TEMPLATE.md`
- `.github/workflows/**`

### Project documentation

- `README.md`
- `README_MASTER.md`
- `README_STAGE_8_13_2.md`
- `REAL_TWO_HOST_ACCEPTANCE_RUNBOOK.md`
- `RELEASE_NOTES_STAGE_8_14_4_5.md`
- `RELEASE_NOTES_STAGE_8_14_4_6.md`
- `RELEASE_NOTES_STAGE_8_14_4_7.md`
- `STAGE_8_14_4_7_LOCAL_TWO_NODE_ACCEPTANCE_20261205.md`
- `STAGE_8_14_4_7_OFFLINE_REVALIDATION_20261205.md`
- `STAGE_8_14_4_7_VALIDATION.md`
- `STEP1_COMPLETION_PLAN.md`
- `docs/**`
- `AGI-X-Full-Development-History-and-Architectural-Roadmap*.txt`
- `AGI-X_ROADMAP.txt`
- `AGI_Research_System_Engineering_Prompt.txt`

### Current cumulative source distribution

The cumulative source archive `AGI-X-Stage8.14.4.7-Cumulative-Source-20261205-r2.zip` is an identified distribution container. Within it, the Apache-2.0 grant covers only files that are identifiable as original AGI-X-authored source code, tests, project configuration, and documentation owned by the AGI-X project owner.

The grant does **not** extend to nested ZIP archives, imported or vendored projects, third-party code, data, generated artifacts, benchmark results, model weights, or material with separate or unknown provenance merely because those items are stored inside the cumulative archive.

## What is not licensed

The root Apache-2.0 grant does not relicense or override any separately licensed, third-party, generated, or unknown-provenance material. In particular:

- All repository-root ZIP archives other than the identified cumulative source distribution above, and their contents, are excluded.
- Every nested ZIP/archive contained within the cumulative source distribution is excluded unless a file-specific license expressly governs that component.
- `HAGI.zip` and HAGI materials are excluded; preserve and follow the bundle's own Apache-2.0 license and notices.
- `grok-workspace-1.zip`, `grok-workspace.zip`, and their contents are excluded. The three skill-specific MIT notices carrying `Copyright (c) 2026 0x0funky` remain in force.
- Financial-market data, including `CNMSshvol*.txt`, `VIX_History*.csv`, source data, and derived datasets, is excluded.
- `llms-full.txt`, generated outputs, benchmark result artifacts, hash manifests, inventories, and other machine-generated records are excluded.
- Third-party libraries, copied snippets, imported repositories, model weights, trademarks, and services are not licensed by this grant.
- Any file not affirmatively identified in the covered paths or the covered portions of the cumulative source distribution is excluded.

The grant is limited to original expression owned by the copyright holder. It does not grant rights in ideas, facts, data, third-party work, trademarks, model weights, or services. Repository inclusion is not evidence of ownership or redistribution permission.

## Contributions

Contributions intentionally submitted for inclusion in the covered AGI-X work are governed by Section 5 of Apache-2.0 unless the copyright owner explicitly states otherwise in writing or a separate agreement applies. This does not transfer contributor ownership or alter third-party component licenses.

## Scope changes

The AGI-X project owner may expand or narrow this scope through a future explicit repository change. A filename extension, archive name, or repository location alone must not be interpreted as proof that excluded or unlisted material is covered. When provenance is uncertain, treat the material as excluded until reviewed.
