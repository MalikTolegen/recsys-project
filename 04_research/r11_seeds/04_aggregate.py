"""R11 step 4: combine the per-seed summaries into mean, spread and intervals.

For every analysis, reads outputs/seed_*/<name>_summary.csv and writes outputs/<name>_seeds.csv with,
per row key, the number of seeds and the mean, standard deviation, min and max of every numeric column.
Shares of windows above alpha also get a 95% Wilson interval over windows for the canonical seed
(2026, the model behind F1-F32), because one week is 4 points with 25 served weeks.

usage: python 04_research/r11_seeds/04_aggregate.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent / "outputs"
CANONICAL = 2026
NAMES = ("temporal", "corrections", "gap", "hp", "group", "tail", "alarm", "norefill", "r9_penalty", "r9_weekly")
DISCRETE = ("rho", "h", "m", "delta", "k", "c", "run", "window")
COUNTS = ("windows", "pairs")


def wilson(p, n, z=1.96):
    """95% Wilson score interval for a share p observed on n windows."""
    p, n = np.asarray(p, float), np.asarray(n, float)
    denom = 1 + z ** 2 / n
    centre = (p + z ** 2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / denom
    return centre - half, centre + half


def aggregate(name):
    files = sorted(OUT.glob(f"seed_*/{name}_summary.csv"))
    if not files:
        return None
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    keys = [c for c in df.columns if df[c].dtype == object] + [c for c in DISCRETE if c in df.columns]
    values = [c for c in df.columns if c not in keys and c != "seed" and np.issubdtype(df[c].dtype, np.number)]
    g = df.groupby(keys, dropna=False)
    out = g.seed.nunique().rename("n_seeds").to_frame()
    for stat in ("mean", "std", "min", "max"):
        out = out.join(g[values].agg(stat).add_suffix(f"_{stat}"))
    out = out.reset_index()
    count = next((c for c in COUNTS if c in df.columns), None)
    shares = [c for c in values if "share" in c or "above" in c]
    if count and shares:
        canon = df[df.seed == CANONICAL].set_index(keys)
        for c in shares:
            lo, hi = wilson(canon[c], canon[count])
            ci = pd.DataFrame({f"{c}_canonical": canon[c], f"{c}_wilson_lo": lo, f"{c}_wilson_hi": hi})
            out = out.merge(ci.reset_index(), on=keys, how="left")
    out.to_csv(OUT / f"{name}_seeds.csv", index=False)
    return out


def main():
    for name in NAMES:
        out = aggregate(name)
        if out is not None:
            print(f"{name}: {len(out)} rows, seeds {int(out.n_seeds.min())}-{int(out.n_seeds.max())}")


if __name__ == "__main__":
    main()
