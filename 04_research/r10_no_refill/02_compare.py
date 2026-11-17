"""R10: refill vs no refill under weekly redeployment, and one recommended recipe.

Serving rules (same lists, scores and grid; 03_temporal_drift/08 and 01_build_curves.py here):
  refill     filter, then the ranker's top 20 of what is left (the Remove strategy so far)
  norefill   the ranker's top 20 first, then filter; nothing moves up (monotone by construction)

Calibration methods (calibrate on data up to window t, serve t+1, as 03_temporal_drift/10):
  crc        plain CRC on the last window (per-list monotonized; a no-op for norefill)
  recency    CRC on the last 4 windows with weights 0.5^age (R1)
  aggregate  CRC with aggregate monotonization (R2; asymptotic guarantee only)
  ltt        Learn-then-Test on the raw loss, delta = 0.1 (R6; per-week guarantee)
  oracle     the served window's own labels (not deployable)

Recipe selection, fixed before looking at the evaluated windows: among the methods with a
finite-sample guarantee (not aggregate, not oracle), keep those with no tuning window above alpha in
any dataset and target, and recommend the one with the highest mean nDCG over the tuning windows
(Yambda weeks 14-17, KuaiRand window 1), averaged over datasets and targets.

usage: python 04_research/r10_no_refill/02_compare.py   (~5 min)
Writes outputs/compare_{rows,summary}.csv, outputs/recipe.txt
"""
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.crc import crc_index
from tcrc.evaluate import WC, oracle_index
from tcrc.highprob import ltt_index
from tcrc.paths import PROCESSED

OUT = Path(__file__).resolve().parent / "outputs"
RHOS = (0.25, 0.5, 0.75)
DELTA = 0.1
GUARANTEED = ("crc", "recency", "ltt")


def thresholds(wc, t, alpha, seed):
    """Grid index of every method, calibrated on data up to window t."""
    L = wc.loss[wc.rows(t)]
    pool = np.isin(wc.win, [s for s in wc.windows if t - 3 <= s <= t])
    return {"crc": int(crc_index(L, alpha)[0]),
            "recency": int(crc_index(wc.loss[pool], alpha, sample_weights=0.5 ** (t - wc.win[pool]))[0]),
            "aggregate": int(crc_index(L, alpha, monotone="aggregate")[0]),
            "ltt": ltt_index(L, alpha, DELTA, seed=seed)}


def evaluate(curves, dataset, run, tune, first_eval):
    """curves: {rule: WC}. Rows for tuning and evaluated windows."""
    ref = curves["refill"]
    wins = ref.windows
    base0 = ref.loss[ref.rows(wins[0]), 0].mean()  # unfiltered: the same under both rules
    assert np.isclose(base0, curves["norefill"].loss[curves["norefill"].rows(wins[0]), 0].mean())
    rows = []
    for rho in RHOS:
        alpha = (1 - rho) * base0
        for t in wins[:-1]:
            v = t + 1
            if v not in wins or not (v in tune or v >= first_eval):
                continue
            for rule, wc in curves.items():
                cal = thresholds(wc, t, alpha, seed=int(v))
                cal["oracle"] = oracle_index(wc.loss[wc.rows(v)], alpha)
                for method, g in cal.items():
                    m = wc.metrics(wc.rows(v), g)
                    rows.append({"dataset": dataset, "run": run, "rho": rho, "alpha": alpha,
                                 "phase": "tune" if v in tune else "eval", "window": int(v),
                                 "rule": rule, "method": method, "risk_over_alpha": m["loss"] / alpha,
                                 "ndcg": m["ndcg"], "recall": m["recall"], "size": m["size"]})
    return rows


def load(dataset, name):
    return WC.load(PROCESSED / dataset / "curves" / f"{name}.npz")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for events in ("rec", "organic"):
        curves = {"refill": load("yambda", f"{events}_remove"), "norefill": load("yambda", f"{events}_norefill")}
        nr = curves["norefill"]
        assert np.array_equal(curves["refill"].users, nr.users) and np.array_equal(curves["refill"].win, nr.win)
        assert (np.diff(nr.loss, axis=1) <= 1e-12).all(), "no-refill curves must be monotone"
        rows += evaluate(curves, f"yambda-{events}", 0, tune=(14, 15, 16, 17), first_eval=18)
        print(f"yambda-{events} done", flush=True)
    for run in range(10):
        curves = {"refill": load("kuairand", f"run{run}_remove"), "norefill": load("kuairand", f"run{run}_norefill")}
        assert np.array_equal(curves["refill"].users, curves["norefill"].users)
        assert (np.diff(curves["norefill"].loss, axis=1) <= 1e-12).all()
        rows += evaluate(curves, "kuairand", run, tune=(1,), first_eval=2)
    print("kuairand done", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "compare_rows.csv", index=False)

    keys = ["phase", "dataset", "rho", "rule", "method"]
    s = df.groupby(keys).agg(risk_over_alpha=("risk_over_alpha", "mean"), worst=("risk_over_alpha", "max"),
                             share_above=("risk_over_alpha", lambda x: (x > 1).mean()),
                             ndcg=("ndcg", "mean"), recall=("recall", "mean"), size=("size", "mean"),
                             windows=("ndcg", "size")).reset_index()
    s.to_csv(OUT / "compare_summary.csv", index=False)

    # Recipe: decided on the tuning windows only.
    tune = s[(s.phase == "tune") & s.method.isin(GUARANTEED)]
    by = tune.groupby(["rule", "method"]).agg(any_above=("share_above", "max"), ndcg=("ndcg", "mean"))
    valid = by[by.any_above == 0]
    pick = valid.ndcg.idxmax() if len(valid) else by.ndcg.idxmax()
    text = ["Tuning windows (Yambda 14-17, KuaiRand 1), mean over datasets and targets:",
            by.round(4).to_string(), "", f"Recommended recipe: rule={pick[0]}, method={pick[1]}"]
    (OUT / "recipe.txt").write_text("\n".join(text) + "\n", encoding="utf-8")
    print("\n".join(text))
    ev = s[s.phase == "eval"]
    print(ev[["dataset", "rho", "rule", "method", "risk_over_alpha", "share_above", "worst", "ndcg", "size"]]
          .round(3).to_string(index=False))


if __name__ == "__main__":
    main()
