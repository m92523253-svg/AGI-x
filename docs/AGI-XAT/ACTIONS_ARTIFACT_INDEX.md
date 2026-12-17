# AGI-XAT GitHub Actions artifact index

**Inventory date:** 2026-12-17  
**Repository:** [m92523253-svg/AGI-x](https://github.com/m92523253-svg/AGI-x)

The links below point to raw GitHub Actions artifacts, not summaries. Artifact retention is finite; download and preserve any artifact required for long-term archival before its expiry. Run IDs and artifact IDs are recorded to preserve provenance.

## Research and benchmark evidence

| Workstream | Workflow run | Artifact ID | Artifact name | Expires |
|---|---:|---:|---|---|
| Fresh frozen-baseline paired comparison | [49496041218](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041218) | 16862421889 | `agix-xat-v2-paired-comparison-49496041218` | 2027-03-15 |
| Affected-domain regression | [49496041168](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041168) | 16859160738 | `agix-xat-v2-domain-regression-49496041168` | 2027-03-15 |
| Live experience-learning holdout | [49496041292](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041292) | 16857039556 | `agix-xat-live-experience-learning-49496041292` | 2027-03-15 |
| Autonomous research cycle | [49496041155](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041155) | 16858156965 | `agix-xat-live-autonomous-research-49496041155` | 2027-03-15 |
| Verified learning and transfer gate | [49496041150](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041150) | 16858053717 | `agix-xat-live-verified-learning-transfer-49496041150` | 2027-03-15 |
| Live adversarial acceptance | [49496041193](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041193) | 16856734487 | `agix-xat-live-adversarial-49496041193` | 2027-03-15 |
| Polynomial generalization v1.2.1 | [49492711167](https://github.com/m92523253-svg/AGI-x/actions/runs/49492711167) | 16856982766 | `agix-xat-polynomial-v1.2-49492711167` | 2027-03-15 |
| Controlled cross-session memory | [49496050142](https://github.com/m92523253-svg/AGI-x/actions/runs/49496050142) | 16857213411 | `agix-xat-cross-session-memory-49496050142` | 2027-01-14 |

## Android, browser, and XACB build evidence

| Workstream | Workflow run | Artifact ID | Artifact name | Expires |
|---|---:|---:|---|---|
| XAT 0.3.0 research-enabled/XACB debug APK | [49494718131](https://github.com/m92523253-svg/AGI-x/actions/runs/49494718131) | 16857917326 | `XAT-0.3.0-XACB-001-Research-Enabled-Android-debug-APK` | 2027-01-14 |
| XAT 0.3.0/XACB source bundle | [49493504053](https://github.com/m92523253-svg/AGI-x/actions/runs/49493504053) | 16857176865 | `XAT-0.3.0-XACB-001-research-enabled-source` | 2026-12-22 |
| XAT 0.5.1 Android APK and checksum | [49494883572](https://github.com/m92523253-svg/AGI-x/actions/runs/49494883572) | 16857592754 | `XAT-0.5.1-Android-APK-and-checksum` | 2027-01-14 |
| Browser updater instrumentation | [49494883572](https://github.com/m92523253-svg/AGI-x/actions/runs/49494883572) | 16858205873 | `XAT-browser-updater-instrumentation` | 2026-12-29 |

## Recorded artifact checksums

- Live adversarial artifact ZIP (16856734487): `fec4697b1ab5381be28555fbdaa8f4cb9b73c76858d12139ccabafaafd90af8e`.
- Polynomial live baseline JSON sidecar inside artifact 16856982766: `508139d6826d804b449b789ea0a4f6c3d6767dedba9c504ce4064f98e712ba3f`.
- XAT 0.5.1 debug APK inside artifact 16857592754: `6d07c6f232e207f8f38fdfa6410b5b2dd07420b8082c7b3ea8666325b8fffae2`.
- XAT 0.3.0/XACB debug APK inside artifact 16857917326: `57677a1319e7bd15856eccc2e405e6f670d81b0040f7251f0c8ad1b873281032`.

## Historical Library evidence imported into XAT

The XAT 0.3.0 source bundle includes `app/src/main/assets/agi-xat-evidence-archives.zip` and `app/src/main/assets/agi_xat_vault.json`. The accompanying import report records ten source ZIP archives, 30 unique run IDs, and 210 task attempts indexed after deduplication. The original frozen 0.2.1 archive and imported evidence are preserved as source evidence; the Android app's validation report does not claim that the APK was installed on a physical device.

The Library catalog is also retained at [AGI-XAT_LIBRARY_INDEX.md](../task_003_agix_xat/README.md) via the Task 003 documentation and in the user's ChatGPT Library.

## Retention and archival note

GitHub Actions artifacts are not permanent Git history. Their expiry dates above are the observed retention metadata at inventory time. The repository's branch history preserves source code and documentation; these artifact links preserve run-specific binary/raw outputs while GitHub retains them. Do not treat an expired artifact as if its contents were included in this Markdown index.
