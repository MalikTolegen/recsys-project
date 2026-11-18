"""R11 step 2: rerun every Yambda analysis of the report on one seed's curves.

Calls each analysis' own evaluate() and summarize() unchanged, on the curves of
data/processed/yambda/seeds/s<SEED>/curves/ (built by 01_train_seed.py). KuaiRand does not depend on
the seed and is not rerun.

  temporal     drift penalty against threshold age      03_temporal_drift/09   (F5)
  corrections  weekly redeployment, all methods          03_temporal_drift/10   (F7)
  gap          margin decomposition                      r2_conservativeness/01 (F12)
  hp           per-week guarantees (RCPS, LTT)           r6_high_probability/01 (F16-F17)
  group        per-group guarantees                      r4_group_guarantees/01 (F21-F22)
  tail         tail guarantees                           r5_tail_guarantees/01  (F24-F26)
  alarm        recalibration schedules and alarms        r8_alarm/01            (F18-F20)
  norefill     refill vs no refill                       r10_no_refill/02       (F31-F32)

usage: python 04_research/r11_seeds/02_evaluate_seed.py SEED [module ...]
Writes 04_research/r11_seeds/outputs/seed_<SEED>/<module>_summary.csv (small, in git) and the row
files to data/processed/yambda/seeds/s<SEED>/rows/ (git-ignored).
"""
import importlib.util
import sys
import time
from pathlib import Path

import pandas as pd

from tcrc.evaluate import WC
from tcrc.paths import PROCESSED, ROOT

SEEDS = PROCESSED / "yambda" / "seeds"
OUT = Path(__file__).resolve().parent / "outputs"
TUNE = [14, 15, 16, 17]


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_temporal(c):
    m = load("m09", "03_temporal_drift/09_temporal_validity.py")
    rows = sum((m.audit(c(e, "remove"), f"yambda-{e}", "remove", max_h=12) for e in ("rec", "organic")), [])
    df = pd.DataFrame(rows)
    return df, m.summarize(df)


def run_corrections(c):
    m = load("m10", "03_temporal_drift/10_corrections.py")
    rows = sum((m.evaluate(c(e, "remove"), f"yambda-{e}", "remove", 0, first_eval=18, tune_windows=TUNE)
                for e in ("rec", "organic")), [])
    df = pd.DataFrame(rows)
    return df, m.summarize(df)


def run_gap(c):
    m = load("mr2", "04_research/r2_conservativeness/01_decompose_gap.py")
    rows = sum((m.evaluate(c(e, "remove"), f"yambda-{e}", 0, first_eval=18) for e in ("rec", "organic")), [])
    df = pd.DataFrame(rows)
    return df, df.groupby(["dataset", "rho", "setting"])[["realized", *m.PARTS, "n"]].mean().reset_index()


def run_simple(name, rel):
    def run(c):
        m = load(name, rel)
        rows = []
        for e in ("rec", "organic"):
            wc = c(e, "remove")
            rows += m.evaluate(wc, f"yambda-{e}") if name == "mr4" else \
                m.evaluate(wc, f"yambda-{e}", 0, first_eval=18)
        df = pd.DataFrame(rows)
        return df, m.summarize(df)
    return run


def run_norefill(c):
    m = load("mr10", "04_research/r10_no_refill/02_compare.py")
    rows = sum((m.evaluate({"refill": c(e, "remove"), "norefill": c(e, "norefill")}, f"yambda-{e}", 0,
                           tune=tuple(TUNE), first_eval=18) for e in ("rec", "organic")), [])
    df = pd.DataFrame(rows)
    s = df.groupby(["phase", "dataset", "rho", "rule", "method"]).agg(
        risk_over_alpha=("risk_over_alpha", "mean"), worst=("risk_over_alpha", "max"),
        share_above=("risk_over_alpha", lambda x: (x > 1).mean()), ndcg=("ndcg", "mean"),
        size=("size", "mean"), windows=("ndcg", "size")).reset_index()
    return df, s


MODULES = {
    "temporal": run_temporal,
    "corrections": run_corrections,
    "gap": run_gap,
    "hp": run_simple("mr6", "04_research/r6_high_probability/01_high_probability.py"),
    "group": run_simple("mr4", "04_research/r4_group_guarantees/01_group_crc.py"),
    "tail": run_simple("mr5", "04_research/r5_tail_guarantees/01_tail_crc.py"),
    "alarm": run_simple("mr8", "04_research/r8_alarm/01_alarm_recalibration.py"),
    "norefill": run_norefill,
}


def main():
    seed = int(sys.argv[1])
    names = sys.argv[2:] or list(MODULES)
    src = SEEDS / f"s{seed}"
    out, rows_dir = OUT / f"seed_{seed}", src / "rows"
    out.mkdir(parents=True, exist_ok=True)
    rows_dir.mkdir(parents=True, exist_ok=True)
    cache = {}

    def curves(events, name):
        key = (events, name)
        if key not in cache:
            cache[key] = WC.load(src / "curves" / f"{events}_{name}.npz")
        return cache[key]

    t0 = time.time()
    for name in names:
        df, s = MODULES[name](curves)
        df.to_csv(rows_dir / f"{name}_rows.csv", index=False)
        s.assign(seed=seed).to_csv(out / f"{name}_summary.csv", index=False)
        print(f"[seed {seed}] {name} done ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
