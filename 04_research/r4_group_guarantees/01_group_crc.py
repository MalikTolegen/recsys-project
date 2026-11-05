"""R4: does the promise hold for every group of users, and what does it cost to make it hold?

Yambda users are grouped by their flag rate in weeks 0-12 (03_temporal_drift/06): 0, (0,0.3], (0.3,1]
and >1 %, 2,500 users drawn per group. The promise is the same α for every group, α = (1 - ρ) x the
unfiltered risk of the first window over all lists (as in 03/10).

Weekly redeployment as in 03_temporal_drift/10_corrections.py: at the end of window t, calibrate with
recency CRC on windows t-3..t (weights 0.5^age, R1) and serve window t+1. Served weeks 18-42.
Remove strategy; KuaiRand has no user groups.

Methods
  none          no filter (each group's unfiltered risk)
  single        one threshold from all lists (our main method, F7): promises the mean over all lists
  group_own     one threshold per group, each group served with its own (CRC paper, Prop. 5):
                promises every group's mean risk
  group_max     the strictest of the group thresholds, for everyone (Prop. 5): one filter, every group
  oracle_group  per group, the loosest threshold whose realized risk on the served week is <= α
                (uses the served week's labels; utility ceiling for group_own)

usage: python 04_research/r4_group_guarantees/01_group_crc.py   (~1 min)
Writes outputs/group_{rows,summary}.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

from tcrc.crc import crc_index, crc_index_by_group
from tcrc.evaluate import WC, oracle_index
from tcrc.paths import PROCESSED

OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(parents=True, exist_ok=True)
RHOS = (0.25, 0.5, 0.75)
POOL, DECAY = 4, 0.5
FIRST_EVAL = 18
GROUPS = ("0", "(0,0.3]", "(0.3,1]", ">1")
LABELS = {"0": "never", "(0,0.3]": "rare", "(0.3,1]": "regular", ">1": "heavy"}


def evaluate(wc, dataset):
    wins = list(wc.windows)
    base0 = wc.loss[wc.rows(wins[0]), 0].mean()
    grp = np.asarray(wc.grp).astype(str)
    rows = []
    for rho in RHOS:
        alpha = (1 - rho) * base0
        for j, t in enumerate(wins[:-1]):
            v = wins[j + 1]
            if v < FIRST_EVAL:
                continue
            pool = np.isin(wc.win, [s for s in wins if t - (POOL - 1) <= s <= t])
            w = DECAY ** (t - wc.win[pool])
            g_single = int(crc_index(wc.loss[pool], alpha, sample_weights=w)[0])
            g_grp = crc_index_by_group(wc.loss[pool], grp[pool], alpha, sample_weights=w)
            rv = wc.rows(v)
            plan = {"none": {G: 0 for G in GROUPS}, "single": {G: g_single for G in GROUPS},
                    "group_own": {G: g_grp[G] for G in GROUPS}, "group_max": {G: g_grp["max"] for G in GROUPS},
                    "oracle_group": {G: oracle_index(wc.loss[rv & (grp == G)], alpha) for G in GROUPS}}
            for method, gmap in plan.items():
                for G in GROUPS:
                    m = rv & (grp == G)
                    if not m.any():
                        continue
                    met = wc.metrics(m, gmap[G])
                    rows.append({"dataset": dataset, "rho": rho, "alpha": alpha, "method": method,
                                 "window": int(v), "group": LABELS[G], "n_lists": int(m.sum()), "g": gmap[G],
                                 "risk": met["loss"], "r": met["loss"] / alpha, "ndcg": met["ndcg"],
                                 "recall": met["recall"], "size": met["size"],
                                 "empty": float((wc.size[m, gmap[G]] == 0).mean())})
    return rows


def summarize(df):
    # "all" = every list of the served week, i.e. groups weighted by their number of lists
    tot = df.assign(wr=df.risk * df.n_lists, wn=df.ndcg * df.n_lists, ws=df["size"] * df.n_lists,
                    we=df["empty"] * df.n_lists)
    tot = tot.groupby(["dataset", "rho", "alpha", "method", "window"], as_index=False)[
        ["n_lists", "wr", "wn", "ws", "we"]].sum()
    tot = tot.assign(group="all", risk=tot.wr / tot.n_lists, ndcg=tot.wn / tot.n_lists,
                     size=tot.ws / tot.n_lists, empty=tot.we / tot.n_lists)
    tot["r"] = tot.risk / tot.alpha
    both = pd.concat([df, tot[df.columns.intersection(tot.columns)]], ignore_index=True)
    out = []
    for key, d in both.groupby(["dataset", "rho", "method", "group"]):
        out.append(dict(zip(["dataset", "rho", "method", "group"], key), windows=len(d),
                        lists_per_window=d.n_lists.mean(), mean_risk_over_alpha=d.r.mean(),
                        share_above_alpha=(d.r > 1).mean(), worst_risk_over_alpha=d.r.max(),
                        ndcg=d.ndcg.mean(), size=d["size"].mean(), empty_lists=d["empty"].mean()))
    s = pd.DataFrame(out)
    worst = (s[s.group != "all"].groupby(["dataset", "rho", "method"]).share_above_alpha.max()
             .rename("worst_group_share_above_alpha"))
    return s.merge(worst.reset_index(), on=["dataset", "rho", "method"], how="left")


def main():
    rows = []
    for events in ("rec", "organic"):
        path = PROCESSED / "yambda" / "curves" / f"{events}_remove.npz"
        if path.exists():
            wc = WC.load(path)
            if wc.grp is None:
                raise SystemExit(f"{path} has no user groups; rebuild it with 03_temporal_drift/08_build_curves.py")
            rows += evaluate(wc, f"yambda-{events}")
            print(f"yambda-{events} done", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "group_rows.csv", index=False)
    s = summarize(df)
    s.to_csv(OUT / "group_summary.csv", index=False)
    order = ["never", "rare", "regular", "heavy", "all"]
    for ds in s.dataset.unique():
        show = s[(s.dataset == ds) & (s.rho == 0.5)].copy()
        show["cell"] = (show.mean_risk_over_alpha.round(2).astype(str) + " | "
                        + (100 * show.share_above_alpha).round(0).astype(int).astype(str) + "% | "
                        + show.ndcg.round(3).astype(str))
        t = show.pivot(index="method", columns="group", values="cell")[order]
        print(f"\n{ds}, 50% reduction: mean risk/alpha | weeks above alpha | nDCG@20")
        print(t.loc[["none", "single", "group_own", "group_max", "oracle_group"]].to_string())


if __name__ == "__main__":
    main()
