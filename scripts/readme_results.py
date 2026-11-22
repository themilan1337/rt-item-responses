"""Write the README's Results section from results/summary.json (between the RESULTS markers).

uv run python scripts/readme_results.py
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START, END = "<!-- RESULTS:START -->", "<!-- RESULTS:END -->"


def f(iv: dict | None, metric: str) -> str:
    if not iv:
        return "not run"
    if metric == "accuracy":
        return f"{100 * iv['value']:.1f}% [{100 * iv['lo']:.1f}, {100 * iv['hi']:.1f}]"
    return f"{iv['value']:.3f} [{iv['lo']:.3f}, {iv['hi']:.3f}]"


def section(s: dict) -> str:
    m = s["meta"]
    out = [
        (
            f"All numbers below are read from `results/summary.json`; "
            f"{m['cells_ran']} of {m['cells_total']} RT-J cells ran. Each table: the same "
            f"{m['rows_per_table']} held-out responses for every method ({m['persons_in_subset']} "
            f"evaluation persons, 4 each), 95% percentile bootstrap intervals over persons "
            f"({m['n_boot']:,} resamples), split seed 0."
        ),
        "",
        f"**{s['sentences']['result']}** {s['sentences']['context']}",
        "",
        "| Table | Method | AUC | Log loss | Accuracy |",
        "|---|---|---|---|---|",
    ]
    for t in s["tables"]:
        for i, meth in enumerate(("rt", "2pl", "1pl", "item_person", "item", "person", "global")):
            h = next(
                (x for x in s["headline"] if x["table"] == t["id"] and x["method"] == meth), None
            )
            label = next(x["label"] for x in s["methods"] if x["id"] == meth)
            name = f"{t['name']} (full history, k = {t['pool']})" if i == 0 else ""
            auc = "0.500 (constant)" if meth == "global" and h else f(h and h["auc"], "auc")
            out.append(
                f"| {name} | {label} | {auc} | {f(h and h['logloss'], 'logloss')} | "
                f"{f(h and h['accuracy'], 'accuracy')} |"
            )
    out += [
        "",
        s["sentences"]["rt_change"],
        "",
        s["sentences"]["trend"],
        "",
        s["sentences"]["calibration"],
        "",
    ]
    leak = s["checks"].get("leakage_check")
    if leak:
        out.append(
            f"Label invariance (`scripts/leakage_check.py`, {leak['n_rows']} rows per table, "
            f"k = {leak['k']}): RT-J's probabilities with the placeholder, the true and permuted "
            + (
                f"true labels in its test table are identical (maximum difference "
                f"{leak['max_abs_diff']:.1f})."
                if leak["max_abs_diff"] == 0
                else f"true labels in its test table differ by at most {leak['max_abs_diff']:.2g}."
            )
        )
    if s["sentences"].get("label_sensitivity"):
        out.append(
            f"Label sensitivity (`scripts/label_sensitivity.py`): {s['sentences']['label_sensitivity']}"
        )
    bf = s["checks"].get("bf16_check")
    if bf:
        out.append(
            f"fp32 against bf16 weights ({bf['rows']} rows, context {bf['ctx']:,}, both with the "
            f"plain-attention patch): maximum difference in probability {bf['max_abs_diff']:.4f}, "
            f"mean {bf['mean_abs_diff']:.4f}."
        )
    if s["ablations"]:
        out += ["", "| Table | Setting | RT-J AUC at the full history |", "|---|---|---|"]
        for a in s["ablations"]:
            name = next(t["name"] for t in s["tables"] if t["id"] == a["table"])
            out.append(f"| {name} | {a['setting']} | {f(a['auc'], 'auc')} |")
    sub = [r for r in s["subset_check"] if r["metric"] == "auc"]
    out += [
        "",
        "Is the 480-row subset typical? 2PL and item-mean AUC at the full history:",
        "",
        "| Table | Method | 480 rows | All held-out rows (seed 0) | Range over 5 split seeds |",
        "|---|---|---|---|---|",
    ]
    for r in sub:
        name = next(t["name"] for t in s["tables"] if t["id"] == r["table"])
        label = next(x["label"] for x in s["methods"] if x["id"] == r["method"])
        out.append(
            f"| {name} | {label} | {r['subset_value']:.3f} | {r['all_value']:.3f} "
            f"[{r['all_lo']:.3f}, {r['all_hi']:.3f}], {r['all_rows']:,} rows | "
            f"{r['seed_min']:.3f} to {r['seed_max']:.3f} |"
        )
    p = s["prior_sensitivity_max_auc_change"]
    out += [
        "",
        (
            f"Prior sensitivity: halving or doubling every IRT prior scale changes AUC on the 480 "
            f"rows by at most {p['1pl']:.3f} (1PL) and {p['2pl']:.3f} (2PL) over all tables and rungs."
        ),
        "",
        (
            f"RT-J compute: {m['rt_rows_scored']:,} rows scored in {m['rt_eval_hours']} hours of "
            f"evaluation ({m['rt_seconds_per_row']} s per row) on a 12-core Apple silicon Mac shared "
            f"with other jobs. Every value per rung and method is in `results/curves.csv`."
        ),
    ]
    return "\n".join(out)


def main() -> None:
    s = json.loads((ROOT / "results" / "summary.json").read_text())
    readme = ROOT / "README.md"
    text = readme.read_text()
    body = f"{START}\n{section(s)}\n{END}"
    if START in text:
        text = re.sub(
            re.escape(START) + r".*?" + re.escape(END), lambda _: body, text, flags=re.DOTALL
        )
    else:
        text = text.replace("RESULTS_PLACEHOLDER", body)
    readme.write_text(text)
    print("README results updated")


if __name__ == "__main__":
    main()
