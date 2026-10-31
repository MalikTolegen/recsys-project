"""R6 figure: utility against the share of weeks above alpha, weekly redeployment, 50% reduction.

usage: python 04_research/r6_high_probability/02_figure.py   (after 01)
Writes outputs/fig_high_probability.png
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

OUT = Path(__file__).resolve().parent / "outputs"
DATASETS = (("yambda-rec", "Yambda rec"), ("yambda-organic", "Yambda organic"), ("kuairand", "KuaiRand"))
METHODS = {  # name, colour, marker; guarantee type in the legend
    "crc_list": ("CRC, per-list (mean)", "#4C72B0", "o"),
    "crc_recency": ("CRC + recency, R1 (mean)", "#4C72B0", "D"),
    "crc_aggregate": ("CRC, aggregate, R2 (mean, asymptotic)", "#8172B3", "s"),
    "rcps_d0.1": ("RCPS, δ = 0.1 (per week)", "#C44E52", "v"),
    "ltt_d0.1": ("LTT raw loss, δ = 0.1 (per week)", "#DD8452", "^"),
    "ltt_d0.2": ("LTT raw loss, δ = 0.2 (per week)", "#DD8452", "<"),
    "ltt_pool4_d0.1": ("LTT, 4 weeks pooled, δ = 0.1", "#55A868", "P"),
}


def main():
    s = pd.read_csv(OUT / "hp_summary.csv")
    s = s[(s.setting == "weekly") & (s.rho == 0.5)]
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))
    for ax, (ds, title) in zip(axes, DATASETS):
        d = s[s.dataset == ds].set_index("method")
        for m, (name, c, mk) in METHODS.items():
            if m in d.index:
                ax.scatter(100 * d.loc[m, "share_above_alpha"], d.loc[m, "ndcg"], color=c, marker=mk, s=60,
                           label=name, zorder=3)
        ax.axvline(10, color="crimson", ls="--", lw=1)
        ax.text(10.5, ax.get_ylim()[0], " δ = 0.1", color="crimson", fontsize=8, va="bottom")
        ax.set_title(f"{title}, 50% reduction")
        ax.set_xlabel("weeks above α (%)")
        ax.set_ylabel("nDCG@20")
        ax.grid(alpha=0.3)
    axes[0].legend(fontsize=7.5, loc="lower right")
    fig.suptitle("Per-week promises: LTT beats CRC on Yambda rec, but needs more lists than organic or KuaiRand have",
                 fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / "fig_high_probability.png", dpi=130)


if __name__ == "__main__":
    main()
