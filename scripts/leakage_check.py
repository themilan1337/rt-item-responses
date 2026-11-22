"""Invariance proof for RT-J: the labels written into test.parquet do not matter.

For each table at k = 8, 96 test rows (the first 96 of the 480), RT-J is run three times with
test.parquet holding the placeholder, the true labels, and randomly permuted true labels.
If no test label reaches the model, the three sets of probabilities are equal.

    HF_HUB_OFFLINE=1 PYTHONPATH=src uv run python scripts/leakage_check.py
Writes results/leakage_check.json.
"""

import json

import numpy as np
import pandas as pd

from irw_rt import RT_REVISION, TABLES
from irw_rt.cpu_patch import load
from irw_rt.rt_run import ROOT, Cell, run_cell

K, N = 8, 96


def main() -> None:
    model = load(RT_REVISION)
    out = {"k": K, "n_rows": N, "ctx": 2048, "revision": RT_REVISION, "tables": {}}
    cache: dict = {}
    for table in TABLES:
        probs = {}
        for labels in ("placeholder", "true", "permuted"):
            path = run_cell(Cell(table, K, labels=labels, n_test=N), model, cache)
            probs[labels] = pd.read_csv(path)
        base = probs["placeholder"]
        diffs = {}
        for other in ("true", "permuted"):
            m = base.merge(probs[other], on=["person", "item"], suffixes=("", "_o"))
            assert len(m) == N
            diffs[other] = float(np.max(np.abs(m.prob - m.prob_o)))
        out["tables"][table] = {
            "max_abs_diff_vs_true": diffs["true"],
            "max_abs_diff_vs_permuted": diffs["permuted"],
        }
        print(table, diffs, flush=True)
    out["max_abs_diff"] = max(max(v.values()) for v in out["tables"].values())
    (ROOT / "results" / "leakage_check.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
