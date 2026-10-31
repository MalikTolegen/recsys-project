"""R2 figure: where the margin goes (left) and what aggregate monotonization buys (right).

usage: python 04_research/r2_conservativeness/03_figure.py   (after 01 and 02)
Writes outputs/fig_conservativeness.png
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent / "outputs"
DATASETS = (("yambda-rec", "Yambda rec"), ("yambda-organic", "Yambda organic"), ("kuairand", "KuaiRand"))
PARTS = (("monotone", "per-list monotonization", "#C44E52"), ("finite", "finite-sample term B/(n+1)", "#4C72B0"),
         ("grid", "grid", "#8C8C8C"), ("shift", "calibration vs served week", "#55A868"))


def main():
    gap = pd.read_csv(OUT / "gap_summary.csv")
    gap = gap[gap.setting == "weekly"]
    mono = pd.read_csv(OUT / "mono_summary.csv")
    mono = mono[(mono.setting == "weekly") & (mono.pool == "last")]
    fig, (a, b) = plt.subplots(1, 2, figsize=(14, 5.2), gridspec_kw={"width_ratios": [1.3, 1]})

    labels, x = [], 0
    for ds, name in DATASETS:
        for rho in (0.25, 0.5, 0.75):
            r = gap[(gap.dataset == ds) & (gap.rho == rho)].iloc[0]
            pos, neg = 0.0, 0.0
            for col, lab, c in PARTS:
                v = r[col]
                a.bar(x, v, bottom=pos if v >= 0 else neg, color=c, label=lab if x == 0 else None)
                pos, neg = (pos + v, neg) if v >= 0 else (pos, neg + v)
            a.plot([x - 0.4, x + 0.4], [1 - r.realized] * 2, color="black", lw=1.5,
                   label="total margin (1 − realized / α)" if x == 0 else None)
            labels.append(f"{int(rho * 100)}%" + (f"\n{name}" if rho == 0.5 else ""))
            x += 1
        x += 0.5
    ticks = [i + 0.5 * (i // 3) for i in range(9)]
    a.set_xticks(ticks, labels, fontsize=8)
    a.axhline(0, color="black", lw=0.6)
    a.set_ylabel("share of α")
    a.set_title("Plain CRC, weekly redeployment: where the safety margin goes")
    a.legend(fontsize=8, loc="upper left")
    a.grid(axis="y", alpha=0.3)

    markers = {"list": "o", "aggregate": "s", "raw": "x"}
    colors = {"yambda-rec": "#DD8452", "yambda-organic": "#55A868", "kuairand": "#4C72B0"}
    for ds, name in DATASETS:
        for rho in (0.25, 0.5, 0.75):
            d = mono[(mono.dataset == ds) & (mono.rho == rho)].set_index("rule")
            b.annotate("", xy=(d.loc["aggregate", "mean_risk_over_alpha"], d.loc["aggregate", "ndcg"]),
                       xytext=(d.loc["list", "mean_risk_over_alpha"], d.loc["list", "ndcg"]),
                       arrowprops=dict(arrowstyle="->", color=colors[ds], lw=1.2))
            for rule in ("list", "aggregate"):
                b.scatter(d.loc[rule, "mean_risk_over_alpha"], d.loc[rule, "ndcg"], marker=markers[rule],
                          color=colors[ds], s=36, zorder=3)
                if rule == "aggregate":
                    b.annotate(f"{d.loc[rule, 'share_above_alpha']:.0%}",
                               (d.loc[rule, "mean_risk_over_alpha"], d.loc[rule, "ndcg"]),
                               textcoords="offset points", xytext=(5, -3), fontsize=7)
    for ds, name in DATASETS:
        b.scatter([], [], color=colors[ds], label=name)
    b.scatter([], [], marker="o", color="gray", label="per-list (current)")
    b.scatter([], [], marker="s", color="gray", label="aggregate (label: weeks above α)")
    b.axvline(1, color="crimson", ls="--", lw=1)
    b.set_xlabel("mean realized risk / α")
    b.set_ylabel("nDCG@20")
    b.set_title("Aggregate monotonization: utility back, weekly misses up")
    b.legend(fontsize=8, loc="upper left")
    b.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / "fig_conservativeness.png", dpi=130)


if __name__ == "__main__":
    main()
