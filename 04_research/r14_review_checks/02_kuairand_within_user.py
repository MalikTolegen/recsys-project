"""R14 check 2: does the authors' KuaiRand harm score rank items within a user (compare with F35)?

F35: our Yambda NCF harm score separates users (AUC 0.87) but barely ranks items within a user (0.52),
which is why ordering calibration lists by it makes them riskier on Yambda (F34), the opposite of
KuaiRand (F4). Here the same measures for the authors' KuaiRand scores (LightGCL harm score s, NCF
ranker r) on their released test and calibration pairs, runs 0-9:
  - global AUC for the flag (all pairs pooled), for s and r;
  - within-user AUC (users with at least one flagged and one unflagged pair, weighted by flags);
  - flag rate of each user's top 20 by s and by r (users with >= 20 pairs).
Higher s = safer (the filter keeps s >= lambda), as for Yambda's score.

usage: python 04_research/r14_review_checks/02_kuairand_within_user.py
Writes outputs/kuairand_within_user.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from tcrc.kuairand import load_run

OUT = Path(__file__).resolve().parent / "outputs"


def top_rate(df, key, k=20):
    d = df[df.groupby("u").u.transform("count") >= k]
    return d.sort_values(["u", key], ascending=[True, False]).groupby("u").head(k).flag.mean()


def main():
    rows = []
    for run in range(10):
        d = load_run(run, with_time=False)
        d = d.assign(flag=d.flag.astype(float))
        within = []
        for _, g in d.groupby("u"):
            if 0 < g.flag.sum() < len(g):
                within.append((roc_auc_score(g.flag, -g.s), roc_auc_score(g.flag, -g.r), g.flag.sum()))
        within = np.array(within)
        rows.append({"run": run, "global_auc_harm": roc_auc_score(d.flag, -d.s),
                     "global_auc_ranker": roc_auc_score(d.flag, -d.r),
                     "within_user_auc_harm": np.average(within[:, 0], weights=within[:, 2]),
                     "within_user_auc_ranker": np.average(within[:, 1], weights=within[:, 2]),
                     "users_with_flags": len(within), "flag_rate_all": d.flag.mean(),
                     "top20_ranker": top_rate(d, "r"), "top20_harm": top_rate(d, "s")})
        print(f"run {run} done", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "kuairand_within_user.csv", index=False)
    print(df.round(4).to_string(index=False))
    print(df.drop(columns="run").agg(["mean", "std"]).round(4).T.to_string())


if __name__ == "__main__":
    main()
