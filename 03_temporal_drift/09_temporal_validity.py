"""Does the CRC guarantee survive when calibration is past and test is future?

For every calibration window t and later window t+h: calibrate (split CRC, monotonized loss,
calibration built like deployment) on window t at a fixed target alpha, serve window t+h,
record realized risk / alpha - 1 ("excess"), utility, and compare with
  * a size-matched exchangeable reference: over 20 random halvings of every window, calibrate
    on half A of t and test on half B of t+h (temporal) vs calibrate on half A of t+h and test
    on half B of t+h (reference); drift penalty = paired difference (same calibration size)
  * the oracle threshold chosen with window t+h's own labels (cost of the calibration error).
Targets alpha = (1 - rho) x unfiltered risk of the first window, rho in {0.25, 0.5, 0.75}.
Yambda rows also carry per-reporting-group realized risk under the global threshold.

usage: python 03_temporal_drift/09_temporal_validity.py
Writes 03_temporal_drift/outputs/temporal_{rows,summary}.csv
"""
import numpy as np
import pandas as pd

from tcrc.crc import crc_index
from tcrc.evaluate import WC, oracle_index
from tcrc.paths import OUT_TEMPORAL, PROCESSED

OUT = OUT_TEMPORAL
OUT.mkdir(parents=True, exist_ok=True)
RHOS = (0.25, 0.5, 0.75)
GROUPS = ("0", "(0,0.3]", "(0.3,1]", ">1")


REPS = 20


def halves(wc, reps=REPS, seed=0):
    """For each repetition and window: a random split of the window's lists into halves A, B."""
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(reps):
        split = {}
        for w in wc.windows:
            idx = rng.permutation(np.nonzero(wc.rows(w))[0])
            split[w] = (idx[: len(idx) // 2], idx[len(idx) // 2:])
        out.append(split)
    return out


def audit(wc, dataset, strategy, run=0, max_h=None):
    """Full-data deployment (calibrate on all of t, serve all of t+h) plus a paired, size-matched
    comparison: over REPS random halvings, calibrate on half A of t and test on half B of t+h
    ("temporal") vs calibrate on half A of t+h and test on half B of t+h ("exchangeable
    reference", same calibration size, disjoint test users). drift_penalty = temporal - reference."""
    wins = wc.windows
    rows = []
    base0 = wc.loss[wc.rows(wins[0]), 0].mean()
    split = halves(wc, seed=run)
    for rho in RHOS:
        alpha = (1 - rho) * base0
        g_half = [{w: crc_index(wc.loss[s[w][0]], alpha)[0] for w in wins} for s in split]
        ref = {v: np.array([wc.loss[s[v][1], g_half[r][v]].mean() / alpha - 1 for r, s in enumerate(split)])
               for v in wins}
        nulls = {v: (ref[v].mean(), np.quantile(ref[v], 0.975)) for v in wins}
        for t in wins[:-1]:
            lt = wc.loss[wc.rows(t)]
            g = crc_index(lt, alpha)[0]
            # CRC precondition: the most conservative setting must meet the bound on window t
            feasible = (lt[:, -1].sum() + 1.0) / (len(lt) + 1.0) <= alpha
            for v in wins[wins > t]:
                h = int(v - t)
                if max_h and h > max_h:
                    continue
                rv = wc.rows(v)
                m = wc.metrics(rv, g)
                go = oracle_index(wc.loss[rv], alpha)
                temporal_half = np.array([wc.loss[s[v][1], g_half[r][t]].mean() / alpha - 1
                                          for r, s in enumerate(split)])
                row = {"dataset": dataset, "strategy": strategy, "run": run, "rho": rho, "alpha": alpha,
                       "t": int(t), "h": h, "n_cal": int(wc.rows(t).sum()), "n_test": int(rv.sum()),
                       "risk": m["loss"], "excess": m["loss"] / alpha - 1,
                       "excess_half": temporal_half.mean(), "null_mean": nulls[v][0], "null_hi": nulls[v][1],
                       "penalty": float((temporal_half - ref[v]).mean()),
                       "p_worse": float((temporal_half > ref[v]).mean()),
                       "base_test": wc.loss[rv, 0].mean(), "ndcg": m["ndcg"], "recall": m["recall"],
                       "size": m["size"], "n_safe": m["n_safe"],
                       "ndcg_oracle": wc.metrics(rv, go)["ndcg"], "recall_oracle": wc.metrics(rv, go)["recall"],
                       "g": int(g), "g_oracle": go, "feasible": bool(feasible),
                       "floor": wc.loss[rv, -1].mean() / alpha}
                if wc.grp is not None:
                    for grp in GROUPS:
                        rg = rv & (wc.grp == grp)
                        row[f"risk_{grp}"] = wc.loss[rg, g].mean() if rg.any() else np.nan
                rows.append(row)
    return rows


def summarize(df):
    out = []
    for key, d in df.groupby(["dataset", "strategy", "rho", "h"]):
        ex = d.excess.to_numpy()
        rng = np.random.default_rng(0)
        pick = rng.integers(0, len(ex), (2000, len(ex)))
        boot = ex[pick].mean(1)
        pen = d.penalty.to_numpy()
        boot_pen = pen[pick].mean(1)
        out.append(dict(zip(["dataset", "strategy", "rho", "h"], key),
                        pairs=len(d), mean_excess=ex.mean(), ci_lo=np.quantile(boot, 0.025),
                        ci_hi=np.quantile(boot, 0.975), share_above_alpha=(ex > 0).mean(),
                        excess_half=d.excess_half.mean(), null_mean=d.null_mean.mean(),
                        share_above_null=(d.excess_half > d.null_hi).mean(),
                        share_pairs_worse=(d.p_worse > 0.5).mean(),
                        drift_penalty=pen.mean(), pen_lo=np.quantile(boot_pen, 0.025),
                        pen_hi=np.quantile(boot_pen, 0.975), share_feasible=d.feasible.mean(),
                        floor_over_alpha=d.floor.mean(),
                        ndcg=d.ndcg.mean(), ndcg_oracle=d.ndcg_oracle.mean(), recall=d.recall.mean(),
                        recall_oracle=d.recall_oracle.mean(), n_safe=d.n_safe.mean()))
    return pd.DataFrame(out)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for events in ("rec", "organic"):
        for strategy in ("remove", "replace"):
            path = PROCESSED / "yambda" / "curves" / f"{events}_{strategy}.npz"
            if path.exists():
                rows += audit(WC.load(path), f"yambda-{events}", strategy, max_h=12)
                print(f"yambda-{events} {strategy} done", flush=True)
    for run in range(10):
        for strategy in ("remove", "replace"):
            path = PROCESSED / "kuairand" / "curves" / f"run{run}_{strategy}.npz"
            if path.exists():
                rows += audit(WC.load(path), "kuairand", strategy, run=run)
        print(f"kuairand run {run} done", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "temporal_rows.csv", index=False)
    s = summarize(df)
    s.to_csv(OUT / "temporal_summary.csv", index=False)
    show = s[s.h.isin([1, 2, 4, 8, 12])]
    print(show.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
