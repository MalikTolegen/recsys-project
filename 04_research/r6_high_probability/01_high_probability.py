"""R6: can a per-week promise replace CRC's average-only promise, and what does it cost?

Methods (all calibrated on the last window, or on the last 4 windows where noted):
  crc_list        plain CRC, per-list monotonized (F7; mean guarantee, finite sample)
  crc_aggregate   CRC with aggregate monotonization (R2; mean guarantee, asymptotic only)
  crc_recency     per-list CRC on 4 windows with weights 0.5^age (R1, our main method)
  rcps            Learn-then-Test on per-list monotonized loss (= RCPS with the WSR bound)
  ltt             Learn-then-Test fixed-sequence on the raw loss (valid for non-monotone loss)
  ltt_pool4       ltt on the last 4 windows, equal weights (more data, no drift correction)
rcps / ltt / ltt_pool4 promise P(risk > alpha) <= delta for each deployment, for delta in
{0.1, 0.2}, under exchangeability.

Settings
  weekly   calibrate on data up to window t, serve t+1 (served Yambda 18-42, KuaiRand 2-7)
  split    exchangeable check: random halves of one served window (50 repetitions). Share of
           repetitions above alpha should be <= delta for the high-probability methods.

usage: python 04_research/r6_high_probability/01_high_probability.py   (~5 min)
Writes outputs/hp_{rows,summary}.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.crc import crc_index
from tcrc.evaluate import WC
from tcrc.highprob import ltt_index
from tcrc.paths import PROCESSED

OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(parents=True, exist_ok=True)
RHOS = (0.25, 0.5, 0.75)
DELTAS = (0.1, 0.2)
REPS = 50


def thresholds(L, alpha, seed, pool=None):
    """Grid index of every method for one calibration set L (pool: (L4, weights) for pooled)."""
    g = {"crc_list": crc_index(L, alpha)[0], "crc_aggregate": crc_index(L, alpha, monotone="aggregate")[0]}
    for d in DELTAS:
        g[f"rcps_d{d:g}"] = ltt_index(L, alpha, d, monotone=True, seed=seed)
        g[f"ltt_d{d:g}"] = ltt_index(L, alpha, d, seed=seed)
    if pool is not None:
        L4, w = pool
        g["crc_recency"] = crc_index(L4, alpha, sample_weights=w)[0]
        for d in DELTAS:
            g[f"ltt_pool4_d{d:g}"] = ltt_index(L4, alpha, d, seed=seed)
    return g


def evaluate(wc, dataset, run, first_eval, seed=0):
    rng = np.random.default_rng(seed)
    wins = wc.windows
    base0 = wc.loss[wc.rows(wins[0]), 0].mean()
    rows = []
    for rho in RHOS:
        alpha = (1 - rho) * base0
        for j, t in enumerate(wins[:-1]):
            v = wins[j + 1]
            if v < first_eval:
                continue
            rv = wc.rows(v)
            pool = (wc.win <= t) & (wc.win >= t - 3)
            gs = thresholds(wc.loss[wc.rows(t)], alpha, seed=int(v),
                            pool=(wc.loss[pool], 0.5 ** (t - wc.win[pool])))
            for method, g in gs.items():
                m = wc.metrics(rv, g)
                rows.append({"dataset": dataset, "run": run, "rho": rho, "setting": "weekly",
                             "method": method, "window": int(v), "g": int(g), "r": m["loss"] / alpha,
                             "ndcg": m["ndcg"], "size": m["size"]})
            idx = np.nonzero(rv)[0]
            for rep in range(REPS):
                perm = rng.permutation(idx)
                a, b = perm[: len(idx) // 2], perm[len(idx) // 2:]
                for method, g in thresholds(wc.loss[a], alpha, seed=rep).items():
                    rows.append({"dataset": dataset, "run": run, "rho": rho, "setting": "split",
                                 "method": method, "window": int(v), "rep": rep, "g": int(g),
                                 "r": wc.loss[b, g].mean() / alpha, "ndcg": wc.ndcg[b, g].mean(),
                                 "size": wc.size[b, g].mean()})
    return rows


def summarize(df):
    out = []
    for key, d in df.groupby(["dataset", "setting", "rho", "method"]):
        out.append(dict(zip(["dataset", "setting", "rho", "method"], key), n=len(d),
                        mean_risk_over_alpha=d.r.mean(), share_above_alpha=(d.r > 1).mean(),
                        worst_risk_over_alpha=d.r.max(), ndcg=d.ndcg.mean(), size=d["size"].mean()))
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
    df.to_csv(OUT / "hp_rows.csv", index=False)
    s = summarize(df)
    s.to_csv(OUT / "hp_summary.csv", index=False)
    show = s[s.rho == 0.5].copy()
    show["cell"] = (show.mean_risk_over_alpha.round(2).astype(str) + " | "
                    + (100 * show.share_above_alpha).round(0).astype(int).astype(str) + "% | "
                    + show.ndcg.round(3).astype(str))
    print(show.pivot_table(index="method", columns=["dataset", "setting"], values="cell",
                           aggfunc="first").to_string())


if __name__ == "__main__":
    main()
