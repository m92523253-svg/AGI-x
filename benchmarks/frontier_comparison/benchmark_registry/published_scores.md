# Published frontier-model score ledger (source-reported; not reproduced)

Captured 2026-12-16. Values below are transcribed from official model publications and must not be represented as AGI-XAT results. Exact benchmark versions, settings, safeguards, effort levels, tool access, and task overlap must be checked against each source before same-task comparisons.

## OpenAI — GPT-6.3 Astra

Source: https://openai.com/index/introducing-gpt-6-3-astra/  
System card: https://deploymentsafety.openai.com/gpt-6-3-astra

- Vals Index v2.3: 71.7% (reported cost $15.94 per task).
- AA Intelligence Index v5.0.2: 64.0 (reported cost $6.13 per task).
- Terminal-Bench 4.1: 67.3% (reported cost $4.40 per task).
- FrontierCode-AA 2.0: 48.4% (reported cost $7.78 per task).
- Vals AI Code Migration: 89.6% (announcement describes a new high; verify exact version and scoring protocol).
- Persistent mode difficult mathematical research set: 78.5%, compared with 67.3% at max effort, with up to 24 hours per problem. This is a separate internal evaluation, not directly comparable to ordinary benchmark runs.
- KernelGen 1P: 76.5% in persistent mode, compared with 60.8% at max effort; internal evaluation.
- HealthBench Professional: length-adjusted 65.3; unadjusted 68.2; mean visible response length 2,981 characters (system card).
- OpenAI reports preference for GPT-6.3 Astra over GPT-6.2 Astra in nearly four out of five comparisons across 855 website prompts. This is a preference study, not a conventional accuracy benchmark.

## Anthropic — Claude Fable 5.2

Source: https://www.anthropic.com/claude/fable  
System cards: https://www.anthropic.com/system-cards  
API model documentation: https://platform.claude.com/docs/en/models/fable-5-2/overview

- FrontierCode 2.0: 49.1% (xhigh effort).
- FrontierSWE v2: 69.9%.
- AutomationBench: 51.4%.
- Terminal-Bench-Science 0.1: 74.6% (the page also reports 75.3% for Mythos 5.2).
- Remote Labor Index: 41.3% (high effort).
- Humanity's Last Exam with tools: 74.2%.
- Chartography without tools: 73.4%.

## Cross-source caution

OpenAI's GPT-6.3 Astra announcement reports Terminal-Bench 4.1 and FrontierCode-AA 2.0. Anthropic's page reports FrontierCode 2.0 and FrontierSWE v2. Similar names do not establish identical datasets, versions, task splits, graders, or scaffolding. Do not rank or compare scores across different benchmark identities.

Published scores are reference facts only. They do not establish that AGI-XAT can access those tasks, that we can reproduce the provider's exact harness, or that our local model configuration is comparable.

## Source references

- OpenAI GPT-6.3 Astra announcement: https://openai.com/index/introducing-gpt-6-3-astra/
- OpenAI GPT-6.3 Astra system card: https://deploymentsafety.openai.com/gpt-6-3-astra
- Anthropic Claude Fable 5.2 benchmark page: https://www.anthropic.com/claude/fable
- Anthropic Claude Fable 5.2 system cards index: https://www.anthropic.com/system-cards
- OpenAI API model page: https://developers.openai.com/api/docs/models/gpt-6-3-astra
- Anthropic API model page: https://platform.claude.com/docs/en/models/fable-5-2/overview
