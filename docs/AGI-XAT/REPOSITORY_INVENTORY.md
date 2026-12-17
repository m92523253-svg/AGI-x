# AGI-XAT repository and branch inventory

**Inventory date:** 2026-12-17  
**Repository:** `m92523253-svg/AGI-x`  
**Current research integration:** [PR #9](https://github.com/m92523253-svg/AGI-x/pull/9)  
**Current research head:** `ee4a6b5de03309058b7b35cb57232c04260e21a6`

## Protected baseline

| Asset | Reference | Preservation rule |
|---|---|---|
| Frozen AGI-XAT 0.2.1 baseline branch | `baseline/agix-xat-0.2.1-live` | Do not rebase, rewrite, or change benchmark tasks/evaluators |
| Baseline branch head at inventory | `ed38a3884be5e6c3ec5b68f5ce6a80c371b64c74` | Historical baseline reference |
| Frozen source commit recorded by the audit | `1c040b3a76d12493556ee340623e99dd455c7506` | Historical source identity |
| Canonical baseline workflow | [48935665751](https://github.com/m92523253-svg/AGI-x/actions/runs/48935665751) | 60 attempts, ten domains, three seeds, two repetitions |
| Canonical baseline ZIP SHA-256 | `654cd6503d5e7da46003bbbe2afb2d99ced1d7099a9bc1c7d7626173c119e9d0` | Keep original archive unchanged |

The current research integration is a candidate built on top of the baseline; it does not replace the baseline branch or its artifacts.

## Research and benchmark branches

| Branch | Head at inventory | Role |
|---|---|---|
| `feature/task-003-agix-awakening-test` | `435d4771b1b46331f9333e943753422d2cf1eea6` | Original Task 003 implementation track |
| `research/agix-xat-persistent-autonomy` | `eab17f01574a79fdd01696040f12a3c99832b37a` | Persistent autonomy research base |
| `research/agix-xat-generalization-v1.2` | `23025b180dc647e501f6bf56c638cad8109c8591` | Polynomial induction/generalization work; PR #19 extension integrated into Stage 3 |
| `research/agix-xat-2.0-stage3` | `ee4a6b5de03309058b7b35cb57232c04260e21a6` | Active Stage 3 research integration and PR #9 head |
| `experiment/agix-xat-tmdb-onboarding` | `6035eb0ae5e1c7cdeacd9858b7fd2f2ad85eb5d3` | Separate onboarding experiment |

PR #19, [polynomial generalization and replay hardening](https://github.com/m92523253-svg/AGI-x/pull/19), was merged into PR #9's research branch by `ee4a6b5de03309058b7b35cb57232c04260e21a6`; it was not merged into `main`.

## Android, browser, bridge, and product branches

These are distinct XAT application tracks. They are indexed here, not merged wholesale into the research runtime because they have separate app histories and validation boundaries.

| Branch | Head at inventory | Workstream |
|---|---|---|
| `feature/xat-autonomous-control-bridge` | `96e284f4b1bd6b559241e6bd90e5ba0673eaabdc` | Earlier local-first XACB bridge track |
| `xat/android-apk-build` | `1e9e90fc81841be3cf16c2cb1faf0f2dab588668` | Android packaging/build track |
| `xat/research-web-access` | `f67141b364b18e2ea8e9e91b908f4fb0906933cd` | XAT 0.3.0 research access and integrated XACB source |
| `xat/ui-refresh` | `e380146b0506ea40768af8ac5e367680f319342b` | Android UI refresh |
| `xat/browser-conversational-platform` | `63b5accbf19e64e690b6766fca7496ffdee0d32c` | Browser/conversation platform |
| `xat/browser-crash-hardening` | `4bc93ec619e9a251f46d72d7886c52d9716e0a24` | Browser crash and recovery hardening |
| `xat/in-app-updater` | `5c9e2d5572e48c29d2e2c49eb3cd2b9f452cfe48` | XAT 0.5.1 updater and APK track |
| `xat/offline-audio-0.6` | `12582ec7328de8bc5c65b70afe499e489cb5669c` | Offline audio work |

## Other repository branches

- `website/agixat-research-observatory` — existing public observatory content. This consolidation does not update or publish to it.
- `license/agix-original-work-apache-2.0` — scoped licensing work; licensing scope is governed by its own documents.
- `feature/AGIX-RE-002-wallstreet-research` — separate AGI-X financial research workstream; not part of AGI-XAT.

## Pull-request boundaries

- [PR #9](https://github.com/m92523253-svg/AGI-x/pull/9): active draft for AGI-XAT 2.0 Stage 3.
- [PR #19](https://github.com/m92523253-svg/AGI-x/pull/19): polynomial generalization/replay-hardening extension, already merged into PR #9's branch.
- Android/browser work remains on its own branches and Actions artifacts.
- No pull request is merged by this documentation consolidation.

## Current branch inventory caveat

The branch heads above are the repository state observed during this inventory. They are provenance pointers, not a statement that every product branch has passed physical-device or release acceptance. Check each branch's own Actions run and validation report before treating an APK or feature as release-ready.
