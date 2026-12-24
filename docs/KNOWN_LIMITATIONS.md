# PROMETHEUS known limitations

**Checkpoint:** 2026-12-23  
**Branch:** `research/prometheus-math-first`

## Mathematical kernel

- Exact rational arithmetic, modular arithmetic, dense rational polynomials and a restricted arithmetic expression grammar are implemented.
- Symbolic simplification is deliberately incomplete. Structural equality does not prove algebraic equivalence.
- No general equation solver, polynomial factorizer, integrator, SAT/SMT solver or theorem prover is implemented in this branch.
- Exact linear algebra is dense and CPU-only; large rational systems may incur substantial coefficient growth.
- Numerical root finding, numerical integration, floating-point error bounds and optimization are not implemented.
- Input-length and AST-node limits exist for symbolic parsing; exact integer bit-growth and matrix-size budgets remain future work.

## Routing and runtime

- Deterministic routing is implemented as a library primitive with a hard no-provider fallback mode.
- Authenticated `/compute` and `/compute/capabilities` endpoints now expose the deterministic math registry. This does not make the natural-language `/ask` and `/api/v1/research` endpoints model-independent.
- The router does not yet perform automatic natural-language task classification or payload schema validation beyond typed handler return values.
- The existing runtime's bounded planner, isolated code sandbox and full objective-to-execution pipeline remain incomplete.
- Do not execute untrusted Python in-process. No general-purpose Python sandbox is delivered by this increment.

## Verification and learning

- Evidence levels are declared, but the current mathematical functions do not produce independently verified proof artifacts.
- No theorem-prover integration or proof-certificate checker is implemented.
- Existing CSG compiler and persistent genome registry are on a separate research branch and have not yet been reconciled with the math-first branch.
- No new held-out transfer or learning experiment has been completed in this increment.
- Persistent storage of a result must not be described as learning without independently measured performance improvement.

## Test scope

- GitHub Actions has run focused runtime tests and earlier math/router subsets.
- At the time of this checkpoint, the complete newest suite including the final router-contract fix and linear algebra tests is pending.
- Full repository tests, security audit, resource exhaustion testing, and release qualification have NOT RUN.
