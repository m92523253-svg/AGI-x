from math import ceil

from verify_lemma_8_5_rounding import inspect_regions, run_audit


def test_all_region_partitions_satisfy_paper_rounding_bound_through_100():
    report = run_audit(100)
    assert report["all_dimensions_satisfy_mu_ge_ceil_d_over_6"] is True
    assert report["bound_violations"] == 0
    assert report["dimensions_checked"] == 99


def test_d_equals_six_disproves_floor_plus_one_strengthening():
    report = inspect_regions(6)
    witness = report["counterexample_to_floor_d_over_6_plus_one"][0]
    assert witness["mu"] == 1
    assert witness["claimed_floor_plus_one"] == 2
    assert witness["size_s"] == 3
    assert witness["size_sp"] == 4


def test_exact_integer_consequence_is_ceiling_not_floor_plus_one():
    for d in range(2, 101):
        report = inspect_regions(d)
        assert report["minimum_mu"] >= ceil(d / 6)
