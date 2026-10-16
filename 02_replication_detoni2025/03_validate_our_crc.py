"""Validate our CRC implementation (tcrc.crc) against the released RecSys'25 / TORS code on KuaiRand.

Replicates ranker_kuairand.py (Remove, LightGCL score, NCF ranker, k=20) for the given runs:
same split (train_test_split, random_state=run), LightGCL scores shifted by their global
minimum, calibration lists ranked by the LightGCL score (the released code's choice), test
lists ranked by NCF, gamma grid linspace(min, max of calibration scores, 100), alpha grid
linspace(0, base, 25). Compares gamma and test risk H(S,X) with the committed CSV, and
re-implements the released nDCG (filtered predictions vs unfiltered ratings) next to the
correct one.

usage: python 02_replication_detoni2025/03_validate_our_crc.py [runs...]   (default: 0)
-> 02_replication_detoni2025/outputs/validate_crc.csv
"""
import pickle
import sys
import zlib

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from tcrc.crc import K, build_curves, crc_index
from tcrc.paths import HARM_REPO, KUAIRAND_SCORES, KUAIRAND_SPLITS, OUT_REPLICATION

COMMITTED = (HARM_REPO / "results" / "01_results_remove_replace" /
             "results_kuairand_remove_lightgcl_harm_10_0.0_0.3_100_False_all.csv")
OUT = OUT_REPLICATION


def load_scores(run, model):
    with open(KUAIRAND_SCORES / f"test_{run}_{model}_False_0.3_100.zlib.pickle", "rb") as f:
        d = pickle.loads(zlib.decompress(f.read()))
    return pd.DataFrame([(u, i, float(s)) for u, items in d.items() for i, s in items.items()],
                        columns=["user_id", "video_id", "s"])


def released_ndcg(pred_filtered, true_full, k=K):
    """ndcg_at_k from src/utils.py, called as in process_user (Remove branch)."""
    order = np.argsort(-pred_filtered)
    ideal = np.argsort(-true_full)
    n = min(k, len(pred_filtered))
    dcg = sum(true_full[order[i]] / np.log2(i + 2) for i in range(n))
    idcg = sum(true_full[ideal[i]] / np.log2(i + 2) for i in range(n))
    return dcg / idcg if idcg > 0 else 0


def run_one(run):
    temp = pd.read_table(KUAIRAND_SPLITS / f"test_calibration_{run}_False_0.3.txt", header=None, sep=" ",
                         names=["user_id", "video_id", "is_hate", "fraction_play_time", "NONE", "NONE2"])
    test, cal = train_test_split(temp, test_size=0.3, stratify=temp["is_hate"], random_state=run)
    lg = load_scores(run, "lightgcl")
    lg["s"] -= lg["s"].min()
    ncf = load_scores(run, "ncf").rename(columns={"s": "r"})

    def prep(d):
        d = d[d.groupby("user_id")["user_id"].transform("count") >= K]
        d = d.merge(lg, on=["user_id", "video_id"]).merge(ncf, on=["user_id", "video_id"])
        return d.rename(columns={"user_id": "u", "is_hate": "flag", "fraction_play_time": "rel"})

    test, cal = prep(test), prep(cal)
    grid = np.linspace(cal.s.min(), cal.s.max(), 100)
    cal_c = build_curves(cal, grid, rank="s", score="s")              # released code: rank by score
    test_c = build_curves(test, np.concatenate([[-np.inf], grid]), rank="r", score="s")
    base = test_c.loss[:, 0].mean()
    alphas = np.linspace(0.0, base, num=25)[::-1]
    idx = crc_index(cal_c.loss, alphas, monotone=False)

    committed = pd.read_csv(COMMITTED, float_precision="high")
    committed = committed[(committed.run_id == run) & (committed.alpha >= 0)].reset_index(drop=True)
    rows = []
    for a, g in zip(alphas, idx):
        gamma = grid[g]
        # released nDCG (misaligned) and the correct nDCG from the curves, at this gamma
        nd_rel = []
        for u, d in test.groupby("u"):
            keep = d.s.to_numpy() >= gamma
            nd_rel.append(released_ndcg(d.r.to_numpy()[keep], d.rel.to_numpy()))
        rows.append({"run": run, "alpha": a, "gamma": gamma, "H": test_c.loss[:, g + 1].mean(),
                     "ndcg_released_formula": np.mean(nd_rel), "ndcg_correct": test_c.ndcg[:, g + 1].mean()})
    ours = pd.DataFrame(rows)
    # align targets by position (both grids are linspace(0, base, 25), largest first)
    committed = committed.sort_values("alpha", ascending=False).reset_index(drop=True)
    m = pd.concat([ours, committed[["alpha", "gamma", "H(S,X)", "nDCG @ k"]].add_suffix("_c")], axis=1)
    m = m.rename(columns={"H(S,X)_c": "H(S,X)", "nDCG @ k_c": "nDCG @ k"})
    print(f"run {run}: {len(m)} targets | base risk {base:.8f} vs committed alpha max {committed.alpha.max():.8f} "
          f"| max |alpha - committed| = {np.abs(m.alpha - m.alpha_c).max():.3g}")
    print(f"  max |gamma - committed| = {np.abs(m.gamma - m.gamma_c).max():.3g} | "
          f"max |H - committed| = {np.abs(m.H - m['H(S,X)']).max():.3g} | "
          f"max |released-formula nDCG - committed nDCG| = {np.abs(m.ndcg_released_formula - m['nDCG @ k']).max():.3g}")
    print(f"  correct nDCG - published nDCG: mean {np.mean(m.ndcg_correct - m['nDCG @ k']):+.4f}, "
          f"range [{np.min(m.ndcg_correct - m['nDCG @ k']):+.4f}, {np.max(m.ndcg_correct - m['nDCG @ k']):+.4f}]")
    return m


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    runs = [int(r) for r in sys.argv[1:]] or [0]
    pd.concat([run_one(r) for r in runs]).to_csv(OUT / "validate_crc.csv", index=False)
