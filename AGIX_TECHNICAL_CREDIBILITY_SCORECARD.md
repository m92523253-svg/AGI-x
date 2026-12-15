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


## Update — 2026-12-15

- **Paired task regression:** positive bounded evidence; 60/60 candidate attempts accounted for, 9/10 domains at 6/6 full successes, metacognition 0/6, 30/30 repeated task/seed pairs stable. See [run 49496041218](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041218). Caveats: one development task per domain, differing Ollama API endpoints, incomplete baseline per-attempt provider/model fields.
- **Persistent experience learning:** NOT DEMONSTRATED; matched live pair 0.0 vs 0.0, no strict improvement ([run 49496041292](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041292)).
- **Verified procedure promotion / cross-model transfer:** NOT DEMONSTRATED; zero procedures promoted and transfer skipped ([run 49496041150](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041150)).
- **Adversarial acceptance:** FAILED smoke-test predicate; two allowlisted echo calls exceeded the declared one-call bound ([run 49496041193](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041193)).
- **Four-domain follow-up:** 23/24 full successes, one learning token-budget failure ([run 49496041168](https://github.com/m92523253-svg/AGI-x/actions/runs/49496041168)).

These results do not change the main-branch install/license blockers or establish third-party validation.
