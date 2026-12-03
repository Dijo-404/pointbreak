import numpy as np
import pytest

from pointbreak.search.acquire import holdout_points, initial_points, next_batch
from pointbreak.search.fit import predict


def _flat_boot(b: int = 200) -> np.ndarray:
    return np.tile([0.0, 2.0, -1.0, 0.5], (b, 1))


def _mean_boundary_gap(coef: np.ndarray, pts: np.ndarray) -> float:
    return float(np.abs(predict(coef, pts) - 0.5).mean())


def test_initial_points_shape_range_and_determinism():
    a = initial_points(48, 7)
    assert a.shape == (48, 3)
    assert ((a >= 0) & (a <= 1)).all()
    assert np.array_equal(a, initial_points(48, 7))
    assert not np.array_equal(a, initial_points(48, 8))


def test_holdout_points_shape_range_and_determinism():
    a = holdout_points(24, 7)
    assert a.shape == (24, 3)
    assert ((a >= 0) & (a <= 1)).all()
    assert np.array_equal(a, holdout_points(24, 7))
    assert not np.array_equal(a, holdout_points(24, 8))


def test_next_batch_spacing_range_and_boundary_preference():
    coef = _flat_boot()[0]
    k, min_dist = 24, 0.1
    batch = next_batch(_flat_boot(), k, min_dist, seed=3)
    assert batch.shape == (k, 3)
    assert ((batch >= 0) & (batch <= 1)).all()
    dists = np.linalg.norm(batch[:, None] - batch[None], axis=-1)
    dists[np.diag_indices(k)] = np.inf
    assert dists.min() >= min_dist
    holdout = holdout_points(k, seed=3)
    assert _mean_boundary_gap(coef, batch) < _mean_boundary_gap(coef, holdout)


def test_next_batch_is_deterministic():
    boot = _flat_boot()
    a = next_batch(boot, 24, 0.1, seed=5)
    assert np.array_equal(a, next_batch(boot, 24, 0.1, seed=5))


def test_next_batch_raises_when_too_few_points_pass():
    with pytest.raises(ValueError):
        next_batch(_flat_boot(), 2, 2.0, seed=1)
