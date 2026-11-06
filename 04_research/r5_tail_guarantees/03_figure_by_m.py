"""R5 report figure: mean promise vs tail promise as the definition of a bad list gets stricter.

For one dataset at 50% reduction, x axis = m (a bad list has more than m disliked items of 20):
  left    share of bad lists / beta_m   (tail promise; red line = promise)
  middle  mean risk / alpha             (mean promise; red line = promise)
  right   nDCG@20
Blue: mean promise (current method). Orange: tail promise. Numbers on bars: share of weeks above the line.
Black ticks: no filter.

usage: python 04_research/r5_tail_guarantees/03_figure_by_m.py [dataset]   (after 01; default yambda-rec)
Writes outputs/fig_tail_by_m.png (outputs/fig_tail_by_m_<dataset>.png for another dataset)
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent / "outputs"
MS = (0, 1, 2)
TITLES = {"yambda-rec": "Yambda rec", "yambda-organic": "Yambda organic", "kuairand": "KuaiRand"}
MLABEL = {0: "m = 0\n(1 or more)", 1: "m = 1\n(2 or more)", 2: "m = 2\n(3 or more)"}


def main(dataset="yambda-rec"):
    s = pd.read_csv(OUT / "tail_summary.csv")
    s = s[(s.rho == 0.5) & (s.dataset == dataset)].set_index("method")
    methods = (("mean", "mean promise (current)", "#4C72B0"), ("tail", "tail promise at m", "#DD8452"))
    x = np.arange(len(MS))
    width = 0.36

    def val(meth, m, col):
        name = "mean" if meth == "mean" else f"tail_m{m}"
        return s.loc[name, col.format(m=m)]

    panels = (("bad_m{m}_over_beta", "weeks_bad_m{m}_above_beta", "share of bad lists / β"),
              ("mean_risk_over_alpha", "weeks_mean_above_alpha", "mean risk / α"),
              ("ndcg", None, "nDCG@20"))
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.4))
    for ax, (col, weeks, ylabel) in zip(axes, panels):
        for k, (meth, label, c) in enumerate(methods):
            vals = [val(meth, m, col) for m in MS]
            pos = x + (k - 0.5) * width
            ax.bar(pos, vals, width, color=c, label=label)
            if weeks:
                for p, v, m in zip(pos, vals, MS):
                    ax.text(p, v + 0.02, f"{100 * val(meth, m, weeks):.0f}%", ha="center", fontsize=8)
        unf = [s.loc["none", col.format(m=m)] for m in MS]
        ax.scatter(x, unf, color="black", marker="_", s=500, zorder=4, label="no filter")
        if weeks:
            ax.axhline(1, color="crimson", lw=1)
            ax.set_ylim(0, max(2.3, max(unf) * 1.08))
        ax.set_xticks(x, [MLABEL[m] for m in MS])
        ax.set_xlabel("a list is bad if it has this many disliked items (of 20)")
        ax.set_ylabel(ylabel)
        ax.grid(alpha=0.3, axis="y")
    axes[0].legend(fontsize=8, loc="upper right")
    fig.suptitle(f"{TITLES.get(dataset, dataset)}, 50% reduction: the mean promise misses lists with any "
                 "disliked item but is stricter than needed against very bad lists", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / ("fig_tail_by_m.png" if dataset == "yambda-rec" else f"fig_tail_by_m_{dataset}.png"),
                dpi=150)


if __name__ == "__main__":
    main(*sys.argv[1:])
