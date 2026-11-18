"""R11 step 5: headline tables of the final report with seed spreads (Yambda; KuaiRand has no seed).

Each cell is "canonical (mean ± sd over seeds)", where canonical is seed 2026, the model behind F1-F32.
Shares of weeks above alpha also get the canonical seed's 95% Wilson interval over weeks.

usage: python 04_research/r11_seeds/05_report_tables.py   (after 04_aggregate.py)
Writes outputs/report_tables.md
"""
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent / "outputs"
CANON = 2026


def seeds(name):
    files = sorted(OUT.glob(f"seed_*/{name}_summary.csv"))
    return pd.concat([pd.read_csv(f) for f in files], ignore_index=True)


def cell(d, col, fmt="{:.3f}", pct=False):
    """'canonical (mean ± sd)' over the seeds in d (one row per seed)."""
    k = 100 if pct else 1
    c = d.loc[d.seed == CANON, col]
    canon = fmt.format(k * c.iloc[0]) if len(c) else "-"
    return f"{canon} ({fmt.format(k * d[col].mean())} ± {fmt.replace('+', '').format(k * d[col].std())})"


def wilson_cell(d, col, n):
    from importlib.util import module_from_spec, spec_from_file_location
    spec = spec_from_file_location("agg", Path(__file__).resolve().parent / "04_aggregate.py")
    agg = module_from_spec(spec)
    spec.loader.exec_module(agg)
    p = d.loc[d.seed == CANON, col].iloc[0]
    lo, hi = agg.wilson(p, n)
    return f"{100 * p:.0f}% [{100 * lo:.0f}, {100 * hi:.0f}]"


def table(title, header, rows):
    lines = [f"### {title}", "", "| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines) + "\n"


def main():
    n_seeds = seeds("corrections").seed.nunique()
    parts = [f"# Headline numbers with seed spreads\n\nCells: canonical seed 2026 (mean ± sd over {n_seeds} seeds). "
             "Yambda only; KuaiRand uses the authors' fixed scores.\n"]

    c = seeds("corrections")
    c = c[(c.strategy == "remove")]
    rows = []
    for ds in ("yambda-rec", "yambda-organic"):
        for m in ("crc", "recency", "tors_w2", "lagged", "rrc", "oracle"):
            d = c[(c.dataset == ds) & (c.rho == 0.5) & (c.method == m)]
            rows.append([ds, m, cell(d, "mean_risk_over_alpha", "{:.2f}"),
                         cell(d, "share_windows_above_alpha", "{:.0f}", pct=True) + " · Wilson " +
                         wilson_cell(d, "share_windows_above_alpha", int(d.windows.iloc[0])),
                         cell(d, "ndcg")])
    parts.append(table("Weekly redeployment, 50% reduction (F7)",
                       ["Dataset", "Method", "Risk / α", "Weeks above α (%)", "nDCG@20"], rows))

    t = seeds("temporal")
    rows = []
    for ds in ("yambda-rec", "yambda-organic"):
        for rho in (0.25, 0.5, 0.75):
            r = [ds, f"{rho:.0%}"]
            for h in (1, 12):
                r.append(cell(t[(t.dataset == ds) & (t.rho == rho) & (t.h == h) & (t.strategy == "remove")],
                              "drift_penalty", "{:+.1f}", pct=True))
            rows.append(r)
    parts.append(table("Drift penalty, % of α (F5)", ["Dataset", "Target", "h = 1", "h = 12"], rows))

    g = seeds("gap")
    g = g[(g.setting == "weekly") & (g.rho == 0.5)]
    rows = [[ds] + [cell(g[g.dataset == ds], p, "{:.2f}") for p in ("monotone", "finite", "grid", "shift")]
            for ds in ("yambda-rec", "yambda-organic")]
    parts.append(table("CRC margin parts, weekly, 50%, units of α (F12)",
                       ["Dataset", "Monotonization", "Finite sample", "Grid", "Shift"], rows))

    hp = seeds("hp")
    rows = []
    for m in ("crc_list", "crc_recency", "crc_aggregate", "rcps_d0.1", "ltt_d0.1"):
        d = hp[(hp.dataset == "yambda-rec") & (hp.rho == 0.5) & (hp.method == m) & (hp.setting == "weekly")]
        rows.append([m, cell(d, "mean_risk_over_alpha", "{:.2f}"), cell(d, "share_above_alpha", "{:.0f}", pct=True),
                     cell(d, "ndcg")])
    parts.append(table("Per-week guarantees, Yambda rec, 50% (F13, F16)",
                       ["Method", "Risk / α", "Weeks above α (%)", "nDCG@20"], rows))

    nr = seeds("norefill")
    nr = nr[(nr.phase == "eval") & (nr.rho == 0.5)]
    rows = []
    for ds in ("yambda-rec", "yambda-organic"):
        for rule, m in (("refill", "crc"), ("refill", "recency"), ("refill", "aggregate"), ("norefill", "crc"),
                        ("norefill", "ltt"), ("norefill", "oracle")):
            d = nr[(nr.dataset == ds) & (nr.rule == rule) & (nr.method == m)]
            rows.append([ds, f"{rule} + {m}", cell(d, "risk_over_alpha", "{:.2f}"),
                         cell(d, "share_above", "{:.0f}", pct=True), cell(d, "ndcg")])
    parts.append(table("Refill vs no refill, 50% (F31-F32)",
                       ["Dataset", "Method", "Risk / α", "Weeks above α (%)", "nDCG@20"], rows))

    p = seeds("r9_penalty")
    rows = []
    for ds in ("yambda-rec", "yambda-organic"):
        for rho in (0.25, 0.5, 0.75):
            d = p[(p.dataset == ds) & (p.rho == rho) & (p.h == 12)]
            rows.append([ds, f"{rho:.0%}", cell(d[d.arm == "A"], "drift_penalty", "{:+.1f}", pct=True),
                         cell(d[d.arm == "B"], "drift_penalty", "{:+.1f}", pct=True)])
    parts.append(table("Drift penalty at h = 12 by harm model, % of α (F29)",
                       ["Dataset", "Target", "A frozen", "B never ages"], rows))

    w = seeds("r9_weekly")
    rows = []
    for ev in ("rec", "organic"):
        for rho in (0.25, 0.5, 0.75):
            d = w[(w.events == ev) & (w.rho == rho)]
            rows.append([ev, f"{rho:.0%}"] + [cell(d[d.arm == a], "ndcg") for a in ("A", "C", "B")]
                        + [cell(d[d.arm == "C"], "share_above", "{:.0f}", pct=True)])
    parts.append(table("Weekly plain CRC by harm model, nDCG@20 (F30)",
                       ["Events", "Target", "A frozen", "C retrained", "B never ages", "C weeks above α (%)"], rows))

    gr = seeds("group")
    rows = []
    for m in ("single", "group_own"):
        for grp in ("heavy", "all"):
            d = gr[(gr.dataset == "yambda-rec") & (gr.rho == 0.5) & (gr.method == m) & (gr.group == grp)]
            rows.append([m, grp, cell(d, "mean_risk_over_alpha", "{:.2f}"), cell(d, "share_above_alpha", "{:.0f}", pct=True),
                         cell(d, "ndcg")])
    parts.append(table("Per-group promise, Yambda rec, 50% (F21-F22)",
                       ["Method", "Group", "Risk / α", "Weeks above α (%)", "nDCG@20"], rows))

    al = seeds("alarm")
    rows = []
    for rho in (0.5, 0.75):
        for m in ("weekly_recency", "every_m4", "frozen", "alarm_risk_k0.8"):
            d = al[(al.dataset == "yambda-rec") & (al.rho == rho) & (al.method == m)]
            rows.append([f"{rho:.0%}", m, cell(d, "mean_risk_over_alpha", "{:.2f}"),
                         cell(d, "share_above_alpha", "{:.0f}", pct=True), cell(d, "ndcg")])
    parts.append(table("Recalibration schedules, Yambda rec (F18-F20)",
                       ["Target", "Schedule", "Risk / α", "Weeks above α (%)", "nDCG@20"], rows))

    ta = seeds("tail")
    rows = []
    for m in ("mean", "tail_m0", "tail_m2"):
        d = ta[(ta.dataset == "yambda-rec") & (ta.rho == 0.5) & (ta.method == m)]
        rows.append([m, cell(d, "bad_m0_over_beta", "{:.2f}"), cell(d, "mean_risk_over_alpha", "{:.2f}"),
                     cell(d, "ndcg")])
    parts.append(table("Tail promise, Yambda rec, 50% (F24-F25)",
                       ["Method", "Lists with any flag / β", "Mean risk / α", "nDCG@20"], rows))

    (OUT / "report_tables.md").write_text("\n".join(parts), encoding="utf-8")
    print(f"wrote {OUT / 'report_tables.md'}")


if __name__ == "__main__":
    main()
