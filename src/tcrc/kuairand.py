"""KuaiRand-Harm data with the authors' precomputed scores (RecSys'25 release).

For a run r: the test+calibration pairs (30% of pairs, unseen by the models) with
  s  LightGCL score shifted by its global minimum (risk-control score; filter keeps s >= lambda)
  r  NCF predicted watch fraction (ranker)
  flag, rel (= observed watch fraction), t1 (first-exposure time, seconds since 2022-04-07 UTC+8)
and the training pairs, from which the safe pool is built as in the released code.
"""
import pickle
import zlib

import pandas as pd
from sklearn.model_selection import train_test_split

from tcrc.paths import KUAIRAND_SCORES, KUAIRAND_SPLITS, PROCESSED

COLS = ["u", "item", "flag", "rel", "flag2", "rel2"]


def load_scores(run, model):
    with open(KUAIRAND_SCORES / f"test_{run}_{model}_False_0.3_100.zlib.pickle", "rb") as f:
        d = pickle.loads(zlib.decompress(f.read()))
    return pd.DataFrame([(u, i, float(s)) for u, items in d.items() for i, s in items.items()],
                        columns=["u", "item", "v"])


def load_run(run, with_time=True):
    """Test+calibration pairs of run `run` with scores (and timestamps), in file order.

    with_time=True adds the first-exposure time t1, which needs data/processed/kuairand/
    pairs.parquet (03_temporal_drift/03_build_kuairand_pairs.py). The replication stage
    does not need timestamps and uses with_time=False.
    """
    temp = pd.read_table(KUAIRAND_SPLITS / f"test_calibration_{run}_False_0.3.txt", header=None, sep=" ",
                         names=COLS)[["u", "item", "flag", "rel"]]
    lg = load_scores(run, "lightgcl")
    lg["v"] -= lg["v"].min()
    ncf = load_scores(run, "ncf")
    out = (temp.merge(lg.rename(columns={"v": "s"}), on=["u", "item"])
               .merge(ncf.rename(columns={"v": "r"}), on=["u", "item"]))
    if with_time:
        t1 = pd.read_parquet(PROCESSED / "kuairand" / "pairs.parquet", columns=["uid", "item_id", "t1"])
        t1.columns = ["u", "item", "t1"]
        out = out.merge(t1, on=["u", "item"], how="left")
        assert out.t1.notna().all()
    assert len(out) == len(temp)
    return out


def random_split(temp, run):
    """The released test/calibration split (70/30, stratified on the flag)."""
    test, cal = train_test_split(temp, test_size=0.3, stratify=temp["flag"], random_state=run)
    return test, cal


def safe_items(run, beta=0.0):
    """Released safe pool: training pairs seen twice, not flagged the first time, watched > beta.
    Ranked by the observed first watch fraction; loss/relevance from the second view."""
    train = pd.read_table(KUAIRAND_SPLITS / f"train_{run}_False_0.3.txt", header=None, sep=" ", names=COLS)
    s = train.dropna()
    s = s[(s.flag == 0) & (s.rel > beta)]
    return pd.DataFrame({"u": s.u.values, "rank": s.rel.values, "flag": s.flag2.values.astype(float),
                         "rel": s.rel2.values})
