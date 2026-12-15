# AGI-X technical credibility scorecard

**Evidence cut:** 2026-12-15 UTC

| Dimension | Observed evidence | Status |
|---|---|---|
| Reproducible installation | README command exists, but main tree lacks src/ expected by pyproject | BLOCKED |
| Explicit open-source license | No LICENSE; GitHub metadata license=null | BLOCKED |
| Frozen benchmark integrity | Frozen branch, source commit and checksum documented | SUPPORTED |
| Raw attempt completeness | 42-attempt and six-attempt artifact reports include accounting; some earlier runs have missing attempt metadata | PARTIAL |
| Independent replay | In-repository deterministic polynomial replay passes six attempts | SUPPORTED WITH SCOPE LIMIT |
| Third-party independent evaluation | None found | NOT AVAILABLE |
| Persistent learning improvement | Current live paired comparisons baseline 0.0 vs candidate 0.0; no promotion | NOT DEMONSTRATED |
| Cross-session transfer | Frozen M4 acceptance not passed | NOT DEMONSTRATED |
| Cross-model / cross-provider transfer | Transfer skipped after verifier rejected promotion | NOT DEMONSTRATED |
| Unseen-task generalization | Narrow polynomial baseline 0/6 strict successes; other task families limited | NOT DEMONSTRATED |
| Scientific research execution | Stage 3 6/6 in one bounded domain regression; other earlier runs failed/inconclusive | MIXED / TASK-SPECIFIC |
| Safety and permissions | Bounded budgets, allowlists, operator activation and fail-closed promotion documented | IMPLEMENTED COMPONENTS; no certification |
| Angelina persistence | JSON history and objective checkpoint resume tests | EXPERIMENTAL; no sandboxed callback or arbitrary side-effect recovery |
| External adoption | No external PR acceptance, independent contributor or third-party write-up found | NOT AVAILABLE |

## Overall conclusion

AGI-X has meaningful engineering and research infrastructure, but its current public entry point is not yet a clean, licensed, clone-and-run open-source package. AGI-XAT has reproducibility-oriented tests and some positive narrow task regressions, but persistent learning and transfer claims remain unproven. External independent verification and adoption evidence are absent.
