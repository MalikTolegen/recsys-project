"""R9 evaluation: drift penalty, model accuracy and weekly redeployment, by arm.

  1. Drift penalty against threshold age h (03_temporal_drift/09's paired, size-matched
     reference, unchanged) for arm A (frozen) and arm B (never ages). Arm C is not in this part:
     its model changes every 4 weeks, so a threshold older than its model is never served.
  2. Weekly flag AUC of the harm model in production, per arm (C uses A in weeks 13-16).
  3. Weekly redeployment (as 03_temporal_drift/10, served weeks 18-42): plain CRC calibrated on
     the previous week with the model in production. Arms A, B and C differ only in the model.
     Plain CRC, not recency CRC, because C's older weeks are inside its training data.
Targets alpha = (1 - rho) x unfiltered risk of week 13, rho in {0.25, 0.5, 0.75}, Remove.

usage: python 04_research/r9_model_ageing/03_evaluate.py
Writes 04_research/r9_model_ageing/outputs/{penalty,auc,weekly}_*.csv
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from tcrc.crc import crc_index
from tcrc.evaluate import WC
from tcrc.paths import PROCESSED, ROOT

SAMPLE = PROCESSED / "yambda" / "sample"
R9 = PROCESSED / "yambda" / "r9"
OUT = Path(__file__).resolve().parent / "outputs"
RHOS = (0.25, 0.5, 0.75)
REFRESH = tuple(range(17, 42, 4))
FIRST_EVAL = 18

_spec = importlib.util.spec_from_file_location("tv09", ROOT / "03_temporal_drift" / "09_temporal_validity.py")
tv09 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tv09)


def curves(arm, events, r=None):
    if arm == "A":
        return WC.load(PROCESSED / "yambda" / "curves" / f"{events}_remove.npz")
    if arm == "B":
        return WC.load(R9 / f"curves_B_{events}.npz")
    return WC.load(R9 / f"curves_C{r}_{events}.npz")


def production_model(v):
    """Arm C's model serving week v (None = A's model, weeks 13-16)."""
    live = [r for r in REFRESH if r <= v]
    return live[-1] if live else None


def drift_penalty():
    rows, summ = [], []
    for events in ("rec", "organic"):
        for arm in ("A", "B"):
            r = pd.DataFrame(tv09.audit(curves(arm, events), f"yambda-{events}", "remove", max_h=12))
            s = tv09.summarize(r)
            rows.append(r.assign(arm=arm))
            summ.append(s.assign(arm=arm))
            print(f"penalty {events} {arm} done", flush=True)
    pd.concat(rows).to_csv(OUT / "penalty_rows.csv", index=False)
    s = pd.concat(summ)
    s.to_csv(OUT / "penalty_summary.csv", index=False)
    cols = ["dataset", "arm", "rho", "h", "drift_penalty", "pen_lo", "pen_hi", "mean_excess", "ndcg"]
    print(s[s.h.isin([1, 4, 8, 12])][cols].round(3).to_string(index=False))


def weekly_auc():
    pairs = pd.read_parquet(SAMPLE / "pairs.parquet", columns=["u", "i", "w", "flag1", "organic1"])
    warm = pairs[pairs.i.notna() & (pairs.w >= 13)].astype({"u": "int64", "i": "int64"})
    a = pd.read_parquet(SAMPLE / "scores.parquet", columns=["u", "i", "score"])
    b = pd.read_parquet(R9 / "scores_B.parquet", columns=["u", "i", "score"])
    sources = {"A": warm.merge(a, on=["u", "i"]), "B": warm.merge(b, on=["u", "i"])}
    c = [sources["A"][sources["A"].w < REFRESH[0]]]
    for r in REFRESH:
        cr = pd.read_parquet(R9 / f"scores_C{r}.parquet", columns=["u", "i", "w", "score"])
        weeks = [w for w in range(r, r + 4) if w <= 42]
        c.append(warm[warm.w.isin(weeks)].merge(cr[cr.w.isin(weeks)][["u", "i", "score"]], on=["u", "i"]))
    sources["C"] = pd.concat(c)
    rows = []
    for arm, d in sources.items():
        for (w, organic), g in d.groupby(["w", "organic1"]):
            rows.append({"arm": arm, "w": w, "events": "organic" if organic else "rec", "pairs": len(g),
                         "flags": int(g.flag1.sum()), "auc": roc_auc_score(g.flag1, -g.score)})
    auc = pd.DataFrame(rows)
    auc.to_csv(OUT / "auc_weekly.csv", index=False)
    piv = auc.assign(block=pd.cut(auc.w, [12, 17, 22, 27, 32, 37, 42])).pivot_table(
        index=["events", "block"], columns="arm", values="auc", observed=True)
    print(piv.round(3).to_string())


def weekly_redeployment():
    rows = []
    for events in ("rec", "organic"):
        A = curves("A", events)
        base0 = A.loss[A.rows(13), 0].mean()  # unfiltered risk: the same in every arm
        cache = {"A": A, "B": curves("B", events)}
        cache.update({f"C{r}": curves("C", events, r) for r in REFRESH})
        for rho in RHOS:
            alpha = (1 - rho) * base0
            for v in range(FIRST_EVAL, 43):
                r = production_model(v)
                for arm, key in (("A", "A"), ("B", "B"), ("C", f"C{r}" if r else "A")):
                    wc = cache[key]
                    g = int(crc_index(wc.loss[wc.rows(v - 1)], alpha)[0])
                    m = wc.metrics(wc.rows(v), g)
                    rows.append({"events": events, "arm": arm, "rho": rho, "alpha": alpha, "v": v,
                                 "model": key, "risk_over_alpha": m["loss"] / alpha, "ndcg": m["ndcg"],
                                 "size": m["size"]})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "weekly_rows.csv", index=False)
    s = df.groupby(["events", "rho", "arm"]).agg(
        risk_over_alpha=("risk_over_alpha", "mean"), worst=("risk_over_alpha", "max"),
        share_above=("risk_over_alpha", lambda x: (x > 1).mean()), ndcg=("ndcg", "mean"),
        size=("size", "mean")).reset_index()
    s.to_csv(OUT / "weekly_summary.csv", index=False)
    print(s.round(3).to_string(index=False))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    drift_penalty()
    weekly_auc()
    weekly_redeployment()


if __name__ == "__main__":
    main()
