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
  alarm_risk_k{k}  risk monitor: the served lists' realized losses at the deployed threshold since
                   the last recalibration form one stream; recalibrate when an anytime-valid betting
                   test (tcrc.highprob.exceed_alarm, delta_alarm = 0.1) rejects H: risk <= k * alpha.
                   Under H the test raises a false alarm with probability <= 0.1 over the whole
                   deployment. k < 1 fires before the promise is broken, while margin is left.
All schedules start at the same deployment (recency CRC at the end of the last tuning window), and
c and k are fixed before looking at the evaluation weeks (sensitivity, not tuning; see R1).

Evaluation windows as in 03/10: Yambda served weeks 18-42, KuaiRand served windows 2-7.
Remove strategy only (Replace has the open issue in the roadmap).

usage: python 04_research/r8_alarm/01_alarm_recalibration.py   (~2 min)
Writes outputs/alarm_{rows,summary}.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.crc import crc_index
from tcrc.evaluate import WC
from tcrc.highprob import exceed_alarm
from tcrc.paths import PROCESSED

OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(parents=True, exist_ok=True)
RHOS = (0.25, 0.5, 0.75)
POOL, DECAY = 4, 0.5                 # recency CRC, fixed in R1
HARM_C = (0.1, 0.2, 0.3)
RISK_K = (0.8, 0.9, 1.0)
DELTA_ALARM = 0.1
EVERY_M = (2, 4)


class Schedule:
    """One method's state: deployed grid index, when it was calibrated, and its monitor."""

    def __init__(self, name, kind, param=None):
        self.name, self.kind, self.param = name, kind, param
        self.g = None                # deployed grid index
        self.cal_t = None            # window at the end of which it was last recalibrated
        self.ref_harm = None         # unfiltered harm rate of the calibration windows
        self.stream = []             # served losses at g since the last recalibration (risk alarm)

    def wants_recal(self, t, wc, alpha, order):
        """Decide at the end of window t (labels of t available, t was served with self.g)."""
        if self.kind in ("weekly_crc", "weekly_recency"):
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
            self.stream.append(wc.loss[rows, self.g])
            return exceed_alarm(np.concatenate(self.stream), self.param * alpha, DELTA_ALARM)[0]
        raise ValueError(self.kind)

    def recalibrate(self, t, wc, wins, alpha):
        if self.kind == "weekly_crc":
            r = wc.rows(t)
            self.g = int(crc_index(wc.loss[r], alpha)[0])
        else:
            pool = np.isin(wc.win, [s for s in wins if t - (POOL - 1) <= s <= t])
            self.g = int(crc_index(wc.loss[pool], alpha, sample_weights=DECAY ** (t - wc.win[pool]))[0])
            self.ref_harm = wc.loss[pool, 0].mean()
        self.cal_t = t
        self.stream = []


def schedules():
    out = [Schedule("weekly_crc", "weekly_crc"), Schedule("weekly_recency", "weekly_recency"),
           Schedule("frozen", "frozen")]
    out += [Schedule(f"every_m{m}", "every", m) for m in EVERY_M]
    out += [Schedule(f"alarm_harm_c{c:g}", "harm", c) for c in HARM_C]
    out += [Schedule(f"alarm_risk_k{k:g}", "risk", k) for k in RISK_K]
    return out


def evaluate(wc, dataset, run, first_eval, seed=0):
    wins = list(wc.windows)
    base0 = wc.loss[wc.rows(wins[0]), 0].mean()
    rng = np.random.default_rng(seed)
    order = {w: rng.permutation(np.nonzero(wc.rows(w))[0]) for w in wins}   # list order for the monitor
    start = max(w for w in wins if w < first_eval)
    rows = []
    for rho in RHOS:
        alpha = (1 - rho) * base0
        for s in schedules():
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
    return pd.DataFrame(out)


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
    show = s[s.rho == 0.5].copy()
    show["cell"] = (show.mean_risk_over_alpha.round(2).astype(str) + " | "
                    + (100 * show.share_above_alpha).round(0).astype(int).astype(str) + "% | "
                    + show.ndcg.round(3).astype(str) + " | recal "
                    + (100 * show.recal_rate).round(0).astype(int).astype(str) + "%")
    print("\n50% reduction: mean risk/alpha | weeks above alpha | nDCG@20 | weeks recalibrated")
    print(show.pivot(index="method", columns="dataset", values="cell").to_string())


if __name__ == "__main__":
    main()
