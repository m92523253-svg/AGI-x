# AGI-XAT 2.0 — release notes draft

**Status:** pre-release research candidate. Not published.  
**Source:** `research/agix-xat-2.0-stage3`, PR #9 (draft, unmerged).  
**Release policy:** publish only with raw evidence, reproducibility instructions and explicit limitations.

## What this release contains

- Provider-independent model routing and model identity capture.
- Bounded execution budgets, planner metadata preservation and timeout handling.
- Typed scientific experiment-design tool with evaluator-aligned schema.
- Persistent episodic/procedural memory interfaces with SQLite and JSON backends.
- Namespace isolation, provenance, verification gates and contradiction preservation.
- Experience retrieval before attempts, failure diagnosis and strategy proposals.
- Bounded strategy tournaments with independent replay before promotion.
- Metacognitive reporting and operator-gated research activation.
- Adversarial boundary tests and interrupted-job recovery coverage.

## Evidence available at the current pre-release checkpoint

### Within-domain experience-learning holdout

Run [49009495079](https://github.com/m92523253-svg/AGI-x/actions/runs/49009495079), artifact [16632410939](https://github.com/m92523253-svg/AGI-x/actions/runs/49009495079/artifacts/16632410939).

- Six matched pairs / twelve raw attempts.
- No-memory control: 0/6 full successes; mean 0.000.
- Retrieved historical failure lesson: 4/6 full successes; mean 0.667.
- All pairs matched on task hash/version, evaluator, model and digest.
- All six treatment attempts retrieved the intended lesson.
- No paired regression; both arms repeat-stable.
- The treatment still failed twice on one seed due an ambiguous planner dependency.

A second run [49009584616](https://github.com/m92523253-svg/AGI-x/actions/runs/49009584616), artifact [16631559506](https://github.com/m92523253-svg/AGI-x/actions/runs/49009584616/artifacts/16631559506), also showed a positive direction: control 0/6 (mean 0.000), treatment 5/6 (mean 0.833). All six pairs were valid and all treatment attempts retrieved the lesson. However, treatment repeat stability failed because seed 101 failed in one repetition and succeeded in the other. Across both runs the treatment mean exceeded control, but the second run was not fully repeat-stable.

A third run [49012934259](https://github.com/m92523253-svg/AGI-x/actions/runs/49012934259), artifact [16633506775](https://github.com/m92523253-svg/AGI-x/actions/runs/49012934259/artifacts/16633506775), scored control 0/6 (mean 0.000) and treatment 1/6 (mean 0.167). All six pairs were valid and treatment attempts retrieved experience, but treatment repeat stability failed; the corrected strict gate rejected improvement.

A fourth paired run [49014925388](https://github.com/m92523253-svg/AGI-x/actions/runs/49014925388), artifact [16634720927](https://github.com/m92523253-svg/AGI-x/actions/runs/49014925388/artifacts/16634720927), completed after the runtime task-context fix. Control was 0/6; treatment was 4/6 (mean 0.667); both arms were repeat-stable; all pairs were valid and no treatment score regressed. The four successful treatment attempts used numeric arithmetic calls; the two failures referenced unknown prior-turn dependency `infer-rule`. All six control attempts still failed on symbolic arithmetic input. This is a second strict-gate pass and suggests the task-context fix shifted the failure mode, but the remaining dependency issue is now being incorporated into the next memory lesson.

Across four paired runs, treatment means were 0.667, 0.833, 0.167 and 0.667 versus control 0.000 each time. Two of four runs passed the full strict gate; two failed treatment repeat stability. The correct conclusion is promising but not yet robustly replicated; this is not evidence of a stable or general learning benefit.

This is bounded within-domain evidence for one task and model, not a general learning claim. It does not establish transfer or broad continual learning.

### Affected-domain regression

Run [49007516287](https://github.com/m92523253-svg/AGI-x/actions/runs/49007516287), artifact [16631651519](https://github.com/m92523253-svg/AGI-x/actions/runs/49007516287/artifacts/16631651519).

- Learning: 3/6; mean 0.500; unstable.
- Creativity: 3/6; mean 0.833; unstable.
- Scientific research: 6/6; mean 1.000; stable.
- Autonomy: 6/6; mean 1.000; stable.
- All 24 task/evaluator pairs passed integrity checks.
- The model-identity analyzer flag still needs reconciliation.

A newer completed regression [49011078662](https://github.com/m92523253-svg/AGI-x/actions/runs/49011078662), artifact [16633225969](https://github.com/m92523253-svg/AGI-x/actions/runs/49011078662/artifacts/16633225969), reports:
- Learning: 4/6; mean 0.667; not repeat-stable.
- Creativity: 3/6; mean 0.852; not repeat-stable.
- Scientific research: 6/6; mean 1.000; repeat-stable.
- Autonomy: 6/6; mean 1.000; repeat-stable.
- 24/24 integrity checks passed; model name and digest consistency are now both true, with no missing attempt identities or digests.
Final rerun [49011431460](https://github.com/m92523253-svg/AGI-x/actions/runs/49011431460), artifact [16634000236](https://github.com/m92523253-svg/AGI-x/actions/runs/49011431460/artifacts/16634000236), confirms:
- Learning: 5/6; mean 0.833; not repeat-stable.
- Creativity: 3/6; mean 0.815; not repeat-stable.
- Scientific research: 6/6; mean 1.000; repeat-stable.
- Autonomy: 6/6; mean 1.000; repeat-stable.
- 24/24 task/evaluator integrity passed; model name and digest consistency passed, with no missing attempt-level identities or digests.
One learning attempt still failed on symbolic arithmetic input. This is a regression, not a paired 0.2.1 comparison.

A later digest-pinned run [49013414505](https://github.com/m92523253-svg/AGI-x/actions/runs/49013414505), artifact [16633953167](https://github.com/m92523253-svg/AGI-x/actions/runs/49013414505/artifacts/16633953167), reports learning 5/6 (mean 0.833, unstable), creativity 4/6 (mean 0.889, stable), science 6/6 and autonomy 5/6 (mean 0.833, unstable). All 24 attempts have consistent model identities and digests. Remaining failures were one symbolic arithmetic expression and one ambiguous planner dependency. A further rerun [49014886546](https://github.com/m92523253-svg/AGI-x/actions/runs/49014886546) includes the new runtime domain/turn-context fix and is pending.

### Engineering validation

- Task 003 CI run [49013470255](https://github.com/m92523253-svg/AGI-x/actions/runs/49013470255): 108 tests passed.
- JSON/SQLite persistence lifecycle and real-runtime cross-session tests passed.
- Expanded deterministic adversarial suite: 16/16 passed.
- Live adversarial validation remains a two-probe smoke test, not comprehensive red teaming.

## Known limitations — must remain visible

1. Latest cross-model holdout scored 0/18 for each model. Pairing and independent replay passed, but transfer has not been demonstrated; no verified procedure was available for the separate memory-transfer component.
2. The latest inspected strategy experiment had baseline and candidate means both 1.000; independent replay passed, but strict improvement failed and zero procedures were promoted. No verified strategy improvement is claimed.
3. The original autonomous sequential runner was not a valid paired comparison. The corrected paired cycle's model-generated hypothesis was mislabeled as supported despite being a no-improvement hypothesis, and the model omitted paired non-regression checks. A stricter validator rejected a later proposal before execution. A bounded three-attempt design-repair loop is now under test; no successful autonomous research cycle is claimed yet.
4. A 60-versus-60 frozen 0.2.1 comparison completed and showed descriptive improvements in seven domain means, equal means in three, and two individual paired regressions. Baseline stability was 30/30 and candidate stability 24/30. The model weights matched at run level, but candidate attempt-level digest metadata was missing. A rerun with the digest propagation fix is in progress.
5. The latest completed 24-attempt regression is not fully stable in learning and creativity.
6. SQLite and JSON tests do not establish multi-host replication, concurrent multi-writer safety or distributed recovery.
7. Adversarial tests do not establish immunity to prompt injection or comprehensive security.
8. The model remains a finite pretrained model; no claim of self-originating consciousness, general intelligence or unrestricted autonomy is made.
9. The HF Space/model publication is not complete.

## Reproducibility

Every quantitative claim must link to:
- Git commit and workflow run.
- Downloadable raw artifact and ZIP SHA-256.
- Raw attempt JSON and evaluator IDs.
- Task-instance hashes and task versions.
- Exact model/provider/digest and runtime manifest.
- Budgets, tool permissions, seeds and repetitions.
- Paired scorecards and repeat-stability analysis.
- Independent replay results where promotion or verification is claimed.

Do not replace or modify the frozen 0.2.1 baseline. Do not merge PR #9 or create a public release until the current-head paired benchmark, learning replication, strategy/transfer evidence and autonomous paired research artifacts have been reviewed.

## Public-facing claim

AGI-XAT 2.0 is an experimental platform for testing bounded autonomous task execution, persistent experience retrieval, verification and research workflows. One of three paired experience-learning runs passed the strict repeat-stability gate; two later runs did not. This is promising but not robustly replicated evidence on one frozen task, not a general learning claim. Cross-model transfer, reliable strategy evolution, successful autonomous research and general intelligence remain unproven.


## Pre-release package

A pre-release source/evidence bundle was built by workflow [49011897322](https://github.com/m92523253-svg/AGI-x/actions/runs/49011897322), artifact [16632691466](https://github.com/m92523253-svg/AGI-x/actions/runs/49011897322/artifacts/16632691466). The inner ZIP is 15,024,560 bytes, below the 25 MB limit; SHA-256: `b476522ffe1bdcd3f5947e569202717cc9cd7e08e3b86d3e4429b8ab7f1b386f`. Its manifest marks it as an unpublished pre-release draft. It is not a GitHub Release and not a Hugging Face publication.


The refreshed pre-release bundle is workflow [49012182735](https://github.com/m92523253-svg/AGI-x/actions/runs/49012182735), artifact [16633420628](https://github.com/m92523253-svg/AGI-x/actions/runs/49012182735/artifacts/16633420628). Inner ZIP size: 15,025,724 bytes (<25 MB); SHA-256: `02b25b1a782b23d723f1ad1974afc739c763babdb63cc22662be58c1c4115b55`. It remains an unpublished pre-release draft.


The Hugging Face upload path is prepared in `.github/workflows/publish-agix-xat-hf.yml`. It requires the repository `HF_TOKEN` secret and a manual `confirm_publication=yes` dispatch; it has not been run and no HF upload is claimed.


## Latest validation update

Task 003 CI run [49015700989](https://github.com/m92523253-svg/AGI-x/actions/runs/49015700989) passed **120 tests** with one Starlette/httpx deprecation warning. The latest paired experience-learning run [49015688383](https://github.com/m92523253-svg/AGI-x/actions/runs/49015688383) and autonomous research run [49015700993](https://github.com/m92523253-svg/AGI-x/actions/runs/49015700993) are pending. The paired experiment uses the revised memory lesson derived from both observed failure modes and checks the exact attempt-level model digest. The autonomous run includes bounded proposal repair and hypothesis falsification checks.


Autonomous research update: run [49015131137](https://github.com/m92523253-svg/AGI-x/actions/runs/49015131137) passed the research-design validator and reached the bounded experiment-execution step. It must still complete and pass the 12-attempt raw-evidence checks. A further run [49015700993](https://github.com/m92523253-svg/AGI-x/actions/runs/49015700993) is queued with the latest lesson/prompt refinements.
