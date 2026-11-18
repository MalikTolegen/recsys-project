"""R12 diagnostic: does the harm score order items within a user, or mostly users?

The released calibration ranks each user's candidates by the harm score; served lists are ranked by the
ranker. Whether that makes calibration lists safer or riskier than served lists depends on which score
better separates a user's own flagged items. This script measures, on the Yambda candidates of
01_mismatch.py (weeks 13-42, frozen canonical NCF scores):
  - global AUC of the harm score and the ranker for the flag (all pairs pooled);
  - within-user AUC (per user with at least one flagged and one unflagged pair, weighted by flags);
  - flag rate of each user's top 20 by the ranker, by the harm score, and of all pairs, on split 0.

usage: python 04_research/r12_mismatch_yambda/03_within_user.py
Writes outputs/within_user.csv
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

OUT = Path(__file__).resolve().parent / "outputs"
_spec = importlib.util.spec_from_file_location("m01", Path(__file__).resolve().parent / "01_mismatch.py")
m01 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m01)


def top_rate(df, key, k=20):
    return df.sort_values(["u", key], ascending=[True, False]).groupby("u").head(k).flag.mean()


def main():
    rows = []
    for events in ("rec", "organic"):
        cand, _, _ = m01.data(events)
        within = []
        for _, g in cand.groupby("u"):
            if 0 < g.flag.sum() < len(g):
                within.append((roc_auc_score(g.flag, -g.score), roc_auc_score(g.flag, -g.ranker), g.flag.sum()))
        within = np.array(within)
        test, cal = m01.split(cand, 0)
        rows.append({"events": events,
                     "global_auc_harm": roc_auc_score(cand.flag, -cand.score),
                     "global_auc_ranker": roc_auc_score(cand.flag, -cand.ranker),
                     "within_user_auc_harm": np.average(within[:, 0], weights=within[:, 2]),
                     "within_user_auc_ranker": np.average(within[:, 1], weights=within[:, 2]),
                     "users_with_flags": len(within),
                     "cal_flag_rate_all": cal.flag.mean(), "cal_top20_ranker": top_rate(cal, "ranker"),
                     "cal_top20_harm": top_rate(cal, "score"), "test_top20_ranker": top_rate(test, "ranker")})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "within_user.csv", index=False)
    print(df.round(4).T.to_string())


if __name__ == "__main__":
    main()
