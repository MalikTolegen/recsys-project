"""Per-(window, user) loss / nDCG / Recall curves for the temporal experiments.

yambda   weekly windows 13-42 of the stratified sample; candidates = first exposures on warm
         items (events: rec = recommendation-driven [main], organic = TORS-comparable check);
         score = 1 - P(flag) from the frozen NCF-harm, ranker = frozen NCF, relevance = played
         share. Safe pool as of each window start: earlier pairs not flagged, played share >
         0.9 (TORS Yambda beta) and re-exposed (outcome = second-exposure flag / played share).
kuairand 4-day windows over the released test+calibration pairs of runs 0-9, authors' scores
         (LightGCL filter, NCF ranker). Safe pool: released definition (beta = 0) restricted to
         training pairs first seen before the window.
Only the top-K safe items per user can ever be served, so the pool is cut there (exact).

usage: python 03_temporal_drift/08_build_curves.py yambda [rec|organic] | kuairand [runs...]
Writes data/processed/<dataset>/curves/*.npz
"""
import sys
import time

import numpy as np
import pandas as pd

from tcrc.crc import K, build_curves, score_grid
from tcrc.kuairand import COLS, load_run
from tcrc.paths import KUAIRAND_SPLITS, PROCESSED

WEEK, KR_WINDOW_DAYS = 7 * 86400, 4
YAMBDA_BETA = 0.9


def top_safe(safe, k=K):
    return safe.sort_values(["u", "rank"], ascending=[True, False]).groupby("u", sort=False).head(k)


def save(path, curves_by_window, extra):
    wins = np.concatenate([np.full(len(c.users), w) for w, c in curves_by_window])
    parts = [c for _, c in curves_by_window]
    np.savez_compressed(path, win=wins, users=np.concatenate([c.users for c in parts]),
                        grid=parts[0].grid, **{f: np.concatenate([getattr(c, f) for c in parts])
                                               for f in ("loss", "size", "ndcg", "recall", "n_safe")}, **extra)


def yambda(events):
    t0 = time.time()
    S = PROCESSED / "yambda" / "sample"
    pairs = pd.read_parquet(S / "pairs.parquet", columns=["u", "i", "w", "t1", "flag1", "played1", "organic1",
                                                         "t2", "flag2", "played2"])
    scores = pd.read_parquet(S / "scores.parquet")
    groups = pd.read_parquet(S / "users.parquet", columns=["u", "grp"])
    warm = pairs[pairs.i.notna()].astype({"i": "int64", "u": "int64"}).merge(scores, on=["u", "i"])
    grid = score_grid(warm.loc[warm.w < 13, "score"].to_numpy(), 200)
    cand_all = warm[(warm.w >= 13) & (warm.organic1 == (events == "organic"))]
    cand_all = cand_all.assign(flag=cand_all.flag1.astype(float), rel=cand_all.played1 / 100.0)
    safe_all = pairs[(~pairs.flag1) & (pairs.played1 / 100.0 > YAMBDA_BETA) & pairs.t2.notna()]
    safe_all = pd.DataFrame({"u": safe_all.u.astype("int64").values, "t1": safe_all.t1.values,
                             "rank": safe_all.played1.values / 100.0,
                             "flag": safe_all.flag2.astype(float).values, "rel": safe_all.played2.values / 100.0})
    out = {"remove": [], "replace": []}
    for w in range(13, 43):
        cand = cand_all[cand_all.w == w]
        safe = top_safe(safe_all[safe_all.t1 < w * WEEK])
        out["remove"].append((w, build_curves(cand, grid, rank="ranker", score="score")))
        out["replace"].append((w, build_curves(cand, grid, rank="ranker", score="score", safe=safe)))
        print(f"week {w}: {len(out['remove'][-1][1].users)} users with >= {K} candidates "
              f"({time.time() - t0:.0f}s)", flush=True)
    dest = PROCESSED / "yambda" / "curves"
    dest.mkdir(parents=True, exist_ok=True)
    gmap = dict(zip(groups.u, groups.grp))
    for strategy, cw in out.items():
        users = np.concatenate([c.users for _, c in cw])
        save(dest / f"{events}_{strategy}.npz", cw, {"grp": np.array([gmap[u] for u in users])})


def kuairand(runs):
    t0 = time.time()
    t1 = pd.read_parquet(PROCESSED / "kuairand" / "pairs.parquet", columns=["uid", "item_id", "t1"])
    t1.columns = ["u", "item", "t1"]
    dest = PROCESSED / "kuairand" / "curves"
    dest.mkdir(parents=True, exist_ok=True)
    for run in runs:
        temp = load_run(run)
        day = (temp.t1 // 86400).astype(int).clip(lower=1)
        temp["w"] = (day - 1) // KR_WINDOW_DAYS
        grid = score_grid(temp.s.to_numpy(), 200)
        train = pd.read_table(KUAIRAND_SPLITS / f"train_{run}_False_0.3.txt", header=None, sep=" ", names=COLS)
        train = train.dropna()
        train = train[(train.flag == 0) & (train.rel > 0.0)].merge(t1, on=["u", "item"])
        safe_all = pd.DataFrame({"u": train.u.values, "t1": train.t1.values, "rank": train.rel.values,
                                 "flag": train.flag2.values.astype(float), "rel": train.rel2.values})
        temp = temp.assign(flag=temp.flag.astype(float))
        out = {"remove": [], "replace": []}
        for w in sorted(temp.w.unique()):
            cand = temp[temp.w == w]
            start = (1 + w * KR_WINDOW_DAYS) * 86400
            safe = top_safe(safe_all[safe_all.t1 < start])
            out["remove"].append((w, build_curves(cand, grid, rank="r", score="s")))
            out["replace"].append((w, build_curves(cand, grid, rank="r", score="s", safe=safe)))
        for strategy, cw in out.items():
            save(dest / f"run{run}_{strategy}.npz", cw, {})
        print(f"run {run}: windows {[len(c.users) for _, c in out['remove']]} ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "yambda":
        yambda(sys.argv[2] if len(sys.argv) > 2 else "rec")
    else:
        kuairand([int(r) for r in sys.argv[2:]] or list(range(10)))
