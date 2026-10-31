"""R3 figure: TV lower bounds by age, and the drift penalty against the base-rate shift.

usage: python 04_research/r3_drift_proxy/03_figure.py   (after 01 and 02)
Writes outputs/fig_drift_proxy.png
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

OUT = Path(__file__).resolve().parent / "outputs"
NAMES = {"yambda-rec": "Yambda rec", "yambda-organic": "Yambda organic", "kuairand": "KuaiRand"}
COLORS = {"yambda-rec": "#DD8452", "yambda-organic": "#55A868", "kuairand": "#4C72B0"}
PROXY_NAMES = {"tv_size": "TV, label-free", "tv_loss": "TV, with labels", "base_shift": "base-rate shift"}


def main():
    dist = pd.read_csv(OUT / "distance_rows.csv")
    pairs = pd.read_csv(OUT / "pairs.csv")
    corr = pd.read_csv(OUT / "correlation_summary.csv")
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))

    ax = axes[0]
    for ds, d in dist.groupby("dataset"):
        m = d.groupby("h").tv_loss.agg(["mean", "std"])
        ax.errorbar(m.index, m["mean"], yerr=m["std"], color=COLORS[ds], marker="o", ms=4, capsize=2,
                    label=NAMES[ds])
    ax.axhline(0, color="black", lw=0.6)
    ax.set_xlabel("weeks (windows) between calibration and serving")
    ax.set_ylabel("TV lower bound, minus same-window value")
    ax.set_title("A classifier sees no drift on Yambda, a lot on KuaiRand")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    ax = axes[1]
    d = pairs[(pairs.dataset == "yambda-rec") & (pairs.rho == 0.5)]
    sc = ax.scatter(d.base_shift, 100 * d.penalty, c=d.h, cmap="viridis", s=14)
    fig.colorbar(sc, ax=ax, label="age h")
    ax.axhline(0, color="black", lw=0.6)
    ax.axvline(0, color="black", lw=0.6)
    ax.set_xlabel("log(unfiltered risk of served / calibration week)")
    ax.set_ylabel("drift penalty (% of α)")
    ax.set_title("Yambda rec, 50%: penalty follows the harm-rate shift")
    ax.grid(alpha=0.3)

    ax = axes[2]
    c = corr[(corr["mode"] == "within age") & (corr.rho == 0.5)]
    width = 0.25
    for i, (p, name) in enumerate(PROXY_NAMES.items()):
        cp = c[c.proxy == p].set_index("dataset").reindex(list(NAMES))
        x = [j + (i - 1) * width for j in range(len(NAMES))]
        ax.bar(x, cp.spearman, width, yerr=[cp.spearman - cp.lo, cp.hi - cp.spearman], capsize=2, label=name)
    ax.set_xticks(range(len(NAMES)), list(NAMES.values()))
    ax.axhline(0, color="black", lw=0.6)
    ax.set_ylabel("Spearman with drift penalty, within age")
    ax.set_title("What explains the penalty beyond age (50%)")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / "fig_drift_proxy.png", dpi=130)


if __name__ == "__main__":
    main()
