# XAT 0.2 — AGI-XAT vault import report

Import source: the user's ChatGPT Library folder `/AGI-XAT/`.

- Original ZIP archives preserved in `app/src/main/assets/agi-xat-evidence-archives.zip`.
- Normalized local seed index: `app/src/main/assets/agi_xat_vault.json`.
- Unique run identity: `run_id`; overlapping archives are deduplicated in the index.
- Per-attempt identity in the mobile database: `run_id#attempt_index`.
- Raw run and report JSON, and raw attempt JSON, are retained in the local SQLite database.
- Four project-memory notes are seeded from the AGI-XAT continuity record; these are research guardrails, not model-generated memories.
- Archive SHA-256, byte size and ZIP entry counts are stored as source provenance.

The `0.2.1` benchmark baseline remains a historical frozen reference. No baseline archive was edited or overwritten. The app does not calculate a new AGI score, promote evidence, or claim that historical imported experiments were rerun.

Verified archive hashes of particular importance:

- Frozen baseline ZIP: `654cd6503d5e7da46003bbbe2afb2d99ced1d7099a9bc1c7d7626173c119e9d0`.
- Affected-domain retest #8 ZIP: `8dc665bba652567f8749dee95d967cb4582873ad919bd9fc1fffd73859726091`.

Both hashes were recomputed from the materialized Library ZIP bytes and match the baseline manifest / Library index values respectively.
