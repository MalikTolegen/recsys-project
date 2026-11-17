"""R10 figure: list quality against the share of served windows above alpha, per method and rule.

usage: python 04_research/r10_no_refill/03_figure.py   (after 02)
Writes outputs/fig_no_refill.png
"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

OUT = Path(__file__).resolve().parent / "outputs"
COLORS = {"refill": "#2a78d6", "norefill": "#eb6834"}
MARKERS = {"crc": "o", "recency": "s", "aggregate": "^", "ltt": "D", "oracle": "*"}
NAMES = {"yambda-rec": "Yambda rec", "yambda-organic": "Yambda organic", "kuairand": "KuaiRand"}
TEXT_2, GRID, SURFACE = "#52514e", "#e4e3df", "#fcfcfb"


def main():
    s = pd.read_csv(OUT / "compare_summary.csv")
    s = s[(s.phase == "eval") & (s.rho == 0.5)]
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.9), facecolor=SURFACE)
    for ax, ds in zip(axes, NAMES):
        d = s[s.dataset == ds]
        for _, r in d.iterrows():
            ax.scatter(100 * r.share_above, r.ndcg, color=COLORS[r.rule], marker=MARKERS[r.method],
                       s=90 if r.method == "oracle" else 45, zorder=3)
        ax.axvline(10, color=TEXT_2, lw=1, ls=(0, (4, 3)))
        ax.set_title(f"{NAMES[ds]}, 50% reduction", loc="left", fontsize=9)
        ax.set_xlabel("served windows above alpha (%)")
        ax.set_ylabel("nDCG@20")
        ax.set_facecolor(SURFACE)
        ax.grid(color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0].text(10.5, axes[0].get_ylim()[0], " delta = 10%", fontsize=7, color=TEXT_2, va="bottom")
    handles = [plt.Line2D([], [], color=c, marker="o", ls="", label=f"{'no refill' if k == 'norefill' else 'refill'}")
               for k, c in COLORS.items()]
    handles += [plt.Line2D([], [], color=TEXT_2, marker=m, ls="", label=k) for k, m in MARKERS.items()]
    fig.legend(handles=handles, loc="lower center", ncol=7, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(OUT / "fig_no_refill.png", dpi=160, facecolor=SURFACE)


if __name__ == "__main__":
    main()
