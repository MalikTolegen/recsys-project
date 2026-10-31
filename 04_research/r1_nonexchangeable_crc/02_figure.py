"""R1 figure: utility vs realized risk for every weighting scheme (Remove strategy).

usage: python 04_research/r1_nonexchangeable_crc/02_figure.py   (after 01_weighting_schemes.py)
Writes outputs/fig_weighting.png
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

OUT = Path(__file__).resolve().parent / "outputs"
DATASETS = (("yambda-rec", "Yambda, recommendation-driven"), ("yambda-organic", "Yambda, organic"),
            ("kuairand", "KuaiRand"))
K_COLORS = {2: "#4C72B0", 4: "#DD8452", 8: "#55A868", 1000: "#8172B3"}
K_NAMES = {2: "last 2 windows", 4: "last 4", 8: "last 8", 1000: "all past"}


def main():
    s = pd.read_csv(OUT / "weighting_summary.csv")
    s = s[s.strategy == "remove"]
    fig, axes = plt.subplots(3, 3, figsize=(13, 11), sharex="col")
    for col, (ds, title) in enumerate(DATASETS):
        for row, rho in enumerate((0.25, 0.5, 0.75)):
            ax = axes[row, col]
            d = s[(s.dataset == ds) & (s.rho == rho)]
            base = d[d.K == 1].iloc[0]
            ax.scatter(base.mean_risk_over_alpha, base.ndcg, color="black", zorder=3, s=40,
                       label="last window only (plain CRC)")
            for K, c in K_COLORS.items():
                dk = d[d.K == K].sort_values("decay")
                ax.plot(dk.mean_risk_over_alpha, dk.ndcg, "-o", color=c, ms=4, label=K_NAMES[K])
                ax.annotate("", xy=(dk.mean_risk_over_alpha.iloc[-1], dk.ndcg.iloc[-1]),
                            xytext=(dk.mean_risk_over_alpha.iloc[-2], dk.ndcg.iloc[-2]),
                            arrowprops=dict(arrowstyle="->", color=c, lw=1))
            ax.axvline(1.0, color="crimson", ls="--", lw=1)
            ax.set_title(f"{title}, {int(rho * 100)}% reduction", fontsize=10)
            if col == 0:
                ax.set_ylabel("nDCG@20")
            if row == 2:
                ax.set_xlabel("mean realized risk / α")
            ax.grid(alpha=0.3)
    axes[0, 0].legend(fontsize=8, loc="lower right", title="calibration pool (arrow: decay 0.25 → 1)",
                      title_fontsize=8)
    fig.suptitle("Non-exchangeable CRC: wider and flatter weights move risk towards α and raise utility",
                 fontsize=12)
    fig.tight_layout()
    fig.savefig(OUT / "fig_weighting.png", dpi=130)


if __name__ == "__main__":
    main()
