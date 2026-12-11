# AGI-XAT benchmark integration register

This register identifies external suites worth evaluating for optional adapters. AGI-XAT does not bundle third-party datasets or copy their answer keys until their current license, terms, version, and redistribution policy have been checked.

| Suite | Primary signal | AGI-XAT use | Important limitation |
|---|---|---|---|
| [GAIA](https://arxiv.org/abs/2311.12983) | Real-world assistant tasks involving reasoning, browsing, multimodality, and tools | External general-assistant comparison | The original paper notes that its scoring focuses on final answers and does not itself evaluate the full action trace; it is not an AGI proof |
| [AgentBench](https://arxiv.org/abs/2308.03688) | Multi-turn interaction across multiple environments | Agent decision-making and tool-use comparison | Environment-specific performance; cannot stand in for learning, memory, or scientific discovery |
| [OSWorld](https://arxiv.org/abs/2404.07972) | Execution-based tasks in real computer environments | Optional computer-use evaluation adapter | Requires a controlled desktop environment and substantial setup; do not conflate GUI performance with general intelligence |
| [ScienceAgentBench](https://arxiv.org/abs/2410.05080) | Data-driven scientific tasks grounded in peer-reviewed publications | Scientific workflow and executable-artifact evaluation | Primarily evaluates specified data-science tasks, not unrestricted discovery |
| [DiscoveryWorld](https://arxiv.org/abs/2406.06769) | Simulated scientific discovery cycles: hypotheses, experiments, analysis, explanation | Controlled scientific-discovery environment | Simulation results do not automatically transfer to real laboratory research |
| [SWE-bench](https://arxiv.org/abs/2310.06770) | Real software issue resolution evaluated with repository tests | Software engineering and tool-execution domain extension | Measures software engineering in a specific task distribution |
| [AstaBench](https://arxiv.org/abs/2510.21652) | Broad scientific research tasks with reproducible tools and baselines | Future scientific-research adapter | Check release version, access, and benchmark terms before integration |

## Benchmark-design safeguards

The 2025 paper [Establishing Best Practices for Building Rigorous Agentic Benchmarks](https://arxiv.org/abs/2507.02825) introduces an Agentic Benchmark Checklist and documents how flawed task setup or reward design can substantially inflate or depress measured agent performance. AGI-XAT therefore requires:

- Explicit task preconditions, postconditions, and evaluator versions.
- Positive and negative controls for every task family.
- No success credit for empty, malformed, or unsupported output.
- Step-level evidence for tool-using tasks.
- Budget and intervention accounting.
- Held-out task instances and leakage checks.
- Human validation for subjective rubrics.
- Independent reproduction for headline claims.

## Integration policy

1. External benchmark results are reported in separate named sections; they are never silently mixed with native AGI-XAT scores.
2. Each imported suite has a pinned upstream version/commit, license record, dataset checksum, environment specification, and evaluator version.
3. If an external evaluator depends on a proprietary API, its cost and version are part of the result metadata.
4. Any benchmark change creates a new benchmark version. Historical results remain immutable.
5. External benchmark completion is evidence of performance on that benchmark only, not evidence of general intelligence.
