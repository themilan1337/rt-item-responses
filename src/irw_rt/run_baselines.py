"""Fit every baseline at every rung, for split seeds 0 to 4, and score all held-out rows.

    uv run python -m irw_rt.run_baselines

Writes, under results/baselines/:
- <short>_s0_rt480.csv: seed 0 predictions on the 480 rows RT-J scores (person, item, resp,
  k, one column per method), read by summarize.py;
- all_rows.csv: metrics on all 20 x |E| held-out rows per table, seed, rung and method, with a
  person bootstrap interval for seed 0 at the full history;
- prior_sensitivity.csv: 1PL and 2PL on the 480 rows (seed 0) with every prior sd halved and
  doubled.
"""

import time

import numpy as np
import pandas as pd

from irw_rt import TABLES
from irw_rt.baselines import METHODS, all_baselines
from irw_rt.data import check_counts, load
from irw_rt.metrics import METRICS, interval, person_resamples
from irw_rt.rt_run import ROOT, SHORT
from irw_rt.split import make_split

SEEDS = (0, 1, 2, 3, 4)


def predictions_frame(rows: pd.DataFrame, k: int, preds: dict) -> pd.DataFrame:
    """person, item, resp, k and one pred_<method> column per method (the prefix keeps the
    methods "item" and "person" from overwriting the identifier columns)."""
    out = rows[["person", "item", "resp"]].reset_index(drop=True).copy()
    out["k"] = k
    for m, v in preds.items():
        out[f"pred_{m}"] = np.asarray(v)
    return out


def main() -> None:
    out = ROOT / "results" / "baselines"
    out.mkdir(parents=True, exist_ok=True)
    all_rows, sens = [], []
    for table in TABLES:
        df = load(table, ROOT / "data" / "raw")
        check_counts(table, df)
        n_p, n_i = df.person.nunique(), df["item"].nunique()
        for seed in SEEDS:
            split = make_split(df, seed)
            calib = split.rows.loc[split.rows.role == "calib", "person"].unique()
            held = split.held_out()
            rt = split.rt_test()
            on_rt = rt.merge(held.reset_index(), on=["person", "item", "resp"])["index"].to_numpy()
            frames = []
            for k in split.rungs():
                t0 = time.time()
                pr = all_baselines(split.train(k), held, n_p, n_i, calib)
                y = held.resp.to_numpy()
                full = k == split.pool_size
                res = person_resamples(held.person.to_numpy()) if (seed == 0 and full) else None
                for m in METHODS:
                    for metric, f in METRICS.items():
                        row = {
                            "table": table,
                            "seed": seed,
                            "k": k,
                            "method": m,
                            "metric": metric,
                            "n_rows": len(y),
                            "value": f(y, pr[m]),
                        }
                        if res is not None:
                            _, row["lo"], row["hi"] = interval(y, pr[m], metric, res)
                        all_rows.append(row)
                if seed == 0:
                    frames.append(predictions_frame(rt, k, {m: pr[m][on_rt] for m in METHODS}))
                    for scale in (0.5, 2.0):
                        alt = all_baselines(split.train(k), rt, n_p, n_i, calib, prior_scale=scale)
                        for m in ("1pl", "2pl"):
                            for metric, f in METRICS.items():
                                sens.append(
                                    {
                                        "table": table,
                                        "k": k,
                                        "method": m,
                                        "prior_scale": scale,
                                        "metric": metric,
                                        "value": f(rt.resp, alt[m]),
                                        "value_scale_1": f(rt.resp, pr[m][on_rt]),
                                    }
                                )
                print(f"{table} seed {seed} k {k}: {time.time() - t0:.1f} s", flush=True)
            if seed == 0:
                pd.concat(frames).to_csv(
                    out / f"{SHORT[table]}_s0_rt480.csv", index=False, float_format="%.6f"
                )
    pd.DataFrame(all_rows).to_csv(out / "all_rows.csv", index=False, float_format="%.6f")
    pd.DataFrame(sens).to_csv(out / "prior_sensitivity.csv", index=False, float_format="%.6f")
    print("check", np.isfinite(pd.DataFrame(all_rows).value).all())


if __name__ == "__main__":
    main()
