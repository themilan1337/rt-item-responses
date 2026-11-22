"""Positive control: a method handed the held-out labels must look perfect through our metrics."""

import numpy as np

from irw_rt.metrics import auc, interval, log_loss, person_resamples
from irw_rt.split import make_split


def test_leaky_method_scores_near_perfect(synthetic_small):
    split = make_split(synthetic_small, seed=0)
    test = split.rt_test()
    y = test.resp.to_numpy()
    leaky = np.where(y == 1, 0.9, 0.1) + np.random.default_rng(0).normal(0, 0.01, len(y))
    assert auc(y, leaky) > 0.99
    assert log_loss(y, leaky) < 0.2
    _, lo, _ = interval(y, leaky, "auc", person_resamples(test.person.to_numpy(), 200))
    assert lo > 0.99
