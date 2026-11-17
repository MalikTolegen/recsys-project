"""R9: loss / nDCG curves of the Yambda lists under the harm models of arms B and C.

Exactly the candidate lists of 03_temporal_drift/08 (first exposures on warm items, weeks 13-42,
rec or organic events, >= 20 candidates per list, Remove strategy) and A's frozen ranker; only the
harm score that the filter thresholds comes from the arm's model. The threshold grid is built as
in 08: 200 quantiles of the model's scores on the prefix weeks 0-12.

  B   one file per event type, weeks 13-42
  C   one file per refresh model r and event type, weeks r-1..r+3 (calibration and served weeks)

Arm A uses the existing data/processed/yambda/curves/<events>_remove.npz.

usage: python 04_research/r9_model_ageing/02_build_curves.py A | B | C
(A only checks that this code reproduces 08's curves from A's scores.)
Writes data/processed/yambda/r9/curves_B_<events>.npz, curves_C<r>_<events>.npz
"""
import importlib.util
import sys
import time

import numpy as np
import pandas as pd

from tcrc.crc import build_curves, score_grid
from tcrc.paths import PROCESSED, ROOT

SAMPLE = PROCESSED / "yambda" / "sample"
R9 = PROCESSED / "yambda" / "r9"
REFRESH = tuple(range(17, 42, 4))

_spec = importlib.util.spec_from_file_location("curves08", ROOT / "03_temporal_drift" / "08_build_curves.py")
curves08 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(curves08)


def load_candidates():
    pairs = pd.read_parquet(SAMPLE / "pairs.parquet", columns=["u", "i", "w", "flag1", "played1", "organic1"])
    ranker = pd.read_parquet(SAMPLE / "scores.parquet", columns=["u", "i", "ranker"])
    warm = pairs[pairs.i.notna()].astype({"i": "int64", "u": "int64"}).merge(ranker, on=["u", "i"])
    cand = warm[warm.w >= 13]
    cand = cand.assign(flag=cand.flag1.astype(float), rel=cand.played1 / 100.0)
    gmap = pd.read_parquet(SAMPLE / "users.parquet", columns=["u", "grp"]).set_index("u").grp
    return cand, gmap


def build(cand, scores, weeks, events, gmap, path):
    """Curves of the given weeks with the harm `scores` (u, i, w, score; prefix rows give the grid)."""
    grid = score_grid(scores.loc[scores.w < 13, "score"].to_numpy(), 200)
    c = cand[(cand.organic1 == (events == "organic")) & cand.w.isin(weeks)]
    c = c.merge(scores[["u", "i", "score"]], on=["u", "i"], how="left")
    assert c.score.notna().all(), "every candidate must have an arm score"
    cw = [(w, build_curves(c[c.w == w], grid, rank="ranker", score="score")) for w in weeks]
    users = np.concatenate([cv.users for _, cv in cw])
    curves08.save(path, cw, {"grp": np.array([gmap[u] for u in users])})
    return sum(len(cv.users) for _, cv in cw)


def main():
    t0 = time.time()
    cand, gmap = load_candidates()
    arm = sys.argv[1]
    for events in ("rec", "organic"):
        if arm == "A":  # check: A's scores through this code must reproduce 08's curves exactly
            a = pd.read_parquet(SAMPLE / "scores.parquet", columns=["u", "i", "score"])
            w = pd.read_parquet(SAMPLE / "pairs.parquet", columns=["u", "i", "w"]).dropna()
            a = a.merge(w.astype({"u": "int64", "i": "int64"}), on=["u", "i"])
            build(cand, a, list(range(13, 43)), events, gmap, R9 / f"curves_A_{events}.npz")
            old = np.load(PROCESSED / "yambda" / "curves" / f"{events}_remove.npz")
            new = np.load(R9 / f"curves_A_{events}.npz")
            same = all(np.array_equal(old[f], new[f]) for f in ("win", "users", "grid", "loss", "ndcg"))
            print(f"A {events}: identical to 08's curves: {same}", flush=True)
        elif arm == "B":
            s = pd.read_parquet(R9 / "scores_B.parquet")
            n = build(cand, s, list(range(13, 43)), events, gmap, R9 / f"curves_B_{events}.npz")
            print(f"B {events}: {n:,} lists ({time.time() - t0:.0f}s)", flush=True)
        else:
            for r in REFRESH:
                path = R9 / f"scores_C{r}.parquet"
                if not path.exists():
                    continue
                weeks = [w for w in range(r - 1, r + 4) if 13 <= w <= 42]
                n = build(cand, pd.read_parquet(path), weeks, events, gmap, R9 / f"curves_C{r}_{events}.npz")
                print(f"C{r} {events}: weeks {weeks[0]}-{weeks[-1]}, {n:,} lists ({time.time() - t0:.0f}s)",
                      flush=True)


if __name__ == "__main__":
    main()
