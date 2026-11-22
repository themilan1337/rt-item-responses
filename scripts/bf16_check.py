"""What does running RT-J in fp32 change? (The bf16 checkpoint is loaded into fp32 parameters.)

Scores the same 32 held-out rows (condon, k = 8, context 1,024 to bound the bf16 run time) with
the weights in fp32 and cast to bf16, both through the plain-attention patch, and writes
the maximum and mean absolute difference in probability to results/bf16_check.json. The original
GPU path (compiled flex_attention) cannot run on this CPU and is not compared.

    HF_HUB_OFFLINE=1 PYTHONPATH=src uv run python scripts/bf16_check.py
"""

import json
import time

import numpy as np

from irw_rt import RT_REVISION
from irw_rt.cpu_patch import load
from irw_rt.data import load as load_table
from irw_rt.rt_run import ROOT, Cell, build, score
from irw_rt.split import make_split


def main() -> None:
    cell = Cell("condon_2025_caq", 8, ctx=1024, n_test=32, tag="_bf16check")
    df = load_table(cell.table, ROOT / "data" / "raw")
    folder = build(cell, make_split(df, 0), df.person.nunique(), df["item"].nunique())
    res, secs = {}, {}
    for name, fp32 in (("fp32", True), ("bf16", False)):
        t0 = time.time()
        res[name] = score(cell, folder, load(RT_REVISION, fp32=fp32)).prob.to_numpy()
        secs[name] = round(time.time() - t0, 1)
        print(name, secs[name], flush=True)
    d = np.abs(res["fp32"] - res["bf16"])
    out = {
        "rows": 32,
        "ctx": 1024,
        "table": cell.table,
        "k": 8,
        "seconds": secs,
        "max_abs_diff": float(d.max()),
        "mean_abs_diff": float(d.mean()),
        "note": "both runs use the plain-attention patch; the GPU flex_attention path was not run",
    }
    (ROOT / "results" / "bf16_check.json").write_text(json.dumps(out, indent=1))
    print(out)


if __name__ == "__main__":
    main()
