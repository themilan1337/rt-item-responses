"""The one place where responses are held out. Pure and seeded.

Persons are split into calibration (70%) and evaluation (30%). Each evaluation person's
responses are put in a random order seeded by (seed, person); the last `n_held` are held out,
the rest form the pool, and rung k shows the first k of the pool. Held-out rows are never in
any training set, at any k.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd

RUNG_GRID = (0, 1, 2, 4, 8, 16, 32, 64, 128)


@dataclass(frozen=True)
class Split:
    rows: pd.DataFrame  # person, item, resp, role, rank, held, rt_test, eval_pos
    pool_size: int
    seed: int

    def train(self, k: int) -> pd.DataFrame:
        """All calibration responses plus the first k pool responses of each evaluation person."""
        if not 0 <= k <= self.pool_size:
            raise ValueError(f"k={k} outside 0..{self.pool_size}")
        r = self.rows
        keep = (r.role == "calib") | ((r.role == "eval") & ~r.held & (r["rank"] < k))
        return r.loc[keep, ["person", "item", "resp"]].reset_index(drop=True)

    def held_out(self) -> pd.DataFrame:
        r = self.rows[self.rows.held]
        return r.sort_values(["eval_pos", "rank"])[["person", "item", "resp"]].reset_index(
            drop=True
        )

    def rt_test(self) -> pd.DataFrame:
        """The 480 rows scored by every method: first 120 evaluation persons, 4 held-out each."""
        r = self.rows[self.rows.rt_test]
        return r.sort_values(["eval_pos", "rank"])[["person", "item", "resp"]].reset_index(
            drop=True
        )

    def eval_persons(self) -> np.ndarray:
        r = self.rows[self.rows.role == "eval"]
        return r.drop_duplicates("person").sort_values("eval_pos").person.to_numpy()

    def rungs(self) -> list[int]:
        return rungs(self.pool_size)


def leaked_pairs(train: pd.DataFrame, held: pd.DataFrame) -> set[tuple[int, int]]:
    """(person, item) pairs that are held out and yet present in a training set."""
    a = set(zip(train.person.tolist(), train["item"].tolist(), strict=True))
    return a & set(zip(held.person.tolist(), held["item"].tolist(), strict=True))


def rungs(pool_size: int) -> list[int]:
    return sorted({k for k in RUNG_GRID if k <= pool_size} | {pool_size})


def make_split(
    df: pd.DataFrame,
    seed: int,
    calib_share: float = 0.7,
    n_held: int = 20,
    n_rt_persons: int = 120,
    rt_per_person: int = 4,
) -> Split:
    persons = np.sort(df.person.unique())
    order = np.random.default_rng(seed).permutation(persons)
    n_calib = round(calib_share * len(persons))
    calib, evals = order[:n_calib], order[n_calib:]
    if len(evals) < n_rt_persons:
        raise ValueError("fewer evaluation persons than the RT subset needs")

    rows = df.sort_values(["person", "item"]).reset_index(drop=True).copy()
    rows["role"] = np.where(rows.person.isin(calib), "calib", "eval")
    rows["rank"] = -1
    rows["eval_pos"] = -1
    pos = {int(p): i for i, p in enumerate(evals)}
    starts = np.flatnonzero(np.r_[True, rows.person.to_numpy()[1:] != rows.person.to_numpy()[:-1]])
    ends = np.r_[starts[1:], len(rows)]
    rank = rows["rank"].to_numpy().copy()
    epos = rows["eval_pos"].to_numpy().copy()
    for s, e in zip(starts, ends, strict=True):
        p = int(rows.person.iat[s])
        if p in pos:
            rank[s:e] = np.random.default_rng([seed, p]).permutation(e - s)
            epos[s:e] = pos[p]
    rows["rank"], rows["eval_pos"] = rank, epos
    n_p = rows.groupby("person").person.transform("size").to_numpy()
    is_eval = rows.role.to_numpy() == "eval"
    rows["held"] = is_eval & (rows["rank"].to_numpy() >= n_p - n_held)
    rows["rt_test"] = (
        rows.held.to_numpy()
        & (epos < n_rt_persons)
        & (rows["rank"].to_numpy() < n_p - n_held + rt_per_person)
    )
    pools = n_p[is_eval] - n_held
    if pools.min() != pools.max():
        raise ValueError("evaluation persons have different pool sizes; rungs need a common pool")
    return Split(rows=rows, pool_size=int(pools.min()), seed=seed)
