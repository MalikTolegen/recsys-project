"""R3: does the drift penalty track the distance between calibration and served window?

Joins outputs/distance_rows.csv with 03_temporal_drift/outputs/temporal_rows.csv (Remove) on
(dataset, run, t, h). For each dataset and target, Spearman correlation of the drift penalty
with each proxy:
  h          the threshold's age (the baseline any proxy must beat)
  tv_size    label-free TV lower bound (items served per threshold)
  tv_loss    TV lower bound on size + flagged curves (needs the served window's labels)
  base_shift log(unfiltered risk of served / calibration window) (needs labels)
"overall" uses all pairs; "within age" first subtracts each age's mean from both variables, so
it asks whether the proxy explains variation that age does not. 95% CIs: bootstrap over
calibration windows (and runs), 1000 repetitions.

usage: python 04_research/r3_drift_proxy/02_correlate.py   (after 01)
Writes outputs/correlation_summary.csv, outputs/pairs.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from tcrc.paths import OUT_TEMPORAL

OUT = Path(__file__).resolve().parent / "outputs"
PROXIES = ("h", "tv_size", "tv_loss", "base_shift")
BOOT = 1000


def within(d, col):
    return d[col] - d.groupby("h")[col].transform("mean")


def corr(d, x, mode):
    if mode == "within age":
        if x == "h":
            return np.nan
        return spearmanr(within(d, x), within(d, "penalty")).statistic
    return spearmanr(d[x], d["penalty"]).statistic


def main():
    dist = pd.read_csv(OUT / "distance_rows.csv")
    dist["base_shift"] = np.log(dist.base_test / dist.base_cal)
    temp = pd.read_csv(OUT_TEMPORAL / "temporal_rows.csv")
    temp = temp[(temp.strategy == "remove") & temp.feasible]
    df = temp[["dataset", "run", "rho", "t", "h", "alpha", "penalty", "excess"]].merge(
        dist, on=["dataset", "run", "t", "h"], how="inner")
    df.to_csv(OUT / "pairs.csv", index=False)
    rng = np.random.default_rng(0)
    out = []
    for (ds, rho), d in df.groupby(["dataset", "rho"]):
        clusters = d.groupby(["run", "t"]).indices
        keys = list(clusters)
        boots = []
        for _ in range(BOOT):
            pick = rng.integers(0, len(keys), len(keys))
            boots.append(d.iloc[np.concatenate([clusters[keys[i]] for i in pick])])
        for mode in ("overall", "within age"):
            for x in PROXIES:
                est = corr(d, x, mode)
                if np.isnan(est):
                    continue
                bs = np.array([corr(b, x, mode) for b in boots])
                out.append({"dataset": ds, "rho": rho, "mode": mode, "proxy": x, "pairs": len(d),
                            "spearman": est, "lo": np.nanquantile(bs, 0.025), "hi": np.nanquantile(bs, 0.975)})
        print(f"{ds} {rho} done", flush=True)
    s = pd.DataFrame(out)
    s.to_csv(OUT / "correlation_summary.csv", index=False)
    s["cell"] = s.spearman.round(2).astype(str) + " [" + s.lo.round(2).astype(str) + ", " + s.hi.round(2).astype(str) + "]"
    print(s.pivot_table(index=["dataset", "rho", "mode"], columns="proxy", values="cell", aggfunc="first").to_string())
    # how large would the TV bound be? B * TV / alpha with B = 1
    df["bound_term"] = df.tv_loss.clip(lower=0) / df.alpha
    print(df.groupby(["dataset", "rho"]).bound_term.median().round(1).to_string())


if __name__ == "__main__":
    main()
