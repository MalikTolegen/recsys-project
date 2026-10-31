"""R3: how far apart are two windows? A classifier lower bound on total variation (TV).

The CRC drift bound (CRC paper, Prop. 3; non-exchangeable CRC) charges B * TV between the
calibration and served distributions. CRC only sees each list through its curves, so we
estimate TV between the distributions of list curves of window t and window v = t + h.

A classifier that tells t-lists from v-lists with balanced held-out accuracy acc certifies
TV >= 2 acc - 1 (its decision region is an event whose probability differs by that much).
Two feature sets:
  size   items served at 25 thresholds (needs only the harm scores: label-free)
  loss   size + flagged items served at the same thresholds (needs the served window's labels)
Classifier noise is removed by subtracting the same-window value (random halves of v).

Pairs match 03_temporal_drift/09_temporal_validity.py: Yambda t = 13..41, h = 1..12; KuaiRand
t = 0..6, every later window, 10 runs. Remove strategy.

usage: python 04_research/r3_drift_proxy/01_drift_distance.py   (~10 min)
Writes outputs/distance_rows.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import balanced_accuracy_score
from sklearn.model_selection import StratifiedKFold

from tcrc.evaluate import WC
from tcrc.paths import PROCESSED

OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(parents=True, exist_ok=True)
N_POINTS = 25
MAX_H = 12
NULL_REPS = 3


def features(wc):
    cols = np.unique(np.linspace(0, wc.loss.shape[1] - 1, N_POINTS).round().astype(int))
    size = wc.size[:, cols]
    flagged = wc.loss[:, cols] * 20
    return {"size": size, "loss": np.hstack([size, flagged])}


def tv_lower_bound(Xa, Xb, rng):
    """2 * balanced accuracy - 1 of a 2-fold cross-fitted classifier (equal class sizes)."""
    n = min(len(Xa), len(Xb))
    Xa, Xb = Xa[rng.permutation(len(Xa))[:n]], Xb[rng.permutation(len(Xb))[:n]]
    X, y = np.vstack([Xa, Xb]), np.r_[np.zeros(n), np.ones(n)]
    pred = np.empty(len(y))
    for tr, te in StratifiedKFold(2, shuffle=True, random_state=int(rng.integers(1 << 30))).split(X, y):
        clf = HistGradientBoostingClassifier(max_iter=60, max_depth=3, learning_rate=0.1)
        pred[te] = clf.fit(X[tr], y[tr]).predict(X[te])
    return 2 * balanced_accuracy_score(y, pred) - 1


def distances(wc, dataset, run, seed=0):
    rng = np.random.default_rng(seed)
    F = features(wc)
    wins = wc.windows
    null = {}
    for v in wins:
        idx = np.nonzero(wc.rows(v))[0]
        vals = {k: [] for k in F}
        for _ in range(NULL_REPS):
            p = rng.permutation(idx)
            a, b = p[: len(p) // 2], p[len(p) // 2:]
            for k, X in F.items():
                vals[k].append(tv_lower_bound(X[a], X[b], rng))
        null[v] = {k: float(np.mean(x)) for k, x in vals.items()}
    rows = []
    for t in wins:
        for v in wins[(wins > t) & (wins <= t + MAX_H)]:
            a, b = wc.rows(t), wc.rows(v)
            row = {"dataset": dataset, "run": run, "t": int(t), "h": int(v - t),
                   "base_cal": wc.loss[a, 0].mean(), "base_test": wc.loss[b, 0].mean()}
            for k, X in F.items():
                raw = tv_lower_bound(X[a], X[b], rng)
                row[f"tv_{k}_raw"] = raw
                row[f"tv_{k}"] = raw - null[v][k]
            rows.append(row)
    return rows


def main():
    rows = []
    for events in ("rec", "organic"):
        rows += distances(WC.load(PROCESSED / "yambda" / "curves" / f"{events}_remove.npz"),
                          f"yambda-{events}", 0)
        print(f"yambda-{events} done", flush=True)
    for run in range(10):
        rows += distances(WC.load(PROCESSED / "kuairand" / "curves" / f"run{run}_remove.npz"),
                          "kuairand", run, seed=run)
    print("kuairand done", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "distance_rows.csv", index=False)
    print(df.groupby(["dataset", "h"])[["tv_size", "tv_loss"]].mean().round(3).to_string())


if __name__ == "__main__":
    main()
