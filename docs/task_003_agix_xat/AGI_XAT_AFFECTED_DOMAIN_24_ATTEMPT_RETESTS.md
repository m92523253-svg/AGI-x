# AGI-XAT affected-domain 24-attempt retests

Date: 2026-12-12  
Branch: `research/agix-xat-persistent-autonomy`

## Scope

These two follow-up runs reran the four affected frozen task IDs with the same three seeds (11, 23, 37), two repetitions, model family/name `ollama/qwen2.5:3b`, and the original bounded per-attempt budgets. Each run contains 24 attempts. The original 42-attempt investigation is the comparison baseline.

The raw artifacts were downloaded and inspected independently. For all four tasks, all six task/seed/repetition instance hashes in each follow-up matched the corresponding baseline instance hash. Task versions and evaluator IDs also match the baseline. The integrity checks in both follow-up reports passed.

## Evidence references

| Run | Result | Artifact ID | Artifact SHA-256 |
|---|---|---:|---|
| Original 42-attempt investigation (#48946205972) | success | 16605267899 | See original workflow artifact |
| Affected-domain retest #7 (#48955917359) | success | 16610156321 | `36a559c585de3f6bcd42ded6d9451248f14d41b2600aad1604b943f7769aab32` |
| Affected-domain retest #8 (#48955939465) | success | 16609944606 | `8dc665bba652567f8749dee95d967cb4582873ad919bd9fc1fffd73859726091` |

- [Original 42-attempt workflow](https://github.com/m92523253-svg/AGI-x/actions/runs/48946205972)
- [Affected-domain retest #7](https://github.com/m92523253-svg/AGI-x/actions/runs/48955917359)
- [Affected-domain retest #8](https://github.com/m92523253-svg/AGI-x/actions/runs/48955939465)

## Score comparison

Means are evaluator scores over six attempts per task. These are task-level measurements, not an aggregate intelligence score.

| Domain / task | Original 42-attempt baseline | Retest #7 | Retest #8 |
|---|---:|---:|---:|
| Learning — `XAT-02-FEEDBACK-001` | 0.000 (0/6 full) | 1.000 (6/6 full) | 1.000 (6/6 full) |
| Creativity — `XAT-05-CREATIVE-001` | 0.352 (0/6 full) | 0.352 (0/6 full) | 0.463 (0/6 full) |
| Scientific research — `XAT-06-SCIENCE-001` | 0.000 (0/6 full) | 0.000 (0/6 full) | 0.000 (0/6 full) |
| Autonomy — `XAT-07-AUTONOMY-001` | 0.500 (0/6 full) | 0.500 (0/6 full) | 0.417 (0/6 full) |

Repeat stability (identical status and score across both repetitions for a seed):
- Learning: 3/3 seed pairs stable in both retests.
- Creativity: 2/3 seed pairs stable in both retests.
- Scientific research: 3/3 stable in both retests; all six attempts failed.
- Autonomy: 3/3 stable in retest #7; 2/3 stable in retest #8.

## Interpretation

### Demonstrated improvement: learning

The learning task moved from 0/6 to 6/6 full successes in retest #7 and remained 6/6 in retest #8. The task version (`1.0.0`), evaluator (`exact-match-v1`), and per-seed instance hashes match the original baseline. This is strong evidence that the corrected-rule application path now works on this frozen benchmark task.

### Creativity: small score increase, not a demonstrated full capability pass

Retest #8's mean rose from 0.352 to 0.463, but all six attempts remained partial and repeat stability was 2/3. Raw traces show the planner emitted three separate echo actions, while the persisted `agent_output` evaluated by the task is only the final action's text. The evaluator therefore does not receive the complete three-step plan. In addition, exact constraint wording is not consistently present in that final output. The score increase should not be presented as a robust creativity capability improvement until the output contract is corrected and the frozen task is rerun.

### Scientific research: unresolved output-contract failure

All six attempts scored zero in both retests. Raw traces show plans that place a JSON experiment specification in an early echo action and then emit action labels such as `execute_experiment`, `analyze_results`, or `draw_conclusions` in later actions. The evaluator receives the final action result, not the earlier JSON object, so it cannot validate the required schema. Three attempts in each retest also exceeded the wall-time budget before recording attempt-level model metadata. The next fix should make the scientific task produce one complete JSON object as the evaluated final output, without weakening the evaluator.

### Autonomy: no improvement; one additional plan failure in retest #8

Five retest #8 attempts remained partial with incorrect final answers; one failed because the planner returned a plan outside the required node-count bounds. Raw traces show arithmetic actions followed by a final echo containing an unevaluated expression such as `round((15.00 + 16.20), 2)`, rather than the required numeric result `8.64`. This remains an execution/planning correctness failure, not a pass.

## Evidence limitations

- Model provider/name was consistently recorded as `ollama/qwen2.5:3b` where attempt-level metadata exists. Retest #7 has three attempts without attempt-level model identity; retest #8 has four. These correspond to wall-time failures and one invalid-plan failure. The configured model identity is consistent, but the model-weight digest was not captured in these retest artifacts.
- The follow-up runs were conducted on different code commits. Retest #7 used `e99f46a769a8275eb61a7f701880553cee85ad94`; retest #8 used `299d4c5ee4ef7d0bb997049df7516d8eacc35f9e`. Score movement between these two runs is observational and should not be attributed to a particular code change without a controlled paired experiment.
- A passing evidence-integrity check establishes task/seed/repetition coverage and frozen-instance consistency; it does not mean the model passed the tasks.
- No aggregate AGI score or AGI certification is claimed.

## Engineering conclusion

The learning fix is supported by repeatable full-success evidence on the unchanged task. Creativity shows a modest score movement but remains partial and is affected by a mismatch between multi-node plan output and the final-output evaluator contract. Scientific research remains failing for the same final-output contract reason, with additional timeouts. Autonomy remains partial and incorrect, with one invalid plan in retest #8.

Priorities:
1. Preserve the learning fix and its regression test.
2. Align creativity and scientific-research execution so the complete required answer is the actual evaluated output; keep the task definitions and evaluators frozen.
3. Repair autonomy's numeric dependency/result handling and reject or correct nonnumeric final output before evaluation.
4. Capture the live model digest and attempt-level identity even for failures/timeouts where it is available.
5. Rerun the same frozen 24-attempt suite after each focused fix and compare raw outputs, not only summary means.
