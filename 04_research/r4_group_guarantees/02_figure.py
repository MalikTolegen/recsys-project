"""R4 figure: risk and list quality per user group, weekly redeployment, 50% reduction.

Left: mean realized risk / α per group (bars) and the share of weeks above α (number on each bar).
Right: nDCG@20 per group. One row per Yambda event type.

usage: python 04_research/r4_group_guarantees/02_figure.py   (after 01)
Writes outputs/fig_groups.png
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent / "outputs"
GROUPS = ("never", "rare", "regular", "heavy", "all")
METHODS = (("single", "one threshold for all (current)", "#4C72B0"),
           ("group_own", "own threshold per group", "#DD8452"),
           ("group_max", "strictest threshold for all", "#C44E52"))
TITLES = {"yambda-rec": "Yambda rec", "yambda-organic": "Yambda organic"}


def main():
    s = pd.read_csv(OUT / "group_summary.csv")
    s = s[s.rho == 0.5]
    datasets = [d for d in TITLES if d in set(s.dataset)]
    fig, axes = plt.subplots(len(datasets), 2, figsize=(14, 4.2 * len(datasets)), squeeze=False)
    x = np.arange(len(GROUPS))
    width = 0.8 / len(METHODS)
    for row, ds in enumerate(datasets):
        d = s[s.dataset == ds].set_index(["method", "group"])
        ax_r, ax_n = axes[row]
        for k, (m, label, c) in enumerate(METHODS):
            r = [d.loc[(m, g), "mean_risk_over_alpha"] for g in GROUPS]
            sh = [d.loc[(m, g), "share_above_alpha"] for g in GROUPS]
            nd = [d.loc[(m, g), "ndcg"] for g in GROUPS]
            pos = x + (k - (len(METHODS) - 1) / 2) * width
            ax_r.bar(pos, r, width, color=c, label=label)
            for p, rv, sv in zip(pos, r, sh):
                ax_r.text(p, rv + 0.03, f"{100 * sv:.0f}%", ha="center", fontsize=7)
            ax_n.bar(pos, nd, width, color=c, label=label)
        unf = [d.loc[("none", g), "mean_risk_over_alpha"] for g in GROUPS]
        ax_r.scatter(x, unf, color="black", marker="_", s=400, zorder=4, label="no filter")
        ax_r.axhline(1, color="crimson", lw=1)
        ax_r.text(len(GROUPS) - 0.5, 1.02, "promise (α)", color="crimson", fontsize=8, ha="right", va="bottom")
        for ax, yl in ((ax_r, "mean realized risk / α  (label: weeks above α)"), (ax_n, "nDCG@20")):
            ax.set_xticks(x, [g if g != "all" else "all users" for g in GROUPS])
            ax.set_ylabel(yl)
            ax.grid(alpha=0.3, axis="y")
            ax.set_title(f"{TITLES[ds]}, 50% reduction")
        top = max(2.0, min(np.nanmax(unf) * 1.05, 4.0))
        ax_r.set_ylim(0, top)
        for xi, u in zip(x, unf):
            if u > top:
                ax_r.text(xi, top * 0.97, f"no filter: {u:.1f}", ha="center", va="top", fontsize=7)
    axes[0, 0].legend(fontsize=8, loc="upper left")
    fig.suptitle("R4: one threshold keeps the promise on average but not for heavy dislikers", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / "fig_groups.png", dpi=130)


if __name__ == "__main__":
    main()
