"""R9: train the harm models of the two new arms and score the Yambda pairs.

Arm A ("frozen") is the existing model of 03_temporal_drift/07 (trained on weeks 0-12); it is
not retrained here. The two new arms change only the harm model; the ranker stays A's frozen
ranker, the candidate lists and the threshold grid procedure stay as in 03_temporal_drift/08.

  B  "never ages": cross-fitted over a random pair-level split of all 43 weeks, as the
     KuaiRand model was trained on a random split. Post-prefix warm pairs are split into two
     folds (seed 2026); model B_k is trained on all prefix pairs plus the other fold, and scores
     fold k. Every evaluated pair is scored out of sample, by a model that has seen half of the
     same week and every later week. Lists stay complete.
  C  "refreshed": retrained every 4 weeks. Model C_r is trained on all warm pairs of weeks
     0..r-2 and serves weeks r..r+3, recalibrated weekly on the previous week (r-1..r+2), so
     calibration and served weeks are never in its training data. r = 17, 21, ..., 41.

Same architecture, loss, optimizer, seed and number of epochs (2, chosen for A on week 12) as A.
Items are A's warm items (seen >= 5 times in weeks 0-12); later new items stay cold and are
excluded in every arm, so all arms are compared on identical lists.

usage: python 04_research/r9_model_ageing/01_train_arms.py B | C [r ...]
Writes data/processed/yambda/r9/scores_B.parquet and scores_C<r>.parquet (u, i, w, score).
"""
import importlib.util
import sys
import time

import numpy as np
import pandas as pd
import torch

from tcrc.paths import PROCESSED, ROOT

SAMPLE = PROCESSED / "yambda" / "sample"
DEST = PROCESSED / "yambda" / "r9"
PREFIX_WEEKS, EPOCHS, SEED = 13, 2, 2026
REFRESH = tuple(range(17, 42, 4))  # 17, 21, ..., 41

# Reuse the exact training code of the frozen model (03_temporal_drift/07_train_models.py).
_spec = importlib.util.spec_from_file_location("train07", ROOT / "03_temporal_drift" / "07_train_models.py")
train07 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(train07)
torch.set_num_threads(4)


def load_warm():
    pairs = pd.read_parquet(SAMPLE / "pairs.parquet", columns=["u", "i", "w", "flag1"])
    warm = pairs[pairs.i.notna()].astype({"u": "int64", "i": "int64"}).reset_index(drop=True)
    n_u = int(pairs.u.max()) + 1
    n_i = int(pd.read_parquet(SAMPLE / "items.parquet", columns=["i"]).i.max()) + 1
    return warm, n_u, n_i


def train_harm(train, n_u, n_i, label):
    t0 = time.time()
    model = train07.make_model(n_u, n_i, "harm", 1.0)
    hist = train07.fit(model, "harm", train.u.values, train.i.values,
                       train.flag1.values.astype(np.float32), EPOCHS)
    print(f"  [{label}] {len(train):,} pairs, {int(train.flag1.sum()):,} flags, "
          f"loss {hist[-1]['train_loss']:.4f} ({time.time() - t0:.0f}s)", flush=True)
    return model


def score(model, df):
    risk = train07.predict(model, df.u.values, df.i.values)
    p = 1.0 / (1.0 + np.exp(-risk)) if risk.min() < 0 or risk.max() > 1 else risk
    return 1.0 - p  # filter keeps items with score >= lambda, as in 07


def arm_b(warm, n_u, n_i):
    post = warm.w >= PREFIX_WEEKS
    fold = np.full(len(warm), -1)
    fold[post.to_numpy()] = np.random.default_rng(SEED).integers(0, 2, int(post.sum()))
    out = []
    for k in (0, 1):
        model = train_harm(warm[fold != k], n_u, n_i, f"B fold {k}")  # prefix + other fold
        held = warm[fold == k]
        out.append(held.assign(score=score(model, held), fold=k))
        if k == 0:  # prefix scores (in sample) for the threshold grid, and a scale check
            pre = warm[~post]
            pre_scores = {k: score(model, pre)}
        else:
            pre_scores[k] = score(model, pre)
    q = np.linspace(0.05, 0.95, 19)
    diff = np.abs(np.quantile(pre_scores[0], q) - np.quantile(pre_scores[1], q)).max()
    print(f"  B folds: max quantile gap of prefix scores {diff:.4f}", flush=True)
    out.append(pre.assign(score=pre_scores[0], fold=-1))
    res = pd.concat(out, ignore_index=True)[["u", "i", "w", "score", "fold"]]
    res.to_parquet(DEST / "scores_B.parquet", index=False)


def arm_c(warm, n_u, n_i, refresh):
    for r in refresh:
        model = train_harm(warm[warm.w <= r - 2], n_u, n_i, f"C r={r}")
        keep = warm[(warm.w >= r - 1) & (warm.w <= r + 3)]
        pre = warm[warm.w < PREFIX_WEEKS]  # for the threshold grid, as in 08
        res = pd.concat([keep.assign(score=score(model, keep)), pre.assign(score=score(model, pre))])
        res[["u", "i", "w", "score"]].to_parquet(DEST / f"scores_C{r}.parquet", index=False)


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    warm, n_u, n_i = load_warm()
    print(f"{len(warm):,} warm pairs ({time.time() - t0:.0f}s)", flush=True)
    if sys.argv[1] == "B":
        arm_b(warm, n_u, n_i)
    else:
        arm_c(warm, n_u, n_i, [int(r) for r in sys.argv[2:]] or REFRESH)
    print(f"done ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
