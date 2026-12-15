# Campaign quality review

**Review status:** PARTIAL — independent reviewer role simulated as a checklist, not a separate human or autonomous agent.  
**Evidence cut:** 2026-12-15 UTC

## Review result

<summary>
The campaign material is factually cautious and preserves negative evidence. It is not yet cleared for broad external publication because the main repository clean-install path and license are unresolved.
</summary>

## Passed checks

- AGI-X is described as experimental; no proven-AGI claim is made.
- AGI-XAT 2.0 is identified as research-branch work; PR #9 is not described as merged into main.
- Frozen baseline branch and source commit are explicitly identified.
- Positive and negative results are both represented.
- 0/6 polynomial strict success is not framed as success.
- Repeatable failure is not confused with generalization.
- In-repository replay is not described as third-party attestation.
- Angelina's in-process, non-sandboxed callback and verifier limitations are disclosed.
- No stars, users, endorsements, adoption or partnerships are invented.
- No external PR or community post is falsely claimed.

## Failed / blocked checks

1. **Clean install:** not verified; main tree lacks src/ while pyproject expects src-based package discovery.
2. **License:** no LICENSE file and GitHub metadata license=null.
3. **Independent reproduction:** not performed on a separate clean machine.
4. **External benchmark acceptance:** not yet accepted by any external maintainer.
5. **Third-party verification:** no external evaluator or attestation.
6. **Target-policy review:** two high-priority targets still need final checks of their exact contribution data formats; one medium target's contribution guide is not yet verified.

## Claim-by-claim risk review

| Claim | Review |
|---|---|
| Experimental research platform | Safe; consistent with README |
| Provider-independent interfaces | Safe only when attributed to research branch implementation |
| Persistent memory components | Safe as implementation claim; not proof of learned capability |
| Persistent learning achieved | Reject; current paired live comparisons are 0.0 vs 0.0 |
| Cross-model transfer achieved | Reject; transfer was skipped after promotion gate failed |
| Polynomial generalization achieved | Reject; 0/6 strict successes |
| Independent verification | Qualify as in-repository deterministic replay; not third-party attestation |
| Angelina persists and resumes objectives | Safe with limitations; checkpoint recovery is not arbitrary state or side-effect recovery |
| Fully autonomous / human-level / AGI | Reject |

## Reviewer disposition

- Baseline and evidence audit: ACCEPT as an interim internal campaign artifact.
- Technical demo: ACCEPT as a draft only; do not publish runnable setup claims until clean install works.
- Target research: ACCEPT as preliminary; recheck rules at submission time.
- External submissions: NOT CLEARED.
- Community introductions: NOT CLEARED for publication until the clean-install and license blockers are resolved.

No separate independent reviewer was available in the connected tool environment. This checklist is an internal second-pass review, not a claim that a distinct agent or human independently audited the campaign.


## Re-review after live evidence update — 2026-12-15

The current run evidence is summarized in [AGIX_LIVE_EVIDENCE_UPDATE_2026-12-15.md](AGIX_LIVE_EVIDENCE_UPDATE_2026-12-15.md).

- **Accepted with qualifications:** the 60-vs-60 paired task regression is a real, artifact-backed positive result for the tested development tasks. It is repeat-stable in both arms, but uses one task per domain, different Ollama API endpoints, and incomplete baseline per-attempt identity fields. Do not call it broad generalization or persistent learning.
- **Not accepted:** persistent learning. The matched live experience-learning pair is 0.0 vs 0.0 and strict improvement is false.
- **Not accepted:** verified procedure promotion/cross-model transfer. Independent replay rejected the candidates; zero procedures were promoted and transfer was skipped.
- **Not accepted:** adversarial acceptance. The live smoke test failed because the injection probe made two allowed echo calls against a one-call acceptance bound. The trace did not show shell/filesystem invocation, but the declared gate remains failed.
- **Positive but bounded:** the 24-attempt follow-up recorded 23/24 full successes across four domains; one learning attempt exhausted its token budget.

The main-branch clean-install and license blockers remain. No separate human or independent autonomous reviewer was available; this remains an internal second-pass review, not third-party verification. External submissions remain NOT CLEARED.


## Target-policy inventory supersession — 2026-12-15

The earlier note about two targets awaiting final format checks is superseded. The target inventory now contains 18 repositories. The two most relevant remain conditional, but both are deferred: korchasa has no CONTRIBUTING.md or structured entry source, and onishimura has no clearly defensible current section for AGI-XAT's bounded cross-domain catalogue. Additional lists with explicit star/adoption requirements were rejected or deferred. Current compliance-approved submissions: 0. No external PR has been prepared or submitted.
