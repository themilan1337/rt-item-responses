"""Baselines fitted on the training responses of one rung only.

B0 global rate; B1 item mean and B2 person mean with add-one smoothing; B3 item and person
means combined on the logit scale; B4 1PL and B5 2PL by MAP with fixed priors
theta ~ N(0, 1), b ~ N(0, 2^2), log a ~ N(0, 0.5^2) (each sd times `prior_scale`).

Item parameters come from the joint MAP fit. Predictions for evaluation persons are EAP on a
grid: the prior over ability is the empirical distribution of the calibration persons' fitted
abilities (Gaussian-smoothed histogram), the likelihood is the person's training responses, and
P(y = 1) averages the item curve over that posterior. With no responses (k = 0) this is the
item's marginal rate over the calibration population. The N(0, 1) plug-in at theta = 0 was
badly calibrated on the skewed creative-achievement scale, which is why EAP is used.
"""

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit, logit

METHODS = ("global", "item", "person", "item_person", "1pl", "2pl")
LABELS = {
    "rt": "RT-J",
    "2pl": "2PL",
    "1pl": "1PL",
    "item_person": "Item and person means",
    "item": "Item mean",
    "person": "Person mean",
    "global": "Global rate",
}
ORDER = ("rt", "2pl", "1pl", "item_person", "item", "person", "global")
SD_THETA, SD_B, SD_ALPHA = 1.0, 2.0, 0.5
ALPHA_BOUNDS = (-3.0, 3.0)


def _rates(idx, y, n):
    c = np.bincount(idx, weights=y, minlength=n)
    m = np.bincount(idx, minlength=n).astype(float)
    return c, m


def simple(train: pd.DataFrame, test: pd.DataFrame, n_persons: int, n_items: int) -> dict:
    y = train.resp.to_numpy(float)
    g = y.mean()
    ci, ni = _rates(train["item"].to_numpy(), y, n_items)
    cp, npp = _rates(train.person.to_numpy(), y, n_persons)
    item = (ci + 1) / (ni + 2)
    person = np.where(npp > 0, (cp + 1) / (npp + 2), g)
    ti, tp = test["item"].to_numpy(), test.person.to_numpy()
    comb = expit(logit(item[ti]) + logit(person[tp]) - logit(g))
    return {
        "global": np.full(len(test), g),
        "item": item[ti],
        "person": person[tp],
        "item_person": comb,
    }


def fit_irt(train: pd.DataFrame, n_persons: int, n_items: int, two_pl: bool, prior_scale=1.0):
    p = train.person.to_numpy()
    i = train["item"].to_numpy()
    y = train.resp.to_numpy(float)
    st, sb, sa = SD_THETA * prior_scale, SD_B * prior_scale, SD_ALPHA * prior_scale

    def unpack(x):
        th, b = x[:n_persons], x[n_persons : n_persons + n_items]
        al = x[n_persons + n_items :] if two_pl else np.zeros(n_items)
        return th, b, al

    def f(x):
        th, b, al = unpack(x)
        a = np.exp(al)
        d = th[p] - b[i]
        eta = a[i] * d
        r = expit(eta) - y
        nll = np.sum(np.logaddexp(0, eta) - y * eta)
        nll += 0.5 * (th @ th / st**2 + b @ b / sb**2 + (al @ al / sa**2 if two_pl else 0))
        ra = r * a[i]
        g_th = np.bincount(p, weights=ra, minlength=n_persons) + th / st**2
        g_b = -np.bincount(i, weights=ra, minlength=n_items) + b / sb**2
        grads = [g_th, g_b]
        if two_pl:
            grads.append(np.bincount(i, weights=ra * d, minlength=n_items) + al / sa**2)
        return nll, np.concatenate(grads)

    x0 = np.zeros(n_persons + n_items * (2 if two_pl else 1))
    # log a is bounded to [-3, 3] (a in [0.05, 20]): on the creative-achievement table a few
    # rare items nearly separate high scorers and an unbounded slope runs off past 1,000.
    bounds = [(None, None)] * (n_persons + n_items) + [ALPHA_BOUNDS] * (n_items if two_pl else 0)
    res = minimize(
        f, x0, jac=True, method="L-BFGS-B", bounds=bounds, options={"maxiter": 10000, "gtol": 1e-4}
    )
    th, b, al = unpack(res.x)
    a = np.exp(al)
    return {"theta": th, "b": b, "a": a, "converged": bool(res.success)}


def predict_irt(
    fit: dict, train: pd.DataFrame, test: pd.DataFrame, calib: np.ndarray, n_grid: int = 81
) -> np.ndarray:
    """EAP prediction for the test rows' persons with an empirical ability prior."""
    th_c = fit["theta"][calib]
    bw = 1.06 * th_c.std() * len(th_c) ** -0.2
    grid = np.linspace(th_c.min() - 3 * bw, th_c.max() + 3 * bw, n_grid)
    log_prior = np.log(np.exp(-0.5 * ((grid[:, None] - th_c[None]) / bw) ** 2).sum(1) + 1e-300)
    persons, t_idx = np.unique(test.person.to_numpy(), return_inverse=True)
    obs = train[train.person.isin(persons)]
    o_idx = np.searchsorted(persons, obs.person.to_numpy())
    oa, ob = fit["a"][obs["item"].to_numpy()], fit["b"][obs["item"].to_numpy()]
    y = obs.resp.to_numpy(float)
    loglik = np.zeros((len(persons), n_grid))
    for g, th in enumerate(grid):
        eta = oa * (th - ob)
        loglik[:, g] = np.bincount(
            o_idx, weights=y * eta - np.logaddexp(0, eta), minlength=len(persons)
        )
    lp = loglik + log_prior
    post = np.exp(lp - lp.max(1, keepdims=True))
    post /= post.sum(1, keepdims=True)
    ti = test["item"].to_numpy()
    curve = expit(fit["a"][ti, None] * (grid[None, :] - fit["b"][ti, None]))
    return np.sum(post[t_idx] * curve, axis=1)


def all_baselines(train, test, n_persons, n_items, calib, prior_scale=1.0) -> dict:
    """Predictions of every baseline for the test rows; `calib` lists calibration persons."""
    out = simple(train, test, n_persons, n_items)
    for name, two in (("1pl", False), ("2pl", True)):
        fit = fit_irt(train, n_persons, n_items, two, prior_scale)
        out[name] = predict_irt(fit, train, test, np.asarray(calib))
    return out
