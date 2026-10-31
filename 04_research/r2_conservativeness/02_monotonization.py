"""R2: how much utility does per-list monotonization cost, and is aggregate monotonization safe?

Three calibration rules (tcrc.crc.crc_index, monotone=...):
  list       monotonize each list's loss curve (CRC paper, Cor. 1); finite-sample guarantee
  aggregate  monotonize the adjusted mean risk (CRC paper, App. A); asymptotic guarantee only
  raw        first grid point meeting the bound (the authors' released code); no guarantee
each with two calibration pools: the last window, and R1's recency pool (4 windows, 0.5^age).

Settings
  weekly   calibrate on data up to window t, serve t+1 (served Yambda 18-42, KuaiRand 2-7)
  split    exchangeable check of validity: within a served window, calibrate on n_cal random
           lists and test on the remaining ones (50 repetitions; n_cal = half, and 600)

usage: python 04_research/r2_conservativeness/02_monotonization.py
Writes outputs/mono_{rows,summary}.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.crc import crc_index
from tcrc.evaluate import WC
from tcrc.paths import PROCESSED

OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(parents=True, exist_ok=True)
RHOS = (0.25, 0.5, 0.75)
RULES = {"list": True, "aggregate": "aggregate", "raw": False}
REPS = 50


def evaluate(wc, dataset, run, first_eval, seed=0):
    rng = np.random.default_rng(seed)
    wins = wc.windows
    base0 = wc.loss[wc.rows(wins[0]), 0].mean()
    alphas = np.array([(1 - r) * base0 for r in RHOS])
    rows = []
    for j, t in enumerate(wins[:-1]):
        v = wins[j + 1]
        if v < first_eval:
            continue
        rv = wc.rows(v)
        last = wc.rows(t)
        pool = (wc.win <= t) & (wc.win >= t - 3)
        pools = {"last": (wc.loss[last], None), "recency": (wc.loss[pool], 0.5 ** (t - wc.win[pool]))}
        for pname, (L, w) in pools.items():
            for rule, mono in RULES.items():
                gs = crc_index(L, alphas, sample_weights=w, monotone=mono)
                for rho, alpha, g in zip(RHOS, alphas, gs):
                    m = wc.metrics(rv, g)
                    rows.append({"dataset": dataset, "run": run, "setting": "weekly", "pool": pname,
                                 "rule": rule, "rho": rho, "window": int(v), "g": int(g),
                                 "r": m["loss"] / alpha, "ndcg": m["ndcg"], "recall": m["recall"],
                                 "size": m["size"]})
        idx = np.nonzero(rv)[0]
        for n_cal in ("half", 600):
            k = len(idx) // 2 if n_cal == "half" else min(600, len(idx) // 2)
            for rep in range(REPS):
                perm = rng.permutation(idx)
                a, b = perm[:k], perm[k:]
                for rule, mono in RULES.items():
                    gs = crc_index(wc.loss[a], alphas, monotone=mono)
                    for rho, alpha, g in zip(RHOS, alphas, gs):
                        rows.append({"dataset": dataset, "run": run, "setting": f"split_{n_cal}",
                                     "pool": "same", "rule": rule, "rho": rho, "window": int(v),
                                     "rep": rep, "g": int(g), "r": wc.loss[b, g].mean() / alpha,
                                     "ndcg": wc.ndcg[b, g].mean(), "recall": np.nan, "size": np.nan})
    return rows


def summarize(df):
    out = []
    for key, d in df.groupby(["dataset", "setting", "pool", "rule", "rho"]):
        # per-window mean first, so every window counts once in the split settings
        per_w = d.groupby(["run", "window"]).agg(r=("r", "mean"), ndcg=("ndcg", "mean"))
        out.append(dict(zip(["dataset", "setting", "pool", "rule", "rho"], key),
                        n=len(d), mean_risk_over_alpha=d.r.mean(),
                        se=d.r.std() / np.sqrt(len(d)),
                        share_above_alpha=(d.r > 1).mean(),
                        share_windows_mean_above_alpha=(per_w.r > 1).mean(),
                        ndcg=d.ndcg.mean()))
    return pd.DataFrame(out)


def main():
    rows = []
    for events in ("rec", "organic"):
        rows += evaluate(WC.load(PROCESSED / "yambda" / "curves" / f"{events}_remove.npz"),
                         f"yambda-{events}", 0, first_eval=18)
        print(f"yambda-{events} done", flush=True)
    for run in range(10):
        rows += evaluate(WC.load(PROCESSED / "kuairand" / "curves" / f"run{run}_remove.npz"),
                         "kuairand", run, first_eval=2, seed=run)
    print("kuairand done", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "mono_rows.csv", index=False)
    s = summarize(df)
    s.to_csv(OUT / "mono_summary.csv", index=False)
    print(s[s.rho == 0.5].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
