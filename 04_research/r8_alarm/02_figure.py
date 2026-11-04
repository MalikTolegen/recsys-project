"""R8 figure, weekly redeployment, 50% reduction.

Top row: nDCG@20 against mean realized risk / alpha. The grey line is recency CRC recalibrated every
week at scaled targets (the ref_s* points): a schedule above the line keeps better lists than weekly
recalibration at the same risk, one on the line just spends margin (F10).
Bottom row: share of weeks above alpha against the share of weeks recalibrated. A good alarm sits far
left of the weekly methods without rising.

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
    "alarm_risk": ("risk alarm (e-detector), k · α", "#C44E52", "v"),
}


def style(method):
    for p, st in STYLE.items():
        if method.startswith(p):
            return p, st
    return None, None


def main():
    s = pd.read_csv(OUT / "alarm_summary.csv")
    s = s[s.rho == 0.5]
    fig, axes = plt.subplots(2, 3, figsize=(16, 8))
    for col, (ds, title) in enumerate(DATASETS):
        d = s[s.dataset == ds]
        ref = d[d.method.str.startswith("ref_")].sort_values("mean_risk_over_alpha")
        axes[0, col].plot(ref.mean_risk_over_alpha, ref.ndcg, color="#BBBBBB", lw=2, zorder=1,
                          label="weekly recency CRC at scaled targets")
        axes[0, col].axvline(1, color="crimson", ls="--", lw=1)
        seen = set()
        for _, r in d.iterrows():
            p, st = style(r.method)
            if p is None:
                continue
            label, c, mk = st
            lab = None if p in seen else label
            seen.add(p)
            axes[0, col].scatter(r.mean_risk_over_alpha, r.ndcg, color=c, marker=mk, s=60, label=lab, zorder=3)
            axes[1, col].scatter(100 * r.recal_rate, 100 * r.share_above_alpha, color=c, marker=mk, s=60, zorder=3)
            if p in ("every_m", "alarm_harm", "alarm_risk"):
                tag = r.method.split("_")[-1]
                axes[0, col].annotate(tag, (r.mean_risk_over_alpha, r.ndcg), fontsize=7, xytext=(4, 2),
                                      textcoords="offset points")
                axes[1, col].annotate(tag, (100 * r.recal_rate, 100 * r.share_above_alpha), fontsize=7,
                                      xytext=(4, 2), textcoords="offset points")
        axes[0, col].set_title(f"{title}, 50% reduction")
        axes[0, col].set_xlabel("mean realized risk / α")
        axes[0, col].set_ylabel("nDCG@20")
        axes[1, col].set_xlabel("weeks recalibrated (%)")
        axes[1, col].set_ylabel("weeks above α (%)")
        for ax in axes[:, col]:
            ax.grid(alpha=0.3)
    axes[0, 0].legend(fontsize=7.5, loc="best")
    fig.suptitle("R8: recalibrating on alarm instead of every week", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / "fig_alarm.png", dpi=130)


if __name__ == "__main__":
    main()
