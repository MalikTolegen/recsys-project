"""R5 figure: mean promise vs tail promise, weekly redeployment, 50% reduction, m = 1.

Panel 1: share of bad lists (more than 1 disliked item of 20) relative to beta. Panel 2: mean risk relative
to alpha. Numbers on the bars: share of weeks above the line. Panel 3: nDCG@20. Black ticks: no filter.

usage: python 04_research/r5_tail_guarantees/02_figure.py [m]   (after 01; default m = 1)
Writes outputs/fig_tail.png (outputs/fig_tail_m{m}.png for another m)
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent / "outputs"
DATASETS = (("yambda-rec", "Yambda rec"), ("yambda-organic", "Yambda organic"), ("kuairand", "KuaiRand"))


def main(m=1):
    m = int(m)
    methods = (("mean", "mean promise (current)", "#4C72B0"),
               (f"tail_m{m}", "tail promise", "#DD8452"),
               (f"both_m{m}", "both promises", "#C44E52"),
               (f"oracle_m{m}", "tail oracle (hindsight)", "#BBBBBB"))
    s = pd.read_csv(OUT / "tail_summary.csv")
    s = s[s.rho == 0.5].set_index(["dataset", "method"])
    ds = [d for d, _ in DATASETS if (d, "none") in s.index]
    x = np.arange(len(ds))
    width = 0.8 / len(methods)
    panels = ((f"bad_m{m}_over_beta", f"weeks_bad_m{m}_above_beta",
               f"share of lists with more than {m} disliked item{'s' if m != 1 else ''} / β"),
              ("mean_risk_over_alpha", "weeks_mean_above_alpha", "mean risk / α"),
              ("ndcg", None, "nDCG@20"))
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.6))
    for ax, (col, weeks, ylabel) in zip(axes, panels):
        for k, (meth, label, c) in enumerate(methods):
            vals = [s.loc[(d, meth), col] for d in ds]
            pos = x + (k - (len(methods) - 1) / 2) * width
            ax.bar(pos, vals, width, color=c, label=label)
            if weeks:
                for p, v, wv in zip(pos, vals, [s.loc[(d, meth), weeks] for d in ds]):
                    ax.text(p, v + 0.02, f"{100 * wv:.0f}%", ha="center", fontsize=7)
        unf = [s.loc[(d, "none"), col] for d in ds]
        ax.scatter(x, unf, color="black", marker="_", s=500, zorder=4, label="no filter")
        if weeks:
            ax.axhline(1, color="crimson", lw=1)
            top = min(max(unf) * 1.1, 3.0)
            ax.set_ylim(0, max(top, 1.5))
            for xi, u in zip(x, unf):
                if u > ax.get_ylim()[1]:
                    ax.text(xi, ax.get_ylim()[1] * 0.97, f"no filter: {u:.1f}", ha="center", va="top", fontsize=7)
        ax.set_xticks(x, [dict(DATASETS)[d] for d in ds])
        ax.set_ylabel(ylabel)
        ax.grid(alpha=0.3, axis="y")
    axes[0].legend(fontsize=8, loc="upper right")
    fig.suptitle(f"R5, 50% reduction: promising the share of bad lists (more than {m} disliked of 20) "
                 "instead of the mean risk", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / ("fig_tail.png" if m == 1 else f"fig_tail_m{m}.png"), dpi=130)


if __name__ == "__main__":
    main(*sys.argv[1:])
