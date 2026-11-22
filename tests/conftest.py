"""Synthetic fixtures (labelled synthetic: drawn from a 2PL model, not IRW data)."""

import numpy as np
import pandas as pd
import pytest
from scipy.special import expit


def synthetic_2pl(n_persons: int, n_items: int, seed: int = 0):
    rng = np.random.default_rng(seed)
    theta = rng.normal(0, 1, n_persons)
    b = rng.normal(0, 1, n_items)
    a = np.exp(rng.normal(0, 0.3, n_items))
    p = expit(a[None, :] * (theta[:, None] - b[None, :]))
    y = (rng.random(p.shape) < p).astype(np.int8)
    df = pd.DataFrame(
        {
            "person": np.repeat(np.arange(n_persons), n_items),
            "item": np.tile(np.arange(n_items), n_persons),
            "resp": y.ravel(),
        }
    )
    return df, theta, b, a


@pytest.fixture(scope="session")
def synthetic_small():
    """Synthetic: 500 persons by 40 items (pool 20 after 20 held out)."""
    return synthetic_2pl(500, 40, seed=1)[0]
