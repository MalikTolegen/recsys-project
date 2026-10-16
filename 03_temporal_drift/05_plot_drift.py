"""Drift overview figure from 03_temporal_drift/outputs/<dataset>_{windows,groups}.csv.

Writes 03_temporal_drift/outputs/drift_overview.png (rows: Yambda weekly, KuaiRand daily).
"""
import matplotlib.pyplot as plt
import pandas as pd

from tcrc.paths import OUT_TEMPORAL

RES = OUT_TEMPORAL
RES.mkdir(parents=True, exist_ok=True)
SLOTS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
TEXT, TEXT_2, SURFACE, GRID, PREFIX = "#0b0b0b", "#52514e", "#fcfcfb", "#e4e3df", "#efeeea"
GROUPS = [("0", "0%"), ("(0,0.3]", "(0, 0.3]%"), ("(0.3,1]", "(0.3, 1]%"), (">1", "> 1%"),
          ("new", "new (not in prefix)")]
MIN_GROUP_USERS = 50
DATASETS = [("yambda", "Yambda-500m", "week", 13), ("kuairand", "KuaiRand-Harm", "day", 7)]


def style(ax, prefix, unit):
    ax.set_facecolor(SURFACE)
    ax.axvspan(-0.5, prefix - 0.5, color=PREFIX, lw=0, zorder=0)
    ax.grid(color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.set_xlabel(unit)


def main():
    plt.rcParams.update({"font.size": 8.5, "axes.edgecolor": TEXT_2, "axes.labelcolor": TEXT,
                         "xtick.color": TEXT_2, "ytick.color": TEXT_2, "text.color": TEXT})
    fig, axes = plt.subplots(2, 3, figsize=(12, 6.6), facecolor=SURFACE)
    for r, (name, title, unit, prefix) in enumerate(DATASETS):
        win = pd.read_csv(RES / f"{name}_windows.csv")
        grp = pd.read_csv(RES / f"{name}_groups.csv")
        grp["grp"] = grp["grp"].replace({"(0,0.1]": "(0,0.3]", "(0.1,0.3]": "(0,0.3]"})
        grp = (grp.assign(w_rate=grp.flag_rate_user_mean * grp.eligible_users)
                  .groupby(["w", "grp"], as_index=False)[["w_rate", "eligible_users"]].sum())
        grp["rate"] = grp.w_rate / grp.eligible_users

        ax = axes[r, 0]
        style(ax, prefix, unit)
        ax.plot(win.w, 100 * win.flag_rate_pooled, color=SLOTS[0], lw=2, label="all first exposures")
        if win.flag_rate_organic.notna().any():
            ax.plot(win.w, 100 * win.flag_rate_organic, color=SLOTS[1], lw=2, label="organic")
            ax.plot(win.w, 100 * win.flag_rate_rec, color=SLOTS[2], lw=2, label="recommendation-driven")
        ax.set_ylim(bottom=0)
        ax.set_ylabel("% of new items flagged")
        ax.set_title(f"{title}: flag rate on first exposure", loc="left", fontsize=9)
        ax.legend(frameon=False, fontsize=7.5, loc="lower right")

        ax = axes[r, 1]
        style(ax, prefix, unit)
        for (key, label), color in zip(GROUPS, SLOTS):
            g = grp[(grp.grp == key) & (grp.w >= prefix)].set_index("w").reindex(win.w[win.w >= prefix])
            rate = (100 * g.rate).where(g.eligible_users >= MIN_GROUP_USERS)  # small groups: gap
            ax.plot(rate.index, rate.values, color=color, lw=2, label=label)
        ax.set_yscale("log")
        ax.set_ylabel("mean per-user flag rate, % (log)")
        ax.set_title(f"by reporting group (>= {MIN_GROUP_USERS} eligible users)", loc="left", fontsize=9)

        ax = axes[r, 2]
        style(ax, prefix, unit)
        new_users = grp[grp.grp == "new"].set_index("w").eligible_users
        tot_users = grp.groupby("w").eligible_users.sum()
        share_new = (100 * new_users / tot_users).reindex(win.w).fillna(0)
        after = win.w >= prefix
        ax.plot(win.w[after], 100 * win.share_item_unseen_in_prefix[after], color=SLOTS[0], lw=2,
                label="new items: item unseen in prefix")
        ax.plot(win.w[after], share_new[after], color=SLOTS[1], lw=2, label="eligible users absent from prefix")
        ax.set_ylim(0, 100)
        ax.set_ylabel("%")
        ax.set_title("catalog and population turnover", loc="left", fontsize=9)
        ax.legend(frameon=False, fontsize=7.5, loc="lower right")
    handles, labels = axes[0, 1].get_legend_handles_labels()
    fig.legend(handles, [f"prefix flag rate {l}" if l[0] in "0(>" else l for l in labels], loc="lower center",
               ncol=5, frameon=False, fontsize=8, bbox_to_anchor=(0.5, 0.025))
    fig.text(0.01, 0.005, "Shaded: training prefix (Yambda weeks 0-12, KuaiRand days 0-6); reporting groups use "
             "the TORS Table 1 bins on the prefix flag rate. Eligible = at least 20 new items in the window.",
             fontsize=7.5, color=TEXT_2)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(RES / "drift_overview.png", dpi=160, facecolor=SURFACE)
    print("wrote", RES / "drift_overview.png")


if __name__ == "__main__":
    main()
