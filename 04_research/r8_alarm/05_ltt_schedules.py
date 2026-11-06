"""R8 addendum: does a monthly schedule also work for the per-week method (LTT, R6)?

F19 found that recalibrating recency CRC every 4 weeks is as safe as every week, because CRC's margin
(realized risk 0.65-0.75α) absorbs a month of drift. Learn-then-Test on the raw loss (R6, F16) keeps
much less margin (0.74α at 50%, and closer to α at 25%), so the same schedule may not be safe for it.

Same setup and schedule logic as 01_alarm_recalibration.py, but every recalibration is LTT
(tcrc.highprob.ltt_index, raw loss, delta = 0.1):
  weekly           LTT on window t, every week (F16)
  every_m{2,4}     LTT on the last window, every 2 or 4 weeks
  frozen           LTT once at the start, never again
  alarm_risk_k{k}  recalibrate when RiskDetector rejects H: risk <= k * alpha (as in 01)
  pool4, grow      LTT every week on the last 4 windows / on every window so far (equal weights)
Yambda rec only: on Yambda organic and KuaiRand, LTT needs more lists than a week has (F17).

usage: python 04_research/r8_alarm/05_ltt_schedules.py   (~3 min)
Writes outputs/ltt_schedule_{rows,summary}.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.evaluate import WC
from tcrc.highprob import RiskDetector, ltt_index
from tcrc.paths import PROCESSED

OUT = Path(__file__).resolve().parent / "outputs"
RHOS = (0.25, 0.5, 0.75)
DELTA_LTT = 0.1
DELTA_ALARM = 0.1
METHODS = ("weekly", "every_m2", "every_m4", "frozen", "alarm_risk_k0.8", "alarm_risk_k1", "pool4", "grow")


def calibrate(wc, wins, t, alpha, method):
    if method == "pool4":
        cal = [s for s in wins if t - 3 <= s <= t]
    elif method == "grow":
        cal = [s for s in wins if s <= t]
    else:
        cal = [t]
    return ltt_index(wc.loss[np.isin(wc.win, cal)], alpha, DELTA_LTT, seed=int(t))


def run(wc, method, alpha, rho, order, start, horizon):
    wins = list(wc.windows)
    g, cal_t = calibrate(wc, wins, start, alpha, method), start
    k = float(method.split("_k")[1]) if method.startswith("alarm") else None
    det = RiskDetector(k * alpha, horizon=horizon, delta=DELTA_ALARM) if k else None
    rows = []
    for j, t in enumerate(wins[:-1]):
        if t < start:
            continue
        recal = False
        if t > start:
            if method in ("weekly", "pool4", "grow"):
                recal = True
            elif method.startswith("every_m"):
                recal = (t - cal_t) >= int(method[len("every_m"):])
            elif det is not None:
                recal = det.update(wc.loss[order[t], g])
            if recal:
                g, cal_t = calibrate(wc, wins, t, alpha, method), t
                if k:
                    det = RiskDetector(k * alpha, horizon=horizon, delta=DELTA_ALARM)
        v = wins[j + 1]
        m = wc.metrics(wc.rows(v), g)
        rows.append({"rho": rho, "method": method, "window": int(v), "g": g, "recal": recal,
                     "age": int(v - cal_t), "r": m["loss"] / alpha, "ndcg": m["ndcg"]})
    return rows


def main():
    wc = WC.load(PROCESSED / "yambda" / "curves" / "rec_remove.npz")
    wins = list(wc.windows)
    base0 = wc.loss[wc.rows(wins[0]), 0].mean()
    rng = np.random.default_rng(0)
    order = {w: rng.permutation(np.nonzero(wc.rows(w))[0]) for w in wins}
    start = max(w for w in wins if w < 18)
    horizon = sum(1 for w in wins if w >= 18)
    rows = []
    for rho in RHOS:
        for method in METHODS:
            rows += run(wc, method, (1 - rho) * base0, rho, order, start, horizon)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "ltt_schedule_rows.csv", index=False)
    s = (df.groupby(["rho", "method"], sort=False)
           .agg(mean_risk_over_alpha=("r", "mean"), share_above_alpha=("r", lambda x: (x > 1).mean()),
                worst_risk_over_alpha=("r", "max"), ndcg=("ndcg", "mean"), recal_rate=("recal", "mean"),
                mean_age=("age", "mean"))
           .reset_index())
    s.to_csv(OUT / "ltt_schedule_summary.csv", index=False)
    print(s.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
