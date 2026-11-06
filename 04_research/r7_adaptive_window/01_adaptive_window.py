"""R7: choose the calibration window from the data instead of fixing it at 4 weeks.

Adapted from the adaptive rolling window of Han, Huang & Wang (arXiv 2406.06516), which picks how many
past periods to pool for a conformal quantile under unknown drift. We apply the same idea to CRC's
risk. At the end of window t, for each candidate k (the last k windows, equal weights):
  g_k        CRC threshold on the pooled lists of the last k windows (per-list monotonized, as F7)
  R_i(g)     mean monotonized loss of the last i windows at threshold g
  psi(k)     noise level of R_k at g_k: sqrt(var * log(1/delta) / n_k) + log(1/delta) / n_k
             (Bernstein form, loss in [0, 1]; the paper's simplified practical version)
  phi_hat(k) estimated drift bias: max over shorter windows i < k of
             ( |R_i(g_k) - R_k(g_k)| - psi(i) - psi(k) )_+
             i.e. how much the threshold's risk on recent data differs from its risk on the whole
             window, beyond what noise explains
  k_hat      argmin_k phi_hat(k) + psi(k);  serve g_{k_hat} on window t+1
Candidates k in {1, 2, 4, 8, 16, all}, as the paper recommends powers of 2; delta = 0.1.

The window is chosen from the data, so non-exchangeable CRC's finite-sample bound (which needs fixed
weights) no longer applies exactly; the paper's guarantee is an oracle inequality up to log factors.

Compared with fixed equal-weight windows (same candidates) and with R1's recency CRC (4 windows,
0.5^age). Weekly redeployment, Remove, served Yambda weeks 18-42, KuaiRand windows 2-7.

usage: python 04_research/r7_adaptive_window/01_adaptive_window.py   (~1 min)
Writes outputs/window_{rows,summary}.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.crc import crc_index, monotonize
from tcrc.evaluate import WC
from tcrc.paths import PROCESSED

OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(parents=True, exist_ok=True)
RHOS = (0.25, 0.5, 0.75)
KS = (1, 2, 4, 8, 16, 1000)
DELTA = 0.1
B = 1.0


def first_ok(adj, alpha):
    ok = adj <= alpha
    return int(ok.argmax()) if ok.any() else len(adj) - 1


def evaluate(wc, dataset, run, first_eval):
    wins = wc.windows
    M = monotonize(wc.loss)
    S1 = np.stack([M[wc.rows(t)].sum(0) for t in wins])            # per-window sums
    S2 = np.stack([(M[wc.rows(t)] ** 2).sum(0) for t in wins])
    n = np.array([wc.rows(t).sum() for t in wins], float)
    base0 = wc.loss[wc.rows(wins[0]), 0].mean()
    L = np.log(1 / DELTA)
    rows = []
    for rho in RHOS:
        alpha = (1 - rho) * base0
        for j in range(len(wins) - 1):
            t, v = wins[j], wins[j + 1]
            if v < first_eval:
                continue

            def pooled(k):
                sel = slice(max(0, j - k + 1), j + 1)
                return S1[sel].sum(0), S2[sel].sum(0), n[sel].sum()

            cands = sorted({min(k, j + 1) for k in KS})
            stats = {k: pooled(k) for k in cands}
            g = {k: first_ok(stats[k][0] / (stats[k][2] + 1) + B / (stats[k][2] + 1), alpha) for k in cands}

            def risk_psi(k, gg):
                s1, s2, nk = stats[k]
                m = s1[gg] / nk
                var = max(s2[gg] / nk - m ** 2, 0.0)
                return m, np.sqrt(var * L / nk) + L / nk

            score = {}
            for k in cands:
                rk, pk = risk_psi(k, g[k])
                phi = 0.0
                for i in cands:
                    if i < k:
                        ri, pi = risk_psi(i, g[k])
                        phi = max(phi, abs(ri - rk) - pi - pk)
                score[k] = (phi + pk, phi)
            k_hat = min(cands, key=lambda k: score[k][0])
            plan = {f"fixed_k{'all' if k == 1000 else k}": g[min(k, j + 1)] for k in KS}
            plan["adaptive"] = g[k_hat]
            pool = np.isin(wc.win, wins[max(0, j - 3): j + 1])
            plan["recency_k4"] = int(crc_index(wc.loss[pool], alpha, sample_weights=0.5 ** (t - wc.win[pool]))[0])
            rv = wc.rows(v)
            for method, gg in plan.items():
                m = wc.metrics(rv, gg)
                rows.append({"dataset": dataset, "run": run, "rho": rho, "window": int(v), "method": method,
                             "g": int(gg), "k_hat": k_hat if method == "adaptive" else np.nan,
                             "phi_hat": score[k_hat][1] / alpha if method == "adaptive" else np.nan,
                             "r": m["loss"] / alpha, "ndcg": m["ndcg"]})
    return rows


def main():
    rows = []
    for events in ("rec", "organic"):
        rows += evaluate(WC.load(PROCESSED / "yambda" / "curves" / f"{events}_remove.npz"), f"yambda-{events}", 0, 18)
        print(f"yambda-{events} done", flush=True)
    for run in range(10):
        rows += evaluate(WC.load(PROCESSED / "kuairand" / "curves" / f"run{run}_remove.npz"), "kuairand", run, 2)
    print("kuairand done", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "window_rows.csv", index=False)
    s = (df.groupby(["dataset", "rho", "method"])
           .agg(windows=("r", "size"), mean_risk_over_alpha=("r", "mean"),
                share_above_alpha=("r", lambda x: (x > 1).mean()), worst=("r", "max"), ndcg=("ndcg", "mean"),
                median_k_hat=("k_hat", "median"), mean_k_hat=("k_hat", "mean"))
           .reset_index())
    s.to_csv(OUT / "window_summary.csv", index=False)
    show = s[s.rho == 0.5].copy()
    show["cell"] = (show.mean_risk_over_alpha.round(2).astype(str) + " | "
                    + (100 * show.share_above_alpha).round(0).astype(int).astype(str) + "% | "
                    + show.ndcg.round(3).astype(str))
    print(show.pivot(index="method", columns="dataset", values="cell").to_string())
    print(df[df.method == "adaptive"].groupby(["dataset", "rho"]).k_hat.value_counts().unstack().fillna(0).astype(int))


if __name__ == "__main__":
    main()
