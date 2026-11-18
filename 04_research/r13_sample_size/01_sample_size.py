"""R13: how do the results change with the number of calibration lists per week?

Yambda rec, canonical model, weekly redeployment as 03_temporal_drift/10 (served weeks 18-42). Only the
calibration side is subsampled: each calibration week keeps n random lists (5 draws per n); the served
week is always evaluated on all its lists, and alpha is fixed from the full first week, so n is the only
thing that changes. n = 250, 500, 1000, 1900 (the smallest week has 1,959 lists) and "full" (all lists,
median 2,467).

Measured at each n:
  margin   R2's exact decomposition of plain CRC's margin (grid, finite sample, monotonization, shift)
  methods  plain CRC, recency CRC (4 weeks, 0.5^age), aggregate monotonization, Learn-then-Test
           (delta = 0.1), no refill + plain CRC (R10), oracle: realized risk / alpha, weeks above alpha,
           nDCG@20
  drift    drift penalty at age h in {1, 4, 8, 12} with calibration size n on both sides: threshold from
           n lists of week t vs from n lists of week t+h, both tested on the other lists of week t+h
           (n <= 1000 so that enough test lists remain)
Formulas for comparison: CRC's finite-sample term B/(n+1) (B = 1) and the LTT floor log(1/delta)/alpha.

usage: python 04_research/r13_sample_size/01_sample_size.py   (~20 min)
Writes outputs/size_{rows,summary}.csv, outputs/drift_{rows,summary}.csv
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.crc import crc_index, monotonize
from tcrc.evaluate import WC, oracle_index
from tcrc.paths import PROCESSED, ROOT

OUT = Path(__file__).resolve().parent / "outputs"
RHOS = (0.25, 0.5, 0.75)
SIZES = (250, 500, 1000, 1900, None)  # None = all lists
DRAWS = 5
HS = (1, 4, 8, 12)
DRIFT_SIZES = (250, 500, 1000)


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


r2 = load("r2", "04_research/r2_conservativeness/01_decompose_gap.py")
r10 = load("r10", "04_research/r10_no_refill/02_compare.py")


def subsample(wc, n, rng):
    """Row mask keeping n random lists of every window (all lists when n is None)."""
    keep = np.zeros(len(wc.win), bool)
    for w in wc.windows:
        idx = np.nonzero(wc.rows(w))[0]
        keep[idx if n is None or n >= len(idx) else rng.choice(idx, n, replace=False)] = True
    return keep


def take(wc, mask):
    return WC(wc.win[mask], wc.users[mask], wc.grid, wc.loss[mask], wc.size[mask], wc.ndcg[mask],
              wc.recall[mask], wc.n_safe[mask], grp=None if wc.grp is None else wc.grp[mask])


def weekly(full, full_nr, n, draw, base0):
    rng = np.random.default_rng(1000 * draw + (n or 0))
    mask = subsample(full, n, rng)
    cal, cal_nr = take(full, mask), take(full_nr, mask)  # same lists for both rules (R10 asserts the order)
    M = monotonize(full.loss)
    rows = []
    for rho in RHOS:
        alpha = (1 - rho) * base0
        for v in range(18, 43):
            t = v - 1
            sv = full.rows(v)  # served week: all lists
            g = r10.thresholds(cal, t, alpha, seed=int(v))
            g["norefill_crc"] = int(crc_index(cal_nr.loss[cal_nr.rows(t)], alpha)[0])
            g["oracle"] = oracle_index(full.loss[sv], alpha)
            n_cal = int(cal.rows(t).sum())
            for method, gi in g.items():
                wc = full_nr if method == "norefill_crc" else full
                m = wc.metrics(wc.rows(v), gi)
                rows.append({"n": n or "full", "n_cal": n_cal, "draw": draw, "rho": rho, "alpha": alpha,
                             "window": v, "method": method, "risk_over_alpha": m["loss"] / alpha,
                             "ndcg": m["ndcg"], "size": m["size"]})
            c = np.nonzero(mask & full.rows(t))[0]
            s = np.nonzero(sv)[0]
            p = r2.parts(M[c], full.loss[c], lambda gg: full.loss[s, gg].mean(), alpha)
            p.pop("n", None)  # r2.parts also returns the calibration size; n here is the subsample label
            rows.append({**p, "n": n or "full", "n_cal": n_cal, "draw": draw, "rho": rho, "alpha": alpha,
                         "window": v, "method": "margin"})
    return rows


def drift(full, n, draw, base0):
    rng = np.random.default_rng(7000 + 1000 * draw + n)
    rows = []
    for rho in RHOS:
        alpha = (1 - rho) * base0
        for h in HS:
            for t in range(13, 43 - h):
                v = t + h
                it, iv = np.nonzero(full.rows(t))[0], rng.permutation(np.nonzero(full.rows(v))[0])
                a, b = iv[:n], iv[n:]
                ct = rng.choice(it, n, replace=False)
                g_old = int(crc_index(full.loss[ct], alpha)[0])
                g_ref = int(crc_index(full.loss[a], alpha)[0])
                rows.append({"n": n, "draw": draw, "rho": rho, "h": h, "t": t,
                             "penalty": (full.loss[b, g_old].mean() - full.loss[b, g_ref].mean()) / alpha})
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    full = WC.load(PROCESSED / "yambda" / "curves" / "rec_remove.npz")
    full_nr = WC.load(PROCESSED / "yambda" / "curves" / "rec_norefill.npz")
    assert np.array_equal(full.users, full_nr.users) and np.array_equal(full.win, full_nr.win)
    base0 = full.loss[full.rows(13), 0].mean()

    rows = []
    for n in SIZES:
        for draw in range(DRAWS if n is not None else 1):
            rows += weekly(full, full_nr, n, draw, base0)
        print(f"weekly n={n or 'full'} done", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "size_rows.csv", index=False)
    meth = df[df.method != "margin"]
    per_draw = meth.groupby(["n", "rho", "method", "draw"]).agg(
        n_cal=("n_cal", "mean"), risk_over_alpha=("risk_over_alpha", "mean"),
        share_above=("risk_over_alpha", lambda x: (x > 1).mean()), ndcg=("ndcg", "mean")).reset_index()
    marg = df[df.method == "margin"].groupby(["n", "rho", "draw"])[["n_cal", "realized", *r2.PARTS]].mean().reset_index()
    marg["method"] = "margin"
    s = pd.concat([per_draw, marg]).groupby(["n", "rho", "method"]).agg(["mean", "std"])
    s.columns = [f"{a}_{b}" for a, b in s.columns]
    s = s.reset_index()
    s["finite_formula"] = 1.0 / (s.n_cal_mean + 1) / ((1 - s.rho) * base0)  # B/(n+1) in units of alpha
    s["ltt_floor_lists"] = np.log(1 / 0.1) / ((1 - s.rho) * base0)
    s.to_csv(OUT / "size_summary.csv", index=False)

    rows = []
    for n in DRIFT_SIZES:
        for draw in range(DRAWS):
            rows += drift(full, n, draw, base0)
        print(f"drift n={n} done", flush=True)
    d = pd.DataFrame(rows)
    d.to_csv(OUT / "drift_rows.csv", index=False)
    ds = d.groupby(["n", "rho", "h", "draw"]).penalty.mean().groupby(["n", "rho", "h"]).agg(["mean", "std"]).reset_index()
    ds.to_csv(OUT / "drift_summary.csv", index=False)

    show = s[s.rho == 0.5]
    print(show[["n", "method", "n_cal_mean", "risk_over_alpha_mean", "share_above_mean", "ndcg_mean", "ndcg_std"]]
          .round(3).to_string(index=False))
    print(s[(s.method == "margin")][["n", "rho", "n_cal_mean", "finite_mean", "finite_formula", "monotone_mean",
                                      "grid_mean", "shift_mean"]].round(3).to_string(index=False))
    print(ds[ds.h.isin([1, 12])].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
