#!/usr/bin/env python3
"""Finite enumeration audit of the region-count inequality in TR26-313, Lemma 8.5.

This is a bounded computational check, not a substitute for the combinatorial proof.
"""
from __future__ import annotations

import argparse
import json
from math import ceil
from pathlib import Path


def inspect_regions(d: int) -> dict:
    if d < 2:
        raise ValueError("Lemma 8.5 assumes d >= 2")

    valid = 0
    violations: list[dict] = []
    tight_witnesses: list[dict] = []
    stronger_bound_counterexamples: list[dict] = []
    minimum_mu: int | None = None

    # a = |S intersection S'|, b = |S minus S'|, c = |S' minus S|,
    # e = |[d] minus (S union S')|. Every nonnegative quadruple summing to d
    # is realizable by a partition of [d] into these four regions.
    for a in range(d + 1):
        for b in range(d - a + 1):
            for c in range(d - a - b + 1):
                e = d - a - b - c
                size_s = a + b
                size_sp = a + c
                if not (3 * size_s > d and 3 * size_s <= 2 * d):
                    continue
                if not (3 * size_sp > d and 3 * size_sp <= 2 * d):
                    continue

                valid += 1
                mu = max(min(b, c), min(a, e))
                if minimum_mu is None or mu < minimum_mu:
                    minimum_mu = mu
                    tight_witnesses = []
                if mu == minimum_mu:
                    tight_witnesses.append({
                        "a_intersection": a,
                        "b_s_minus_sp": b,
                        "c_sp_minus_s": c,
                        "e_outside_union": e,
                        "size_s": size_s,
                        "size_sp": size_sp,
                        "mu": mu,
                    })
                if mu < ceil(d / 6):
                    violations.append({"a": a, "b": b, "c": c, "e": e, "mu": mu})
                if mu < d // 6 + 1 and not stronger_bound_counterexamples:
                    stronger_bound_counterexamples.append({
                        "a_intersection": a,
                        "b_s_minus_sp": b,
                        "c_sp_minus_s": c,
                        "e_outside_union": e,
                        "size_s": size_s,
                        "size_sp": size_sp,
                        "mu": mu,
                        "claimed_floor_plus_one": d // 6 + 1,
                    })

    return {
        "d": d,
        "valid_region_partitions": valid,
        "minimum_mu": minimum_mu,
        "required_ceil_d_over_6": ceil(d / 6),
        "bound_violations": violations,
        "tight_witnesses": tight_witnesses[:5],
        "counterexample_to_floor_d_over_6_plus_one": stronger_bound_counterexamples,
    }


def run_audit(max_d: int = 100) -> dict:
    if max_d < 2:
        raise ValueError("max_d must be at least 2")
    dimensions = [inspect_regions(d) for d in range(2, max_d + 1)]
    return {
        "schema": "pvnp-lemma-8-5-region-rounding-audit-v1",
        "source": "ECCC TR26-313, Lemma 8.5, pp. 43-44",
        "max_dimension": max_d,
        "dimensions_checked": len(dimensions),
        "valid_region_partitions_checked": sum(x["valid_region_partitions"] for x in dimensions),
        "bound_violations": sum(len(x["bound_violations"]) for x in dimensions),
        "all_dimensions_satisfy_mu_ge_ceil_d_over_6": all(
            not x["bound_violations"] for x in dimensions
        ),
        "tight_dimensions": [
            {"d": x["d"], "minimum_mu": x["minimum_mu"], "ceil_d_over_6": x["required_ceil_d_over_6"]}
            for x in dimensions if x["minimum_mu"] == x["required_ceil_d_over_6"]
        ],
        "counterexamples_to_floor_plus_one": [
            {"d": x["d"], **x["counterexample_to_floor_d_over_6_plus_one"][0]}
            for x in dimensions if x["counterexample_to_floor_d_over_6_plus_one"]
        ],
        "per_dimension": dimensions,
        "interpretation": (
            "The finite enumeration found no violation of mu >= ceil(d/6) for the tested dimensions. "
            "It found equality witnesses and counterexamples to floor(d/6)+1. "
            "The general inequality is established by the separate combinatorial argument in the audit note, not by finite enumeration."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-d", type=int, default=100)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run_audit(args.max_d)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(json.dumps({
        "max_dimension": result["max_dimension"],
        "dimensions_checked": result["dimensions_checked"],
        "valid_region_partitions_checked": result["valid_region_partitions_checked"],
        "bound_violations": result["bound_violations"],
        "all_dimensions_satisfy_mu_ge_ceil_d_over_6": result["all_dimensions_satisfy_mu_ge_ceil_d_over_6"],
        "first_counterexample_to_floor_plus_one": result["counterexamples_to_floor_plus_one"][0],
    }, indent=2))
    return 0 if result["all_dimensions_satisfy_mu_ge_ceil_d_over_6"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
