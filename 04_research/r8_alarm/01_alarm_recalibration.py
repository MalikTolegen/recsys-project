"""R8: recalibrate only when an alarm fires, instead of every week.

Weekly redeployment as in 03_temporal_drift/10_corrections.py: at the end of window t the labels of t
are in, a threshold is chosen with data up to t and served on the next window. What changes is WHEN
the threshold is recalibrated. Every recalibration uses our main rule, recency-weighted CRC on
windows t-3..t with weights 0.5^age (R1, F7), so the methods differ only in their schedule.

Methods
  weekly_crc       plain CRC on window t, every week (F7 baseline)
  weekly_recency   recency CRC every week (F7 main method; recalibrates 100% of weeks)
  frozen           recency CRC once at the start, never again (the cost of not recalibrating)
  every_m{2,4}     recency CRC every m weeks (a fixed schedule with the same budget as an alarm)
  alarm_harm_c{c}  harm-rate monitor (F15): recalibrate when the unfiltered harm rate of window t
                   differs from that of the windows the threshold was calibrated on by more than a
                   relative c, in either direction. Label-based, one number per week, no test.
  alarm_risk_k{k}  risk monitor: a week-level change detector (tcrc.highprob.RiskDetector, a
                   Shiryaev-Roberts e-detector) on the served lists' realized losses at the deployed
                   threshold; recalibrate when it rejects H: risk <= k * alpha. It restarts its bet
                   every week, so a recent rise is not diluted by older safe weeks (the first
                   version pooled all weeks since the last recalibration and never fired; LOG
                   2026-11-04). Under H, P(any false alarm over the evaluation horizon) <= 0.1.
                   k < 1 fires before the promise is broken, while margin is left.
Matched-risk reference
  ref_s{s}         recency CRC every week, calibrated to s * alpha (s in REF_SCALES). These points
                   trace the weekly method's risk-utility curve; summary column ndcg_vs_ref is a
                   method's nDCG minus that curve's nDCG at the same mean risk (interpolated), so a
                   method cannot look better just by spending more of the safety margin (F10).
All schedules start at the same deployment (recency CRC at the end of the last tuning window), and
c and k are fixed before looking at the evaluation weeks (sensitivity, not tuning; see R1).

Evaluation windows as in 03/10: Yambda served weeks 18-42, KuaiRand served windows 2-7.
Remove strategy only (Replace has the open issue in the roadmap).

usage: python 04_research/r8_alarm/01_alarm_recalibration.py   (~3 min)
Writes outputs/alarm_{rows,summary}.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.crc import crc_index
from tcrc.evaluate import WC
from tcrc.highprob import RiskDetector
from tcrc.paths import PROCESSED

OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(parents=True, exist_ok=True)
RHOS = (0.25, 0.5, 0.75)
POOL, DECAY = 4, 0.5                 # recency CRC, fixed in R1
HARM_C = (0.1, 0.2, 0.3)
RISK_K = (0.8, 0.9, 1.0)
DELTA_ALARM = 0.1
EVERY_M = (2, 4)
REF_SCALES = (0.8, 0.9, 1.0, 1.1, 1.2, 1.35, 1.5, 1.75, 2.0)


class Schedule:
    """One method's state: deployed grid index, when it was calibrated, and its monitor."""

    def __init__(self, name, kind, param=None, horizon=None):
        self.name, self.kind, self.param, self.horizon = name, kind, param, horizon
        self.g = None                # deployed grid index
        self.cal_t = None            # window at the end of which it was last recalibrated
        self.ref_harm = None         # unfiltered harm rate of the calibration windows
        self.detector = None         # risk alarm, restarted at every recalibration

    def wants_recal(self, t, wc, alpha, order):
        """Decide at the end of window t (labels of t available, t was served with self.g)."""
        if self.kind in ("weekly_crc", "weekly_recency", "ref"):
            return True
        if self.kind == "frozen":
            return False
        if self.kind == "every":
            return (t - self.cal_t) >= self.param
        rows = order[t]
        if self.kind == "harm":
            harm = wc.loss[rows, 0].mean()
            return abs(harm / self.ref_harm - 1) > self.param if self.ref_harm > 0 else harm > 0
        if self.kind == "risk":
            return self.detector.update(wc.loss[rows, self.g])
        raise ValueError(self.kind)

    def recalibrate(self, t, wc, wins, alpha):
        if self.kind == "weekly_crc":
            r = wc.rows(t)
            self.g = int(crc_index(wc.loss[r], alpha)[0])
        else:
            a = alpha * self.param if self.kind == "ref" else alpha
            pool = np.isin(wc.win, [s for s in wins if t - (POOL - 1) <= s <= t])
            self.g = int(crc_index(wc.loss[pool], a, sample_weights=DECAY ** (t - wc.win[pool]))[0])
            self.ref_harm = wc.loss[pool, 0].mean()
        self.cal_t = t
        if self.kind == "risk":
            self.detector = RiskDetector(self.param * alpha, horizon=self.horizon, delta=DELTA_ALARM)


def schedules(horizon):
    out = [Schedule("weekly_crc", "weekly_crc"), Schedule("weekly_recency", "weekly_recency"),
           Schedule("frozen", "frozen")]
    out += [Schedule(f"every_m{m}", "every", m) for m in EVERY_M]
    out += [Schedule(f"alarm_harm_c{c:g}", "harm", c) for c in HARM_C]
    out += [Schedule(f"alarm_risk_k{k:g}", "risk", k, horizon) for k in RISK_K]
    out += [Schedule(f"ref_s{s:g}", "ref", s) for s in REF_SCALES]
    return out


def evaluate(wc, dataset, run, first_eval, seed=0):
    wins = list(wc.windows)
    base0 = wc.loss[wc.rows(wins[0]), 0].mean()
    rng = np.random.default_rng(seed)
    order = {w: rng.permutation(np.nonzero(wc.rows(w))[0]) for w in wins}   # list order for the monitor
    start = max(w for w in wins if w < first_eval)
    horizon = sum(1 for w in wins if w >= first_eval)                   # served evaluation windows
    rows = []
    for rho in RHOS:
        alpha = (1 - rho) * base0
        for s in schedules(horizon):
            s.recalibrate(start, wc, wins, alpha)
            for j, t in enumerate(wins[:-1]):
                if t < start:
                    continue
                recal = False
                if t > start:                                   # t was served by this schedule
                    recal = s.wants_recal(t, wc, alpha, order)
                    if recal:
                        s.recalibrate(t, wc, wins, alpha)
                v = wins[j + 1]
                m = wc.metrics(wc.rows(v), s.g)
                rows.append({"dataset": dataset, "run": run, "rho": rho, "alpha": alpha, "method": s.name,
                             "window": int(v), "g": s.g, "recal": recal, "age": int(v - s.cal_t),
                             "r": m["loss"] / alpha, "ndcg": m["ndcg"], "recall": m["recall"],
                             "size": m["size"]})
    return rows


def summarize(df):
    out = []
    for key, d in df.groupby(["dataset", "rho", "method"]):
        out.append(dict(zip(["dataset", "rho", "method"], key), windows=len(d),
                        mean_risk_over_alpha=d.r.mean(), share_above_alpha=(d.r > 1).mean(),
                        worst_risk_over_alpha=d.r.max(), ndcg=d.ndcg.mean(), recall=d.recall.mean(),
                        recal_rate=d.recal.mean(), mean_age=d.age.mean()))
    s = pd.DataFrame(out)
    s["ndcg_vs_ref"] = np.nan
    for key, d in s.groupby(["dataset", "rho"]):
        ref = d[d.method.str.startswith("ref_")].sort_values("mean_risk_over_alpha")
        x, y = ref.mean_risk_over_alpha.to_numpy(), ref.ndcg.to_numpy()
        y = np.maximum.accumulate(y)                     # the curve is non-decreasing in risk
        inside = d.mean_risk_over_alpha.between(x.min(), x.max())
        idx = d.index[inside & ~d.method.str.startswith("ref_")]
        s.loc[idx, "ndcg_vs_ref"] = s.loc[idx, "ndcg"] - np.interp(s.loc[idx, "mean_risk_over_alpha"], x, y)
    return s


def main():
    rows = []
    for events in ("rec", "organic"):
        path = PROCESSED / "yambda" / "curves" / f"{events}_remove.npz"
        if path.exists():
            rows += evaluate(WC.load(path), f"yambda-{events}", 0, first_eval=18)
            print(f"yambda-{events} done", flush=True)
    for run in range(10):
        path = PROCESSED / "kuairand" / "curves" / f"run{run}_remove.npz"
        if path.exists():
            rows += evaluate(WC.load(path), "kuairand", run, first_eval=2, seed=run)
    print("kuairand done", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "alarm_rows.csv", index=False)
    s = summarize(df)
    s.to_csv(OUT / "alarm_summary.csv", index=False)
    show = s[(s.rho == 0.5) & ~s.method.str.startswith("ref_")].copy()
    show["cell"] = (show.mean_risk_over_alpha.round(2).astype(str) + " | "
                    + (100 * show.share_above_alpha).round(0).astype(int).astype(str) + "% | "
                    + show.ndcg.round(3).astype(str) + " (" + show.ndcg_vs_ref.round(3).astype(str)
                    + " vs ref) | recal "
                    + (100 * show.recal_rate).round(0).astype(int).astype(str) + "%")
    print("\n50% reduction: mean risk/alpha | weeks above alpha | nDCG@20 (minus the weekly curve at the same"
          " risk) | weeks recalibrated")
    print(show.pivot(index="method", columns="dataset", values="cell").to_string())


if __name__ == "__main__":
    main()
