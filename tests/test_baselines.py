import numpy as np
import pandas as pd
import pytest
from conftest import synthetic_2pl
from scipy.stats import spearmanr

from irw_rt.baselines import all_baselines, fit_irt
from irw_rt.split import make_split


def _calib(split):
    return split.rows.loc[split.rows.role == "calib", "person"].unique()


def test_synthetic_parameter_recovery_2pl():
    """Synthetic data (2,000 persons by 40 items drawn from a 2PL): estimates track the truth."""
    df, theta, b, a = synthetic_2pl(2000, 40, seed=7)
    fit = fit_irt(df, 2000, 40, two_pl=True)
    assert np.corrcoef(fit["theta"], theta)[0, 1] > 0.9
    assert np.corrcoef(fit["b"], b)[0, 1] > 0.95
    assert np.corrcoef(fit["a"], a)[0, 1] > 0.5


def test_synthetic_parameter_recovery_1pl():
    df, theta, b, _ = synthetic_2pl(2000, 40, seed=8)
    fit = fit_irt(df, 2000, 40, two_pl=False)
    assert np.corrcoef(fit["theta"], theta)[0, 1] > 0.9
    assert np.corrcoef(fit["b"], b)[0, 1] > 0.95


def test_baselines_never_see_held_out_labels(synthetic_small):
    split = make_split(synthetic_small, seed=0)
    flipped_rows = split.rows.copy()
    rng = np.random.default_rng(0)
    h = flipped_rows.held.to_numpy()
    flipped_rows.loc[h, "resp"] = rng.permutation(flipped_rows.loc[h, "resp"].to_numpy())
    flipped_rows.loc[h, "resp"] = 1 - flipped_rows.loc[h, "resp"]
    flipped = type(split)(rows=flipped_rows, pool_size=split.pool_size, seed=split.seed)
    test = split.rt_test()
    for k in (0, 8):
        a = all_baselines(split.train(k), test, 500, 40, _calib(split))
        b = all_baselines(flipped.train(k), test, 500, 40, _calib(split))
        for m in a:
            assert np.array_equal(a[m], b[m]), m


def test_k0_irt_ranks_items_like_item_mean(synthetic_small):
    split = make_split(synthetic_small, seed=0)
    test = split.rt_test()
    pr = all_baselines(split.train(0), test, 500, 40, _calib(split))
    per_item = pd.DataFrame({"item_id": test["item"], **pr}).groupby("item_id").mean()
    assert spearmanr(per_item["item"], per_item["1pl"]).statistic > 0.99
    assert spearmanr(per_item["item"], per_item["2pl"]).statistic > 0.95
    # no person information at k = 0: person mean and global rate are constant
    assert np.ptp(pr["person"]) == 0 and np.ptp(pr["global"]) == 0
    assert np.allclose(pr["item_person"], pr["item"])
    # the EAP prediction at k = 0 is close to the item's calibration rate
    assert np.abs(per_item["2pl"] - per_item["item"]).max() < 0.05


@pytest.mark.parametrize("scale", [0.5, 2.0])
def test_prior_scale_changes_little(synthetic_small, scale):
    split = make_split(synthetic_small, seed=0)
    test = split.rt_test()
    base = all_baselines(split.train(20), test, 500, 40, _calib(split))
    alt = all_baselines(split.train(20), test, 500, 40, _calib(split), prior_scale=scale)
    assert np.abs(base["2pl"] - alt["2pl"]).max() < 0.1
