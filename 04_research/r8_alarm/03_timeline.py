"""R8 timeline figure: when does the risk alarm fire, compared with when the promise breaks?

Weekly realized risk / alpha on Yambda-rec at 75% reduction (the one setting where never recalibrating
breaks the promise), for the frozen threshold, the risk alarm (k = 0.8), recalibration every 4 weeks
and every week. The alarm is checked at the end of each week; a triangle marks the last week before it
fired (still served with the old threshold) and a dotted line the moment the threshold is reset.

usage: python 04_research/r8_alarm/03_timeline.py   (after 01; reads outputs/alarm_rows.csv)
Writes outputs/fig_alarm_timeline.png
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

OUT = Path(__file__).resolve().parent / "outputs"
DATASET, RHO, ALARM = "yambda-rec", 0.75, "alarm_risk_k0.8"
LINES = (("frozen", "never recalibrate", "#7F7F7F", "-"),
         (ALARM, "recalibrate on risk alarm (k = 0.8; same as never until it fires)", "#C44E52", "-"),
         ("every_m4", "recalibrate every 4 weeks", "#55A868", "--"),
         ("weekly_recency", "recalibrate every week", "#4C72B0", ":"))


def main(rows=OUT / "alarm_rows.csv", out=OUT / "fig_alarm_timeline.png"):
    r = pd.read_csv(rows)
    d = r[(r.dataset == DATASET) & (r.rho == RHO)]
    fig, ax = plt.subplots(figsize=(9, 4))
    for method, label, c, ls in LINES:
        m = d[d.method == method].sort_values("window")
        if method == ALARM:                      # identical to frozen until the first alarm: draw from there
            first = m.loc[m.recal, "window"].min()
            m = m[m.window >= first - 1] if pd.notna(first) else m.iloc[:0]
        ax.plot(m.window, m.r, color=c, ls=ls, lw=2, label=label)
        if method == ALARM:
            frozen = d[d.method == "frozen"].set_index("window").r
            for k, w in enumerate(m.loc[m.recal, "window"]):           # recal=True on the first new week
                ax.scatter(w - 1, frozen.get(w - 1), color=c, marker="v", s=90, zorder=4,
                           label="alarm fires (end of this week)" if k == 0 else None)
                ax.axvline(w - 0.5, color=c, ls=":", lw=1)
                ax.text(w - 0.4, 0.42, "threshold reset", color=c,
                        fontsize=8, rotation=90, va="bottom")
    ax.axhline(1, color="crimson", lw=1)
    ax.text(d.window.max(), 1.01, "promise (α) ", color="crimson", fontsize=8, va="bottom", ha="right")
    ax.set_xlabel("served week")
    ax.set_ylabel("realized risk / α")
    ax.set_title("Yambda rec, 75% reduction: the alarm fires after three weeks above the promise")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="lower left", ncol=2)
    fig.tight_layout()
    fig.savefig(out, dpi=150)


if __name__ == "__main__":
    main(*sys.argv[1:])
