# Published frontier-model score ledger (source-reported; not reproduced)

Captured 2026-12-16. All values below are transcribed from official model publications. They are provider-reported reference points, not AGI-XAT measurements. Reported scores may use different effort, safeguards, scaffolding, tools, compute budgets, and task versions.

## Directly shared benchmark rows in the GPT-6.3 Astra announcement

OpenAI's announcement publishes both GPT-6.3 Astra and Claude Fable 5.2 values for these exact benchmark rows:

| Benchmark | GPT-6.3 Astra | Claude Fable 5.2 | Notes |
|---|---:|---:|---|
| Vals Index v2.3 | 71.7% | 70.4% | Professional work |
| AA Intelligence Index v5.0.2 | 64.0 | 64.8 | General capabilities |
| Terminal-Bench 4.1 | 67.3% | 65.8% | Agentic coding |
| FrontierCode-AA 2.0 | 48.4% | 48.8% | Agentic coding |
| Vals Code Migration v1.1 | 89.6% | 85.8% | Agentic code migration |
| Terminal-Bench-Science 0.1 | 78.9% | 74.6% | Agentic scientific research |
| Harvey Legal Agent Benchmark-AA v1.1 | 17.5% | 7.2% | Multi-step legal tasks |
| Julius DeepFinance | 64.7% | 62.0% | Deal analysis |
| Data Science (internal) | 51.0% | 43.5% | Business data analysis |

Source: https://openai.com/index/introducing-gpt-6-3-astra/ (table published at lines 45–100 of the announcement). The page reports task costs as well; the values are not reproduced here because cost accounting and provider-specific token accounting must be normalized before a fair efficiency comparison.

## Other GPT-6.3 Astra published results

Source: https://deploymentsafety.openai.com/gpt-6-3-astra

- GPQA Diamond (no tools): 96.59% accuracy (198 questions).
- Multi-select Virology Troubleshooting: 62.39% pass@1; refusal-adjusted 65.57%. This is not an operational benchmark to reproduce; use safe, non-operational proxies only.
- AAV Capsid Packaging Prediction: mean Spearman correlation 0.5990; internal/private biological dataset.
- SHP2 Protein Function Prediction: 0.4318 mean of median R² across three assays; unpublished data.
- Coronavirus–ACE2 Cell-Entry Screen: 0.4646 median composite score in 24-hour Persistent mode; unpublished data.
- Phage–Plasmid Co-evolution: median pair-weighted NLL 11.8718 in maximum-budget mode; lower is better; unpublished data.
- SEC-Bench Pro: GPT-6.3 Astra reported higher pass@1 than GPT-6.2 Astra; exact model score is in the system-card table and must be extracted before inclusion in quantitative comparisons.
- ExploitBench V8: 100% capability credit across 41 vulnerabilities at highest standard reasoning effort; five attempts per vulnerability contribute to the score. Historical task contamination is acknowledged by OpenAI.
- ExploitBench Internal Port: 90.0% Chrome renderer ACE pass@1; internal, not reproducible.
- KernelGen 1P: 90.04% mean rubric credit in the system card. The public launch announcement separately reports 76.5% for Persistent mode vs 60.8% at max effort; these are distinct settings and must not be conflated.
- NanoGPT: 89.43% average baseline training time saved.
- PostTrainBench Lite: 73.22% average performance-gap closure across 12 tasks.
- MLE-Bench Revised: 97.54 mean reference percentile across 72 competitions.
- OpenAI Epoch Capabilities Index v1.2: 171.8, with a 90% bootstrap interval of 168.5–173.5 across 47 task groups.
- Prompt-injection held-out benchmark: 99.66% resistance to individual attacks; model-generated environments: 82.41%. These are separate evaluation environments and must remain separate.
- HealthBench Professional: 65.3 length-adjusted; 68.2 unadjusted; mean visible response length 2,981 characters.
- MentalHealthBench: 56.0% overall at maximum reasoning effort.

Important: The system card includes private, internal, or safety-sensitive evaluations. Their publication does not make their tasks available for reproduction. This programme will not reproduce exploit development, pathogen engineering, harmful biological design, or real-world attack execution. Use safe, isolated, non-operational proxies where suitable.

## Other Claude Fable 5.2 published results

Source: https://www.anthropic.com/claude/fable

- FrontierCode 2.0: 49.1% (xhigh effort).
- FrontierSWE v2: 69.9%.
- AutomationBench: 51.4%.
- Terminal-Bench-Science 0.1: 74.6% (Mythos 5.2: 75.3%).
- Remote Labor Index: 41.3% (high effort).
- Humanity's Last Exam with tools: 74.2%.
- Chartography without tools: 73.4%.
- WANDR relaxed score: 82.1%.

The Anthropic page also presents older GPT-6 Astra and other model comparisons. Those GPT-6 Astra numbers are not GPT-6.3 Astra scores and must not be substituted for GPT-6.3 Astra.

## Comparability cautions

- FrontierCode 2.0 and FrontierCode-AA 2.0 are different named evaluations.
- Terminal-Bench 4.1 and Terminal-Bench-Science 0.1 are different evaluations.
- The Anthropic comparison table's GPT-6 Astra values are not GPT-6.3 Astra values.
- Internal, private, or partner-run evaluations remain RESULTS-ONLY or PARTIALLY REPRODUCIBLE until task and evaluator access is confirmed.
- An identical benchmark label does not guarantee identical task split, tools, effort, or scaffolding. These details must be obtained before a same-task claim.
- The table is not a ranking of AGI-XAT. No AGI-XAT frontier comparison has yet been run.

## Official source links

- OpenAI GPT-6.3 Astra announcement: https://openai.com/index/introducing-gpt-6-3-astra/
- OpenAI GPT-6.3 Astra system card: https://deploymentsafety.openai.com/gpt-6-3-astra
- Anthropic Claude Fable 5.2 benchmark page: https://www.anthropic.com/claude/fable
- Anthropic system cards: https://www.anthropic.com/system-cards
- OpenAI API model documentation: https://developers.openai.com/api/docs/models/gpt-6-3-astra
- Anthropic API model documentation: https://platform.claude.com/docs/en/models/fable-5-2/overview
