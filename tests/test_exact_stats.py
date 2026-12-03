import random

import pytest

from ados_benchmark.exact_stats import detectable, exact_signflip, min_p, paired_diffs


def test_all_ties_gives_p_one():
    # The published tiers 1-2 result: 12 tasks, every one tied.
    assert exact_signflip([0.0] * 12) == 1.0


def test_one_sided_extreme_matches_min_p():
    for n in range(1, 13):
        assert exact_signflip([1.0] * n) == pytest.approx(min_p(n))


def test_symmetry():
    d = [1.0, -1.0, 1.0, 1.0, 0.0, 1.0]
    assert exact_signflip(d) == exact_signflip([-x for x in d])


def test_paired_diffs_checks_length():
    assert paired_diffs([1, 0, 1], [1, 1, 0]) == [0, -1, 1]
    with pytest.raises(ValueError):
        paired_diffs([1], [1, 0])


def test_detectable_small_design():
    # With 5 tasks, only 5-0 reaches p < 0.05 (p = 2/32 = 0.0625 is not below it).
    assert detectable(5) == []
    # With 6 tasks, 6-0 gives p = 2/64 = 0.03125.
    assert [(w, lo) for w, lo, _ in detectable(6)] == [(6, 0)]


def test_matches_monte_carlo():
    np = pytest.importorskip("numpy")  # noqa: F841
    from ados_benchmark.blinded_analysis import signflip_p

    rng = random.Random(3)
    for _ in range(5):
        d = [rng.choice([-1.0, 0.0, 1.0]) for _ in range(10)]
        if not any(d):
            continue
        assert signflip_p(d) == pytest.approx(exact_signflip(d), abs=0.01)
