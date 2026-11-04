"""R8 check: is harm concentrated in a few lists (users)? That is why the risk alarm is slow (LOG 2026-11-04).

For every dataset, over the served evaluation windows, on the unfiltered lists (threshold index 0):
  harm_rate        mean list loss (share of flagged items)
  lists_with_harm  share of lists with at least one flagged item
  top1_share       share of all flagged items that sit in the 1% of lists with the most flags
  top10_share      the same for the top 10% of lists (equals 1 when fewer than 10% of lists have any
                   harm, as on all our datasets; then it carries no information)
  dispersion       q * k with q = E[x^2] / E[x]. About 1 if every item were flagged independently with the
                   same probability; the larger, the more the harm sits in a few lists
  effective_lists  lists per window / dispersion: how many "independent" lists a week is worth for
                   detecting a change in risk
If dispersion is well above 1 and a few percent of lists carry most of the harm, the delay of the risk
alarm is explained by the data, not by its tuning.

usage: python 04_research/r8_alarm/04_check_concentration.py   (seconds)
Writes outputs/concentration.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.crc import K
from tcrc.evaluate import WC
from tcrc.paths import PROCESSED

OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(parents=True, exist_ok=True)


def stats(x, n_windows):
    x = np.sort(np.asarray(x, float))[::-1]
    total = x.sum()
    top = lambda f: x[: max(1, int(round(f * len(x))))].sum() / total if total > 0 else np.nan
    disp = (x ** 2).mean() / x.mean() * K if x.mean() > 0 else np.nan
    per_window = len(x) / n_windows
    return {"lists_per_window": per_window, "harm_rate": x.mean(), "lists_with_harm": (x > 0).mean(),
            "top1_share": top(0.01), "top10_share": top(0.10), "dispersion": disp,
            "effective_lists_per_window": per_window / disp if disp > 0 else np.nan}


def main():
    rows = []
    for events in ("rec", "organic"):
        path = PROCESSED / "yambda" / "curves" / f"{events}_remove.npz"
        if path.exists():
            wc = WC.load(path)
            served = wc.win >= 18
            rows.append({"dataset": f"yambda-{events}", **stats(wc.loss[served, 0], len(np.unique(wc.win[served])))})
    parts = []
    for run in range(10):
        path = PROCESSED / "kuairand" / "curves" / f"run{run}_remove.npz"
        if path.exists():
            wc = WC.load(path)
            served = wc.win >= 2
            parts.append(stats(wc.loss[served, 0], len(np.unique(wc.win[served]))))
    if parts:
        rows.append({"dataset": "kuairand (mean of runs)", **pd.DataFrame(parts).mean().to_dict()})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "concentration.csv", index=False)
    print(df.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
