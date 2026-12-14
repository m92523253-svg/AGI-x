# PVNP-003-MATH-002 — Lemma 8.5 region-count and integer-rounding audit

**Record date:** 2026-12-14  
**Status:** Subclaim reconstructed and checked; full Lemma 8.5 audit remains open  
**Evidence level:** Mathematical derivation with finite computational corroboration  
**Primary source:** Chukhin, Gajulapalli, Golovnev and Mihajlin, ECCC TR26-313, Lemma 8.5, pp. 43–44.

- [Official ECCC record](https://eccc.weizmann.ac.il/report/2026/313/)
- [Original paper PDF](https://eccc.weizmann.ac.il/report/2026/313/download/)

## 1. Scope

This audit isolates one step in the proof of Theorem 5: the combinatorial lower bound on the exponent-saving parameter in Lemma 8.5, including the integer-rounding consequence used in the running-time bound.

It does **not** certify the entire inner-product factorization, all operation counts, the coefficient-growth argument, or Theorem 5 as a whole. It does not establish P = NP or P ≠ NP.

## 2. Exact set partition and notation

Let S,S' be subsets of [d], with d/3 < |S|,|S'| ≤ 2d/3.

Partition [d] into four disjoint regions and denote their cardinalities by

- a = |S intersect S'|
- b = |S minus S'|
- c = |S' minus S|
- e = |[d] minus (S union S')|

Thus a+b+c+e=d, |S|=a+b, and |S'|=a+c. The quantity in Lemma 8.5 is

    μ = max{ min(b,c), min(a,e) }.

The two contraction orders in the lemma give costs with exponents controlled by d-min(b,c) and d-min(a,e). Choosing the better order therefore gives the exponent d-μ.

## 3. Independent proof of the lower bound

We prove μ ≥ d/6.

Assume for contradiction that μ < d/6. By the definition of the maximum,

    min(b,c) < d/6
    min(a,e) < d/6.

Therefore one member of {b,c} and one member of {a,e} are each strictly smaller than d/6. Their sum is one of

- a+b = |S|
- a+c = |S'|
- b+e = |[d] minus S'|
- c+e = |[d] minus S|.

Every quantity in this list is at least d/3: the first two are strictly greater than d/3, and the last two are at least d/3 because |S|,|S'| ≤ 2d/3. But the selected sum is strictly smaller than d/3, a contradiction. Hence

    μ ≥ d/6.

Since μ is an integer, the exact integer consequence is

    μ ≥ ceil(d/6).

Consequently, the exponent saving justified by this argument is m^(d-ceil(d/6)), matching the rounding in the paper's Theorem 5.

## 4. Counterexample to the withdrawn stronger rounding claim

The stronger claim μ ≥ floor(d/6)+1 is false when d is divisible by six.

For every integer k ≥ 1, set d=6k and choose region sizes

    (a,b,c,e) = (k+1, k, 3k-1, k).

These are nonnegative and sum to 6k. They give

    |S| = a+b = 2k+1
    |S'| = a+c = 4k,

so both satisfy d/3 < |S|,|S'| ≤ 2d/3. But

    μ = max{ min(k,3k-1), min(k+1,k) } = k = d/6,

whereas floor(d/6)+1 = k+1. Thus the stronger claim fails for every positive multiple of six. At d=6, one concrete witness is (a,b,c,e)=(2,1,2,1), giving |S|=3, |S'|=4, and μ=1, not 2.

The correct consequence is ceil(d/6), not floor(d/6)+1 for all d.

## 5. Finite exhaustive computational check

The four region cardinalities completely determine the set-pair quantities in this inequality. Every nonnegative integer quadruple (a,b,c,e) summing to d is realizable by a partition of [d]. The script therefore enumerates all region-count partitions satisfying the size constraints, rather than sampling particular sets.

Execution:

    python verify_lemma_8_5_rounding.py --max-d 100 --output audit-results.json
    pytest -q

Recorded result:

- Dimensions checked: 99 (d=2,...,100).
- Valid region-count partitions checked: 1,139,391.
- Violations of μ ≥ ceil(d/6): 0.
- Minimum observed μ equals ceil(d/6) in every checked dimension.
- Counterexamples to floor(d/6)+1 found at every checked positive multiple of six.
- Unit tests: 3 passed.

This finite check corroborates the proof and exhibits tight witnesses. It is not the proof of the all-dimensions statement; the contradiction argument in Section 3 is the proof.

## 6. Reproducibility and integrity

Verified execution environment: Python 3.13.5 and pytest 9.0.2. The script uses only the Python standard library; no external dataset is used.

Commands:

```bash
python verify_lemma_8_5_rounding.py --max-d 100 --output ../data/PVNP-003-MATH-002-lemma-8-5-audit-results.json
pytest -q
```

SHA-256 integrity values:

| Artifact | SHA-256 |
|---|---|
| `verify_lemma_8_5_rounding.py` | `322e7e6ce04b9ac7095166c44430726f5cae57368f1064d04864188d1a356783` |
| `test_lemma_8_5_rounding.py` | `f64dcf1893854cea886dda81f79063ab8e4ca9bebd5f697ec7db0e12638ddceb` |
| `PVNP-003-MATH-002-lemma-8-5-audit-results.json` | `29b617227b8da7f3e30c84bf1814da24bde5f1e54096f6d178bc5dd7975130d7` |

## 7. Audit disposition

**Accepted within scope:** the four-region cardinality argument establishes μ ≥ d/6, and integrality yields μ ≥ ceil(d/6). The proposed floor(d/6)+1 strengthening is disproved by an explicit infinite family of counterexamples.

**Still open:** independently reconstruct the two contraction-cost expressions and all indexing details in Lemma 8.5; verify the coefficient-magnitude bound and bit-complexity accounting in Theorem 5; formalize the combinatorial subclaim in Lean 4; and complete the downstream Section 8.2-to-Theorem 1 dependency audit.

This is a verified subclaim, not a verification of the whole paper and not a resolution of P versus NP.
