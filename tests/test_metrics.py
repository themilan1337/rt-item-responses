import numpy as np
import pytest
from sklearn import metrics as skm

from irw_rt.metrics import accuracy, auc, diff_interval, interval, log_loss, person_resamples


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_metrics_equal_sklearn(seed):
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 2, 300)
    p = np.round(rng.random(300), 2)  # rounding makes ties
    assert auc(y, p) == pytest.approx(skm.roc_auc_score(y, p), abs=1e-12)
    assert log_loss(y, p) == pytest.approx(skm.log_loss(y, np.clip(p, 1e-6, 1 - 1e-6)), abs=1e-9)
    assert accuracy(y, p) == pytest.approx(skm.accuracy_score(y, p >= 0.5))


def test_hand_cases():
    assert auc([0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8]) == 0.75
    assert auc([0, 1], [0.5, 0.5]) == 0.5
    assert accuracy([1, 0, 1], [0.5, 0.49, 0.2]) == pytest.approx(2 / 3)
    assert log_loss([1], [0.0]) == pytest.approx(-np.log(1e-6))


def test_resamples_are_by_person_and_reproducible():
    persons = np.repeat(np.arange(10), 4)
    r1, r2 = person_resamples(persons, 50, seed=0), person_resamples(persons, 50, seed=0)
    assert all((a == b).all() for a, b in zip(r1, r2, strict=True))
    for ix in r1:
        assert len(ix) == 40
        counts = np.bincount(persons[ix], minlength=10)
        assert set(counts.tolist()) <= {0, 4, 8, 12, 16, 20, 24, 28, 32, 36, 40}


def test_interval_and_paired_difference():
    rng = np.random.default_rng(0)
    persons = np.repeat(np.arange(100), 4)
    y = rng.integers(0, 2, 400)
    good = np.clip(y * 0.6 + rng.random(400) * 0.4, 0, 1)
    bad = rng.random(400)
    res = person_resamples(persons, 300)
    v, lo, hi = interval(y, good, "auc", res)
    assert lo <= v <= hi
    d, dlo, _dhi = diff_interval(y, good, bad, "auc", res)
    assert dlo > 0 and d > 0
    # log loss: positive means the first method is better (lower loss)
    d2, lo2, _ = diff_interval(y, good, bad, "logloss", res)
    assert d2 > 0 and lo2 > 0
    assert diff_interval(y, good, good, "auc", res) == (0.0, 0.0, 0.0)
