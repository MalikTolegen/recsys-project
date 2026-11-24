"""R14 check 1: the headline Yambda results for the user population instead of the stratified sample.

The sample has 25% of users in each reporting group, the eligible population 69% / 16% / 9% / 6%
(00_group_population.py). Every list gets its group's weight w = population share / sample share, fixed
in advance and normalized to mean 1 within each calibration set, so the calibration size W stays n:
  - alpha = (1 - rho) x the weighted unfiltered risk of week 13;
  - weighted CRC (sample_weights = w; recency CRC: w x 0.5^age), weighted oracle;
  - served risk and nDCG as weighted means over the served week's lists;
  - drift penalty (03_temporal_drift/09's paired, size-matched halves) with weights on both sides;
  - R2's exact margin decomposition with weighted means.
Also reported: Kish's effective calibration size (sum w)^2 / sum w^2, which weighting reduces.

usage: python 04_research/r14_review_checks/01_population.py   (~5 min)
Writes outputs/population_{weekly,penalty,margin}.csv and population_summary.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.crc import crc_index, monotonize
from tcrc.evaluate import WC
from tcrc.paths import PROCESSED

OUT = Path(__file__).resolve().parent / "outputs"
RHOS = (0.25, 0.5, 0.75)
HS = (1, 4, 8, 12)
REPS = 20


def wmean(x, w, axis=0):
    return (x * w[:, None]).sum(axis) / w.sum() if x.ndim == 2 else (x * w).sum() / w.sum()


def wcrc(L, w, alpha, B=1.0):
    """Weighted split CRC with weights normalized to mean 1 (W = n), per-list monotonized loss."""
    w = w / w.mean()
    return int(crc_index(L, alpha, sample_weights=w)[0])


def woracle(L, w, alpha):
    m = monotonize(wmean(L, w)[None])[0]
    ok = m <= alpha
    return int(ok.argmax()) if ok.any() else len(m) - 1


def margin_parts(Lc, wc_, Ls_at, ws, g_alpha, B=1.0):
    """R2's decomposition with weighted means (weights normalized to mean 1, W = n)."""
    alpha, g = g_alpha
    n = len(Lc)
    M, R = wmean(monotonize(Lc), wc_), wmean(Lc, wc_)
    adj = n / (n + 1) * M[g] + B / (n + 1)
    srv = Ls_at(g)
    return {"realized": srv / alpha, "grid": (alpha - adj) / alpha, "finite": (B - M[g]) / (n + 1) / alpha,
            "monotone": (M[g] - R[g]) / alpha, "shift": (R[g] - srv) / alpha}


def run(events, weights):
    wc = WC.load(PROCESSED / "yambda" / "curves" / f"{events}_remove.npz")
    nr = WC.load(PROCESSED / "yambda" / "curves" / f"{events}_norefill.npz")
    w_all = np.array([weights[g] for g in wc.grp])
    out = {"weekly": [], "penalty": [], "margin": []}
    for scheme in ("sample", "population"):
        w = np.ones(len(w_all)) if scheme == "sample" else w_all
        r0 = wc.rows(13)
        base0 = wmean(wc.loss[r0, 0], w[r0])
        for rho in RHOS:
            alpha = (1 - rho) * base0
            for v in range(18, 43):
                t = v - 1
                ct, sv = np.nonzero(wc.rows(t))[0], np.nonzero(wc.rows(v))[0]
                pool = np.nonzero(np.isin(wc.win, range(t - 3, t + 1)))[0]
                g = {"crc": wcrc(wc.loss[ct], w[ct], alpha),
                     "recency": int(crc_index(wc.loss[pool], alpha,
                                              sample_weights=w[pool] / w[pool].mean() * 0.5 ** (t - wc.win[pool]))[0]),
                     "oracle": woracle(wc.loss[sv], w[sv], alpha)}
                g_nr = wcrc(nr.loss[ct], w[ct], alpha)
                for m, gi in list(g.items()) + [("norefill_crc", g_nr)]:
                    src = nr if m == "norefill_crc" else wc
                    out["weekly"].append({"events": events, "scheme": scheme, "rho": rho, "alpha": alpha, "window": v,
                                          "method": m, "risk_over_alpha": wmean(src.loss[sv, gi], w[sv]) / alpha,
                                          "ndcg": wmean(src.ndcg[sv, gi], w[sv]),
                                          "kish_n": w[ct].sum() ** 2 / (w[ct] ** 2).sum(), "n": len(ct)})
                p = margin_parts(wc.loss[ct], w[ct], lambda gg: wmean(wc.loss[sv, gg], w[sv]), w[sv],
                                 (alpha, g["crc"]))
                out["margin"].append({"events": events, "scheme": scheme, "rho": rho, "window": v, **p})
            # drift penalty, paired halves as 09 (same halves for both schemes: seed 0)
            rng = np.random.default_rng(0)
            wins = wc.windows
            split = []
            for _ in range(REPS):  # exactly 09's halves(): same seed, order and split sizes
                sp = {}
                for u in wins:
                    idx = rng.permutation(np.nonzero(wc.rows(u))[0])
                    sp[u] = (idx[: len(idx) // 2], idx[len(idx) // 2:])
                split.append(sp)
            g_half = [{u: wcrc(wc.loss[s[u][0]], w[s[u][0]], alpha) for u in wins} for s in split]
            for h in HS:
                for t in wins[wins + h <= wins.max()]:
                    v = t + h
                    pen = [(wmean(wc.loss[s[v][1], g_half[r][t]], w[s[v][1]])
                            - wmean(wc.loss[s[v][1], g_half[r][v]], w[s[v][1]])) / alpha for r, s in enumerate(split)]
                    out["penalty"].append({"events": events, "scheme": scheme, "rho": rho, "h": h, "t": int(t),
                                           "penalty": float(np.mean(pen))})
        print(f"{events} {scheme} done", flush=True)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pop = pd.read_csv(OUT / "group_population.csv")
    weights = dict(zip(pop.grp, pop.weight))
    res = {"weekly": [], "penalty": [], "margin": []}
    for events in ("rec", "organic"):
        r = run(events, weights)
        for k in res:
            res[k] += r[k]
    wk, pen, mar = (pd.DataFrame(res[k]) for k in ("weekly", "penalty", "margin"))
    for k, d in (("weekly", wk), ("penalty", pen), ("margin", mar)):
        d.to_csv(OUT / f"population_{k}.csv", index=False)
    s = wk.groupby(["events", "scheme", "rho", "method"]).agg(
        alpha=("alpha", "first"), risk_over_alpha=("risk_over_alpha", "mean"),
        share_above=("risk_over_alpha", lambda x: (x > 1).mean()), ndcg=("ndcg", "mean"),
        n=("n", "mean"), kish_n=("kish_n", "mean")).reset_index()
    p = pen.groupby(["events", "scheme", "rho", "h"]).penalty.mean().unstack("h").add_prefix("penalty_h").reset_index()
    m = mar.groupby(["events", "scheme", "rho"])[["realized", "grid", "finite", "monotone", "shift"]].mean().reset_index()
    s.to_csv(OUT / "population_summary.csv", index=False)
    p.merge(m, on=["events", "scheme", "rho"]).to_csv(OUT / "population_penalty_margin.csv", index=False)
    print(s[s.rho == 0.5].round(4).to_string(index=False))
    print(p.merge(m, on=["events", "scheme", "rho"]).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
