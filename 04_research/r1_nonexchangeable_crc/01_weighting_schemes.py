"""R1: which recency weights work best for non-exchangeable CRC under weekly redeployment?

Same setup as 03_temporal_drift/10_corrections.py: at the end of window t a threshold is chosen
with data up to t and served on window t+1. Every scheme is non-exchangeable CRC (Farinhas et
al., ICLR 2024) with fixed weights that depend only on a list's age a = t - window:

    w = rho ** a   for the last K windows (a < K), 0 before.

K = 1 is plain CRC on the last window. K = 4, rho = 0.5 is the "recency" method of
10_corrections.py (finding F7). The weights are fixed in advance and lie in [0, 1], as the
paper's theorem requires.

Speed-up: the monotonized loss is per-list, so the weighted risk of a pool equals
sum_t rho^a S_t / (sum_t rho^a n_t + 1), with S_t the per-window sum of monotonized curves.
The script checks this against tcrc.crc.crc_index once per dataset.

usage: python 04_research/r1_nonexchangeable_crc/01_weighting_schemes.py
Writes outputs/weighting_{rows,summary}.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.crc import crc_index, monotonize
from tcrc.evaluate import WC
from tcrc.paths import PROCESSED

OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(parents=True, exist_ok=True)
RHOS = (0.25, 0.5, 0.75)                      # promised reductions (as in 03_temporal_drift)
KS = (1, 2, 4, 8, 1000)                        # window counts; 1000 = every past window
DECAYS = (1.0, 0.75, 0.5, 0.25)                # weight per window of age
B = 1.0


def schemes():
    out = [("K1", 1, 1.0)]
    for K in KS[1:]:
        for d in DECAYS:
            out.append((f"K{'all' if K == 1000 else K}_d{d:g}", K, d))
    return out


def threshold(S, n, ages, K, decay, alpha):
    """Grid index of non-exchangeable CRC from per-window sums S (W, G) and counts n (W,)."""
    w = np.where(ages < K, decay ** ages, 0.0)
    Nw = w @ n
    adjusted = (w @ S) / (Nw + 1.0) + B / (Nw + 1.0)
    ok = adjusted <= alpha
    return (int(ok.argmax()) if ok.any() else len(adjusted) - 1), float(Nw)


def evaluate(wc, dataset, strategy, run, first_eval):
    wins = wc.windows
    M = monotonize(wc.loss)
    S = np.stack([M[wc.rows(t)].sum(0) for t in wins])
    n = np.array([wc.rows(t).sum() for t in wins], float)
    base0 = wc.loss[wc.rows(wins[0]), 0].mean()
    rows = []
    for rho in RHOS:
        alpha = (1 - rho) * base0
        for j, t in enumerate(wins[:-1]):
            v = wins[j + 1]
            if v < first_eval:
                continue
            ages = np.where(wins <= t, t - wins, 10**6).astype(float)
            # once per dataset: the fast path equals crc_index on the pooled lists (F7's recency)
            if rho == RHOS[0] and j == len(wins) - 2:
                pool = np.isin(wc.win, wins[(wins <= t) & (wins >= t - 3)])
                ref = crc_index(wc.loss[pool], alpha, sample_weights=0.5 ** (t - wc.win[pool]))[0]
                assert ref == threshold(S, n, ages, 4, 0.5, alpha)[0], "fast path disagrees"
            rv = wc.rows(v)
            for name, K, d in schemes():
                g, Nw = threshold(S, n, ages, K, d, alpha)
                m = wc.metrics(rv, g)
                rows.append({"dataset": dataset, "strategy": strategy, "run": run, "rho": rho,
                             "alpha": alpha, "scheme": name, "K": K, "decay": d, "window": int(v),
                             "g": g, "N_w": Nw, "risk": m["loss"], "ndcg": m["ndcg"],
                             "recall": m["recall"], "size": m["size"]})
    return rows


def summarize(df):
    df = df.assign(r=df.risk / df.alpha)
    out = []
    for key, d in df.groupby(["dataset", "strategy", "rho", "scheme"]):
        out.append(dict(zip(["dataset", "strategy", "rho", "scheme"], key), K=d.K.iloc[0],
                        decay=d.decay.iloc[0], windows=len(d), mean_risk_over_alpha=d.r.mean(),
                        sd_risk_over_alpha=d.r.std(), share_windows_above_alpha=(d.r > 1).mean(),
                        worst_risk_over_alpha=d.r.max(), ndcg=d.ndcg.mean(), recall=d.recall.mean(),
                        mean_N_w=d.N_w.mean()))
    return pd.DataFrame(out)


def main():
    rows = []
    for events in ("rec", "organic"):
        for strategy in ("remove", "replace"):
            path = PROCESSED / "yambda" / "curves" / f"{events}_{strategy}.npz"
            if path.exists():
                rows += evaluate(WC.load(path), f"yambda-{events}", strategy, 0, first_eval=18)
                print(f"yambda-{events} {strategy} done", flush=True)
    for run in range(10):
        for strategy in ("remove", "replace"):
            path = PROCESSED / "kuairand" / "curves" / f"run{run}_{strategy}.npz"
            if path.exists():
                rows += evaluate(WC.load(path), "kuairand", strategy, run, first_eval=2)
    print("kuairand done", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "weighting_rows.csv", index=False)
    s = summarize(df)
    s.to_csv(OUT / "weighting_summary.csv", index=False)
    show = s[(s.strategy == "remove") & (s.rho == 0.5)]
    print(show.drop(columns=["strategy", "rho", "K", "decay"]).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
