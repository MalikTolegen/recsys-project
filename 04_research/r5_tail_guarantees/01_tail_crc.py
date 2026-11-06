"""R5: promise the share of bad lists, not the mean risk.

A list is "bad at m" when it serves more than m flagged items out of k = 20. The tail promise is
    share of lists that are bad at m <= beta_m,
with beta_m = (1 - rho) x the unfiltered share of bad lists in the first window, so rho is again the
promised reduction (25, 50, 75%), as for alpha. CRC on the 0/1 loss 1{list bad at m}
(tcrc.crc.bad_list_loss) controls exactly this share (CRC paper, Prop. 4 style). m in {0, 1, 2}.

Weekly redeployment as in 03_temporal_drift/10_corrections.py: at the end of window t, recency CRC on
windows t-3..t (weights 0.5^age, R1), served on window t+1. Remove strategy.
Evaluation windows: Yambda served weeks 18-42, KuaiRand served windows 2-7 (runs 0-9).

Methods
  none          no filter
  mean          CRC on the mean loss at alpha (our main method, F7)
  tail_m{m}     CRC on the tail loss at beta_m
  both_m{m}     the stricter of mean and tail_m{m}: keeps both promises
  oracle_m{m}   loosest threshold whose share of bad lists on the served week is <= beta_m (uses the
                served week's labels; utility ceiling for tail_m{m})
Every method is scored on every promise: mean risk / alpha and, for each m, share of bad lists / beta_m.
Yambda rows also report the heavy group's share of bad lists (R4 groups).

usage: python 04_research/r5_tail_guarantees/01_tail_crc.py   (~2 min)
Writes outputs/tail_{rows,summary}.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.crc import bad_list_loss, crc_index
from tcrc.evaluate import WC, oracle_index
from tcrc.paths import PROCESSED

OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(parents=True, exist_ok=True)
RHOS = (0.25, 0.5, 0.75)
MS = (0, 1, 2)
POOL, DECAY = 4, 0.5
HEAVY = ">1"


def evaluate(wc, dataset, run, first_eval):
    wins = list(wc.windows)
    tails = {m: bad_list_loss(wc.loss, m) for m in MS}
    first = wc.rows(wins[0])
    base_mean = wc.loss[first, 0].mean()
    base_bad = {m: tails[m][first, 0].mean() for m in MS}
    grp = None if wc.grp is None else np.asarray(wc.grp).astype(str)
    rows = []
    for rho in RHOS:
        alpha = (1 - rho) * base_mean
        beta = {m: (1 - rho) * base_bad[m] for m in MS}
        for j, t in enumerate(wins[:-1]):
            v = wins[j + 1]
            if v < first_eval:
                continue
            pool = np.isin(wc.win, [s for s in wins if t - (POOL - 1) <= s <= t])
            w = DECAY ** (t - wc.win[pool])
            W = w.sum()
            rv = wc.rows(v)
            plan = {"none": 0, "mean": int(crc_index(wc.loss[pool], alpha, sample_weights=w)[0])}
            for m in MS:
                plan[f"tail_m{m}"] = int(crc_index(tails[m][pool], beta[m], sample_weights=w)[0])
                plan[f"both_m{m}"] = max(plan["mean"], plan[f"tail_m{m}"])
                plan[f"oracle_m{m}"] = oracle_index(tails[m][rv], beta[m])
            idx = np.nonzero(rv)[0]
            heavy = None if grp is None else rv & (grp == HEAVY)
            for method, g in plan.items():
                met = wc.metrics(rv, g)
                row = {"dataset": dataset, "run": run, "rho": rho, "alpha": alpha, "method": method,
                       "window": int(v), "g": g, "n_lists": len(idx), "r_mean": met["loss"] / alpha,
                       "ndcg": met["ndcg"], "size": met["size"],
                       "empty": float((wc.size[idx, g] == 0).mean()),
                       "margin_over_beta_m1": 1.0 / (W + 1) / beta[1] if beta[1] > 0 else np.nan}
                for m in MS:
                    share = tails[m][idx, g].mean()
                    row[f"bad_m{m}"] = share
                    row[f"r_bad_m{m}"] = share / beta[m] if beta[m] > 0 else np.nan
                    row[f"beta_m{m}"] = beta[m]
                    if heavy is not None:
                        row[f"heavy_bad_m{m}"] = tails[m][heavy, g].mean()
                rows.append(row)
    return rows


def summarize(df):
    out = []
    for key, d in df.groupby(["dataset", "rho", "method"]):
        row = dict(zip(["dataset", "rho", "method"], key), windows=len(d),
                   mean_risk_over_alpha=d.r_mean.mean(), weeks_mean_above_alpha=(d.r_mean > 1).mean(),
                   ndcg=d.ndcg.mean(), size=d["size"].mean(), empty_lists=d["empty"].mean(),
                   margin_over_beta_m1=d.margin_over_beta_m1.mean())
        for m in MS:
            row[f"beta_m{m}"] = d[f"beta_m{m}"].iloc[0]
            row[f"bad_m{m}"] = d[f"bad_m{m}"].mean()
            row[f"bad_m{m}_over_beta"] = d[f"r_bad_m{m}"].mean()
            row[f"weeks_bad_m{m}_above_beta"] = (d[f"r_bad_m{m}"] > 1).mean()
            if f"heavy_bad_m{m}" in d:
                row[f"heavy_bad_m{m}"] = d[f"heavy_bad_m{m}"].mean()
        out.append(row)
    return pd.DataFrame(out)


def main():
    rows = []
    for events in ("rec", "organic"):
        path = PROCESSED / "yambda" / "curves" / f"{events}_remove.npz"
        if path.exists():
            rows += evaluate(WC.load(path), f"yambda-{events}", 0, first_eval=18)
            print(f"yambda-{events} done", flush=True)
    for run in range(10):
        path = PROCESSED / "kuairand" / "curves" / f"run{run}_remove.npz"
        if path.exists():
            rows += evaluate(WC.load(path), "kuairand", run, first_eval=2)
    print("kuairand done", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "tail_rows.csv", index=False)
    s = summarize(df)
    s.to_csv(OUT / "tail_summary.csv", index=False)
    show = s[(s.rho == 0.5) & s.method.isin(["none", "mean", "tail_m1", "both_m1", "oracle_m1"])].copy()
    show["cell"] = (show.bad_m1_over_beta.round(2).astype(str) + " | "
                    + (100 * show.weeks_bad_m1_above_beta).round(0).astype(int).astype(str) + "% | "
                    + show.mean_risk_over_alpha.round(2).astype(str) + " | "
                    + (100 * show.weeks_mean_above_alpha).round(0).astype(int).astype(str) + "% | "
                    + show.ndcg.round(3).astype(str))
    print("\n50% reduction, m = 1 (bad list = more than 1 disliked item of 20):")
    print("bad lists / beta | weeks above beta | mean risk / alpha | weeks above alpha | nDCG@20")
    print(show.pivot(index="method", columns="dataset", values="cell")
          .loc[["none", "mean", "tail_m1", "both_m1", "oracle_m1"]].to_string())
    b = s[(s.rho == 0.5) & (s.method == "none")][["dataset", "beta_m0", "beta_m1", "beta_m2", "margin_over_beta_m1"]]
    print("\nbeta per m at 50% and CRC's margin / beta_m1:")
    print(b.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
