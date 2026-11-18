"""R11 step 3: R9's model-ageing comparison for one seed.

Arm A is the seed's own frozen model (01_train_seed.py). Arm B (never ages) and arm C (retrained
every 4 weeks) are trained exactly as in 04_research/r9_model_ageing/01, with the seed changed (model
initialisation, batch order and B's fold split), and use the seed's ranker.

  B   drift penalty against age (03_temporal_drift/09's audit) for A and B          -> F29
  C   weekly redeployment with plain CRC for A, B and C (r9_model_ageing/03)          -> F30 (optional)

usage: python 04_research/r11_seeds/03_r9_seed.py SEED [C]
Writes 04_research/r11_seeds/outputs/seed_<SEED>/r9_{penalty,weekly}_summary.csv
"""
import importlib.util
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.crc import crc_index
from tcrc.evaluate import WC
from tcrc.paths import PROCESSED, ROOT

SAMPLE = PROCESSED / "yambda" / "sample"
SEEDS = PROCESSED / "yambda" / "seeds"
OUT = Path(__file__).resolve().parent / "outputs"
RHOS = (0.25, 0.5, 0.75)


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


r9train = load("r9train", "04_research/r9_model_ageing/01_train_arms.py")
r9curves = load("r9curves", "04_research/r9_model_ageing/02_build_curves.py")
tv09 = load("tv09", "03_temporal_drift/09_temporal_validity.py")


def candidates(src):
    """r9_model_ageing/02's candidate lists with the seed's ranker."""
    pairs = pd.read_parquet(SAMPLE / "pairs.parquet", columns=["u", "i", "w", "flag1", "played1", "organic1"])
    ranker = pd.read_parquet(src / "scores.parquet", columns=["u", "i", "ranker"])
    warm = pairs[pairs.i.notna()].astype({"i": "int64", "u": "int64"}).merge(ranker, on=["u", "i"])
    cand = warm[warm.w >= 13]
    cand = cand.assign(flag=cand.flag1.astype(float), rel=cand.played1 / 100.0)
    gmap = pd.read_parquet(SAMPLE / "users.parquet", columns=["u", "grp"]).set_index("u").grp
    return cand, gmap


def main():
    seed = int(sys.argv[1])
    with_c = "C" in sys.argv[2:]
    src, out = SEEDS / f"s{seed}", OUT / f"seed_{seed}"
    dest = src / "r9"
    dest.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    r9train.train07.SEED = seed
    r9train.SEED = seed
    r9train.DEST = dest
    t0 = time.time()
    warm, n_u, n_i = r9train.load_warm()
    if not (dest / "scores_B.parquet").exists():
        r9train.arm_b(warm, n_u, n_i)
    if with_c and not (dest / f"scores_C{r9train.REFRESH[-1]}.parquet").exists():
        r9train.arm_c(warm, n_u, n_i, r9train.REFRESH)
    print(f"[seed {seed}] models trained ({time.time() - t0:.0f}s)", flush=True)

    cand, gmap = candidates(src)
    for events in ("rec", "organic"):
        r9curves.build(cand, pd.read_parquet(dest / "scores_B.parquet"), list(range(13, 43)), events, gmap,
                       dest / f"curves_B_{events}.npz")
        if with_c:
            for r in r9train.REFRESH:
                weeks = [w for w in range(r - 1, r + 4) if 13 <= w <= 42]
                r9curves.build(cand, pd.read_parquet(dest / f"scores_C{r}.parquet"), weeks, events, gmap,
                               dest / f"curves_C{r}_{events}.npz")
    print(f"[seed {seed}] curves built ({time.time() - t0:.0f}s)", flush=True)

    summ = []
    for events in ("rec", "organic"):
        for arm, path in (("A", src / "curves" / f"{events}_remove.npz"), ("B", dest / f"curves_B_{events}.npz")):
            rows = tv09.audit(WC.load(path), f"yambda-{events}", "remove", max_h=12)
            summ.append(tv09.summarize(pd.DataFrame(rows)).assign(arm=arm))
    pd.concat(summ).assign(seed=seed).to_csv(out / "r9_penalty_summary.csv", index=False)
    print(f"[seed {seed}] penalty done ({time.time() - t0:.0f}s)", flush=True)

    if with_c:
        rows = []
        for events in ("rec", "organic"):
            A = WC.load(src / "curves" / f"{events}_remove.npz")
            cache = {"A": A, "B": WC.load(dest / f"curves_B_{events}.npz")}
            cache.update({f"C{r}": WC.load(dest / f"curves_C{r}_{events}.npz") for r in r9train.REFRESH})
            base0 = A.loss[A.rows(13), 0].mean()
            for rho in RHOS:
                alpha = (1 - rho) * base0
                for v in range(18, 43):
                    r = max(x for x in r9train.REFRESH if x <= v)
                    for arm, key in (("A", "A"), ("B", "B"), ("C", f"C{r}")):
                        wc = cache[key]
                        g = int(crc_index(wc.loss[wc.rows(v - 1)], alpha)[0])
                        m = wc.metrics(wc.rows(v), g)
                        rows.append({"events": events, "arm": arm, "rho": rho, "v": v,
                                     "risk_over_alpha": m["loss"] / alpha, "ndcg": m["ndcg"]})
        df = pd.DataFrame(rows)
        s = df.groupby(["events", "rho", "arm"]).agg(
            risk_over_alpha=("risk_over_alpha", "mean"), share_above=("risk_over_alpha", lambda x: (x > 1).mean()),
            ndcg=("ndcg", "mean")).reset_index()
        s.assign(seed=seed).to_csv(out / "r9_weekly_summary.csv", index=False)
        print(f"[seed {seed}] weekly done ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
