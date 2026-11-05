"""R4 check: how large is CRC's finite-sample margin B / (W + 1) relative to α, per group?

W = effective number of calibration lists (recency weights 1, 0.5, 0.25, 0.125 over 4 weeks x mean lists
per week). CRC needs (calibration risk) + margin <= α, so a margin near 100% of α leaves no room for any
harm and the filter must empty the lists. Explains why per-group CRC collapses on Yambda organic (F23).

usage: python 04_research/r4_group_guarantees/03_margin.py   (after 01; reads outputs/group_rows.csv)
Writes outputs/margin.csv
"""
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent / "outputs"
W = 1 + 0.5 + 0.25 + 0.125


def main():
    r = pd.read_csv(OUT / "group_rows.csv")
    d = r[r.method == "none"]
    rows = []
    for (ds, rho), g in d.groupby(["dataset", "rho"]):
        a = g.alpha.iloc[0]
        n_all = g.groupby("window").n_lists.sum().mean()
        rows.append({"dataset": ds, "rho": rho, "group": "all", "lists_per_week": n_all,
                     "margin_over_alpha": 1 / (W * n_all + 1) / a})
        for grp, gg in g.groupby("group"):
            n = gg.n_lists.mean()
            rows.append({"dataset": ds, "rho": rho, "group": grp, "lists_per_week": n,
                         "margin_over_alpha": 1 / (W * n + 1) / a})
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "margin.csv", index=False)
    print(out.pivot_table(index=["dataset", "rho"], columns="group", values="margin_over_alpha").round(2))


if __name__ == "__main__":
    main()
