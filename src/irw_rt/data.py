"""Load an IRW long CSV: keep id, item, resp only; drop NA; map ids to 0..n-1."""

from pathlib import Path

import numpy as np
import pandas as pd

from irw_rt import EXPECTED

# Response-level columns that must never reach any model (they come with the response).
LEAKY = ("resp_raw", "rt", "Flagged", "Tot_time")


def clean(raw: pd.DataFrame) -> pd.DataFrame:
    """Raw IRW rows (string columns) -> person, item, resp (ints); one row per pair."""
    df = raw[["id", "item", "resp"]].astype(str)
    df = df[df.resp != "NA"]
    if not df.resp.isin(["0", "1"]).all():
        raise ValueError("table is not dichotomous after dropping NA")
    persons = np.sort(df.id.unique())
    items = np.sort(df["item"].unique())
    out = pd.DataFrame(
        {
            "person": np.searchsorted(persons, df.id.to_numpy()).astype(np.int64),
            "item": np.searchsorted(items, df["item"].to_numpy()).astype(np.int64),
            "resp": (df.resp == "1").to_numpy().astype(np.int8),
        }
    )
    if out.duplicated(["person", "item"]).any():
        raise ValueError("more than one response for a (person, item) pair")
    return out.sort_values(["person", "item"]).reset_index(drop=True)


def load(table: str, raw_dir: str | Path = "data/raw") -> pd.DataFrame:
    raw = pd.read_csv(
        Path(raw_dir) / f"{table}.csv",
        dtype=str,
        keep_default_na=False,
        usecols=["id", "item", "resp"],
    )
    return clean(raw)


def counts(df: pd.DataFrame) -> tuple[int, int, int]:
    return int(df.person.nunique()), int(df["item"].nunique()), len(df)


def check_counts(table: str, df: pd.DataFrame) -> None:
    got = counts(df)
    if table in EXPECTED and got != EXPECTED[table]:
        raise ValueError(f"{table}: persons, items, responses {got} != expected {EXPECTED[table]}")
