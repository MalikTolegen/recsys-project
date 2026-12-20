"""Recompute headline results of the report from the per-list curves in this folder. No download needed.

Runs the same evaluation code as the full pipeline (03_temporal_drift/09 and 10, 04_research/r10_no_refill)
on Yambda, recommended traffic: every threshold is calibrated again, week by week, and served on the
following weeks. Each recomputed number is compared with the value in the report.

usage: python reproduce/reproduce.py
Prints the two tables, writes reproduce/results.csv and exits with an error if a number differs.
"""
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
from tcrc.evaluate import WC  # noqa: E402

# Values printed in the report: risk / alpha, % of weeks above alpha, nDCG@20 (50% reduction target)
WEEKLY = {
    "CRC on the last week": ("crc", 0.64, 0, 0.676),
    "Recency-weighted CRC, last 4 weeks": ("recency", 0.68, 0, 0.685),
    "CRC with inflation w = 2": ("tors_w2", 0.33, 0, 0.550),
    "Rolling Risk Control": ("rrc", 0.91, 20, 0.602),
    "CRC without refill": ("norefill", 0.90, 24, 0.721),
    "Oracle": ("oracle", 0.98, 0, 0.726),
}
# Drift penalty of a 12-week-old threshold, % of alpha, by reduction target
PENALTY = {0.25: 7.9, 0.50: 10.5, 0.75: 15.7}


def script(path):
    """Import a numbered script of the pipeline as a module."""
    spec = spec_from_file_location(Path(path).stem, ROOT / path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def curves(z, rule):
    loss, ndcg = z[f"{rule}_flagged"] / 20, z[f"{rule}_ndcg"].astype(float)
    unused = np.broadcast_to(np.nan, loss.shape)
    n, m = loss.shape
    return WC(z["week"].astype(int), np.arange(n), np.arange(m), loss, unused, ndcg, unused, unused)


def main():
    z = np.load(HERE / "yambda_rec_curves.npz")
    refill, norefill = curves(z, "refill"), curves(z, "norefill")
    weeks = refill.windows
    print(f"{len(refill.win):,} lists of 20 items, weeks {weeks[0]}-{weeks[-1]}\n")
    results = []

    def check(name, metric, value, reported, digits):
        ok = f"{value:.{digits}f}" == f"{reported:.{digits}f}"
        results.append({"result": name, "metric": metric, "recomputed": value, "report": reported, "match": ok})
        return f"{value:.{digits}f} ({reported:.{digits}f})" + ("" if ok else " DIFFERS")

    print("1/2  Weekly recalibration, 50% reduction, 25 served weeks ...", flush=True)
    rows = pd.DataFrame(script("03_temporal_drift/10_corrections.py").evaluate(
        refill, "yambda-rec", "remove", 0, first_eval=18, tune_windows=[14, 15, 16, 17]))
    rows["risk_over_alpha"] = rows.risk / rows.alpha
    nr = pd.DataFrame(script("04_research/r10_no_refill/02_compare.py").evaluate(
        {"refill": refill, "norefill": norefill}, "yambda-rec", 0, tune=(14, 15, 16, 17), first_eval=18))
    nr = nr[(nr.phase == "eval") & (nr.rule == "norefill") & (nr.method == "crc")].assign(method="norefill")
    rows = pd.concat([rows, nr])
    rows = rows[rows.rho == 0.5]
    print("\nRecomputed (value in the report)\n")
    print(f"{'Method':<36}{'Risk / alpha':<16}{'Weeks above %':<16}nDCG@20")
    for name, (method, risk, above, ndcg) in WEEKLY.items():
        d = rows[rows.method == method]
        print(f"{name:<36}{check(name, 'risk / alpha', d.risk_over_alpha.mean(), risk, 2):<16}"
              f"{check(name, 'weeks above alpha, %', 100 * (d.risk_over_alpha > 1).mean(), above, 0):<16}"
              f"{check(name, 'nDCG@20', d.ndcg.mean(), ndcg, 3)}")

    print("\n2/2  Drift penalty of a 12-week-old threshold ...", flush=True)
    validity = script("03_temporal_drift/09_temporal_validity.py")
    s = pd.DataFrame(validity.audit(refill, "yambda-rec", "remove", max_h=12))
    s = s[s.h == 12].groupby("rho").penalty.mean() * 100
    print("\nRecomputed (value in the report), % of alpha\n")
    for rho, reported in PENALTY.items():
        print(f"{rho:.0%} reduction".ljust(36) + check(f"drift penalty, {rho:.0%} reduction", "% of alpha", s[rho], reported, 1))

    results = pd.DataFrame(results)
    results.to_csv(HERE / "results.csv", index=False, float_format="%.6f", lineterminator="\n")
    print(f"\n{results.match.sum()} of {len(results)} numbers match the report.")
    sys.exit(0 if results.match.all() else 1)


if __name__ == "__main__":
    main()
