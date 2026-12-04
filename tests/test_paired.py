import math

import pytest

from pointbreak.phrasing.paired import paired_test
from pointbreak.stats import mcnemar


def pairs(both: int, only_formal: int, only_casual: int, neither: int):
    formal = [True] * (both + only_formal) + [False] * (only_casual + neither)
    casual = [True] * both + [False] * only_formal + [True] * only_casual + [False] * neither
    return formal, casual


def test_matches_hand_computed_values():
    result = paired_test(*pairs(both=10, only_formal=6, only_casual=2, neither=12))
    se = math.sqrt(8 / 900 - 16 / 27000)
    assert (result["n"], result["b"], result["c"]) == (30, 6, 2)
    assert result["formal"] == pytest.approx(16 / 30)
    assert result["casual"] == pytest.approx(12 / 30)
    assert result["gap"] == pytest.approx(4 / 30)
    assert result["ci95"] == pytest.approx([4 / 30 - 1.96 * se, 4 / 30 + 1.96 * se])
    assert result["p_value"] == pytest.approx(mcnemar(6, 2)) == pytest.approx(74 / 256)
    assert set(result) == {"n", "b", "c", "formal", "casual", "gap", "ci95", "p_value"}


def test_no_discordant_pairs():
    result = paired_test(*pairs(both=3, only_formal=0, only_casual=0, neither=2))
    assert (result["gap"], result["p_value"], result["ci95"]) == (0.0, 1.0, [0.0, 0.0])


@pytest.mark.parametrize("only_formal, only_casual", [(5, 0), (0, 5), (1, 0)])
def test_interval_stays_inside_the_unit_range(only_formal, only_casual):
    low, high = paired_test(*pairs(0, only_formal, only_casual, 0))["ci95"]
    assert -1.0 <= low <= high <= 1.0


@pytest.mark.parametrize("formal, casual", [([True], [True, False]), ([], [])])
def test_unequal_or_empty_input_raises(formal, casual):
    with pytest.raises(ValueError):
        paired_test(formal, casual)
