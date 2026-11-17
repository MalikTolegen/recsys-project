"""R10: curves of the "no refill" serving rule on the same lists as 03_temporal_drift/08.

No refill: the ranker's top 20 is fixed first, then items below the threshold are dropped and
nothing moves up (tcrc.crc.list_curves, refill=False). Same candidates, scores, ranker and
threshold grid as 08's Remove curves; only the serving rule changes.

usage: python 04_research/r10_no_refill/01_build_curves.py yambda [rec|organic] | kuairand [runs...]
Writes data/processed/<dataset>/curves/<events>_norefill.npz, run<r>_norefill.npz
"""
import importlib.util
import sys
import time

import numpy as np
import pandas as pd

from tcrc.crc import build_curves, score_grid
from tcrc.kuairand import load_run
from tcrc.paths import PROCESSED, ROOT

_spec = importlib.util.spec_from_file_location("curves08", ROOT / "03_temporal_drift" / "08_build_curves.py")
curves08 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(curves08)


def yambda(events):
    t0 = time.time()
    S = PROCESSED / "yambda" / "sample"
    pairs = pd.read_parquet(S / "pairs.parquet", columns=["u", "i", "w", "flag1", "played1", "organic1"])
    scores = pd.read_parquet(S / "scores.parquet")
    groups = pd.read_parquet(S / "users.parquet", columns=["u", "grp"])
    warm = pairs[pairs.i.notna()].astype({"i": "int64", "u": "int64"}).merge(scores, on=["u", "i"])
    grid = score_grid(warm.loc[warm.w < 13, "score"].to_numpy(), 200)  # as in 08
    cand_all = warm[(warm.w >= 13) & (warm.organic1 == (events == "organic"))]
    cand_all = cand_all.assign(flag=cand_all.flag1.astype(float), rel=cand_all.played1 / 100.0)
    cw = [(w, build_curves(cand_all[cand_all.w == w], grid, rank="ranker", score="score", refill=False))
          for w in range(13, 43)]
    gmap = dict(zip(groups.u, groups.grp))
    users = np.concatenate([c.users for _, c in cw])
    curves08.save(PROCESSED / "yambda" / "curves" / f"{events}_norefill.npz", cw,
                  {"grp": np.array([gmap[u] for u in users])})
    print(f"yambda {events}: {len(users):,} lists ({time.time() - t0:.0f}s)", flush=True)


def kuairand(runs):
    t0 = time.time()
    for run in runs:
        temp = load_run(run)
        day = (temp.t1 // 86400).astype(int).clip(lower=1)
        temp["w"] = (day - 1) // curves08.KR_WINDOW_DAYS
        grid = score_grid(temp.s.to_numpy(), 200)  # as in 08
        temp = temp.assign(flag=temp.flag.astype(float))
        cw = [(w, build_curves(temp[temp.w == w], grid, rank="r", score="s", refill=False))
              for w in sorted(temp.w.unique())]
        curves08.save(PROCESSED / "kuairand" / "curves" / f"run{run}_norefill.npz", cw, {})
        print(f"kuairand run {run} ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "yambda":
        yambda(sys.argv[2] if len(sys.argv) > 2 else "rec")
    else:
        kuairand([int(r) for r in sys.argv[2:]] or list(range(10)))
