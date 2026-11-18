"""R12 figure: realized against desired reduction on random Yambda splits, by calibration construction.

Same layout as 02_replication_detoni2025's fig_mismatch.png (KuaiRand). Rows: rec, organic; columns:
Remove, Replace. Shaded: test risk above the target. Hatched band (Replace): reductions no threshold can
reach, because re-shown safe items are flagged too (F27).

usage: python 04_research/r12_mismatch_yambda/02_figure.py   (after 01)
Writes outputs/fig_mismatch_yambda.png
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent / "outputs"
LABELS = {"released": ("#2a78d6", "released calibration (score-ranked, replacements unflagged)"),
          "released_w1.2": ("#8fb8e8", "released calibration x w = 1.2 (TORS Yambda runs)"),
          "monotone": ("#eb6834", "consistent calibration + monotone CRC")}
TEXT_2, SURFACE, GRID, BAD = "#52514e", "#fcfcfb", "#e4e3df", "#f3d9d6"


def main():
    d = pd.read_csv(OUT / "mismatch_rows.csv")
    d["emp"] = 100 * (1 - d.risk / d.base)
    d["target"] = np.round(d.desired_pct / (100 / 24)).astype(int)
    events = [e for e in ("rec", "organic") if e in set(d.events)]
    fig, axes = plt.subplots(len(events), 2, figsize=(9, 3.4 * len(events)), facecolor=SURFACE, sharey=True,
                             squeeze=False)
    for row, ev in zip(axes, events):
        for ax, strategy in zip(row, ("remove", "replace")):
            ax.set_facecolor(SURFACE)
            ax.grid(color=GRID, lw=0.8)
            ax.set_axisbelow(True)
            for side in ("top", "right"):
                ax.spines[side].set_visible(False)
            ax.set_title(f"Yambda {ev}, random split, {strategy.capitalize()} (NCF)", loc="left", fontsize=9)
            grid = np.linspace(0, 100, 50)
            ax.fill_between(grid, grid, 0, color=BAD, alpha=0.6, lw=0, zorder=0)
            ax.plot([0, 100], [0, 100], color=TEXT_2, lw=1, ls=(0, (4, 3)))
            g0 = d[(d.events == ev) & (d.strategy == strategy)]
            reach = 100 * (1 - (g0.floor / g0.base).mean())
            if strategy == "replace" and reach < 99:
                ax.axvspan(reach, 100, facecolor="none", hatch="///", edgecolor="#c9c7c1", lw=0)
                ax.text(reach + 1, 97, "unreachable", fontsize=7, color=TEXT_2)
            for variant, (color, label) in LABELS.items():
                g = g0[g0.variant == variant]
                st = g.groupby("target").agg(x=("desired_pct", "mean"), m=("emp", "mean"), s=("emp", "std"))
                ax.fill_between(st.x, st.m - st.s, st.m + st.s, color=color, alpha=0.15, lw=0)
                ax.plot(st.x, st.m, color=color, lw=2, marker="o", ms=3, label=label)
            ax.set_xlim(0, 100)
            ax.set_ylim(100, -2)
            ax.set_xlabel("desired reduction (%)")
        row[0].set_ylabel("realized reduction on test (%), raw")
    h, l = axes[0][1].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=2, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(OUT / "fig_mismatch_yambda.png", dpi=160, facecolor=SURFACE)


if __name__ == "__main__":
    main()
