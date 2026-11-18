"""R13 figure: margin parts, utility, weeks above alpha and drift penalty against calibration size.

Yambda rec, 50% reduction. x = lists per calibration week (log scale). Dashed: CRC's finite-sample term
B/(n+1) in units of alpha. Error bars: sd over 5 random subsamples.

usage: python 04_research/r13_sample_size/02_figure.py   (after 01)
Writes outputs/fig_sample_size.png
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent / "outputs"
RHO = 0.5
METHODS = {"crc": ("#2a78d6", "plain CRC"), "recency": ("#1baa7d", "recency CRC"),
           "ltt": ("#8a5cc2", "Learn-then-Test"), "norefill_crc": ("#eb6834", "no refill + CRC"),
           "aggregate": ("#9aa3ad", "aggregate monotonization"), "oracle": ("#0b0b0b", "oracle")}
TEXT_2, GRID, SURFACE = "#52514e", "#e4e3df", "#fcfcfb"


def style(ax, title):
    ax.set_facecolor(SURFACE)
    ax.grid(color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.set_xscale("log")
    ax.set_title(title, loc="left", fontsize=9)
    ax.set_xlabel("calibration lists per week")


def main():
    s = pd.read_csv(OUT / "size_summary.csv")
    s = s[s.rho == RHO].sort_values("n_cal_mean")
    d = pd.read_csv(OUT / "drift_summary.csv")
    fig, axes = plt.subplots(1, 4, figsize=(16, 3.9), facecolor=SURFACE)

    ax = axes[0]
    m = s[s.method == "margin"]
    for part, color, label in (("monotone", "#eb6834", "monotonization"), ("finite", "#2a78d6", "finite sample"),
                               ("grid", "#9aa3ad", "grid"), ("shift", "#1baa7d", "shift")):
        ax.errorbar(m.n_cal_mean, m[f"{part}_mean"], yerr=m[f"{part}_std"], color=color, marker="o", ms=4,
                    lw=2, capsize=2, label=label)
    x = np.geomspace(200, 3000, 50)
    alpha = m.finite_formula.iloc[0] * (m.n_cal_mean.iloc[0] + 1)  # 1/alpha
    ax.plot(x, alpha / (x + 1), color=TEXT_2, ls=(0, (4, 3)), lw=1, label="B/(n+1), formula")
    ax.axhline(0, color="black", lw=0.8)
    ax.legend(fontsize=7, frameon=False)
    style(ax, "plain CRC's margin, units of alpha")

    for ax, col, title in ((axes[1], "ndcg", "nDCG@20"), (axes[2], "share_above", "served weeks above alpha")):
        for method, (color, label) in METHODS.items():
            g = s[s.method == method]
            k = 100 if col == "share_above" else 1
            ax.errorbar(g.n_cal_mean, k * g[f"{col}_mean"], yerr=k * g[f"{col}_std"], color=color, marker="o",
                        ms=4, lw=2, capsize=2, label=label)
        style(ax, title + (" (%)" if col == "share_above" else ""))
    axes[1].legend(fontsize=7, frameon=False)

    ax = axes[3]
    for h, color in zip((1, 4, 8, 12), ("#c9d9ee", "#8fb8e8", "#4f8fd8", "#1f4e8c")):
        g = d[(d.rho == RHO) & (d.h == h)].sort_values("n")
        ax.errorbar(g.n, 100 * g["mean"], yerr=100 * g["std"], color=color, marker="o", ms=4, lw=2, capsize=2,
                    label=f"h = {h}")
    ax.axhline(0, color="black", lw=0.8)
    ax.legend(fontsize=7, frameon=False)
    style(ax, "drift penalty, % of alpha")
    fig.tight_layout()
    fig.savefig(OUT / "fig_sample_size.png", dpi=160, facecolor=SURFACE)


if __name__ == "__main__":
    main()
