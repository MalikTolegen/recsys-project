"""R8 figure: what each schedule buys per recalibration, weekly redeployment, 50% reduction.

Top row: nDCG@20 against the share of weeks recalibrated. Bottom row: share of weeks above alpha.
A good alarm sits left of the weekly methods (fewer recalibrations) without rising in the bottom row.

usage: python 04_research/r8_alarm/02_figure.py   (after 01)
Writes outputs/fig_alarm.png
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

OUT = Path(__file__).resolve().parent / "outputs"
DATASETS = (("yambda-rec", "Yambda rec"), ("yambda-organic", "Yambda organic"), ("kuairand", "KuaiRand"))
STYLE = {  # prefix: label, colour, marker
    "weekly_crc": ("CRC every week", "#4C72B0", "o"),
    "weekly_recency": ("recency CRC every week (F7)", "#4C72B0", "D"),
    "frozen": ("frozen (never recalibrate)", "#7F7F7F", "X"),
    "every_m": ("fixed schedule, every m weeks", "#55A868", "s"),
    "alarm_harm": ("harm-rate alarm, c", "#DD8452", "^"),
    "alarm_risk": ("risk alarm, k · α", "#C44E52", "v"),
}


def style(method):
    for p, st in STYLE.items():
        if method.startswith(p):
            return p, st
    return method, (method, "black", ".")


def main():
    s = pd.read_csv(OUT / "alarm_summary.csv")
    s = s[s.rho == 0.5]
    fig, axes = plt.subplots(2, 3, figsize=(16, 8), sharex=True)
    for col, (ds, title) in enumerate(DATASETS):
        d = s[s.dataset == ds]
        seen = set()
        for _, r in d.iterrows():
            p, (label, c, mk) = style(r.method)
            lab = None if p in seen else label
            seen.add(p)
            x = 100 * r.recal_rate
            axes[0, col].scatter(x, r.ndcg, color=c, marker=mk, s=60, label=lab, zorder=3)
            axes[1, col].scatter(x, 100 * r.share_above_alpha, color=c, marker=mk, s=60, zorder=3)
            tag = r.method.split("_")[-1]
            if p in ("every_m", "alarm_harm", "alarm_risk"):
                axes[0, col].annotate(tag, (x, r.ndcg), fontsize=7, xytext=(4, 2), textcoords="offset points")
        axes[0, col].set_title(f"{title}, 50% reduction")
        axes[0, col].set_ylabel("nDCG@20")
        axes[1, col].set_ylabel("weeks above α (%)")
        axes[1, col].set_xlabel("weeks recalibrated (%)")
        for ax in axes[:, col]:
            ax.grid(alpha=0.3)
    axes[0, 0].legend(fontsize=7.5, loc="best")
    fig.suptitle("R8: recalibrating on alarm instead of every week", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / "fig_alarm.png", dpi=130)


if __name__ == "__main__":
    main()
