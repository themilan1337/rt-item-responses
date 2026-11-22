"""Collect every result into results/summary.json, table.csv and curves.csv.

    PYTHONPATH=src uv run python -m irw_rt.summarize

Every number the page and the write-up show is read from summary.json, and the result
sentences are generated here from the numbers, so "lower" and "higher" follow the data.
Intervals: cluster bootstrap over the 120 evaluation persons of the RT-J subset, 2,000
replicates, the same resampled persons for every method and rung (paired differences).
"""

import json
import re
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from irw_rt import RT_REVISION, TABLES
from irw_rt.baselines import LABELS, ORDER
from irw_rt.data import counts, load
from irw_rt.metrics import HIGHER_IS_BETTER, METRICS, diff_interval, interval, person_resamples
from irw_rt.rt_run import ROOT, SHORT
from irw_rt.split import make_split, rungs

N_BOOT = 2000
LICENCE = {
    "borges_brazil_residency_2024_cbt": "CC0 1.0",
    "credentialform_lnirt": "GPL-3.0",
    "condon_2025_caq": "CC0 1.0",
}
# Cited on the page and in the note by display name and source, not by IRW id (SOURCES.md)
SOURCE = {
    "borges_brazil_residency_2024_cbt": (
        "doi:10.7910/DVN/YJP1ZM",
        "https://doi.org/10.7910/DVN/YJP1ZM",
    ),
    "credentialform_lnirt": (
        "LNIRT on CRAN",
        "https://cran.r-project.org/web/packages/LNIRT/index.html",
    ),
    "condon_2025_caq": ("doi:10.7910/DVN/2IBBMG", "https://doi.org/10.7910/DVN/2IBBMG"),
}
METRIC_NAMES = {"auc": "AUC", "logloss": "Log loss", "accuracy": "Accuracy"}
WORDS = {1: "one", 2: "two", 3: "all three"}


def rt_path(table: str, k: int, suffix: str = "") -> Path:
    return ROOT / "results" / "rt" / f"{SHORT[table]}_k{k}_s0{suffix}.csv"


def cell_frame(table: str, k: int, base: pd.DataFrame) -> pd.DataFrame:
    """Baseline predictions on the 480 rows at rung k, plus RT-J's if that cell ran."""
    b = base[base.k == k].drop(columns="k").reset_index(drop=True)
    p = rt_path(table, k)
    if p.exists():
        rt = pd.read_csv(p)
        if len(rt) != len(b):
            raise ValueError(f"{p.name}: {len(rt)} rows, expected {len(b)}")
        b = b.merge(rt[["person", "item", "prob"]].rename(columns={"prob": "pred_rt"}), how="left")
        if b.pred_rt.isna().any():
            raise ValueError(f"{p.name}: rows do not match the 480 test rows")
    return b


def result_sentence(head: list[dict], names: dict) -> str:
    """Direction and size of RT-J's AUC gap to the 2PL at the full history, across tables."""
    gaps = []
    for t in names:
        r = {h["method"]: h for h in head if h["table"] == t}
        if "rt" in r:
            gaps.append((t, r["rt"]["auc"]["value"] - r["2pl"]["auc"]["value"]))
    if not gaps:
        return "RT-J has not run at the full history yet; only baselines are shown."
    lower = [g for g in gaps if g[1] < 0]
    higher = [g for g in gaps if g[1] > 0]
    n = len(gaps)
    scope = {1: "the one table where it ran", 2: "the two tables where it ran"}.get(
        n, "all three tables"
    )

    def rng(gs):
        a = sorted(abs(g[1]) for g in gs)
        return f"{a[0]:.3f}" if len(a) == 1 else f"{a[0]:.3f} to {a[-1]:.3f}"

    if len(lower) == n:
        return (
            f"With each person's full history, RT-J's AUC is lower than the 2PL model's on "
            f"{scope}, by {rng(lower)}."
        )
    if len(higher) == n:
        return (
            f"With each person's full history, RT-J's AUC is higher than the 2PL model's on "
            f"{scope}, by {rng(higher)}."
        )
    parts = []
    if lower:
        parts.append(
            f"lower on {' and '.join(names[t] for t, _ in lower).lower()} (by {rng(lower)})"
        )
    if higher:
        parts.append(
            f"higher on {' and '.join(names[t] for t, _ in higher).lower()} (by {rng(higher)})"
        )
    return f"With each person's full history, RT-J's AUC is {' and '.join(parts)} than the 2PL model's."


def side(lo: float, hi: float) -> str:
    return "below zero" if hi < 0 else "above zero" if lo > 0 else "across zero"


def trend_sentence(diffs: list[dict], tables: list[dict]) -> str:
    """Per table: where the paired AUC interval of RT-J minus 2PL lies at k = 0 and full history."""
    out, verdicts = [], []
    for t in tables:
        d = {x["k"]: x for x in diffs if x["table"] == t["id"] and x["metric"] == "auc"}
        ends = [(k, side(d[k]["lo"], d[k]["hi"])) for k in (0, t["pool"]) if k in d]
        bits = [f"{v} {'with no history' if k == 0 else 'with the full history'}" for k, v in ends]
        if bits:
            out.append(f"{t['name'].lower()}, {' and '.join(bits)}")
            verdicts.append(tuple(v for _, v in ends) if len(ends) == 2 else None)
    if not out:
        return ""
    if len(out) == len(tables) > 1 and None not in verdicts and len(set(verdicts)) == 1:
        a, b = verdicts[0]
        where = (
            f"{a} both with no history and with the full history"
            if a == b
            else f"{a} with no history and {b} with the full history"
        )
        lead = "On all three tables" if len(tables) == 3 else f"On all {len(tables)} tables"
        return f"{lead} the paired 95% interval of RT-J minus 2PL in AUC lies {where}."
    return "Paired 95% intervals of RT-J minus 2PL in AUC: " + "; ".join(out) + "."


def rt_change_sentence(rows: list[dict], names: dict) -> str:
    """RT-J's own AUC from k = 0 to the full history, with the paired interval of the change."""
    if not rows:
        return ""
    bits = []
    for r in rows:
        word = "rises" if r["lo"] > 0 else "falls" if r["hi"] < 0 else "does not change clearly"
        bits.append(
            f"{names[r['table']].lower()} {r['from']:.3f} to {r['to']:.3f} "
            f"({word}; paired interval of the change [{r['lo']:.3f}, {r['hi']:.3f}])"
        )
    return (
        ("RT-J's own AUC from no history to the full history: " + "; ".join(bits) + ".")
        .replace("-", "\u2212")
        .replace("RT\u2212J", "RT-J")
    )


def rt_change_short(rows: list[dict], names: dict) -> str:
    """Compact form for the note's caption: tables grouped by the direction of RT-J's change."""
    if not rows:
        return ""
    groups: dict[str, list[str]] = {}
    for r in rows:
        word = "rises" if r["lo"] > 0 else "falls" if r["hi"] < 0 else "does not change clearly"
        groups.setdefault(word, []).append(
            f"{names[r['table']].lower()} ({r['from']:.3f} to {r['to']:.3f})"
        )
    parts = [f"{w} on {' and '.join(ts)}" for w, ts in groups.items()]
    return (
        "From no history to the full history, RT-J's own AUC "
        + "; it ".join(parts)
        + " (paired 95% intervals of the change)."
    )


def calibration_sentence(rows: list[dict], names: dict) -> str:
    """Spread of RT-J's probabilities against the 2PL's, and their mean against the share of 1s."""
    if not rows:
        return ""
    lead = (
        "RT-J's predicted probabilities vary far less than the 2PL's"
        if all(r["rt_sd"] < 0.5 * r["twopl_sd"] for r in rows)
        else "Spread of the predicted probabilities"
    )
    sds = "; ".join(
        f"{names[r['table']].lower()} {r['rt_sd']:.3f} against {r['twopl_sd']:.3f}" for r in rows
    )
    means = "; ".join(
        f"{names[r['table']].lower()} {r['rt_mean']:.3f} against {100 * r['share_1']:.1f}%"
        for r in rows
    )
    return (
        f"{lead} (standard deviation at the full history, RT-J against 2PL: {sds}). "
        f"RT-J's mean probability against the share of 1s: {means}."
    )


CTX = (("_ctx1024", "1,024"), ("", "2,048"), ("_ctx4096", "4,096"))


def context_sentence(ablations: list[dict], names: dict) -> str:
    """RT-J's full-history AUC at contexts 1,024, 2,048 and 4,096, per table that ran all three."""
    bits, up = [], 0
    for t, name in names.items():
        auc = {a["suffix"]: a["auc"]["value"] for a in ablations if a["table"] == t}
        if not all(suf in auc for suf, _ in CTX):
            continue
        up += auc["_ctx4096"] > auc[""]
        bits.append(f"{name.lower()} " + ", ".join(f"{auc[suf]:.3f}" for suf, _ in CTX))
    if not bits:
        return ""
    n = len(bits)
    lead = (
        f"A context of 4,096 cells gave a higher AUC than 2,048 on {up} of {n} tables"
        if up
        else f"A context of 4,096 cells did not give a higher AUC than 2,048 on any of {n} tables"
    )
    return (
        f"{lead} (RT-J's AUC at the full history with contexts of 1,024, 2,048 and 4,096 cells: "
        + "; ".join(bits)
        + ")."
    )


def calibration_short(rows: list[dict], names: dict) -> str:
    """Two-line form for the note: the range of spreads, and the table whose mean is furthest off."""
    if not rows:
        return ""
    worst = max(rows, key=lambda r: abs(r["rt_mean"] - r["share_1"]))
    return (
        f"RT-J's probabilities vary little (standard deviation {min(r['rt_sd'] for r in rows):.3f} "
        f"to {max(r['rt_sd'] for r in rows):.3f}, against {min(r['twopl_sd'] for r in rows):.3f} "
        f"to {max(r['twopl_sd'] for r in rows):.3f} for the 2PL); on "
        f"{names[worst['table']].lower()} they average {worst['rt_mean']:.3f} while "
        f"{100 * worst['share_1']:.1f}% of the held-out responses are 1."
    )


def label_sensitivity_sentence(ls: dict | None, names: dict) -> str:
    """RT-J's AUC with every training and validation label flipped, against the placeholder run."""
    if not ls:
        return ""
    rows = ls["tables"]
    bits = "; ".join(
        f"{names[t].lower()} {r['auc_placeholder']:.3f} to {r['auc_flipped']:.3f}"
        for t, r in rows.items()
    )
    falls = all(r["auc_flipped"] < r["auc_placeholder"] for r in rows.values())
    verdict = (
        "so it does read the labelled history"
        if falls
        else "so on some tables the labelled history barely reaches it"
    )
    return (
        f"With every training and validation label flipped ({ls['n_rows']} rows per table, "
        f"k = {ls['k']}), RT-J's AUC {'falls on every table' if falls else 'changes'} ({bits}), "
        f"{verdict}."
    )


def main() -> None:
    res_dir = ROOT / "results"
    tables, headline, curves, diffs, subset = [], [], [], [], []
    rt_change, calibration = [], []
    names = dict(TABLES)
    cells_ran, cells_total, missing, rt_meta = 0, 0, [], {}
    all_rows = pd.read_csv(res_dir / "baselines" / "all_rows.csv")
    for table, name in TABLES.items():
        df = load(table, ROOT / "data" / "raw")
        n_p, n_i, n_r = counts(df)
        split = make_split(df, 0)
        pool = split.pool_size
        test = split.rt_test()
        tables.append(
            {
                "id": table,
                "short": SHORT[table],
                "name": name,
                "persons": n_p,
                "items": n_i,
                "responses": n_r,
                "share_1": round(float(df.resp.mean()), 4),
                "pool": pool,
                "rungs": rungs(pool),
                "licence": LICENCE[table],
                "source_label": SOURCE[table][0],
                "source_url": SOURCE[table][1],
                "calibration_persons": int(
                    (split.rows.drop_duplicates("person").role == "calib").sum()
                ),
                "evaluation_persons": len(split.eval_persons()),
                "held_out_rows": len(split.held_out()),
                "test_share_1": round(float(test.resp.mean()), 4),
            }
        )
        base = pd.read_csv(res_dir / "baselines" / f"{SHORT[table]}_s0_rt480.csv")
        res = person_resamples(test.person.to_numpy(), N_BOOT, seed=0)
        for k in rungs(pool):
            cells_total += 1
            f = cell_frame(table, k, base)
            ran = "pred_rt" in f
            if ran:
                cells_ran += 1
                meta = json.loads(rt_path(table, k).with_suffix(".json").read_text())
                rt_meta[f"{SHORT[table]}_k{k}"] = {
                    "eval_s": meta.get("eval"),
                    "rows": meta["n_rows"],
                    "revision": meta["revision"],
                }
            else:
                missing.append({"table": table, "k": k})
            y = f.resp.to_numpy()
            for m in ORDER:
                if f"pred_{m}" not in f:
                    for metric in METRICS:
                        curves.append(
                            {
                                "table": table,
                                "method": m,
                                "k": k,
                                "metric": metric,
                                "value": None,
                                "lo": None,
                                "hi": None,
                                "n_rows": 0,
                                "ran": False,
                            }
                        )
                    continue
                for metric in METRICS:
                    if m == "global" and metric == "auc":
                        v, lo, hi = 0.5, 0.5, 0.5  # a constant has AUC 0.5 by construction
                    else:
                        v, lo, hi = interval(y, f[f"pred_{m}"].to_numpy(), metric, res)
                    curves.append(
                        {
                            "table": table,
                            "method": m,
                            "k": k,
                            "metric": metric,
                            "value": v,
                            "lo": lo,
                            "hi": hi,
                            "n_rows": len(y),
                            "ran": True,
                        }
                    )
            if ran:
                for metric in METRICS:
                    v, lo, hi = diff_interval(
                        y, f.pred_rt.to_numpy(), f.pred_2pl.to_numpy(), metric, res
                    )
                    diffs.append(
                        {
                            "table": table,
                            "k": k,
                            "metric": metric,
                            "comparator": "2pl",
                            "value": v,
                            "lo": lo,
                            "hi": hi,
                        }
                    )
        for m in ORDER:
            rec = {"table": table, "method": m, "label": LABELS[m]}
            got = [c for c in curves if c["table"] == table and c["method"] == m and c["k"] == pool]
            if not got or not got[0]["ran"]:
                continue
            for c in got:
                rec[c["metric"]] = {"value": c["value"], "lo": c["lo"], "hi": c["hi"]}
            headline.append(rec)
        # RT-J's own change from no history to the full history, paired on the same rows and resamples
        f0, ff = cell_frame(table, 0, base), cell_frame(table, pool, base)
        if "pred_rt" in f0 and "pred_rt" in ff:
            v, lo, hi = diff_interval(
                ff.resp.to_numpy(), ff.pred_rt.to_numpy(), f0.pred_rt.to_numpy(), "auc", res
            )
            rt_change.append(
                {
                    "table": table,
                    "k_from": 0,
                    "k_to": pool,
                    "metric": "auc",
                    "from": interval(y0 := f0.resp.to_numpy(), f0.pred_rt.to_numpy(), "auc", res)[
                        0
                    ],
                    "to": interval(y0, ff.pred_rt.to_numpy(), "auc", res)[0],
                    "change": v,
                    "lo": lo,
                    "hi": hi,
                }
            )
        # calibration at the full history: how far RT-J's probabilities move from 0.5
        if "pred_rt" in ff:
            calibration.append(
                {
                    "table": table,
                    "k": pool,
                    "share_1": float(ff.resp.mean()),
                    "rt_mean": float(ff.pred_rt.mean()),
                    "rt_sd": float(ff.pred_rt.std()),
                    "twopl_mean": float(ff.pred_2pl.mean()),
                    "twopl_sd": float(ff.pred_2pl.std()),
                }
            )
        # is the 480-row subset typical? baselines on all held-out rows and over 5 split seeds
        full = all_rows[(all_rows.table == table) & (all_rows.k == pool)]
        for m in ("2pl", "item"):
            for metric in METRICS:
                s = full[(full.method == m) & (full.metric == metric)]
                s0 = s[s.seed == 0].iloc[0]
                sub = next(
                    c
                    for c in curves
                    if c["table"] == table
                    and c["method"] == m
                    and c["k"] == pool
                    and c["metric"] == metric
                )
                subset.append(
                    {
                        "table": table,
                        "method": m,
                        "metric": metric,
                        "subset_value": sub["value"],
                        "all_value": float(s0.value),
                        "all_lo": float(s0.lo),
                        "all_hi": float(s0.hi),
                        "all_rows": int(s0.n_rows),
                        "seed_min": float(s.value.min()),
                        "seed_max": float(s.value.max()),
                        "seeds": int(s.seed.nunique()),
                    }
                )

    extras = {}
    for fn in ("leakage_check.json", "bf16_check.json", "label_sensitivity.json"):
        p = res_dir / fn
        extras[fn.removesuffix(".json")] = json.loads(p.read_text()) if p.exists() else None
    pt = res_dir / "pytest.txt"
    extras["pytest"] = None
    if pt.exists():
        line = pt.read_text().strip().splitlines()[-1].strip("= ")
        passed = re.search(r"(\d+) passed", line)
        failed = re.search(r"(\d+) failed", line)
        extras["pytest"] = {
            "passed": int(passed.group(1)) if passed else 0,
            "failed": int(failed.group(1)) if failed else 0,
            "line": re.sub(r" in [\d.]+s.*", "", line),
        }
    ablations = []
    for table in TABLES:
        pool = next(t for t in tables if t["id"] == table)["pool"]
        base = pd.read_csv(res_dir / "baselines" / f"{SHORT[table]}_s0_rt480.csv")
        f = base[base.k == pool].reset_index(drop=True)
        test_res = person_resamples(f.person.to_numpy(), N_BOOT, seed=0)
        for suffix, what in (
            ("_ctx1024", "context 1,024"),
            ("", "context 2,048 (main run)"),
            ("_ctx4096", "context 4,096"),
            ("_random", "prefer_latest off"),
        ):
            p = rt_path(table, pool, suffix)
            if not p.exists():
                continue
            r = f.merge(pd.read_csv(p)[["person", "item", "prob"]], how="left")
            if r.prob.isna().any():
                raise ValueError(p.name)
            row = {"table": table, "k": pool, "setting": what, "suffix": suffix}
            for metric in METRICS:
                v, lo, hi = interval(r.resp.to_numpy(), r.prob.to_numpy(), metric, test_res)
                row[metric] = {"value": v, "lo": lo, "hi": hi}
            meta = json.loads(p.with_suffix(".json").read_text())
            row["eval_s"] = meta.get("eval")
            ablations.append(row)
    sens = pd.read_csv(res_dir / "baselines" / "prior_sensitivity.csv")
    sens["abs_change"] = (sens.value - sens.value_scale_1).abs()
    prior = {
        m: float(sens[(sens.metric == "auc") & (sens.method == m)].abs_change.max())
        for m in ("1pl", "2pl")
    }

    eval_s = [v["eval_s"] for v in rt_meta.values() if v["eval_s"]]
    rows_done = sum(v["rows"] for v in rt_meta.values())
    summary = {
        "meta": {
            "date": date.today().isoformat(),
            "rt_revision": RT_REVISION,
            "context": 2048,
            "n_boot": N_BOOT,
            "rows_per_table": 480,
            "persons_in_subset": 120,
            "cells_ran": cells_ran,
            "cells_total": cells_total,
            "missing": missing,
            "rt_rows_scored": rows_done,
            "rt_seconds_per_row": round(sum(eval_s) / rows_done, 2) if rows_done else None,
            "rt_eval_hours": round(sum(eval_s) / 3600, 2) if eval_s else None,
            "pseudo_time": "synthetic: random order inside 1 to 9 Jan 2000",
        },
        "split": {
            "calibration_share": 0.7,
            "held_out_per_person": 20,
            "rt_persons": 120,
            "rt_rows_per_person": 4,
            "seed": 0,
            "baseline_seeds": 5,
        },
        "tables": tables,
        "methods": [{"id": m, "label": LABELS[m]} for m in ORDER],
        "metrics": [
            {"id": m, "label": METRIC_NAMES[m], "higher_is_better": HIGHER_IS_BETTER[m]}
            for m in METRICS
        ],
        "headline": headline,
        "curves": curves,
        "diffs": diffs,
        "subset_check": subset,
        "ablations": ablations,
        "rt_change": rt_change,
        "calibration": calibration,
        "prior_sensitivity_max_auc_change": prior,
        "checks": extras,
        "rt_cells": rt_meta,
    }
    summary["sentences"] = {
        "result": result_sentence(headline, names),
        "context": (
            "RT-J ran zero-shot with a context of 2,048 cells on a CPU, a quarter of the "
            "paper's default context of 8,192 cells; held-out responses were never in its input."
        ),
        "trend": trend_sentence(diffs, tables),
        "rt_change": rt_change_sentence(rt_change, names),
        "rt_change_short": rt_change_short(rt_change, names),
        "calibration": calibration_sentence(calibration, names),
        "calibration_short": calibration_short(calibration, names),
        "context_ablation": context_sentence(ablations, names),
        "label_sensitivity": label_sensitivity_sentence(extras["label_sensitivity"], names),
        "status": (
            "All 27 cells ran"
            if cells_ran == cells_total
            else f"{cells_ran} of {cells_total} cells ran; the missing ones are named in Table 1"
        ),
    }
    (res_dir / "summary.json").write_text(json.dumps(summary, indent=1, allow_nan=False))
    pd.DataFrame(
        [
            {
                "table": h["table"],
                "method": h["label"],
                **{f"{m}_{q}": h[m][q] for m in METRICS for q in ("value", "lo", "hi")},
            }
            for h in headline
        ]
    ).to_csv(res_dir / "table.csv", index=False, float_format="%.6f")
    pd.DataFrame(curves).to_csv(res_dir / "curves.csv", index=False, float_format="%.6f")
    print(json.dumps(summary["sentences"], indent=1))
    print(f"cells {cells_ran}/{cells_total}", np.round(prior["2pl"], 4))


if __name__ == "__main__":
    main()
