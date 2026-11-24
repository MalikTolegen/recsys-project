"""R14 check 4: a "margin budget" for when a never-recalibrated threshold breaks the promise.

Idea: a threshold starts with a safety margin m0 (realized risk = (1 - m0) alpha) and drift adds d alpha
per week of age (F5's drift penalty grows about linearly with age). Its mean risk then reaches alpha
after about h* = m0 / d weeks. If this holds, F5 (drift rate), F12 (margin) and F19 (when a frozen
threshold breaks) are one mechanism, and R13's shrinking margin at scale predicts earlier breaks.

Test on R8's "frozen" schedule (recency CRC calibrated at week 17, never recalibrated, served weeks 18-42,
age 1-25), for 5 seeds x {rec, organic} x {25, 50, 75%}. Inputs and outcome are measured separately:
  m0            1 - mean risk/alpha of the frozen threshold over its first 4 served weeks
  d             slope through the origin of the seed's drift penalty against age h = 1..12
                (09's paired, size-matched halves; a different measurement from the frozen series)
  predicted     h* = m0 / d
  observed      slope b and crossing age (1 - a) / b of a line r = a + b age fitted to the frozen series
                (ages 1-25), and the first served week with risk above alpha
A crossing beyond the 25 served weeks is reported as "> 25".

usage: python 04_research/r14_review_checks/04_margin_budget.py   (after 04_research/r11_seeds)
Writes outputs/margin_budget.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.paths import PROCESSED

OUT = Path(__file__).resolve().parent / "outputs"
SEEDS = (2026, 1, 2, 3, 4)
HORIZON = 25


def main():
    rows = []
    for seed in SEEDS:
        src = PROCESSED / "yambda" / "seeds" / f"s{seed}" / "rows"
        alarm = pd.read_csv(src / "alarm_rows.csv")
        temp = pd.read_csv(src / "temporal_rows.csv")
        for (ds, rho), f in alarm[alarm.method == "frozen"].groupby(["dataset", "rho"]):
            f = f.sort_values("age")
            pen = temp[(temp.dataset == ds) & (temp.rho == rho) & (temp.strategy == "remove") & (temp.h <= 12)]
            p = pen.groupby("h").penalty.mean()
            h = p.index.to_numpy(float)
            d = float((h * p.to_numpy()).sum() / (h ** 2).sum())
            m0 = 1 - f[f.age <= 4].r.mean()
            b, a = np.polyfit(f.age, f.r, 1)
            above = f[f.r > 1].age
            rows.append({"seed": seed, "dataset": ds, "rho": rho, "m0": m0, "d_per_week": d,
                         "predicted_cross": m0 / d if d > 0 else np.inf, "observed_slope": b,
                         "observed_cross": (1 - a) / b if b > 0 else np.inf,
                         "first_above": int(above.min()) if len(above) else np.nan,
                         "share_above": (f.r > 1).mean()})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "margin_budget.csv", index=False)
    fmt = lambda x: "> 25" if not np.isfinite(x) or x > HORIZON else f"{x:.0f}"
    show = df.copy()
    for c in ("predicted_cross", "observed_cross"):
        show[c] = show[c].map(fmt)
    print(show.round(3).to_string(index=False))
    ok = df[np.isfinite(df.predicted_cross) & np.isfinite(df.observed_cross)]
    print("\nslope agreement, Spearman(d, observed slope):", round(df.d_per_week.corr(df.observed_slope, method="spearman"), 2))
    both = ok[(ok.predicted_cross <= 60) & (ok.observed_cross <= 60)]
    print("crossing agreement, Spearman (both <= 60 weeks, n=%d):" % len(both),
          round(both.predicted_cross.corr(both.observed_cross, method="spearman"), 2))
    inside = (df.predicted_cross <= HORIZON) == (df.first_above.notna())
    print("predicted to cross within 25 weeks vs any week above alpha observed: agree in %d of %d" % (inside.sum(), len(df)))


if __name__ == "__main__":
    main()
