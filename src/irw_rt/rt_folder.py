"""Write one RelBench-format folder (persons, items, responses + an external task) per rung.

The database holds no response value: `db/responses.parquet` is resp_id, person_id, item_id,
time. Labels live only in `tasks/resp/{train,val}.parquet`. The test labels written into the
folder are a fixed placeholder (0, 1, 0, 1, ...) that does not depend on the truth (the
library's own scorer needs both classes present); the truth goes to `<folder>.truth.parquet`,
outside the folder, read only by our scorer.

Time is synthetic: IRW tables have no clock, but RelBench splits by time. Training responses
get pseudo-timestamps in a random order inside 1 to 9 Jan 2000; validation rows sit at
10 Jan 12:00, test rows at 11 Jan 12:00. The order carries no information.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from irw_rt.split import Split

VAL_TS, TEST_TS = "2000-01-10", "2000-01-11"
VAL_SHARE = 0.02
DB_COLUMNS = {
    "persons": ["person_id"],
    "items": ["item_id"],
    "responses": ["resp_id", "person_id", "item_id", "time"],
}


def placeholder(n: int) -> np.ndarray:
    return (np.arange(n) % 2).astype(np.int64)


def build_frames(split: Split, k: int, n_persons: int, n_items: int, labels: str = "placeholder"):
    """Return (db tables, task tables, truth) for rung k. `labels` picks what test.parquet holds:
    'placeholder' (main run), 'true' or 'permuted' (leakage check only). 'flipped' keeps the
    placeholder in test.parquet and writes 1 - y for every training and validation label
    (label-sensitivity check only)."""
    rng = np.random.default_rng([split.seed, k, 2000])
    train = split.train(k)
    calib = set(split.rows.loc[split.rows.role == "calib", "person"].unique().tolist())
    is_cal = train.person.isin(calib).to_numpy()
    cal_idx = np.flatnonzero(is_cal)
    val_idx = rng.choice(cal_idx, size=round(VAL_SHARE * len(cal_idx)), replace=False)
    is_val = np.zeros(len(train), bool)
    is_val[val_idx] = True

    hist = train[~is_val].iloc[rng.permutation(int((~is_val).sum()))].reset_index(drop=True)
    start = pd.Timestamp("2000-01-01").value
    span = pd.Timestamp("2000-01-09").value - start
    hist["time"] = pd.to_datetime(start + (np.arange(len(hist)) * (span // max(len(hist), 1))))
    hist["part"] = "train"
    val = train[is_val].reset_index(drop=True)
    val["time"] = pd.Timestamp(VAL_TS) + pd.Timedelta(hours=12)
    val["part"] = "val"
    test = split.rt_test().copy()
    test["time"] = pd.Timestamp(TEST_TS) + pd.Timedelta(hours=12)
    test["part"] = "test"

    resp = pd.concat([hist, val, test], ignore_index=True)
    resp = resp.sort_values("time", kind="stable").reset_index(drop=True)
    resp["resp_id"] = np.arange(len(resp), dtype=np.int64)
    resp = resp.rename(columns={"person": "person_id", "item": "item_id"})

    db = {
        "persons": pd.DataFrame({"person_id": np.arange(n_persons, dtype=np.int64)}),
        "items": pd.DataFrame({"item_id": np.arange(n_items, dtype=np.int64)}),
        "responses": resp[DB_COLUMNS["responses"]].copy(),
    }
    tasks = {}
    for part in ("train", "val", "test"):
        t = resp.loc[resp.part == part, ["time", "resp_id", "resp"]].copy()
        t["resp"] = t.resp.astype(np.int64)
        tasks[part] = t.reset_index(drop=True)
    truth = resp.loc[resp.part == "test", ["resp_id", "person_id", "item_id", "resp"]]
    truth = truth.reset_index(drop=True)
    n = len(tasks["test"])
    if labels == "flipped":  # label-sensitivity check: every training and validation label is 1 - y
        for part in ("train", "val"):
            tasks[part]["resp"] = 1 - tasks[part].resp
        tasks["test"]["resp"] = placeholder(n)
    elif labels == "placeholder":
        tasks["test"]["resp"] = placeholder(n)
    elif labels == "permuted":
        tasks["test"]["resp"] = np.random.default_rng(12345).permutation(truth.resp.to_numpy())
    elif labels != "true":
        raise ValueError(labels)
    return db, tasks, truth


def write_folder(out: Path, name: str, db, tasks, truth) -> Path:
    from relbench.manifest import DatasetManifest, TableSpec, TaskManifest

    out = Path(out)
    (out / "db").mkdir(parents=True, exist_ok=True)
    for t, frame in db.items():
        frame.to_parquet(out / "db" / f"{t}.parquet", index=False)
    DatasetManifest(
        name=name,
        val_timestamp=VAL_TS,
        test_timestamp=TEST_TS,
        tables={
            "persons": TableSpec(pkey="person_id"),
            "items": TableSpec(pkey="item_id"),
            "responses": TableSpec(
                pkey="resp_id", time_col="time", fkeys={"person_id": "persons", "item_id": "items"}
            ),
        },
    ).save(out / "manifest.yaml")
    d = out / "tasks" / "resp"
    d.mkdir(parents=True, exist_ok=True)
    TaskManifest(
        name="resp",
        kind="external",
        task_type="binary_classification",
        entity_table="responses",
        entity_col="resp_id",
        target_col="resp",
        time_col="time",
    ).save(d / "manifest.yaml")
    for part, frame in tasks.items():
        frame.to_parquet(d / f"{part}.parquet", index=False)
    truth.to_parquet(truth_path(out), index=False)
    return out


def truth_path(folder: Path) -> Path:
    folder = Path(folder)
    return folder.parent / f"{folder.name}.truth.parquet"
