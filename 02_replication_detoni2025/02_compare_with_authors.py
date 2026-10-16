"""Compare our rerun of the authors' KuaiRand experiment with their committed results, and check
the risk guarantee with and without the authors' per-run min-max rescaling of the measured risk.

This is the remove-vs-replace experiment of De Toni et al. (RecSys'25 Figs. 3-4; TORS'26 Fig. 5a).

usage: python 02_replication_detoni2025/02_compare_with_authors.py [AUTHORS_DIR] [OURS_DIR]
  AUTHORS_DIR  default: external/mitigating-harm-recsys/results/01_results_remove_replace
  OURS_DIR     default: 02_replication_detoni2025/outputs/rerun (from 01_run_authors_experiment.sh)
-> outputs/summary.csv, outputs/rerun_vs_authors.csv, outputs/fig_reproduction.png
"""
import importlib.util
import re
import sys
import warnings
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from tcrc.paths import HARM_REPO, OUT_REPLICATION

HERE = OUT_REPLICATION
PLOT_SCRIPT = HARM_REPO / "analytics" / "plot_figure_3_and_4.py"
AUTHORS_DIR = HARM_REPO / "results" / "01_results_remove_replace"
OURS_DIR = OUT_REPLICATION / "rerun"
FILE_RE = re.compile(r"results_kuairand_(?P<method>hybrid|remove)_(?P<model>\w+?)_harm_")

MODELS = {"lightgcl": "LightGCL", "gformer": "GFormer", "siren": "SiReN", "sigformer": "SIGformer"}
METHODS = {"hybrid": "Replace", "remove": "Remove"}
COLORS = {"lightgcl": "#2a78d6", "gformer": "#eb6834", "siren": "#1baf7a", "sigformer": "#eda100"}
TEXT, TEXT_2, SURFACE, GRID = "#0b0b0b", "#52514e", "#fcfcfb", "#e4e3df"
TOL = 1e-9  # percentage points; guards against float noise in the reduction grid


def load_authors_rescale():
    """Import rescale_group from the authors' plotting script (exact published transform)."""
    spec = importlib.util.spec_from_file_location("authors_plot", PLOT_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    matplotlib.rcdefaults()  # their module sets a LaTeX/serif seaborn theme on import
    return module.rescale_group


def load_dir(directory, rescale_group):
    frames = []
    for path in sorted(Path(directory).glob("results_kuairand_*_harm_*_all.csv")):
        match = FILE_RE.match(path.name)
        if match is None or match["model"] not in MODELS:
            continue
        raw = pd.read_csv(path, float_precision="high")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            per_run = []
            for flag in (False, True):
                out = raw.groupby("run_id", group_keys=False).apply(
                    rescale_group, rescale=flag, include_groups=True)
                per_run.append(out)
        df = per_run[0].rename(columns={"empr_harmfulness": "emp_raw", "alpha": "desired"})
        df["emp_published"] = per_run[1]["empr_harmfulness"].values
        df["model"], df["method"] = match["model"], match["method"]
        frames.append(df)
    if not frames:
        raise SystemExit(f"no result CSVs found in {directory}")
    return pd.concat(frames, ignore_index=True)


def summarize(df, source):
    """Guarantee check per (model, method) on targets with desired reduction > 0."""
    rows = []
    targets = df[df.desired > 0]
    for (model, method), g in targets.groupby(["model", "method"]):
        row = {"source": source, "model": MODELS[model], "strategy": METHODS[method],
               "runs": g.run_id.nunique(), "targets_per_run": g.desired.nunique()}
        for col, name in (("emp_raw", "raw"), ("emp_published", "pub")):
            shortfall = g.desired - g[col]  # > 0 means test risk above the target alpha
            by_target = shortfall.groupby(g.desired).agg(["mean", "std", "count"])
            worst = by_target["mean"].idxmax()
            t = by_target.loc[worst, "mean"] / (by_target.loc[worst, "std"] / np.sqrt(by_target.loc[worst, "count"]))
            row[f"{name}_pts_viol_%"] = round(100 * (shortfall > TOL).mean(), 1)
            row[f"{name}_tgts_viol_avg"] = int((by_target["mean"] > TOL).sum())
            row[f"{name}_worst_pp"] = round(max(by_target.loc[worst, "mean"], 0.0), 2)
            row[f"{name}_worst_t"] = round(t, 1) if by_target.loc[worst, "mean"] > TOL else 0.0
        rows.append(row)
    return pd.DataFrame(rows)


def compare_runs(authors, ours):
    key = ["model", "method", "run_id", "desired"]
    cols = ["gamma", "H(S,X)", "nDCG @ k", "Recall @ k", "|S|"]
    merged = authors[key + cols].merge(ours[key + cols], on=key, suffixes=("_authors", "_ours"))
    rows = []
    for (model, method), g in merged.groupby(["model", "method"]):
        row = {"model": MODELS[model], "strategy": METHODS[method], "runs": g.run_id.nunique(),
               "points": len(g)}
        for c in cols:
            row[f"max_abs_diff_{c}"] = float(np.abs(g[f"{c}_authors"] - g[f"{c}_ours"]).max())
        rows.append(row)
    return pd.DataFrame(rows)


def plot(df, path):
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 9, "axes.edgecolor": TEXT_2, "axes.labelcolor": TEXT,
                         "xtick.color": TEXT_2, "ytick.color": TEXT_2, "text.color": TEXT})
    fig, axes = plt.subplots(2, 2, figsize=(9, 7.4), sharex=True, sharey=True, facecolor=SURFACE)
    panels = [("emp_published", "As published (per-run min-max rescaled risk)"),
              ("emp_raw", "Raw test risk (no rescaling)")]
    for r, (col, row_title) in enumerate(panels):
        for c, method in enumerate(METHODS):
            ax = axes[r, c]
            ax.set_facecolor(SURFACE)
            grid = np.linspace(0, 100, 50)
            ax.fill_between(grid, grid, 0, color="#f3d9d6", alpha=0.55, lw=0, zorder=0)
            ax.plot([0, 100], [0, 100], color=TEXT_2, lw=1, ls=(0, (4, 3)), zorder=1)
            for model, label in MODELS.items():
                g = df[(df.model == model) & (df.method == method)]
                if g.empty:
                    continue
                stats = g.groupby("desired")[col].agg(["mean", "std"]).reset_index()
                ax.fill_between(stats.desired, stats["mean"] - stats["std"], stats["mean"] + stats["std"],
                                color=COLORS[model], alpha=0.15, lw=0, zorder=2)
                ax.plot(stats.desired, stats["mean"], color=COLORS[model], lw=2, marker="o", ms=3.5,
                        label=label, zorder=3)
            ax.set_xlim(0, 100)
            ax.set_ylim(100, -2)  # paper orientation: points below the diagonal meet the target
            ax.grid(color=GRID, lw=0.8)
            ax.set_axisbelow(True)
            for side in ("top", "right"):
                ax.spines[side].set_visible(False)
            ax.set_title(f"{METHODS[method]}  |  {row_title}", fontsize=9, color=TEXT, loc="left")
    fig.supxlabel("Desired reduction in unwanted content (%)", fontsize=9, color=TEXT)
    fig.supylabel("Empirical reduction in unwanted content (%)", fontsize=9, color=TEXT)
    axes[0, 0].text(58, 16, "shaded: test risk above target\n(guarantee violated)", fontsize=8, color=TEXT_2)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.suptitle("KuaiRand, k = 20, beta = 0, mean ± sd over runs", y=0.955, fontsize=10, color=TEXT_2)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(path, dpi=160, facecolor=SURFACE)


def main():
    HERE.mkdir(parents=True, exist_ok=True)
    rescale_group = load_authors_rescale()
    authors_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else AUTHORS_DIR
    ours_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else OURS_DIR
    authors = load_dir(authors_dir, rescale_group)
    summaries = [summarize(authors, "authors")]
    ours = None
    if ours_dir.exists() and any(ours_dir.glob("results_kuairand_*_all.csv")):
        ours = load_dir(ours_dir, rescale_group)
        summaries.append(summarize(ours, "rerun"))
        diff = compare_runs(authors, ours)
        diff.to_csv(HERE / "rerun_vs_authors.csv", index=False)
        print("\n=== rerun vs authors' committed numbers (same run_id and target) ===")
        print(diff.to_string(index=False))
    summary = pd.concat(summaries, ignore_index=True)
    summary.to_csv(HERE / "summary.csv", index=False)
    print("\n=== guarantee check (targets with desired reduction > 0) ===")
    print(summary.to_string(index=False))
    plot(ours if ours is not None else authors, HERE / "fig_reproduction.png")
    print(f"\nwrote {HERE / 'fig_reproduction.png'}")


if __name__ == "__main__":
    main()
