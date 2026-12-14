# PVNP-005-MATH-004 — Theorem 1: padding implication and the P vs NP boundary

**Record date:** 2026-12-14  
**Status:** Padding implication reconstructed; second-alternative implication remains unproved  
**Primary source:** ECCC TR26-313, Theorem 1 and the discussion immediately following it, pp. 4–5; Theorem 7.1, pp. 36–39.

- [Official ECCC record](https://eccc.weizmann.ac.il/report/2026/313/)
- [Original paper PDF](https://eccc.weizmann.ac.il/report/2026/313/download/)

## 1. The exact win–win statement

The paper proves the disjunction

1. NE is not contained in SIZE[2^n/(2n)]; or
2. VP^0_Z is not equal to VNP^0_Z.

This is an unconditional win–win theorem. It does not identify which alternative holds.

## 2. Padding derivation: the first alternative implies NP circuit lower bounds

We reconstruct the paper's stated padding consequence.

Assume, for contradiction, that NP is contained in SIZE[n^k] for some fixed integer k. Let L be any language in NE. There is a constant C such that L is decidable nondeterministically in time at most 2^(C n) on inputs of length n.

Choose a fixed integer c greater than 2k. For each residue r in {0,...,c-1}, define a padded language L_(c,r). On an input z of length N=2^t, set n=ct+r. Interpret z as a valid padded encoding exactly when:

- its first n bits are an input x for L;
- the next bit is a delimiter 1;
- every remaining bit is 0.

The padded language accepts precisely those valid encodings for which x belongs to L; all malformed strings and all other input lengths are rejected.

For each fixed c and r, L_(c,r) belongs to NP. On an input of length N=2^t, its verifier simulates L on n=ct+r bits. The simulation takes at most

    2^(C n) = 2^(C(ct+r)) = N^(Cc) * 2^(Cr),

which is polynomial in N because C and c are fixed. Checking the padding format is also polynomial in N.

By the assumed inclusion NP ⊆ SIZE[N^k], each L_(c,r) has circuits of size at most N^k for all sufficiently large N. For an original input length n, choose r=n mod c and t=(n-r)/c, so N=2^t and n=ct+r. Fix the delimiter and padding bits of the circuit for L_(c,r) to their prescribed constants. The resulting circuit computes L on n input bits and has size at most

    N^k = 2^(k(n-r)/c) ≤ 2^(kn/c) < 2^(n/2).

For sufficiently large n,

    2^(n/2) ≤ 2^n/(2n).

Thus every L in NE has circuits of size at most 2^n/(2n) for all sufficiently large n. This contradicts the first alternative. Therefore

    NE not-subset SIZE[2^n/(2n)]  implies
    NP not-subset SIZE[n^k] for every fixed k.

Since every language in P has polynomial-size circuits, P ⊆ SIZE[n^k] for some fixed k. Consequently the first alternative implies P ≠ NP.

## 3. Why the win–win theorem is not itself a P vs NP proof

The second alternative is the constant-free algebraic separation VP^0_Z ≠ VNP^0_Z. It is a major algebraic-complexity statement, but Theorem 1 does not prove that this alternative implies P ≠ NP.

The theorem establishes

    A or B,

where A is the NE circuit lower bound and B is the constant-free algebraic separation. Because it does not determine which alternative holds, it does not by itself establish A and therefore does not by itself establish P ≠ NP.

To turn this win–win into a P vs NP resolution, one would need either:

- an independent proof that the first alternative holds; or
- an additional theorem showing that the second alternative also implies P ≠ NP.

Neither implication is supplied by Theorem 1 itself.

## 4. Audit disposition

**Accepted within scope:** the padding construction above establishes the paper's stated implication from the first alternative to NP not having polynomial-size circuits, and therefore to P ≠ NP.

**Not established:** that the first alternative holds; that the second alternative implies P ≠ NP; or that P versus NP is resolved.

The theorem is an unconditional Boolean–algebraic win–win result, not a completed proof of either P = NP or P ≠ NP.
