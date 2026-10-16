"""Is the "calibration-test shift" reported for the released pipeline a pipeline artifact?

On the released KuaiRand random splits (exchangeable by construction), the test lists are
ranked by NCF and replaced items carry their observed second-view flag. We calibrate:
  released    lists ranked by the LightGCL score; replaced items count as unflagged
              (what ranker_kuairand.py does), first grid point meeting the bound
  consistent  lists built exactly like the test lists, same selection rule
  monotone    consistent + monotonized loss (valid CRC when ranker != score)
Test risk vs alpha over the released alpha grid linspace(0, base, 25).

usage: python 02_replication_detoni2025/04_pipeline_mismatch.py [runs...] (default 0-9) | --summarize
-> 02_replication_detoni2025/outputs/mismatch.csv, mismatch_summary.csv, fig_mismatch.png
"""
import sys

import numpy as np
import pandas as pd

from tcrc.crc import K, build_curves, crc_index
from tcrc.kuairand import load_run, random_split, safe_items
from tcrc.paths import OUT_REPLICATION

OUT = OUT_REPLICATION


def run_one(run):
    temp = load_run(run, with_time=False)
    test, cal = random_split(temp, run)
    test = test[test.groupby("u")["u"].transform("count") >= K]
    cal = cal[cal.groupby("u")["u"].transform("count") >= K]
    grid = np.concatenate([[-np.inf], np.linspace(cal.s.min(), cal.s.max(), 100)])
    safe = safe_items(run)
    safe_zero = safe.assign(flag=0.0)
    rows = []
    for strategy in ("remove", "replace"):
        sp = safe if strategy == "replace" else None
        test_c = build_curves(test, grid, rank="r", score="s", safe=sp)
        base = test_c.loss[:, 0].mean()
        alphas = np.linspace(0.0, base, 25)[::-1]
        variants = {
            "released": (build_curves(cal, grid, rank="s", score="s",
                                      safe=safe_zero if strategy == "replace" else None), False),
            "consistent": (build_curves(cal, grid, rank="r", score="s", safe=sp), False),
        }
        variants["monotone"] = (variants["consistent"][0], True)
        for name, (cal_c, mono) in variants.items():
            idx = crc_index(cal_c.loss, alphas, monotone=mono)
            for a, g in zip(alphas, idx):
                rows.append({"run": run, "strategy": strategy, "variant": name, "alpha": a, "base": base,
                             "desired_pct": 100 * (1 - a / base), "risk": test_c.loss[:, g].mean(),
                             "cal_base": cal_c.loss[:, 0].mean(), "ndcg": test_c.ndcg[:, g].mean(),
                             "recall": test_c.recall[:, g].mean(), "size": test_c.size[:, g].mean()})
    print(f"run {run} done", flush=True)
    return pd.DataFrame(rows)


def summarize(df):
    d = df[(df.desired_pct > 1e-9)].copy()
    d["short_pp"] = 100 * (d.risk - d.alpha) / d.base          # > 0: test risk above target
    d["target"] = np.round(d.desired_pct / (100 / 24)).astype(int)   # 1..24 (float-safe key)
    rows = []
    for (s, v), g in d.groupby(["strategy", "variant"]):
        by = g.groupby("target").short_pp.agg(["mean", "std", "count"])
        worst = by["mean"].idxmax()
        t = by.loc[worst, "mean"] / (by.loc[worst, "std"] / np.sqrt(by.loc[worst, "count"]))
        rows.append({"strategy": s, "variant": v, "cal/test base risk": g.cal_base.mean() / g.base.mean(),
                     "points above target %": 100 * (g.short_pp > 1e-9).mean(),
                     "targets above on avg (of 24)": int((by["mean"] > 1e-9).sum()),
                     "worst avg gap pp": round(max(by.loc[worst, "mean"], 0), 2),
                     "t (worst)": round(t, 1) if by.loc[worst, "mean"] > 1e-9 else 0.0,
                     "mean nDCG": g.ndcg.mean()})
    return pd.DataFrame(rows)

# ---------------------------------------------------------------- figure
def figure(d):
    import matplotlib.pyplot as plt

    SLOTS = ["#2a78d6", "#eb6834"]
    TEXT, TEXT_2, SURFACE, GRID, BAD = "#0b0b0b", "#52514e", "#fcfcfb", "#e4e3df", "#f3d9d6"
    d = d.copy()
    d["target"] = np.round(d.desired_pct / (100 / 24)).astype(int)
    d["emp"] = 100 * (1 - d.risk / d.base)
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6), facecolor=SURFACE, sharey=True)
    labels = {"released": "released calibration (score-ranked, replacements unflagged)",
              "monotone": "consistent calibration + monotone CRC"}
    for ax, strategy in zip(axes, ("remove", "replace")):
        ax.set_facecolor(SURFACE)
        ax.grid(color=GRID, lw=0.8)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.set_title(f"KuaiRand random split, {strategy.capitalize()} (LightGCL/NCF)", loc="left", fontsize=9)
        grid = np.linspace(0, 100, 50)
        ax.fill_between(grid, grid, 0, color=BAD, alpha=0.6, lw=0, zorder=0)
        ax.plot([0, 100], [0, 100], color=TEXT_2, lw=1, ls=(0, (4, 3)))
        for (variant, label), color in zip(labels.items(), SLOTS):
            g = d[(d.strategy == strategy) & (d.variant == variant)]
            st = g.groupby("target").agg(x=("desired_pct", "mean"), m=("emp", "mean"), s=("emp", "std"))
            ax.fill_between(st.x, st.m - st.s, st.m + st.s, color=color, alpha=0.15, lw=0)
            ax.plot(st.x, st.m, color=color, lw=2, marker="o", ms=3, label=label)
        ax.set_xlim(0, 100)
        ax.set_ylim(100, -2)
        ax.set_xlabel("desired reduction (%)")
    axes[0].set_ylabel("realized reduction on test (%), raw")
    axes[0].text(55, 12, "shaded: test risk above target", fontsize=7.5, color=TEXT_2)
    h, l = axes[1].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=2, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(OUT / "fig_mismatch.png", dpi=160, facecolor=SURFACE)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1:] == ["--summarize"]:
        df = pd.read_csv(OUT / "mismatch.csv")
    else:
        runs = [int(r) for r in sys.argv[1:]] or list(range(10))
        df = pd.concat([run_one(r) for r in runs], ignore_index=True)
        df.to_csv(OUT / "mismatch.csv", index=False)
    s = summarize(df)
    s.to_csv(OUT / "mismatch_summary.csv", index=False)
    print(s.round(4).to_string(index=False))
    figure(df)
