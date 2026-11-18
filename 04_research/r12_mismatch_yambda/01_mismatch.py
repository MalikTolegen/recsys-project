"""R12: does the released pipeline's calibration-test mismatch (F4, KuaiRand) also appear on Yambda?

The journal version (TORS) introduces the inflation constants on Yambda. Its code
(external/risk-controlling-recommender-systems) builds calibration lists as the RecSys code does:
  - ranked by the harm score (src/calibration.py, process_gammas: argsort(-predictions), with the harm
    scores passed as `predictions`), while served lists are ranked by the ranker (src/utils.py);
  - replacement items count as unflagged in calibration (calibration.py: harmful_items[...] = 0) but
    carry their observed second-view flag when served (utils.py: second_time_feedback);
  - the calibration risk is multiplied by `weight_calibration` (w, 1.2 in their Yambda runs).
It splits interactions at random (ranker.py: train_test_split 70/30, stratified on the flag).

We rebuild that construction on our Yambda sample with our frozen NCF scores (the authors' Yambda scores
are not released), so this tests the mechanism on Yambda, not their exact numbers:
  - candidates: first exposures on warm items in weeks 13-42 (out of the model's training weeks), rec or
    organic events, pooled over weeks per user (a random split ignores time);
  - split: 10 random 70/30 test/calibration splits, stratified on the flag (as ranker.py); lists need
    >= 20 pairs on each side, so the same users appear in both;
  - safe pool for Replace: the user's prefix pairs (weeks 0-12) not flagged, played share > 0.9 and seen
    again; outcome = second-view flag (03_temporal_drift/08's definition), disjoint from the candidates;
  - targets: 25 levels, alpha = linspace(0, unfiltered test risk, 25), as the released code.
Variants (as 02_replication_detoni2025/04_pipeline_mismatch.py):
  released      calibration ranked by the harm score, replacements unflagged, first grid point meeting
                the bound (no monotonization), w = 1
  released_w1.2 / released_w2  the same with the TORS inflation constants
  consistent    calibration built exactly like the served lists, same selection rule
  monotone      consistent + per-list monotonization (valid CRC)

usage: python 04_research/r12_mismatch_yambda/01_mismatch.py [rec|organic ...]   (~1 h for both)
Writes outputs/mismatch_{rows,summary}.csv
"""
import importlib.util
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.crc import build_curves, crc_index, score_grid
from tcrc.paths import PROCESSED, ROOT

SAMPLE = PROCESSED / "yambda" / "sample"
OUT = Path(__file__).resolve().parent / "outputs"
RUNS = range(10)
BETA = 0.9  # 03_temporal_drift/08's Yambda safe-pool threshold (TORS Yambda beta)


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


curves08 = load("curves08", "03_temporal_drift/08_build_curves.py")
mismatch = load("mismatch", "02_replication_detoni2025/04_pipeline_mismatch.py")


def data(events):
    pairs = pd.read_parquet(SAMPLE / "pairs.parquet", columns=["u", "i", "w", "flag1", "played1", "organic1",
                                                                "t2", "flag2", "played2"])
    scores = pd.read_parquet(SAMPLE / "scores.parquet")
    warm = pairs[pairs.i.notna()].astype({"i": "int64", "u": "int64"}).merge(scores, on=["u", "i"])
    grid = score_grid(warm.loc[warm.w < 13, "score"].to_numpy(), 200)  # as in 08
    cand = warm[(warm.w >= 13) & (warm.organic1 == (events == "organic"))]
    cand = cand.assign(flag=cand.flag1.astype(float), rel=cand.played1 / 100.0)[["u", "score", "ranker", "flag", "rel"]]
    safe = pairs[(pairs.w < 13) & (~pairs.flag1) & (pairs.played1 / 100.0 > BETA) & pairs.t2.notna()]
    safe = pd.DataFrame({"u": safe.u.astype("int64").values, "rank": safe.played1.values / 100.0,
                         "flag": safe.flag2.astype(float).values, "rel": safe.played2.values / 100.0})
    return cand.reset_index(drop=True), curves08.top_safe(safe), grid


def split(cand, run):
    """70/30 test/calibration split stratified on the flag, then keep users with >= 20 pairs on both sides."""
    rng = np.random.default_rng(run)
    is_cal = np.zeros(len(cand), bool)
    for f in (0.0, 1.0):
        idx = np.nonzero(cand.flag.to_numpy() == f)[0]
        is_cal[rng.choice(idx, size=int(round(0.3 * len(idx))), replace=False)] = True
    test, cal = cand[~is_cal], cand[is_cal]
    both = set(test.u[test.groupby("u").u.transform("count") >= 20]) & set(cal.u[cal.groupby("u").u.transform("count") >= 20])
    return test[test.u.isin(both)], cal[cal.u.isin(both)]


def run_one(cand, safe, grid, events, run):
    test, cal = split(cand, run)
    safe_zero = safe.assign(flag=0.0)
    rows = []
    for strategy in ("remove", "replace"):
        sp = safe if strategy == "replace" else None
        test_c = build_curves(test, grid, rank="ranker", score="score", safe=sp)
        base = test_c.loss[:, 0].mean()
        floor = test_c.loss[:, -1].mean()  # risk with every candidate removed: no threshold goes below it
        alphas = np.linspace(0.0, base, 25)[::-1]
        released = build_curves(cal, grid, rank="score", score="score",
                                safe=safe_zero if strategy == "replace" else None)
        consistent = build_curves(cal, grid, rank="ranker", score="score", safe=sp)
        variants = {"released": (released, False, 1.0), "released_w1.2": (released, False, 1.2),
                    "released_w2": (released, False, 2.0), "consistent": (consistent, False, 1.0),
                    "monotone": (consistent, True, 1.0)}
        for name, (cal_c, mono, w) in variants.items():
            idx = crc_index(cal_c.loss, alphas, weight=w, monotone=mono)
            for a, g in zip(alphas, idx):
                rows.append({"events": events, "run": run, "strategy": strategy, "variant": name, "alpha": a,
                             "base": base, "floor": floor, "feasible": bool(floor <= a),
                             "desired_pct": 100 * (1 - a / base), "risk": test_c.loss[:, g].mean(),
                             "cal_base": cal_c.loss[:, 0].mean(), "ndcg": test_c.ndcg[:, g].mean(),
                             "size": test_c.size[:, g].mean(), "n_test": len(test_c.users)})
    return rows


def summarize(df):
    out = []
    for events, d in df.groupby("events"):
        s = mismatch.summarize(d).assign(events=events, scope="all targets")
        f = d[d.feasible | (d.strategy == "remove")]  # Replace: only targets the floor allows (F27)
        sf = mismatch.summarize(f).assign(events=events, scope="feasible targets")
        out += [s, sf]
    return pd.concat(out, ignore_index=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    rows = []
    for events in sys.argv[1:] or ("rec", "organic"):
        cand, safe, grid = data(events)
        for run in RUNS:
            rows += run_one(cand, safe, grid, events, run)
            print(f"{events} run {run} ({time.time() - t0:.0f}s)", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "mismatch_rows.csv", index=False)
    s = summarize(df)
    s.to_csv(OUT / "mismatch_summary.csv", index=False)
    print(s.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
