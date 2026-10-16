"""Train the frozen Yambda recommender on the prefix (weeks 0-12) and score all pairs.

Two models, both the TORS NCF architecture (RankerNN, unchanged):
  ranker  NCF regression on the played share (MSE), outputs in [0, max training share]
          (the KuaiRand bounds; the released Yambda branch used the MovieLens [1, 5] range)
  harm    NCF-harm: BCE-with-logits on the flag label with pos_weight = #neg / #pos, as in
          the released "ncfharm" option; the risk-control score is s = 1 - P(flag)
LightGCL is ~12-25 s per step on this CPU (full-graph sparse propagation), i.e. days per
epoch, so it is left for a GPU run.

Epochs are chosen on a temporal split inside the prefix (train weeks 0-11, validate week 12),
then each model is refit on weeks 0-12 for that many epochs. Nothing after week 12 is used.

Writes data/processed/yambda/sample/scores.parquet (u, i, score, ranker for every warm pair of
sampled users) and 03_temporal_drift/outputs/yambda_model_{training,weekly_auc}.csv.
"""
import time

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.metrics import roc_auc_score

from tcrc.models import RankerNN
from tcrc.paths import OUT_TEMPORAL, PROCESSED

SAMPLE = PROCESSED / "yambda" / "sample"
RES = OUT_TEMPORAL
RES.mkdir(parents=True, exist_ok=True)
PREFIX_WEEKS, MAX_EPOCHS, PATIENCE, BATCH, LR, SEED = 13, 15, 2, 8192, 1e-3, 2026
torch.set_num_threads(2)


def make_model(n_u, n_i, kind, max_share):
    torch.manual_seed(SEED)
    if kind == "ranker":
        return RankerNN(n_u, n_i, num_genres=1, max_output_value=max_share, min_output_value=0)
    return RankerNN(n_u, n_i, num_genres=1, max_output_value=1, min_output_value=0)


def fit(model, kind, u, i, y, epochs, val=None):
    """Train for `epochs`; with `val`, return the per-epoch validation metric instead."""
    u, i, y = torch.as_tensor(u), torch.as_tensor(i), torch.as_tensor(y, dtype=torch.float32)
    if kind == "ranker":
        loss_fn = nn.MSELoss()
    else:
        loss_fn = nn.BCEWithLogitsLoss(pos_weight=torch.tensor([(y == 0).sum().item() / y.sum().item()]))
    opt = torch.optim.Adam(model.parameters(), lr=LR)
    genre = torch.zeros(BATCH, 1)
    history = []
    gen = torch.Generator().manual_seed(SEED)
    for epoch in range(1, epochs + 1):
        model.train()
        model.disable_sigmoid_in_forward(kind == "harm")  # logits for BCE, as in train_model
        perm = torch.randperm(len(y), generator=gen)
        total = 0.0
        for s in range(0, len(y), BATCH):
            idx = perm[s:s + BATCH]
            opt.zero_grad()
            loss = loss_fn(model(u[idx], i[idx], genre[:len(idx)]), y[idx])
            loss.backward()
            opt.step()
            total += loss.item() * len(idx)
        model.disable_sigmoid_in_forward(False)
        row = {"kind": kind, "epoch": epoch, "train_loss": total / len(y)}
        if val is not None:
            row["val_metric"] = evaluate(model, kind, *val)
            print(f"  {kind} epoch {epoch}: train loss {row['train_loss']:.4f} | val {row['val_metric']:.4f}", flush=True)
        history.append(row)
        if val is not None:
            best = max(history, key=lambda r: r["val_metric"])["epoch"]
            if epoch - best >= PATIENCE:  # early stopping on the week-12 validation metric
                break
    return history


@torch.no_grad()
def predict(model, u, i, batch=500_000):
    model.eval()
    out = np.empty(len(u), dtype=np.float32)
    u, i = torch.as_tensor(u), torch.as_tensor(i)
    for s in range(0, len(u), batch):
        n = len(u[s:s + batch])
        out[s:s + n] = model(u[s:s + batch], i[s:s + batch], torch.zeros(n, 1)).numpy()
    return out


def evaluate(model, kind, u, i, y):
    """Validation metric, higher is better: flag AUC for harm, negative MSE for the ranker."""
    pred = predict(model, u, i)
    return roc_auc_score(y, pred) if kind == "harm" else -float(np.mean((pred - y) ** 2))


def main():
    t0 = time.time()
    pairs = pd.read_parquet(SAMPLE / "pairs.parquet", columns=["u", "i", "w", "flag1", "played1", "organic1"])
    warm = pairs[pairs.i.notna()].copy()
    warm["i"] = warm.i.astype("int64")
    warm["u"] = warm.u.astype("int64")
    warm["share"] = warm.played1 / 100.0
    n_u = int(pairs.u.max()) + 1
    n_i = int(pd.read_parquet(SAMPLE / "items.parquet", columns=["i"]).i.max()) + 1
    prefix = warm[warm.w < PREFIX_WEEKS]
    max_share = float(prefix.share.max())
    print(f"{len(warm):,} warm pairs, {len(prefix):,} in prefix | {n_u:,} users, {n_i:,} items "
          f"| max share {max_share:.2f} ({time.time() - t0:.0f}s)", flush=True)

    tr, va = prefix[prefix.w < PREFIX_WEEKS - 1], prefix[prefix.w == PREFIX_WEEKS - 1]
    histories, models = [], {}
    for kind, target in (("harm", "flag1"), ("ranker", "share")):
        print(f"[{kind}] epoch selection: train weeks 0-{PREFIX_WEEKS - 2}, validate week {PREFIX_WEEKS - 1}", flush=True)
        model = make_model(n_u, n_i, kind, max_share)
        hist = fit(model, kind, tr.u.values, tr.i.values, tr[target].values.astype(np.float32), MAX_EPOCHS,
                   val=(va.u.values, va.i.values, va[target].values.astype(np.float32)))
        best = max(hist, key=lambda r: r["val_metric"])["epoch"]
        print(f"[{kind}] best epoch {best}; refit on weeks 0-{PREFIX_WEEKS - 1} ({time.time() - t0:.0f}s)", flush=True)
        model = make_model(n_u, n_i, kind, max_share)
        fit(model, kind, prefix.u.values, prefix.i.values, prefix[target].values.astype(np.float32), best)
        models[kind] = model
        histories += [dict(r, selected_epochs=best) for r in hist]
    pd.DataFrame(histories).to_csv(RES / "yambda_model_training.csv", index=False)

    risk = predict(models["harm"], warm.u.values, warm.i.values)
    warm["p_flag"] = 1.0 / (1.0 + np.exp(-risk)) if risk.min() < 0 or risk.max() > 1 else risk
    warm["score"] = 1.0 - warm.p_flag  # filter keeps items with score >= lambda
    warm["ranker"] = predict(models["ranker"], warm.u.values, warm.i.values)
    warm[["u", "i", "score", "ranker"]].to_parquet(SAMPLE / "scores.parquet", index=False)

    # Model staleness: weekly flag AUC of the frozen score model on first exposures.
    rows = []
    for (w, organic), g in warm.groupby(["w", "organic1"]):
        if g.flag1.nunique() == 2:
            rows.append({"w": w, "organic": organic, "pairs": len(g), "flags": int(g.flag1.sum()),
                         "auc_score": roc_auc_score(g.flag1, -g.score),
                         "auc_ranker": roc_auc_score(g.flag1, -g.ranker)})
    auc = pd.DataFrame(rows)
    auc.to_csv(RES / "yambda_model_weekly_auc.csv", index=False)
    print(auc[auc.organic == False].round(3).to_string(index=False))  # noqa: E712
    print(f"done ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
