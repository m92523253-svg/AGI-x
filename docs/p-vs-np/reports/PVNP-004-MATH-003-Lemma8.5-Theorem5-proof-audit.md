# PVNP-004-MATH-003 — Lemma 8.5 contraction accounting and Theorem 5 audit

**Record date:** 2026-12-14  
**Status:** Scoped derivation reconstructed; no formal Lean verification yet  
**Primary source:** ECCC TR26-313, Lemma 8.5 and Theorem 5, pp. 41–44.  
**Related record:** PVNP-003-MATH-002, which proves the region-count bound and checks its integer rounding.

- [Official ECCC record](https://eccc.weizmann.ac.il/report/2026/313/)
- [Original paper PDF](https://eccc.weizmann.ac.il/report/2026/313/download/)

## 1. Scope and verdict

This note reconstructs the two contraction orders in Lemma 8.5, their arithmetic-operation counts, the bound on intermediate values, and the way those bounds enter Theorem 5.

**Scoped verdict:** the displayed contraction identities, exponent accounting, coefficient-growth recurrence and resulting bit-length estimate are internally consistent under the paper's set-multilinear coefficient representation and arithmetic model. No defect was found in this part of the proof.

This is not a formal proof checked by Lean, does not audit every earlier definition in the paper, and does not establish Theorem 1 or resolve P versus NP. The full Section 8.2-to-Theorem 1 dependency chain remains under audit.

## 2. Four-region decomposition

Let S,S' be subsets of [d] with d/3 < |S|,|S'| ≤ 2d/3. Partition [d] into four disjoint regions:

- A = S intersect S', with size a;
- B = S minus S', with size b;
- C = S' minus S, with size c;
- D = [d] minus (S union S'), with size e.

Then a+b+c+e=d, |S|=a+b, and |S'|=a+c. A tuple u in [m]^d is uniquely represented by its restrictions (u_A,u_B,u_C,u_D).

The coefficient arrays g,h,g',h' have index types A∪B, C∪D, A∪C and B∪D, respectively. Hence

    <gh, g'h'>
      = sum_(u_A,u_B,u_C,u_D)
          g[u_A,u_B] h'[u_B,u_D] h[u_C,u_D] g'[u_A,u_C].

This is the coefficient-wise expansion of the inner product over all u in [m]^d.

## 3. First contraction order

Define

    P[u_A,u_D] = sum_(u_B) g[u_A,u_B] h'[u_B,u_D]
    Q[u_A,u_D] = sum_(u_C) g'[u_A,u_C] h[u_C,u_D].

Then

    <gh, g'h'> = sum_(u_A,u_D) P[u_A,u_D] Q[u_A,u_D].

There are m^(a+e) entries in each array.

- Computing P uses m^b summands per entry: O(m^(a+e+b)) = O(m^(d-c)).
- Computing Q uses m^c summands per entry: O(m^(a+e+c)) = O(m^(d-b)).
- The final sum uses O(m^(a+e)) operations, no more than either preceding bound.

Total: O(m^(d-c) + m^(d-b)) = O(m^(d-min(b,c))).

## 4. Second contraction order

Instead contract over A and D first:

    R[u_B,u_C] = sum_(u_A) g[u_A,u_B] g'[u_A,u_C]
    T[u_B,u_C] = sum_(u_D) h'[u_B,u_D] h[u_C,u_D].

Then

    <gh, g'h'> = sum_(u_B,u_C) R[u_B,u_C] T[u_B,u_C].

There are m^(b+c) entries in each array.

- Computing R uses m^a summands per entry: O(m^(a+b+c)) = O(m^(d-e)).
- Computing T uses m^e summands per entry: O(m^(b+c+e)) = O(m^(d-a)).
- The final sum uses O(m^(b+c)) operations, no more than either preceding bound.

Total: O(m^(d-e) + m^(d-a)) = O(m^(d-min(a,e))).

Choosing the cheaper contraction order gives

    O(m^(d-mu)),
    mu = max{ min(b,c), min(a,e) }.

PVNP-003-MATH-002 proves mu ≥ d/6 and, because mu is integral, mu ≥ ceil(d/6). Therefore the operation count is O(m^(d-ceil(d/6))), exactly the exponent used in Theorem 5.

## 5. Intermediate-value bound in Lemma 8.5

Every entry of P, Q, R or T is a sum of products of two input coefficients. The final contraction is a sum of products of two such entries. Expanding an intermediate value gives at most m^d products, each containing at most four coefficients from g,h,g',h'. The same bound holds for either contraction order. This verifies the structural intermediate-expression bound in Lemma 8.5.

## 6. Heavy-gate decomposition used by Theorem 5

A gate is heavy when its type contains more than 2d/3 variable blocks. Let F be the heavy product gates whose children are not heavy.

A product gate cannot have two heavy children because the child types are disjoint. Replacing every beta in F by a fresh variable y_beta preserves linearity in the y variables:

- a heavy sum gate has two heavy children and adds their linear expressions;
- a heavy product gate outside F has one heavy child and one non-heavy child, so it multiplies a linear expression by a polynomial independent of the y variables;
- a gate beta in F is represented by y_beta.

Thus every heavy gate alpha has coefficients [alpha:beta] in its linear expression. The recurrence is:

- [beta:beta] = 1 and [beta:beta'] = 0 for beta' != beta at beta in F;
- at a heavy sum gate, [alpha:beta] is the sum of the child coefficients;
- at a heavy product gate outside F, [alpha:beta] is the heavy-child coefficient times the non-heavy child's polynomial.

Substitution recovers

    f_Phi = sum_(beta in F) f_(beta,0) * h_beta,
    h_beta = f_(beta,1) [alpha_out:beta].

The larger child beta,0 has a type S_beta satisfying d/3 < |S_beta| ≤ 2d/3: beta is heavy, so its disjoint child types sum to more than 2d/3; the larger child has more than d/3 blocks. It is not heavy, so it has at most 2d/3 blocks. This supplies the hypotheses needed to apply Lemma 8.5 to every pair of summands.

## 7. Coefficient growth and bit complexity

Assume every gate alpha satisfies ||f_alpha||_1 ≤ 2^L, as in Theorem 5's completeness condition.

Induction over the heavy-gate recurrence gives

    ||[alpha:beta]||_1 ≤ 2^((L+1) s_alpha),

where s_alpha is the number of gates in the subcircuit rooted at alpha. At a sum gate, the l1 norm is bounded by the sum of the child norms; at a product gate, it is bounded by the heavy-child coefficient norm times the non-heavy child's l1 norm, at most 2^L. The base case at beta in F has norm at most one.

With s the total number of gates, set

    M = 2^((L+1)(s+1)).

Then ||f_(beta,0)||_1 and ||h_beta||_1 are at most M. Every coefficient used before the inner products is a coefficient of a gate polynomial, a coefficient [alpha:beta], or a coefficient of h_beta.

By Section 5, every integer formed in the inner-product phase is a sum of at most m^d products of at most four coefficients, and there are at most |F|^2 ≤ s^2 inner products. Hence every such integer is bounded in absolute value by

    s^2 m^d M^4.

Its binary length is O(log s + d log(2m) + (L+1)(s+1)) = O(sL + d log(2m)), using L ≥ 1 and s ≥ 1. This matches the paper's bit-length estimate. The algorithm can safely stop and reject if it encounters an integer exceeding this global bound.

## 8. Theorem 5 operation count and one-sided behavior

- Every non-heavy gate has at most floor(2d/3) blocks, at most d-ceil(d/6). Its coefficient table is therefore computable within O(m^(d-ceil(d/6))) operations per gate.
- Each [alpha:beta] table has fewer than d/3 blocks; each h_beta table has fewer than 2d/3 blocks. Their table sizes are also bounded by m^(d-ceil(d/6)). There are O(s^2) such tables.
- There are at most |F|^2 ≤ s^2 pairwise inner products, each costing O(m^(d-ceil(d/6))) by Lemma 8.5.

Combining these terms yields

    m^(d-ceil(d/6)) * (d s L log(2m))^O(1).

The acceptance conditions are deliberately asymmetric:

1. If f_Phi is nonzero, its squared coefficient norm is positive, so the algorithm rejects (or rejects earlier if the integer safety bound is exceeded).
2. If f_Phi is zero and every gate satisfies the l1-norm promise, all intermediate values remain within the proven bound, the algorithm computes the exact zero norm and accepts.
3. If f_Phi is zero but some gate violates the norm promise, either outcome is permitted.

Thus Theorem 5 is not an unconditional complete PIT for arbitrary syntactically set-multilinear circuits. Its completeness guarantee is conditional on the stated gate-norm promise. The downstream application must establish that promise for the circuits it submits.

## 9. Remaining proof obligations

1. Formalize the four-region contraction identities and heavy-gate recurrence in Lean 4.
2. Independently audit the reductions that ensure the gate-norm promise when Theorem 5 is applied in Section 8.3.
3. Audit Lemma 8.6, Proposition 8.7 and Theorem 8.8 line by line.
4. Verify the padding argument connecting the first alternative of Theorem 1 to P != NP.
5. Verify that the second alternative is exactly the stated algebraic-complexity separation and is not silently treated as a resolution of P versus NP.

**Disposition:** Lemma 8.5's contraction accounting and Theorem 5's local coefficient/operation analysis are reconstructed and consistent within this scope. No claim is made that the paper proves P = NP or P != NP.
