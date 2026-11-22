"""The metrics every method is scored with, and the paired cluster bootstrap over persons."""

import numpy as np

EPS = 1e-6


def accuracy(y, p) -> float:
    y, p = np.asarray(y), np.asarray(p, float)
    return float(np.mean((p >= 0.5) == (y == 1)))


def auc(y, p) -> float:
    """ROC AUC as the Mann-Whitney statistic, ties counted one half."""
    y, p = np.asarray(y), np.asarray(p, float)
    pos, neg = p[y == 1], p[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    order = np.argsort(np.r_[pos, neg], kind="mergesort")
    allp = np.r_[pos, neg][order]
    ranks = np.empty(len(allp))
    # average ranks over ties
    _, start, counts = np.unique(allp, return_index=True, return_counts=True)
    avg = start + (counts + 1) / 2.0
    ranks[order] = np.repeat(avg, counts)
    r_pos = ranks[: len(pos)]
    return float((r_pos.sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def log_loss(y, p) -> float:
    y, p = np.asarray(y, float), np.clip(np.asarray(p, float), EPS, 1 - EPS)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


METRICS = {"auc": auc, "logloss": log_loss, "accuracy": accuracy}
HIGHER_IS_BETTER = {"auc": True, "logloss": False, "accuracy": True}


def person_resamples(persons, n_boot: int = 2000, seed: int = 0) -> list[np.ndarray]:
    """Row-index arrays, one per replicate: persons drawn with replacement, all their rows kept.
    The same replicates are reused for every method and rung, so differences are paired."""
    persons = np.asarray(persons)
    uniq, inv = np.unique(persons, return_inverse=True)
    rows_of = [np.flatnonzero(inv == j) for j in range(len(uniq))]
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n_boot):
        pick = rng.integers(0, len(uniq), len(uniq))
        out.append(np.concatenate([rows_of[j] for j in pick]))
    return out


def interval(y, p, metric: str, resamples) -> tuple[float, float, float]:
    f = METRICS[metric]
    y, p = np.asarray(y), np.asarray(p, float)
    vals = np.array([f(y[ix], p[ix]) for ix in resamples])
    lo, hi = np.nanpercentile(vals, [2.5, 97.5])
    return f(y, p), float(lo), float(hi)


def diff_interval(y, p_a, p_b, metric: str, resamples) -> tuple[float, float, float]:
    """Advantage of a over b (positive = a better), with its paired percentile interval."""
    f, sign = METRICS[metric], (1 if HIGHER_IS_BETTER[metric] else -1)
    y, p_a, p_b = np.asarray(y), np.asarray(p_a, float), np.asarray(p_b, float)
    vals = np.array([sign * (f(y[ix], p_a[ix]) - f(y[ix], p_b[ix])) for ix in resamples])
    lo, hi = np.nanpercentile(vals, [2.5, 97.5])
    return sign * (f(y, p_a) - f(y, p_b)), float(lo), float(hi)
