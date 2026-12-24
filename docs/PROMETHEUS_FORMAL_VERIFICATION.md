# PROMETHEUS formal verification layers

## Exact arithmetic

prometheus_math.exact uses fractions.Fraction and rejects binary floats at input boundaries. Polynomial coefficients and arithmetic are exact. prometheus_learning.mechanisms is a bounded typed AST interpreter; it does not evaluate Python source, import modules, access the filesystem or use network calls.

## SMT equivalence

Install the optional formal extra:

    python -m pip install -e ".[formal]"

prometheus_learning.smt.verify_equivalent(left, right) translates supported rational AST nodes into Z3 Real arithmetic. It requires matching interfaces, bounds, assumptions, invariants and failure boundaries; applies the common declared bounds and explicit nonzero-denominator constraints; then asks whether any output differs.

Statuses:
- PROVED_EQUIVALENT — Z3 found the difference query unsatisfiable on the declared common rational domain.
- COUNTEREXAMPLE — Z3 found a rational input where outputs differ.
- INVALID — malformed mechanisms, mismatched declarations or an empty domain.
- UNKNOWN — solver could not decide.

This is a bounded semantic equivalence result for the encoded expressions and declared domain. It does not establish that assumptions are true in the world, that a mechanism is scientifically correct, or that source evidence is authentic. The Z3 result must be stored with its input mechanism digests and solver version when used as research evidence.

## Control-loop model checking

spec/PrometheusLoop.tla and spec/PrometheusLoop.cfg model two workers and at most three cycles. CI runs the official TLC 1.7.4 distribution with a pinned checksum and checks type correctness, single-owner state, monotonic fencing tokens, sequence consistency, lease consistency and absence of unowned running cycles.

The current finite model check covers 20 distinct states (39 generated) at depth 9. This is a safety check of a finite abstraction, not an unbounded liveness proof, a distributed-systems proof, or a guarantee that a real host remains online.

## Evidence discipline

Exact arithmetic, SMT equivalence, CSG verification receipts, held-out transfer tests, runtime tests and external attestations are distinct evidence types. One must not be promoted into another without an explicit verifier and provenance record. A model-generated proof sketch or a successful test run is not a proof of AGI.


## Lean 4 kernel-checked identities

The root Lean project pins Lean 4.24.0 and Mathlib 4.24.0. `PrometheusFormal.lean` proves:
- the affine identity used by the rational mechanism corpus;
- rational division cancellation under an explicit nonzero denominator;
- self-division under a nonzero guard;
- an affine composition identity.

The proof file contains no `sorry` or `admit`. CI uses the pinned lean-action and builds the project after resolving Mathlib and its compiled cache. These are small kernel-checked lemmas supporting the arithmetic layer, not a formalization of the entire Python runtime or a proof of general intelligence.
