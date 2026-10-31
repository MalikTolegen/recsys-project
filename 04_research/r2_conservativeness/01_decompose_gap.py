"""R2: where does CRC's safety margin go? Split alpha - realized risk into four parts.

Plain CRC on n lists picks the first grid index g with
    adj(g) = n/(n+1) * M_cal(g) + B/(n+1) <= alpha,
where M is the per-list monotonized loss (max over larger thresholds) and R the raw loss that
is actually served. Then, exactly,

    alpha - R_srv(g) = [alpha - adj(g)]                 grid:      the first point that fits
                     + [(B - M_cal(g)) / (n+1)]           finite:    CRC's finite-sample term
                     + [M_cal(g) - R_cal(g)]              monotone:  monotonized vs raw loss
                     + [R_cal(g) - R_srv(g)]              shift:     calibration vs served lists

All parts are reported as a share of alpha. Two settings:
  weekly   calibrate on window t, serve t+1 (03_temporal_drift's plain CRC, served Yambda 18-42,
           KuaiRand 2-7)
  split    exchangeable reference: random halves of the same window (20 repetitions)

usage: python 04_research/r2_conservativeness/01_decompose_gap.py
Writes outputs/gap_{rows,summary}.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.crc import monotonize
from tcrc.evaluate import WC
from tcrc.paths import PROCESSED

OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(parents=True, exist_ok=True)
RHOS = (0.25, 0.5, 0.75)
B = 1.0
PARTS = ("grid", "finite", "monotone", "shift")


def parts(M_cal, R_cal, R_srv_at, alpha):
    """M_cal, R_cal: (n, G) calibration curves; R_srv_at(g): served raw risk at index g."""
    n = len(M_cal)
    m, r = M_cal.mean(0), R_cal.mean(0)
    adj = n / (n + 1) * m + B / (n + 1)
    ok = adj <= alpha
    g = int(ok.argmax()) if ok.any() else len(adj) - 1
    srv = R_srv_at(g)
    out = {"g": g, "n": n, "realized": srv / alpha,
           "grid": (alpha - adj[g]) / alpha, "finite": (B - m[g]) / (n + 1) / alpha,
           "monotone": (m[g] - r[g]) / alpha, "shift": (r[g] - srv) / alpha,
           # what a perfectly fine grid would leave: the largest feasible adj value is alpha
           "adj_prev": adj[g - 1] / alpha if g > 0 else np.nan}
    assert abs(1 - out["realized"] - sum(out[p] for p in PARTS)) < 1e-9
    return out


def evaluate(wc, dataset, run, first_eval, seed=0):
    rng = np.random.default_rng(seed)
    wins = wc.windows
    M = monotonize(wc.loss)
    base0 = wc.loss[wc.rows(wins[0]), 0].mean()
    rows = []
    for rho in RHOS:
        alpha = (1 - rho) * base0
        for j, t in enumerate(wins[:-1]):
            v = wins[j + 1]
            if v < first_eval:
                continue
            c, s = np.nonzero(wc.rows(t))[0], np.nonzero(wc.rows(v))[0]
            p = parts(M[c], wc.loss[c], lambda g: wc.loss[s, g].mean(), alpha)
            rows.append({"dataset": dataset, "run": run, "rho": rho, "setting": "weekly", "window": int(v), **p})
            for rep in range(20):
                perm = rng.permutation(s)
                a, b = perm[: len(s) // 2], perm[len(s) // 2:]
                p = parts(M[a], wc.loss[a], lambda g: wc.loss[b, g].mean(), alpha)
                rows.append({"dataset": dataset, "run": run, "rho": rho, "setting": "split",
                             "window": int(v), "rep": rep, **p})
    return rows


def main():
    rows = []
    for events in ("rec", "organic"):
        rows += evaluate(WC.load(PROCESSED / "yambda" / "curves" / f"{events}_remove.npz"),
                         f"yambda-{events}", 0, first_eval=18)
    for run in range(10):
        rows += evaluate(WC.load(PROCESSED / "kuairand" / "curves" / f"run{run}_remove.npz"),
                         "kuairand", run, first_eval=2, seed=run)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "gap_rows.csv", index=False)
    s = (df.groupby(["dataset", "rho", "setting"])[["realized", *PARTS, "n"]].mean().reset_index())
    s.to_csv(OUT / "gap_summary.csv", index=False)
    print(s.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
