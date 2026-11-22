"""Fill note/note.src.html from results/summary.json and write note/note.html.

    uv run python scripts/build_note.py && (cd note && npm run pdf)

Every {{name}} in the template must be filled; an unfilled or unknown name stops the build.
The figure is copied from results/figures/.
"""

import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORDER = ("rt", "2pl", "1pl", "item_person", "item", "person")  # global rate goes in the caption
MONTHS = "January February March April May June July August September October November December"


def fmt(v: float, metric: str) -> str:
    s = f"{100 * v:.1f}%" if metric == "accuracy" else f"{v:.3f}"
    return s.replace("-", "−")


def cell(iv: dict | None, metric: str) -> str:
    if not iv:
        return '<span class="text-ink-3">not run</span>'
    return (
        f'{fmt(iv["value"], metric)} <span class="text-ink-3">'
        f"[{fmt(iv['lo'], metric)}, {fmt(iv['hi'], metric)}]</span>"
    )


def long_date(iso: str) -> str:
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{d} {MONTHS.split()[m - 1]} {y}"


def table1(s: dict) -> str:
    out = []
    for gi, t in enumerate(s["tables"]):
        zebra = ' class="bg-zebra"' if gi % 2 else ""
        rows = []
        for i, m in enumerate(ORDER):
            h = next((x for x in s["headline"] if x["table"] == t["id"] and x["method"] == m), None)
            label = next(x["label"] for x in s["methods"] if x["id"] == m)
            first = {
                0: f'<span class="font-semibold">{html.escape(t["name"])}</span>',
                1: f'<span class="text-ink-3">{t["persons"]:,} persons, {t["items"]} items</span>',
                2: f'<span class="text-ink-3">{100 * t["share_1"]:.1f}% of responses 1</span>',
            }.get(i, "")
            weight = ' class="font-semibold"' if m == "rt" else ""
            rows.append(
                f'<tr{weight}><td class="py-[0.3mm] pr-[3mm] pl-[2mm] align-top">{first}</td>'
                f'<td class="py-[0.3mm] pr-[3mm]">{label}</td>'
                + "".join(
                    f'<td class="py-[0.3mm] text-right{" pr-[2mm]" if mi == 2 else ""}">'
                    f"{cell(h.get(metric) if h else None, metric)}</td>"
                    for mi, metric in enumerate(("auc", "logloss", "accuracy"))
                )
                + "</tr>"
            )
        out.append(f"<tbody{zebra}>" + "".join(rows) + "</tbody>")
    return "\n          ".join(out)


def values(s: dict) -> dict[str, str]:
    m, sp, t = s["meta"], s["split"], s["tables"]
    leak = s["checks"].get("leakage_check")
    bf16 = s["checks"].get("bf16_check")
    pytest = s["checks"].get("pytest")
    lsj = s["checks"].get("label_sensitivity")
    ls = [lsj["tables"][x["id"]] for x in s["tables"]] if lsj else []
    majority = [
        next(
            (
                h["accuracy"]["value"]
                for h in s["headline"]
                if h["table"] == x["id"] and h["method"] == "global"
            ),
            None,
        )
        for x in t
    ]
    sub = [r for r in s["subset_check"] if r["metric"] == "auc"]
    # Compact: "RT-J's AUC at the full history with context 1,024 / 2,048 / 4,096 cells: residency
    # exam 0.61 / 0.64 / 0.66; ...", then the order ablation, so page 2 keeps its two-page budget.
    main_auc = {h["table"]: h["auc"]["value"] for h in s["headline"] if h["method"] == "rt"}
    ctx = {(a["table"], a["suffix"]): a["auc"]["value"] for a in s["ablations"]}
    parts = []
    rows = [x for x in t if (x["id"], "_ctx1024") in ctx or (x["id"], "_ctx4096") in ctx]
    if rows:

        def v(tid, suf):
            val = main_auc.get(tid) if suf == "" else ctx.get((tid, suf))
            return "not run" if val is None else fmt(val, "auc")

        parts.append(
            "RT-J's full-history AUC at 1,024 / 2,048 / 4,096 cells: "
            + "; ".join(
                f"{x['name'].lower()} {v(x['id'], '_ctx1024')} / {v(x['id'], '')} / "
                f"{v(x['id'], '_ctx4096')}"
                for x in rows
            )
            + "."
        )
    rnd = [(x, ctx[(x["id"], "_random")]) for x in t if (x["id"], "_random") in ctx]
    if rnd:
        parts.append(
            "With the sampler's preference for the latest rows off: "
            + "; ".join(
                f"{x['name'].lower()} {fmt(val, 'auc')} against {fmt(main_auc[x['id']], 'auc')}"
                for x, val in rnd
            )
            + "."
        )
    ablations = " ".join(parts)
    return {
        "result": html.escape(s["sentences"]["result"]),
        "context": html.escape(s["sentences"]["context"]),
        "trend": html.escape(s["sentences"]["trend"]),
        "rt_change": html.escape(s["sentences"]["rt_change_short"]),
        "calibration": html.escape(s["sentences"]["calibration_short"]),
        "date": long_date(m["date"]),
        "rev": m["rt_revision"][:7],
        "ctx": f"{m['context']:,}",
        "rows": str(m["rows_per_table"]),
        "persons": str(m["persons_in_subset"]),
        "per": str(sp["rt_rows_per_person"]),
        "boot": f"{m['n_boot']:,}",
        "held": str(sp["held_out_per_person"]),
        "calib": f"{round(100 * sp['calibration_share'])}%",
        "pools": ", ".join(str(x["pool"]) for x in t),
        "tables_line": "; ".join(
            f"{x['name'].lower()} ({x['persons']:,} persons, {x['items']} items, "
            f"{100 * x['share_1']:.1f}% of responses 1)"
            for x in t
        ),
        "table_ids": "; ".join(
            f"{html.escape(x['name'].lower())} ({x['licence']}, "
            f'<a href="{x["source_url"]}">{html.escape(x["source_label"])}</a>)'
            for x in t
        ),
        "majority": ", ".join("not run" if v is None else fmt(v, "accuracy") for v in majority),
        "table1": table1(s),
        "leak": (
            f"On {leak['n_rows']} rows per table at "
            f'<span class="math" data-tex="k = {leak["k"]}"><!--k--><!--/k--></span>, RT-J gives '
            + (
                "identical predictions"
                if leak["max_abs_diff"] == 0
                else f"predictions within {leak['max_abs_diff']:.2g}"
            )
            + " with placeholder, true or permuted test labels"
            + (
                (
                    "; with every training label flipped its AUC "
                    + (
                        "falls"
                        if all(r["auc_flipped"] < r["auc_placeholder"] for r in ls)
                        else "moves"
                    )
                    + " ("
                    + ", ".join(
                        f"{fmt(r['auc_placeholder'], 'auc')} to {fmt(r['auc_flipped'], 'auc')}"
                        for r in ls
                    )
                    + "), so it reads the labelled history."
                )
                if ls
                else "."
            )
        )
        if leak
        else "The label-invariance run has not finished.",
        "tests_line": f"Test suite: {pytest['line']}." if pytest else "",
        "bf16": (
            f" (bf16 weights moved probabilities by at most {bf16['max_abs_diff']:.2g} on "
            f"{bf16['rows']} rows); the original GPU path was not run"
        )
        if bf16
        else "; the original GPU path was not run",
        "ablations": ablations,
        "seed_range": (
            f"{min(r['seed_max'] - r['seed_min'] for r in sub):.3f} to "
            f"{max(r['seed_max'] - r['seed_min'] for r in sub):.3f}"
        )
        if sub
        else "",
        "seeds": str(sp["baseline_seeds"]),
        "rt_time": (f" RT-J took {m['rt_eval_hours']} h on a laptop CPU.")
        if m["rt_eval_hours"]
        else "",
    }


def fill(template: str, vals: dict[str, str]) -> str:
    names = set(re.findall(r"\{\{(\w+)\}\}", template))
    missing = names - vals.keys()
    if missing:
        raise KeyError(f"template names without a value: {sorted(missing)}")
    return re.sub(r"\{\{(\w+)\}\}", lambda mt: vals[mt.group(1)], template)


def main() -> None:
    s = json.loads((ROOT / "results" / "summary.json").read_text())
    note = ROOT / "note"
    out = fill((note / "note.src.html").read_text(), values(s))
    (note / "note.html").write_text(out)
    (note / "figures").mkdir(exist_ok=True)
    shutil.copy(ROOT / "results" / "figures" / "history_auc_light.svg", note / "figures")
    print("wrote note/note.html")


if __name__ == "__main__":
    main()
