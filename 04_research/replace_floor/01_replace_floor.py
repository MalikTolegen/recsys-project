"""Open issue: why can Replace not reach 50% and 75% reductions on Yambda, even with the oracle?

Replace fills every slot the filter frees with one of the user's "safe" items (consumed earlier, not
flagged, played past a cutoff, shown again; 03_temporal_drift/08_build_curves.py). Its outcome is the
flag on that second exposure. If safe items are themselves flagged, a list made only of safe items
still carries risk, and no threshold can push the risk below that floor.

For each dataset and window this measures, from the Replace curves:
  base          unfiltered risk (grid index 0)
  floor         risk with every candidate replaced (strictest threshold)
  lowest        lowest mean risk over the whole grid
  flag rate per served item, for candidates (unfiltered) and for safe items (everything replaced)
and the largest reduction any threshold can reach, 1 - lowest / base of the first window.

usage: python 04_research/replace_floor/01_replace_floor.py
Writes outputs/replace_floor.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.evaluate import WC
from tcrc.paths import PROCESSED

OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(parents=True, exist_ok=True)
K = 20


def measure(wc, dataset, run):
    base0 = wc.loss[wc.rows(wc.windows[0]), 0].mean()
    rows = []
    for w in wc.windows:
        r = wc.rows(w)
        mean = wc.loss[r].mean(0)
        size0, size_all = wc.size[r, 0].mean(), wc.size[r, -1].mean()
        rows.append({"dataset": dataset, "run": run, "window": int(w), "lists": int(r.sum()),
                     "base": mean[0], "floor": mean[-1], "lowest": mean.min(),
                     "floor_over_base0": mean[-1] / base0, "lowest_over_base0": mean.min() / base0,
                     "flag_rate_candidates": mean[0] * K / size0 if size0 else np.nan,
                     "flag_rate_safe_items": mean[-1] * K / size_all if size_all else np.nan,
                     "safe_items_per_list": wc.n_safe[r, -1].mean(), "list_size_all_replaced": size_all})
    return rows


def main():
    rows = []
    for events in ("rec", "organic"):
        rows += measure(WC.load(PROCESSED / "yambda" / "curves" / f"{events}_replace.npz"), f"yambda-{events}", 0)
    for run in range(10):
        rows += measure(WC.load(PROCESSED / "kuairand" / "curves" / f"run{run}_replace.npz"), "kuairand", run)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "replace_floor.csv", index=False)
    s = df.groupby("dataset").agg(
        lists=("lists", "mean"), flag_rate_candidates=("flag_rate_candidates", "mean"),
        flag_rate_safe_items=("flag_rate_safe_items", "mean"), safe_items_per_list=("safe_items_per_list", "mean"),
        floor_over_base0=("floor_over_base0", "mean"), lowest_over_base0=("lowest_over_base0", "mean"),
        weeks_lowest_above_half=("lowest_over_base0", lambda x: (x > 0.5).mean()),
        weeks_lowest_above_quarter=("lowest_over_base0", lambda x: (x > 0.25).mean()))
    s["max_reduction"] = 1 - s.lowest_over_base0
    print(s.round(4).to_string())


if __name__ == "__main__":
    main()
