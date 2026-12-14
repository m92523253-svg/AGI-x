# PVNP-002-MATH-001 — Independent reconstruction and audit note

**Record date:** 2026-12-14  
**Status:** Preliminary reconstruction; proof audit incomplete  
**Evidence level:** Derived — unverified, with source-checked theorem statements  
**Primary source:** N. Chukhin, K. Gajulapalli, A. Golovnev, and I. Mihajlin, “A Little Derandomization Goes a Long Way: Unconditional Circuit Lower Bounds using Low-Degree PIT,” ECCC Report TR26-313, 5 November 2026; published in ECCC on 9 November 2026.

- [Official ECCC record](https://eccc.weizmann.ac.il/report/2026/313/)
- [Original paper PDF](https://eccc.weizmann.ac.il/report/2026/313/download/)

## 1. Scope and epistemic status

This note records an independent reconstruction target and a first-pass audit of the paper's headline implications and selected technical claims. It is not a complete line-by-line verification of the 58-page proof. No theorem resolving P versus NP is claimed. The paper's results are attributed to its authors; this project is auditing and reconstructing them, not claiming authorship or novelty.

The primary source record identifies four authors and the report date above. The paper also contains an explicit AI-methodology section describing material AI assistance in proof development, theorem discovery, and checking. That disclosure is part of the source record and should be read in full; it neither substitutes for proof verification nor by itself establishes an error.

## 2. Main theorem: exact logical shape

The paper's Theorem 1 states the unconditional disjunction

\[
NE\not\subseteq SIZE\!\left[\frac{2^n}{2n}\right]
\quad\lor\quad
VP^0_{\mathbb Z}\ne VNP^0_{\mathbb Z}.
\]

The Boolean alternative implies

\[
NP\not\subseteq SIZE[n^k]
\qquad\text{for every fixed constant }k\ge 1.
\]

The conclusion is a disjunction. It does **not** establish which alternative holds. In particular, it does not prove \(P\ne NP\), nor does the arithmetic alternative alone imply that separation. A publication or summary that turns this win–win statement into an unconditional proof of P versus NP would misstate the theorem.

The notation \(VP^0_{\mathbb Z}\) and \(VNP^0_{\mathbb Z}\) denotes the paper's constant-free integer arithmetic circuit classes; this is not interchangeable with the ordinary Boolean classes P and NP.

## 3. Selected theorem reconstruction

### 3.1 Theorem 2 — constant-degree PIT over a fixed finite field

For a fixed finite field \(\mathbb F\) and fixed constant degree bound \(d\ge 1\), the paper gives deterministic degree-\(d\) polynomial identity testing in time

\[
O_d(s t^{d-1}),
\]

for size-\(s\) arithmetic circuits with \(t\) variables whose **output polynomial** is promised to have degree at most \(d\).

Important model detail: the degree promise concerns the output polynomial. Intermediate gates may compute polynomials of larger degree. Treating this as a promise that every intermediate gate has degree at most \(d\) changes the problem and is not a faithful statement of the theorem.

### 3.2 Theorem 3 and Corollary 4 — conditional lower-bound consequences

The paper gives a quantitative connection between faster nondeterministic low-degree PIT and either a strong Boolean lower bound for NE or arithmetic circuit lower bounds. The parameters and quantifiers are essential: the theorem fixes the finite field and degree parameters, and the arithmetic conclusion is a statement about explicit polynomial families under the stated PIT running-time hypothesis.

Corollary 4 considers degree improvements across infinitely many degrees and yields a Boolean–arithmetic alternative with a VP/VNP separation in the arithmetic branch. These are conditional implications about hypothetical PIT algorithms; they are not unconditional proofs of P versus NP.

This note does not yet certify every parameter transfer in Theorem 3 or Corollary 4. Those are open proof-audit obligations.

### 3.3 Theorem 5 — restricted integer PIT

The integer PIT algorithm in Section 8.2 is for **syntactically set-multilinear circuits**, under the paper's stated block structure and coefficient-growth assumptions. It is not a deterministic polynomial-time algorithm for unrestricted integer PIT.

The paper's abstract describes the running time as \(s^{O(1)}t^{5d/6}\). The detailed theorem includes further parameters and a one-sided correctness condition; the exact statement, including the coefficient \(\ell_1\)-norm bound needed for completeness on zero outputs, must be retained when reconstructing the algorithm. The restricted algorithm must not be generalized beyond its syntactic and coefficient hypotheses.

## 4. Technical core to reconstruct

The proof architecture to be audited includes:

1. The constant-free arithmetic-circuit model over the integers and its formal-degree conventions.
2. The universal partition polynomial and the relevant coefficient identities.
3. The set-multilinear decomposition used in the integer PIT construction.
4. The heavy-gate decomposition and the resulting partition/cut family.
5. The contraction procedure and its exact arithmetic operation count.
6. Coefficient growth and bit-complexity control throughout the construction.
7. The transfer from restricted PIT to the unconditional Boolean–arithmetic win–win.

The current project record does not yet contain a complete independently checked derivation of all these steps. Each item remains an explicit obligation rather than an established result of this project.

## 5. Corrections and withdrawn claims

The reconstruction history contained two claims that must not be treated as results:

- A prior derivation used an incorrect set-region expression for the overlap parameter. That derivation is withdrawn.
- A subsequent proposed strengthening of the paper's integer-rounding bound to \(\lfloor d/6\rfloor+1\) is also withdrawn. Exhaustive small-parameter checks found counterexamples to that strengthening; it is not a valid improvement and must not be cited or reused as a lemma.

A separate proposal to use Strassen-style matrix multiplication in the contraction step, with a claimed exponent improvement, remains **derived — unverified**. It is not part of the paper, is not a theorem of this project, and is not included as an established result here. Before any promotion, the contraction identity, all dimension regimes, exact integer coefficient growth, bit complexity, and the downstream theorem transfer must be independently proved and checked.

## 6. P versus NP relevance

A superpolynomial lower bound for unrestricted Boolean circuits computing SAT would imply \(P\ne NP\), because every polynomial-time algorithm has polynomial-size circuit families and SAT is NP-complete. The Boolean alternative in TR26-313 is instead a circuit lower bound for a language in NE. Although the paper notes that it implies strong nonuniform lower bounds for NP, the theorem remains a disjunction with an arithmetic alternative.

No implication from the paper's arithmetic branch to \(P\ne NP\) is asserted in this record. No uniform/nonuniform equivalence is assumed.

## 7. Audit checklist and current status

| Obligation | Status |
|---|---|
| Bibliographic record and headline theorem checked against ECCC source | Source-checked |
| Boolean consequence and disjunctive logic reconstructed | Preliminary reconstruction |
| Theorem 2 output-degree promise recorded correctly | Source-checked |
| Theorem 3 / Corollary 4 parameter transfer | Open obligation |
| Theorem 5 complete hypotheses and one-sided correctness | Open obligation |
| Section 8.2 heavy-gate and contraction proof, line by line | Open obligation |
| Coefficient and bit-complexity bounds independently derived | Open obligation |
| Lean 4 formalization | Not started / not verified |
| Independent external proof review | Not performed |
| Resolution of P versus NP | Not established |

## 8. Reproducibility and provenance

This note is a source-linked reconstruction record. It does not claim a completed executable reproduction or a Lean-checked formalization. A future reproducibility package should include the original source PDF, its SHA-256 hash, extracted theorem statements with page references, derivation notes, exact checker source, deterministic test inputs, toolchain versions, test outputs, and a manifest linking every result to the relevant commit.

## References

[1] N. Chukhin, K. Gajulapalli, A. Golovnev, and I. Mihajlin. “A Little Derandomization Goes a Long Way: Unconditional Circuit Lower Bounds using Low-Degree PIT.” Electronic Colloquium on Computational Complexity, Report TR26-313, 5 November 2026 (published 9 November 2026). [Official record](https://eccc.weizmann.ac.il/report/2026/313/); [PDF](https://eccc.weizmann.ac.il/report/2026/313/download/).

[2] V. Kabanets and R. Impagliazzo. “Derandomizing Polynomial Identity Tests Means Proving Circuit Lower Bounds.” *Computational Complexity* (2004). Cited here as background for the PIT/lower-bound connection developed by the source paper; bibliographic details should be checked against the paper's reference list before formal citation export.
