# Community introduction drafts — not yet published

## GitHub / agent-evaluation community

I’m working on AGI-XAT, an experimental benchmark and research track inside AGI-X. The focus is on task-specific evaluation of agent behavior across feedback application, memory retrieval, planning, scientific task output and self-correction, with frozen task definitions, multi-seed runs and raw-attempt replay.

The results are mixed, which is why I’m sharing the implementation for technical criticism rather than presenting it as a capability breakthrough. A recent polynomial-induction baseline had 0/6 strict successes; the raw attempts did pass the repository's deterministic replay verifier. Paired live experience-learning comparisons have not shown a strict improvement, and cross-model transfer remains unproven.

Code and research artifacts: https://github.com/m92523253-svg/AGI-x/tree/research/agix-xat-2.0-stage3

I’d especially value feedback on evaluator leakage, benchmark design, replay independence, and how to make the clean-checkout reproduction path more robust. I’m the project author/maintainer.

## Hacker News — Show HN draft

Show HN: AGI-X — an experimental platform for reproducible autonomous-agent research

AGI-X is an experimental research platform exploring bounded agent runtimes, persistent experience and verification-oriented evaluation. AGI-XAT is its benchmark track. We are deliberately publishing negative results alongside positive task-specific regressions: the latest polynomial induction baseline had 0/6 strict successes, and current paired learning runs have not shown measurable improvement. The project is not a claim of AGI.

Repository: https://github.com/m92523253-svg/AGI-x

Before submitting this draft, resolve the missing main-branch source layout and license issues, and verify the quickstart from a clean machine. Do not publish before those gates pass.

## Reddit / research forum draft

I’m looking for technical criticism of an experimental agent-evaluation project rather than asking for stars. AGI-XAT uses frozen task/evaluator versions, seeded attempts and raw artifacts. Some task-specific regressions are positive, but persistent verified learning and cross-model transfer have not passed. The current polynomial-induction baseline is a useful negative result (0/6 strict successes) with successful in-repository replay.

If this is appropriate for the community, I’d appreciate feedback on benchmark methodology and reproducibility. I’m the author, and the project is experimental: https://github.com/m92523253-svg/AGI-x

**Publication checklist:** read the current community rules; verify self-promotion disclosure; ensure the quickstart works; post once only; respond to substantive criticism; do not cross-post identical text.
