"""R14 check 3: drift-penalty intervals that respect the correlation between neighbouring weeks.

03_temporal_drift/09 (and R9, R11) bootstrap the drift penalty at age h by resampling calibration weeks t
independently. Neighbouring weeks drift together, so that interval is too narrow. Here a moving-block
bootstrap over t: resample runs of L consecutive calibration weeks (L = 1 is the original i.i.d.
bootstrap, L = 4 and 8 are a month and two months), 4,000 draws, 95% percentile interval.

Sources: canonical drift penalty (03_temporal_drift/outputs/temporal_rows.csv, Remove), R9's frozen and
never-ageing models (04_research/r9_model_ageing/outputs/penalty_rows.csv), and the population-weighted
penalty (outputs/population_penalty.csv).

usage: python 04_research/r14_review_checks/03_block_bootstrap.py
Writes outputs/block_bootstrap.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.paths import ROOT

OUT = Path(__file__).resolve().parent / "outputs"
BLOCKS = (1, 4, 8)
DRAWS = 4000


def block_ci(x, L, rng, draws=DRAWS):
    """Moving-block bootstrap of the mean of the series x (ordered by calibration week)."""
    n = len(x)
    k = int(np.ceil(n / L))
    starts = rng.integers(0, n - L + 1, size=(draws, k))
    idx = (starts[:, :, None] + np.arange(L)[None, None, :]).reshape(draws, -1)[:, :n]
    m = x[idx].mean(1)
    return np.quantile(m, 0.025), np.quantile(m, 0.975)


def series():
    t = pd.read_csv(ROOT / "03_temporal_drift" / "outputs" / "temporal_rows.csv")
    t = t[t.dataset.str.startswith("yambda") & (t.strategy == "remove")]
    yield "canonical (F5)", t.rename(columns={"penalty": "pen"})[["dataset", "rho", "h", "t", "pen"]]
    r9 = pd.read_csv(ROOT / "04_research" / "r9_model_ageing" / "outputs" / "penalty_rows.csv")
    for arm, name in (("A", "R9 frozen (A)"), ("B", "R9 never ages (B)")):
        d = r9[r9.arm == arm].rename(columns={"penalty": "pen"})
        yield name, d[["dataset", "rho", "h", "t", "pen"]]
    p = pd.read_csv(OUT / "population_penalty.csv")
    p = p[p.scheme == "population"].assign(dataset="yambda-" + p.events)
    yield "population weights (R14)", p.rename(columns={"penalty": "pen"})[["dataset", "rho", "h", "t", "pen"]]


def main():
    rng = np.random.default_rng(0)
    rows = []
    for source, d in series():
        for (ds, rho, h), g in d[d.h.isin([1, 4, 8, 12])].groupby(["dataset", "rho", "h"]):
            x = g.sort_values("t").pen.to_numpy()
            row = {"source": source, "dataset": ds, "rho": rho, "h": h, "weeks": len(x), "penalty": x.mean()}
            for L in BLOCKS:
                lo, hi = block_ci(x, L, rng)
                row[f"lo_L{L}"], row[f"hi_L{L}"] = lo, hi
            rows.append(row)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "block_bootstrap.csv", index=False)
    show = df[df.h == 12].copy()
    for L in BLOCKS:
        show[f"L{L}"] = [f"[{100 * a:+.1f}, {100 * b:+.1f}]" for a, b in zip(show[f"lo_L{L}"], show[f"hi_L{L}"])]
    show["penalty"] = (100 * show.penalty).round(1)
    print(show[["source", "dataset", "rho", "weeks", "penalty", "L1", "L4", "L8"]].to_string(index=False))


if __name__ == "__main__":
    main()
