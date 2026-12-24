# PROMETHEUS open formal-mathematics corpus

## Purpose

Every long-running RSI campaign prepares a reproducible local corpus of open mathematical benchmarks and formal proof libraries. The corpus is used as a rotating stress-test source for proposing deterministic regression/property tests and improvements to PROMETHEUS math tooling. Upstream repositories are parsed as data; their code is never imported or executed by the corpus scanner.

## Sources

| Source | Content | Treatment |
|---|---|---|
| [PutnamBench](https://github.com/trishullab/PutnamBench) | Putnam competition formalizations in Lean 4, Isabelle and Coq | Reference statements; do not assume every formalization contains a complete proof |
| [MiniF2F](https://github.com/facebookresearch/miniF2F) | Olympiad and undergraduate problem statements | Reference benchmark; version/commit recorded |
| [Formal Problem Solving](https://github.com/Purewhite2019/formal_problem_solving_main) | FormalMath500, MiniF2F-Solving and PutnamBench-Solving JSONL | Preserve informal problem, informal answer, formal answer, hypotheses and conclusions where present |
| [ProofNet](https://github.com/zhangir-azerbayev/ProofNet) | Undergraduate mathematics formalization dataset | Lean 3 legacy reference; not silently treated as Lean 4 |
| [Formal Conjectures](https://github.com/google-deepmind/formal-conjectures) | Research conjectures and solved statements | Status is deliberately unclassified by default; never claim an open conjecture is solved |
| [Mathlib4](https://github.com/leanprover-community/mathlib4) | Large machine-checked Lean mathematics library | Theorem/lemma inventory and reusable mathematical context |
| [Metamath set.mm](https://github.com/metamath/set.mm) | Machine-verifiable proof database | Full proof verification using the upstream Metamath executable |

Each source records its resolved Git commit SHA, source URL/ref, detected root license files and license-file hashes. Metamath uses the `develop` branch and file-only sparse checkout; Mathlib4 and Formal Conjectures use sparse checkouts to avoid downloading unrelated repository content.

## Execution

Run locally:

    python tools/prepare_math_corpus.py /tmp/prometheus-math-corpus

The script writes `index.json` with source commits, declarations, problem records, statement snippets, content hashes and aggregate counts. The RSI workflow stores this index in its persistent `.rsi-state` directory. The engine loads the index once per supervisor process and selects the next record using the persisted cycle count, so a restart continues the rotation.

The hosted RSI workflow compiles the Metamath executable from [metamath/metamath-exe](https://github.com/metamath/metamath-exe), loads the complete `set.mm` database and runs `verify proof *`. The step must find the upstream success marker, `All proofs in the database were verified`, or the corpus-verification step fails.

## Evidence and boundaries

- A Metamath proof-verification pass checks proofs in that exact `set.mm` snapshot; it does not prove every mathematical result ever discovered.
- FormalMath500 includes answer-bearing problem records; an answer record is not automatically equivalent to a kernel-checked proof.
- PutnamBench and MiniF2F are benchmark statements, not evidence that every item is solved by PROMETHEUS.
- Formal Conjectures contains open research statements; its status is not inferred from a theorem name or path.
- Mathlib declarations are a reusable formal knowledge base, not a list of independent unsolved problems.
- Dataset overlaps are retained with source provenance rather than falsely deduplicated across different formalizations.
- The rotating task is a stress-test prompt, not an assertion that the model has solved the selected problem. New mathematical claims require deterministic tests, formal proof checking or independent falsification appropriate to the claim.
- The corpus is a curated, growing sample of open-source formal mathematics, not an exhaustive index of all published mathematics or all known solved problems.

No external benchmark test split should be used for training or patch acceptance in a way that contaminates a held-out evaluation. Preserve upstream attribution and each dataset's license terms.
