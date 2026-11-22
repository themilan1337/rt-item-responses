"""Label sensitivity for RT-J: does the labelled history reach the model at all?

For each table at k = 8, on the same 96 test rows as the leakage check, RT-J is run with every
training and validation label flipped (1 - y). If the model reads the labelled history, its
AUC on the true test labels should fall well below the placeholder run's.

    HF_HUB_OFFLINE=1 PYTHONPATH=src uv run python scripts/label_sensitivity.py
Writes results/label_sensitivity.json. The placeholder runs come from scripts/leakage_check.py.
"""

import json

import pandas as pd

from irw_rt import RT_REVISION, TABLES
from irw_rt.cpu_patch import load
from irw_rt.metrics import auc
from irw_rt.rt_run import ROOT, Cell, run_cell

K, N = 8, 96


def main() -> None:
    model = load(RT_REVISION)
    out = {"k": K, "n_rows": N, "ctx": 2048, "revision": RT_REVISION, "tables": {}}
    cache: dict = {}
    for table in TABLES:
        runs = {
            v: pd.read_csv(run_cell(Cell(table, K, labels=v, n_test=N), model, cache))
            for v in ("placeholder", "flipped")
        }
        m = runs["placeholder"].merge(runs["flipped"], on=["person", "item"], suffixes=("", "_f"))
        assert len(m) == N and (m.resp == m.resp_f).all()
        out["tables"][table] = {
            "share_1": float(m.resp.mean()),
            "auc_placeholder": auc(m.resp, m.prob),
            "auc_flipped": auc(m.resp, m.prob_f),
            "mean_placeholder": float(m.prob.mean()),
            "mean_flipped": float(m.prob_f.mean()),
        }
        print(table, out["tables"][table], flush=True)
    (ROOT / "results" / "label_sensitivity.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
