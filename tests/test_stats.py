import pytest

from pointbreak.stats import brier, mcnemar, reliability_bins, wilson


def test_wilson_known_value():
    lo, hi = wilson(5, 10)
    assert lo == pytest.approx(0.2366, abs=1e-3)
    assert hi == pytest.approx(0.7634, abs=1e-3)


def test_wilson_empty_and_extremes():
    assert wilson(0, 0) == (0.0, 1.0)
    assert wilson(10, 10)[1] == 1.0
    assert wilson(0, 10)[0] == 0.0


def test_brier():
    assert brier([1.0, 0.0], [1, 0]) == 0.0
    assert brier([0.5, 0.5], [1, 0]) == 0.25


def test_reliability_bins_cover_all_points():
    p = [0.1, 0.3, 0.6, 0.9, 1.0]
    bins = reliability_bins(p, [0, 0, 1, 1, 1])
    assert sum(b["n"] for b in bins) == len(p)
    assert bins[-1]["acc"] == 1.0
    assert bins[1]["n"] == 1


def test_mcnemar_exact():
    assert mcnemar(0, 0) == 1.0
    assert mcnemar(5, 5) == 1.0
    assert mcnemar(0, 8) == pytest.approx(2 * 0.5**8)
