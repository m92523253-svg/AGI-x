# AGI-XAT randomized polynomial generalization benchmark v1.2.1

**Task ID:** `XAT-02-POLYNOMIAL-INDUCTION-001`  
**Version:** `1.2.1`  
**Evaluator:** `polynomial-exact-and-heldout-v1`  
**Status:** Experimental revision 1.2.1; deterministic CI and one fresh live-model baseline have passed independent replay. The benchmark remains unaccepted because strict success was 0/6.

## Purpose

This task replaces neither the frozen AGI-XAT 0.2.1 benchmark nor the historical 1.1.0 two-turn corrective-feedback task. It is a new, isolated experimental task intended to measure mathematical rule induction over randomized polynomial instances.

## Task construction

For each deterministic seed, the generator selects:

- A polynomial degree from 1 through 3.
- Integer coefficients, with a nonzero leading coefficient.
- Four distinct training inputs sampled from -5 through 5.
- Two hidden holdout inputs sampled outside the training set.

The model receives only the four input-output examples and must return a polynomial expression in `x` as a JSON object through the registered, bounded `echo` tool. The required tool is part of the execution protocol; no unregistered structured-output tool is permitted. The holdout inputs and outputs are not included in the prompt.

The instance hash binds the task ID, version, seed, training data, hidden holdout data, coefficients and evaluator identity. The same seed produces the same instance.

## Independent expression evaluator

The evaluator does not use `eval` or `exec`. It parses Python expression syntax into an exact rational polynomial representation and permits only:

- The variable `x`.
- Integer literals.
- Unary plus and minus.
- Addition and subtraction.
- Multiplication.
- Division by a nonzero constant.
- Integer powers from zero through three.
- Parentheses.

It rejects function calls, attribute access, subscripting, imports, unknown names, floating-point literals, zero division, excessive syntax size, excessive coefficient size and polynomial degree greater than three.

Equivalent expressions are accepted based on exact polynomial coefficients, not string matching.

## Scoring

The evaluator reports training accuracy and hidden-holdout accuracy separately. The descriptive score is the average of those two accuracies. Strict task success requires a valid supported polynomial and exact agreement on every training and hidden holdout point.

A score below 1.0 is not a successful induction result. The evaluator records detailed evidence, including the task instance hash, inferred degree, per-split matches, and audit-only expected coefficients.

## Initial live baseline evidence

The exact-head live baseline completed in GitHub Actions run [49488912938](https://github.com/m92523253-svg/AGI-x/actions/runs/49488912938), using source commit `12155205fc28455da5ab39dae1e07891eedde7f8`.

- Provider/model: `ollama / qwen2.5:3b`
- Pinned model digest: `357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b`
- Seeds: `101, 211, 307`; two repetitions; six attempts total.
- Mean descriptive score: `0.10416666666666667`.
- Strict successes: `0/6`.
- Repeat stability: `false`.
- All six outputs were valid expressions in the permitted syntax, but none solved all training and hidden holdout points.
- Independent replay: `passed=true`, six attempts replayed, zero replay errors.
- Raw JSON SHA-256: `25b7999a27709afe3325496a096fb7e6bd066e7f68612a8f595032be13a055df`.
- Uploaded ZIP SHA-256: `b170637dcc0d864493b8d346d3e70b465a64491de211cd288a855902bfaab6c0`.

Per-attempt evaluator results:

| Repetition | Seed | Training matches | Holdout matches | Score |
|---:|---:|---:|---:|---:|
| 1 | 101 | 0/4 | 0/2 | 0.000 |
| 1 | 211 | 0/4 | 0/2 | 0.000 |
| 1 | 307 | 1/4 | 0/2 | 0.125 |
| 2 | 101 | 0/4 | 0/2 | 0.000 |
| 2 | 211 | 1/4 | 0/2 | 0.125 |
| 2 | 307 | 1/4 | 1/2 | 0.375 |

This is a reproducible negative baseline, not a learning or generalization success. The live run demonstrates that the runner, pinned model identity, artifact capture and independent replay functioned; it does not demonstrate that the model acquired the target capability.

The repository-wide deterministic validation completed in [run 49488922286](https://github.com/m92523253-svg/AGI-x/actions/runs/49488922286): 303 tests passed, Ruff passed, and Python compilation passed (33 non-blocking warnings).

## Limitations

This is a narrow, controlled polynomial-induction benchmark, not a general intelligence measure. It tests one bounded family of functions and should be followed by additional task families (for example, rational functions, piecewise rules, sequences, symbolic transformations and constraint problems) only after this version is independently validated.

The task's evaluator metadata contains hidden holdout values and expected coefficients for post-run auditing. Those fields are not part of the model prompt and must not be exposed to the model before the attempt is complete.

## Validation plan

1. Run deterministic unit tests for seed stability and task identity.
2. Verify mathematically equivalent expression acceptance.
3. Verify rejection of unsafe and out-of-family syntax.
4. Verify the hidden values are absent from the prompt.
5. Run paired no-memory and verified-experience conditions with identical task instances.
6. Use multiple seeds and repeated attempts.
7. Preserve raw prompts, outputs, model digests, evaluator evidence and artifact hashes.
8. Require independent replay before any learning claim.

**Current acceptance:** not yet accepted. Deterministic CI and the initial live baseline have completed with independent replay. Paired no-memory versus verified-experience conditions, additional model/provider comparisons, and further task families remain outstanding.
