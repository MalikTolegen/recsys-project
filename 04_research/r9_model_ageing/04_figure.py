"""R9 figure: drift penalty against threshold age (arms A and B) and weekly model AUC (A, B, C).

usage: python 04_research/r9_model_ageing/04_figure.py   (after 03)
Writes 04_research/r9_model_ageing/outputs/fig_model_ageing.png
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

OUT = Path(__file__).resolve().parent / "outputs"
COLORS = {"A": "#2a78d6", "B": "#eb6834", "C": "#1baa7d"}
LABELS = {"A": "A: frozen after week 12", "B": "B: never ages (random split)", "C": "C: retrained every 4 weeks"}
TEXT_2, GRID, SURFACE = "#52514e", "#e4e3df", "#fcfcfb"


def main():
    pen = pd.read_csv(OUT / "penalty_summary.csv")
    auc = pd.read_csv(OUT / "auc_weekly.csv")
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.8), facecolor=SURFACE)
    for ax, events in zip(axes[:2], ("rec", "organic")):
        d = pen[(pen.dataset == f"yambda-{events}") & (pen.rho == 0.5)]
        for arm in ("A", "B"):
            g = d[d.arm == arm].sort_values("h")
            ax.fill_between(g.h, 100 * g.pen_lo, 100 * g.pen_hi, color=COLORS[arm], alpha=0.15, lw=0)
            ax.plot(g.h, 100 * g.drift_penalty, color=COLORS[arm], lw=2, marker="o", ms=3, label=LABELS[arm])
        ax.axhline(0, color="black", lw=1)
        ax.set_title(f"Yambda {events}, 50% reduction: drift penalty", loc="left", fontsize=9)
        ax.set_xlabel("threshold age h (weeks)")
        ax.set_ylabel("old minus fresh threshold (% of alpha)")
    ax = axes[2]
    d = auc[auc.events == "rec"]
    for arm in ("A", "B", "C"):
        g = d[d.arm == arm].sort_values("w")
        ax.plot(g.w, g.auc, color=COLORS[arm], lw=2, label=LABELS[arm])
    ax.set_title("Yambda rec: weekly flag AUC of the model in production", loc="left", fontsize=9)
    ax.set_xlabel("week")
    ax.set_ylabel("AUC")
    for a in axes:
        a.set_facecolor(SURFACE)
        a.grid(color=GRID, lw=0.8)
        a.set_axisbelow(True)
        for side in ("top", "right"):
            a.spines[side].set_visible(False)
    h, l = axes[2].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(OUT / "fig_model_ageing.png", dpi=160, facecolor=SURFACE)


if __name__ == "__main__":
    main()
