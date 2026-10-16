"""Figures of the temporal-drift experiments, from 03_temporal_drift/outputs/*_summary.csv.

usage: python 03_temporal_drift/11_figures.py
-> 03_temporal_drift/outputs/fig_temporal.png  (drift penalty vs calibration age, from 09)
   03_temporal_drift/outputs/fig_corrections.png (risk vs nDCG of each recalibration method, from 10)
"""
import matplotlib.pyplot as plt
import pandas as pd

from tcrc.paths import OUT_TEMPORAL

RES = OUT_TEMPORAL
SLOTS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]
TEXT, TEXT_2, SURFACE, GRID, BAD = "#0b0b0b", "#52514e", "#fcfcfb", "#e4e3df", "#f3d9d6"
plt.rcParams.update({"font.size": 8.5, "axes.edgecolor": TEXT_2, "axes.labelcolor": TEXT,
                     "xtick.color": TEXT_2, "ytick.color": TEXT_2, "text.color": TEXT})


def style(ax, title):
    ax.set_facecolor(SURFACE)
    ax.grid(color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.set_title(title, loc="left", fontsize=9)


def fig_temporal():
    s = pd.read_csv(RES / "temporal_summary.csv")
    panels = [("yambda-rec", "remove", "weeks"), ("yambda-organic", "remove", "weeks"),
              ("kuairand", "remove", "4-day windows")]
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.7), facecolor=SURFACE, sharey=True)
    for ax, (ds, st, unit) in zip(axes, panels):
        style(ax, f"{ds}, {st}: drift penalty vs calibration age")
        for rho, color in zip((0.25, 0.5, 0.75), SLOTS):
            g = s[(s.dataset == ds) & (s.strategy == st) & (s.rho == rho)].sort_values("h")
            ax.fill_between(g.h, 100 * g.pen_lo, 100 * g.pen_hi, color=color, alpha=0.15, lw=0)
            ax.plot(g.h, 100 * g.drift_penalty, color=color, lw=2, marker="o", ms=3,
                    label=f"target: {int(rho * 100)}% reduction")
        ax.axhline(0, color=TEXT, lw=1)
        ax.set_xlabel(f"calibration age h ({unit})")
    axes[0].set_ylabel("temporal - exchangeable excess (% of alpha)")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(RES / "fig_temporal.png", dpi=160, facecolor=SURFACE)


def fig_corrections():
    s = pd.read_csv(RES / "corrections_summary.csv")
    methods = ["crc", "tors_w1.2", "tors_w2", "tors_w3", "lagged", "recency", "rrc", "oracle"]
    panels = [("yambda-rec", "remove", 0.5), ("yambda-rec", "remove", 0.75), ("yambda-organic", "remove", 0.5),
              ("kuairand", "remove", 0.5)]
    fig, axes = plt.subplots(1, 4, figsize=(13, 3.8), facecolor=SURFACE)
    for ax, (ds, st, rho) in zip(axes, panels):
        style(ax, f"{ds}, {st}, {int(rho * 100)}% reduction")
        ax.axvspan(1.0, 10, color=BAD, alpha=0.5, lw=0, zorder=0)
        g = s[(s.dataset == ds) & (s.strategy == st) & (s.rho == rho)].set_index("method")
        xs = []
        for m, color in zip(methods, SLOTS):
            if m in g.index:
                ax.scatter(g.loc[m, "mean_risk_over_alpha"], g.loc[m, "ndcg"], s=40, color=color,
                           edgecolor=SURFACE, linewidth=1.5, zorder=3, label=m)
                xs.append(g.loc[m, "mean_risk_over_alpha"])
        ax.set_xlim(0, max(1.3, max(xs) * 1.1))
        ax.set_xlabel("mean realized risk / alpha (served windows)")
    axes[0].set_ylabel("mean nDCG@20")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=8, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(RES / "fig_corrections.png", dpi=160, facecolor=SURFACE)


if __name__ == "__main__":
    for f in (fig_temporal, fig_corrections):
        try:
            f()
            print("ok", f.__name__)
        except FileNotFoundError as e:
            print("skip", f.__name__, e)
