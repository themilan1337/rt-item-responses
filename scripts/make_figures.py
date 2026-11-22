"""Figure for the write-up (and the README): AUC against observed history, and RT-J minus 2PL.

    PYTHONPATH=src uv run python scripts/make_figures.py
Reads results/summary.json; writes results/figures/history_auc.{pdf,png} and
history_auc_{light,dark}.svg. Same marks as the page: RT-J plum with dots and band, 2PL ink
with band, item mean moss dashed, other baselines grey, global rate dashed (no skill).
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "chart-theme"))
import kit

GREY = {"light": "#a3a3a3", "dark": "#52525b"}
OTHERS = ("1pl", "item_person", "person")


def x(k):
    return np.log2(np.asarray(k, float) + 1)


def draw(summary: dict, theme: str, width: float = 6.9, height: float = 2.4):
    kit.use(theme)
    s1, s2, s3 = kit.SERIES[theme]
    ink3, grey = kit.INK_3[theme], GREY[theme]
    tables = summary["tables"]
    fig, axes = plt.subplots(
        2, 3, figsize=(width, height), gridspec_kw={"height_ratios": [1.9, 1.15]}, sharex="col"
    )
    curves = summary["curves"]
    dmax = max(
        [abs(d[q]) for d in summary["diffs"] if d["metric"] == "auc" for q in ("lo", "hi")] or [0.1]
    )
    for j, t in enumerate(tables):
        ax, bx = axes[0, j], axes[1, j]
        ks = t["rungs"]

        def series(m, _t=t):
            c = sorted(
                (
                    c
                    for c in curves
                    if c["table"] == _t["id"]
                    and c["method"] == m
                    and c["metric"] == "auc"
                    and c["ran"]
                ),
                key=lambda c: c["k"],
            )
            return (
                np.array([c["k"] for c in c]),
                np.array([c["value"] for c in c]),
                np.array([c["lo"] for c in c]),
                np.array([c["hi"] for c in c]),
            )

        ax.axhline(0.5, color=ink3, lw=0.75, ls=(0, (2, 3)), zorder=1)
        for m in OTHERS:
            k, v, _, _ = series(m)
            ax.plot(x(k), v, color=grey, lw=0.95, zorder=2)
        k, v, _, _ = series("item")
        ax.plot(x(k), v, color=s3, lw=1.5, ls=(0, (6, 3)), zorder=3)
        k, v, lo, hi = series("2pl")
        ax.fill_between(x(k), lo, hi, color=s1, alpha=0.08 if theme == "light" else 0.14, lw=0)
        ax.plot(x(k), v, color=s1, lw=1.5, zorder=4)
        k, v, lo, hi = series("rt")
        if len(k):
            ax.fill_between(x(k), lo, hi, color=s2, alpha=0.12 if theme == "light" else 0.18, lw=0)
            ax.plot(
                x(k),
                v,
                color=s2,
                lw=1.5,
                zorder=5,
                marker="o",
                ms=4,
                mec=fig.get_facecolor(),
                mew=1,
            )
        ax.set_title(t["name"], fontfamily=kit.TITLE_FONT, fontsize=9.5, loc="left", pad=14)
        ax.text(
            0,
            1.02,
            f"{t['persons']:,} persons, {t['items']} items",
            transform=ax.transAxes,
            fontsize=7,
            color=ink3,
            va="bottom",
        )
        if j == 0:
            ax.set_ylabel("AUC\n(higher is better)", fontsize=7, linespacing=1.1)
        ax.tick_params(labelsize=7)
        lo_y = min(0.45, ax.get_ylim()[0])
        ax.set_ylim(lo_y, ax.get_ylim()[1])

        d = sorted(
            (d for d in summary["diffs"] if d["table"] == t["id"] and d["metric"] == "auc"),
            key=lambda d: d["k"],
        )
        bx.axhline(0, color=ink3, lw=0.8, zorder=1)
        if d:
            dk = np.array([e["k"] for e in d])
            bx.fill_between(
                x(dk),
                [e["lo"] for e in d],
                [e["hi"] for e in d],
                color=s2,
                alpha=0.12 if theme == "light" else 0.18,
                lw=0,
            )
            bx.plot(
                x(dk),
                [e["value"] for e in d],
                color=s2,
                lw=1.5,
                marker="o",
                ms=3.5,
                mec=fig.get_facecolor(),
                mew=0.8,
            )
        bx.set_ylim(-1.45 * dmax, 1.45 * dmax)  # room for the two direction labels
        bx.tick_params(labelsize=7)
        if j == 0:
            bx.set_ylabel("RT-J\nminus 2PL", fontsize=7, linespacing=1.1)
            bx.text(
                0.02,
                0.97,
                "RT-J better",
                transform=bx.transAxes,
                fontsize=6,
                color=ink3,
                va="top",
            )
            bx.text(
                0.02,
                0.03,
                "2PL better",
                transform=bx.transAxes,
                fontsize=6,
                color=ink3,
                va="bottom",
            )
        else:
            bx.set_yticklabels([])
        ticks = [kk for kk in (0, 1, 4, 16, 64) if 2 * kk <= t["pool"]] + [t["pool"]]
        bx.set_xticks(x(ticks), [str(kk) for kk in ticks])
        bx.set_xlim(-0.2, x(t["pool"]) + 0.2)
        del ks
    handles = [
        plt.Line2D([], [], color=s2, lw=1.5, marker="o", ms=4, label="RT-J (context 2,048)"),
        plt.Line2D([], [], color=s1, lw=1.5, label="2PL"),
        plt.Line2D([], [], color=s3, lw=1.5, ls=(0, (6, 3)), label="Item mean"),
        plt.Line2D([], [], color=grey, lw=0.95, label="Other baselines"),
        plt.Line2D([], [], color=ink3, lw=0.75, ls=(0, (2, 3)), label="No skill"),
    ]
    fig.legend(
        handles=handles,
        loc="upper left",
        ncol=5,
        fontsize=7,
        bbox_to_anchor=(0.0, 1.04),
        handlelength=2.2,
        columnspacing=1.4,
    )
    # The x title belongs to the middle bottom panel, so it sits right under the tick labels.
    axes[1, 1].set_xlabel(
        "Observed responses per person, $k$ (log scale, plotted at $k + 1$)",
        fontsize=7.5,
        color=kit.INK_3[theme],
        labelpad=6,
    )
    fig.tight_layout(h_pad=0.4, w_pad=1.0)
    fig.align_ylabels(axes[:, 0])
    return fig


def main() -> None:
    summary = json.loads((ROOT / "results" / "summary.json").read_text())
    out = ROOT / "results" / "figures"
    out.mkdir(parents=True, exist_ok=True)
    fig = draw(summary, "light")
    fig.savefig(out / "history_auc.pdf")
    fig.savefig(out / "history_auc.png", dpi=200)
    fig.savefig(out / "history_auc_light.svg")
    plt.close(fig)
    fig = draw(summary, "dark")
    fig.savefig(out / "history_auc_dark.svg")
    plt.close(fig)
    print("wrote", *sorted(p.name for p in out.iterdir()))


if __name__ == "__main__":
    main()
