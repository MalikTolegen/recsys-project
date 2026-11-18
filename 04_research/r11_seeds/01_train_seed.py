"""R11 step 1: train the Yambda recommender with one seed and build its curves.

Exactly 03_temporal_drift/07 (harm model and ranker, epochs chosen on week 12, refit on weeks 0-12,
2 CPU threads) with the seed changed, then the Remove curves of 08 and the no-refill curves of R10
for rec and organic events. KuaiRand uses the authors' fixed scores and does not change with the seed.

Seed 2026 is the seed of the existing model. Running it here checks that training is reproducible
on this machine: its scores must equal data/processed/yambda/sample/scores.parquet.

usage: python 04_research/r11_seeds/01_train_seed.py SEED
Writes data/processed/yambda/seeds/s<SEED>/{scores.parquet, curves/*.npz} and
04_research/r11_seeds/outputs/seed_<SEED>/{training,weekly_auc}.csv
"""
import importlib.util
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from tcrc.crc import build_curves, score_grid
from tcrc.paths import PROCESSED, ROOT

SAMPLE = PROCESSED / "yambda" / "sample"
SEEDS = PROCESSED / "yambda" / "seeds"
OUT = Path(__file__).resolve().parent / "outputs"


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


train07 = load("train07", "03_temporal_drift/07_train_models.py")   # sets 2 threads, as the original run
curves08 = load("curves08", "03_temporal_drift/08_build_curves.py")


def train(seed, dest, out):
    """03_temporal_drift/07 main() with SEED = seed; returns the scored warm pairs."""
    train07.SEED = seed  # read by make_model and fit at call time
    t0 = time.time()
    pairs = pd.read_parquet(SAMPLE / "pairs.parquet", columns=["u", "i", "w", "flag1", "played1", "organic1"])
    warm = pairs[pairs.i.notna()].copy()
    warm["i"] = warm.i.astype("int64")
    warm["u"] = warm.u.astype("int64")
    warm["share"] = warm.played1 / 100.0
    n_u = int(pairs.u.max()) + 1
    n_i = int(pd.read_parquet(SAMPLE / "items.parquet", columns=["i"]).i.max()) + 1
    P = train07.PREFIX_WEEKS
    prefix = warm[warm.w < P]
    max_share = float(prefix.share.max())
    tr, va = prefix[prefix.w < P - 1], prefix[prefix.w == P - 1]
    histories, models = [], {}
    for kind, target in (("harm", "flag1"), ("ranker", "share")):
        model = train07.make_model(n_u, n_i, kind, max_share)
        hist = train07.fit(model, kind, tr.u.values, tr.i.values, tr[target].values.astype(np.float32),
                           train07.MAX_EPOCHS, val=(va.u.values, va.i.values, va[target].values.astype(np.float32)))
        best = max(hist, key=lambda r: r["val_metric"])["epoch"]
        model = train07.make_model(n_u, n_i, kind, max_share)
        train07.fit(model, kind, prefix.u.values, prefix.i.values, prefix[target].values.astype(np.float32), best)
        models[kind] = model
        histories += [dict(r, selected_epochs=best) for r in hist]
        print(f"[seed {seed}] {kind}: {best} epochs ({time.time() - t0:.0f}s)", flush=True)
    pd.DataFrame(histories).to_csv(out / "training.csv", index=False)
    risk = train07.predict(models["harm"], warm.u.values, warm.i.values)
    warm["p_flag"] = 1.0 / (1.0 + np.exp(-risk)) if risk.min() < 0 or risk.max() > 1 else risk
    warm["score"] = 1.0 - warm.p_flag
    warm["ranker"] = train07.predict(models["ranker"], warm.u.values, warm.i.values)
    warm[["u", "i", "score", "ranker"]].to_parquet(dest / "scores.parquet", index=False)
    rows = []
    for (w, organic), g in warm.groupby(["w", "organic1"]):
        if g.flag1.nunique() == 2:
            rows.append({"w": w, "organic": organic, "auc_score": roc_auc_score(g.flag1, -g.score)})
    pd.DataFrame(rows).to_csv(out / "weekly_auc.csv", index=False)
    return warm


def curves(warm, dest):
    """08's Yambda Remove curves (refill) and R10's no-refill curves, for rec and organic."""
    groups = pd.read_parquet(SAMPLE / "users.parquet", columns=["u", "grp"])
    gmap = dict(zip(groups.u, groups.grp))
    grid = score_grid(warm.loc[warm.w < 13, "score"].to_numpy(), 200)
    (dest / "curves").mkdir(exist_ok=True)
    for events in ("rec", "organic"):
        cand = warm[(warm.w >= 13) & (warm.organic1 == (events == "organic"))]
        cand = cand.assign(flag=cand.flag1.astype(float), rel=cand.played1 / 100.0)
        for name, refill in (("remove", True), ("norefill", False)):
            cw = [(w, build_curves(cand[cand.w == w], grid, rank="ranker", score="score", refill=refill))
                  for w in range(13, 43)]
            users = np.concatenate([c.users for _, c in cw])
            curves08.save(dest / "curves" / f"{events}_{name}.npz", cw, {"grp": np.array([gmap[u] for u in users])})
        print(f"  curves {events} done", flush=True)


def main():
    seed = int(sys.argv[1])
    dest, out = SEEDS / f"s{seed}", OUT / f"seed_{seed}"
    dest.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    warm = train(seed, dest, out)
    if seed == 2026:
        old = pd.read_parquet(SAMPLE / "scores.parquet")
        new = pd.read_parquet(dest / "scores.parquet")
        same = old.equals(new)
        diff = float(np.abs(old.score.to_numpy() - new.score.to_numpy()).max()) if len(old) == len(new) else np.nan
        print(f"seed 2026 reproduces the existing scores exactly: {same} (max score difference {diff:.2e})",
              flush=True)
    curves(warm, dest)
    print(f"seed {seed} done ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
