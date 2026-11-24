"""Generate the final report's results tables (LaTeX) directly from the committed result files.

No number in these tables is typed by hand. Yambda values are the canonical build (seed 2026, R11) with
the standard deviation over the five model seeds where it is shown; KuaiRand values come from the
authors' fixed scores (no seed).

usage: python docs/final/make_tables.py
Writes docs/final/overleaf/Chapters/tables/*.tex
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / "04_research"
SEEDS = R / "r11_seeds" / "outputs"
OUT = Path(__file__).resolve().parent / "overleaf" / "Chapters" / "tables"
CANON = 2026
DOT = r"\,$\cdot$\,"


def seeds(name):
    return pd.concat([pd.read_csv(f) for f in sorted(SEEDS.glob(f"seed_*/{name}_summary.csv"))], ignore_index=True)


def canon(d):
    return d[d.seed == CANON]


def sd(x, digits=3):
    return rf"$_{{\pm{x:.{digits}f}}}$".replace("0.", ".", 1) if np.isfinite(x) else ""


def write(name, body):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.tex").write_text(body, encoding="utf-8")
    print(f"wrote {name}.tex")


def cell(risk, above, ndcg, ndcg_sd=np.nan):
    return f"{risk:.2f}{DOT}{100 * above:.0f}{DOT}{ndcg:.3f}{sd(ndcg_sd)}"


def weekly_table():
    c = seeds("corrections")
    kr = pd.read_csv(ROOT / "03_temporal_drift" / "outputs" / "corrections_summary.csv")
    kr = kr[(kr.dataset == "kuairand") & (kr.strategy == "remove")]
    names = {"crc": "CRC, last week", "tors_w1.2": "Inflated CRC, $w = 1.2$", "tors_w2": "Inflated CRC, $w = 2$",
             "lagged": "Learned inflation", "recency": "Recency-weighted CRC", "rrc": "Rolling Risk Control",
             "oracle": "Oracle (served labels)"}
    cols = (("yambda-rec", 0.5), ("yambda-rec", 0.75), ("yambda-organic", 0.5), ("kuairand", 0.5))
    rows = []
    for m, label in names.items():
        cells = []
        for ds, rho in cols:
            if ds == "kuairand":
                r = kr[(kr.rho == rho) & (kr.method == m)].iloc[0]
                cells.append(cell(r.mean_risk_over_alpha, r.share_windows_above_alpha, r.ndcg))
            else:
                d = c[(c.dataset == ds) & (c.rho == rho) & (c.method == m) & (c.strategy == "remove")]
                r = canon(d).iloc[0]
                cells.append(cell(r.mean_risk_over_alpha, r.share_windows_above_alpha, r.ndcg, d.ndcg.std()))
        if m == "oracle":
            rows.append(r"\midrule")
        rows.append(f"{label} & " + " & ".join(cells) + r" \\")
    body = r"""\begin{table*}[t]
  \caption{Weekly redeployment (Remove). Cells: mean realized risk$/\alpha$ $\cdot$ \% of served windows above
  $\alpha$ $\cdot$ nDCG@20, with the standard deviation of nDCG over five model seeds as a subscript (Yambda;
  KuaiRand uses fixed scores). Yambda: 25 served weeks; KuaiRand: 6 windows $\times$ 10 splits.}
  \label{tab:weekly}
  \centering
  \small
  \setlength{\tabcolsep}{4.5pt}
  \begin{tabular}{@{}lcccc@{}}
    \toprule
    Method & Yambda rec, 50\% & Yambda rec, 75\% & Yambda organic, 50\% & KuaiRand, 50\% \\
    \midrule
""" + "\n".join("    " + r for r in rows) + r"""
    \bottomrule
  \end{tabular}
\end{table*}
"""
    write("weekly", body)


def margin_table():
    g = seeds("gap")
    g = g[(g.setting == "weekly") & (g.rho == 0.5)]
    kr = pd.read_csv(R / "r2_conservativeness" / "outputs" / "gap_summary.csv")
    kr = kr[(kr.dataset == "kuairand") & (kr.setting == "weekly") & (kr.rho == 0.5)].iloc[0]
    parts = (("Total margin", None), ("\\quad Monotonization", "monotone"), ("\\quad Finite sample", "finite"),
             ("\\quad Grid", "grid"), ("\\quad Shift", "shift"))
    rows = []
    for label, p in parts:
        cells = []
        for ds in ("yambda-rec", "yambda-organic"):
            d = g[g.dataset == ds]
            x = 1 - d.realized if p is None else d[p]
            cells.append(f"{x[d.seed == CANON].iloc[0]:.2f}{sd(x.std(), 2)}")
        cells.append(f"{(1 - kr.realized) if p is None else kr[p]:.2f}")
        rows.append(f"{label} & " + " & ".join(cells) + r" \\")
    body = r"""\begin{table}[t]
  \caption{Exact decomposition of plain CRC's margin $1 - R_{\mathrm{srv}}/\alpha$ (Eq.~\ref{eq:margin}), weekly
  redeployment, 50\% reduction, in units of $\alpha$ (subscript: sd over five seeds).}
  \label{tab:margin}
  \centering
  \small
  \setlength{\tabcolsep}{3pt}
  \begin{tabular}{@{}lccc@{}}
    \toprule
    & Yambda rec & Yambda org. & KuaiRand \\
    \midrule
""" + "\n".join("    " + r for r in rows) + r"""
    \bottomrule
  \end{tabular}
\end{table}
"""
    write("margin", body)


def size_table():
    s = pd.read_csv(R / "r13_sample_size" / "outputs" / "size_summary.csv")
    s = s[s.rho == 0.5]
    order = ["250", "500", "1000", "1900", "full"]
    rows = []
    for n in order:
        d = s[s.n.astype(str) == n]
        m = d[d.method == "margin"].iloc[0]
        nd = lambda meth: d[d.method == meth].iloc[0]
        nr = nd("norefill_crc")
        label = f"{int(round(m.n_cal_mean)):,}" + (" (all)" if n == "full" else "")
        rows.append(f"{label} & {m.finite_mean:.2f} & {m.monotone_mean:.2f} & {nd('crc').ndcg_mean:.3f} & "
                    f"{nd('recency').ndcg_mean:.3f} & {nr.ndcg_mean:.3f} ({100 * nr.share_above_mean:.0f}\\%) & "
                    f"{nd('ltt').ndcg_mean:.3f} \\\\")
    body = r"""\begin{table}[t]
  \caption{Calibration lists per week (Yambda rec, 50\%, mean over 5 subsamples). Margin parts in units of
  $\alpha$; nDCG@20 under weekly redeployment (no refill: \% of weeks above $\alpha$).}
  \label{tab:size}
  \centering
  \small
  \setlength{\tabcolsep}{2.5pt}
  \begin{tabular}{@{}lcccccc@{}}
    \toprule
    Lists & Finite & Monot. & CRC & Recency & No refill & LTT \\
    \midrule
""" + "\n".join("    " + r for r in rows) + r"""
    \bottomrule
  \end{tabular}
\end{table}
"""
    write("size", body)


def recipe_table():
    s = seeds("norefill")
    s = s[(s.phase == "eval") & (s.rho == 0.5)]
    kr = pd.read_csv(R / "r10_no_refill" / "outputs" / "compare_summary.csv")
    kr = kr[(kr.phase == "eval") & (kr.rho == 0.5) & (kr.dataset == "kuairand")]
    items = (("refill", "crc", "Refill, plain CRC"), ("refill", "recency", "Refill, recency CRC"),
             ("refill", "aggregate", "Refill, aggregate monot."), ("refill", "ltt", "Refill, LTT ($\\delta = 0.1$)"),
             ("norefill", "crc", "No refill, plain CRC"), ("norefill", "recency", "No refill, recency CRC"),
             ("norefill", "ltt", "No refill, LTT ($\\delta = 0.1$)"), ("norefill", "oracle", "No refill, oracle"))
    rows = []
    for rule, m, label in items:
        cells = []
        for ds in ("yambda-rec", "yambda-organic"):
            d = s[(s.dataset == ds) & (s.rule == rule) & (s.method == m)]
            r = canon(d).iloc[0]
            cells.append(cell(r.risk_over_alpha, r.share_above, r.ndcg, d.ndcg.std()))
        r = kr[(kr.rule == rule) & (kr.method == m)].iloc[0]
        cells.append(cell(r.risk_over_alpha, r.share_above, r.ndcg))
        if (rule, m) == ("norefill", "crc") or m == "oracle":
            rows.append(r"\midrule")
        rows.append(f"{label} & " + " & ".join(cells) + r" \\")
    body = r"""\begin{table*}[t]
  \caption{Serving rule and calibration method, weekly redeployment at 50\% reduction. Cells as in
  Tab.~\ref{tab:weekly}. ``No refill'' takes the ranker's top 20 first and then filters, so the loss is
  monotone by construction (Sec.~\ref{sec:method-norefill}).}
  \label{tab:recipe}
  \centering
  \small
  \setlength{\tabcolsep}{5pt}
  \begin{tabular}{@{}lccc@{}}
    \toprule
    Serving rule, method & Yambda rec & Yambda organic & KuaiRand \\
    \midrule
""" + "\n".join("    " + r for r in rows) + r"""
    \bottomrule
  \end{tabular}
\end{table*}
"""
    write("recipe", body)


def age_table():
    p = pd.read_csv(R / "r9_model_ageing" / "outputs" / "penalty_summary.csv")
    sp = seeds("r9_penalty")
    rows = []
    for ds, label in (("yambda-rec", "rec"), ("yambda-organic", "organic")):
        for rho in (0.25, 0.5, 0.75):
            cells = []
            for arm in ("A", "B"):
                for h in (1, 12):
                    r = p[(p.dataset == ds) & (p.arm == arm) & (p.rho == rho) & (p.h == h)].iloc[0]
                    x = sp[(sp.dataset == ds) & (sp.arm == arm) & (sp.rho == rho) & (sp.h == h)].drift_penalty
                    cells.append(f"{100 * r.drift_penalty:+.1f} [{100 * r.pen_lo:.1f}, {100 * r.pen_hi:.1f}]")
            rows.append(f"{label} & {rho:.0%}".replace("%", r"\%") + " & " + " & ".join(cells) + r" \\")
    body = r"""\begin{table*}[t]
  \caption{Drift penalty $\Delta(h)$ (Eq.~\ref{eq:penalty}) in \% of $\alpha$ with 95\% bootstrap intervals, for
  the frozen harm model (A, trained on weeks 0--12) and a model that never ages (B, cross-fitted on a random
  split of all weeks). Same lists, ranker and pipeline; only the harm model differs.}
  \label{tab:age}
  \centering
  \small
  \setlength{\tabcolsep}{4pt}
  \begin{tabular}{@{}llcccc@{}}
    \toprule
    & & \multicolumn{2}{c}{A: frozen after week 12} & \multicolumn{2}{c}{B: never ages} \\
    \cmidrule(lr){3-4}\cmidrule(lr){5-6}
    Yambda & Target & $h = 1$ & $h = 12$ & $h = 1$ & $h = 12$ \\
    \midrule
""" + "\n".join("    " + r for r in rows) + r"""
    \bottomrule
  \end{tabular}
\end{table*}
"""
    write("age", body)


def population_table():
    s = pd.read_csv(R / "r14_review_checks" / "outputs" / "population_summary.csv")
    pm = pd.read_csv(R / "r14_review_checks" / "outputs" / "population_penalty_margin.csv")
    s = s[(s.events == "rec") & (s.rho == 0.5)]
    pm = pm[pm.events == "rec"]
    def col(scheme):
        d = s[s.scheme == scheme].set_index("method")
        m = pm[(pm.scheme == scheme) & (pm.rho == 0.5)].iloc[0]
        pen = [pm[(pm.scheme == scheme) & (pm.rho == r)].iloc[0].penalty_h12 for r in (0.25, 0.5, 0.75)]
        return [f"{d.loc['crc'].alpha:.4f}", f"{d.loc['crc'].kish_n:,.0f}",
                cell(d.loc["crc"].risk_over_alpha, d.loc["crc"].share_above, d.loc["crc"].ndcg),
                cell(d.loc["recency"].risk_over_alpha, d.loc["recency"].share_above, d.loc["recency"].ndcg),
                cell(d.loc["norefill_crc"].risk_over_alpha, d.loc["norefill_crc"].share_above, d.loc["norefill_crc"].ndcg),
                f"{d.loc['oracle'].ndcg:.3f}", f"{m.finite:.2f} / {m.monotone:.2f}",
                " / ".join(f"{100 * x:+.0f}" for x in pen)]
    labels = [r"$\alpha$ (50\%)", "Effective calibration size", "Plain CRC", "Recency CRC", "No refill, plain CRC",
              "Oracle nDCG", r"Margin: finite / monot.", r"$\Delta(12)$, 25 / 50 / 75\%"]
    a, b = col("sample"), col("population")
    rows = [f"{l} & {x} & {y} \\\\" for l, x, y in zip(labels, a, b)]
    body = r"""\begin{table}[t]
  \caption{Yambda rec for the stratified sample (as in all other tables) and reweighted to the eligible user
  population (69\% never dislike; Sec.~\ref{sec:res-robust}). Method cells as in Tab.~\ref{tab:weekly}.}
  \label{tab:population}
  \centering
  \small
  \setlength{\tabcolsep}{2pt}
  \begin{tabular}{@{}lcc@{}}
    \toprule
    & Sample & Population \\
    \midrule
""" + "\n".join("    " + r for r in rows) + r"""
    \bottomrule
  \end{tabular}
\end{table}
"""
    write("population", body)


def appendix_tables():
    gr = canon(seeds("group"))
    gr = gr[(gr.dataset == "yambda-rec") & (gr.rho == 0.5)]
    order = ["never", "rare", "regular", "heavy", "all"]
    rows = []
    for m, label in (("single", "One threshold (recency CRC)"), ("group_own", "Own threshold per group"),
                     ("group_max", "Strictest group threshold for all"), ("oracle_group", "Per-group oracle")):
        d = gr[gr.method == m].set_index("group")
        rows.append(f"{label} & " + " & ".join(
            f"{d.loc[g].mean_risk_over_alpha:.2f}{DOT}{100 * d.loc[g].share_above_alpha:.0f}" for g in order)
            + f" & {d.loc['all'].ndcg:.3f} \\\\")
    groups = r"""\begin{table*}[t]
  \caption{Per-group promises, Yambda rec, 50\% (canonical seed). Cells: mean risk$/\alpha$ $\cdot$ \% of weeks
  above $\alpha$ within each reporting group (prefix flag rate: never 0\%, rare $\le 0.3\%$, regular
  $\le 1\%$, heavy $> 1\%$).}
  \label{tab:groups}
  \centering
  \small
  \begin{tabular}{@{}lcccccc@{}}
    \toprule
    Method & Never & Rare & Regular & Heavy & All & nDCG@20 \\
    \midrule
""" + "\n".join("    " + r for r in rows) + r"""
    \bottomrule
  \end{tabular}
\end{table*}
"""
    write("groups", groups)

    al = canon(seeds("alarm"))
    al = al[al.dataset == "yambda-rec"]
    rows = []
    for m, label in (("weekly_recency", "Every week"), ("every_m2", "Every 2 weeks"), ("every_m4", "Every 4 weeks"),
                     ("frozen", "Never"), ("alarm_harm_c0.2", "Harm-rate alarm ($c = 0.2$)"),
                     ("alarm_risk_k0.8", "Risk alarm ($k = 0.8$)")):
        cells = []
        for rho in (0.5, 0.75):
            r = al[(al.method == m) & (al.rho == rho)].iloc[0]
            cells.append(f"{cell(r.mean_risk_over_alpha, r.share_above_alpha, r.ndcg)}{DOT}{100 * r.recal_rate:.0f}")
        rows.append(f"{label} & " + " & ".join(cells) + r" \\")
    sched = r"""\begin{table}[t]
  \caption{When to recalibrate (recency CRC), Yambda rec. Cells as in Tab.~\ref{tab:weekly}, then \% of weeks
  recalibrated.}
  \label{tab:schedules}
  \centering
  \small
  \setlength{\tabcolsep}{2pt}
  \begin{tabular}{@{}lcc@{}}
    \toprule
    Recalibrate & 50\% & 75\% \\
    \midrule
""" + "\n".join("    " + r for r in rows) + r"""
    \bottomrule
  \end{tabular}
\end{table}
"""
    write("schedules", sched)

    ta = canon(seeds("tail"))
    ta = ta[(ta.rho == 0.5)]
    rows = []
    for m, label in (("mean", "Mean promise"), ("tail_m0", "Tail promise, $m = 0$"), ("tail_m1", "Tail promise, $m = 1$"),
                     ("tail_m2", "Tail promise, $m = 2$")):
        cells = []
        for ds in ("yambda-rec", "yambda-organic"):
            r = ta[(ta.dataset == ds) & (ta.method == m)].iloc[0]
            cells.append(f"{r.bad_m0_over_beta:.2f}{DOT}{r.bad_m1_over_beta:.2f}{DOT}{r.mean_risk_over_alpha:.2f}"
                         f"{DOT}{r.ndcg:.3f}")
        rows.append(f"{label} & " + " & ".join(cells) + r" \\")
    tails = r"""\begin{table*}[t]
  \caption{Tail promises (Yambda, 50\%, canonical seed). A list is bad at $m$ if it has more than $m$ flagged
  items of 20; $\beta_m = (1-\rho)\times$ the unfiltered share of bad lists. Cells: share of lists bad at $m = 0$
  $/\beta_0$ $\cdot$ bad at $m = 1$ $/\beta_1$ $\cdot$ mean risk$/\alpha$ $\cdot$ nDCG@20.}
  \label{tab:tails}
  \centering
  \small
  \begin{tabular}{@{}lcc@{}}
    \toprule
    Promise & Yambda rec & Yambda organic \\
    \midrule
""" + "\n".join("    " + r for r in rows) + r"""
    \bottomrule
  \end{tabular}
\end{table*}
"""
    write("tails", tails)

    b = pd.read_csv(R / "r14_review_checks" / "outputs" / "margin_budget.csv")
    b = b[(b.dataset == "yambda-rec") & (b.rho == 0.75)].sort_values("seed")
    fmt = lambda x: "$>25$" if not np.isfinite(x) or x > 25 else f"{x:.0f}"
    rows = [f"{int(r.seed)} & {r.m0:.2f} & {r.d_per_week:.3f} & {fmt(r.predicted_cross)} & {fmt(r.observed_cross)} & "
            f"{int(r.first_above) if np.isfinite(r.first_above) else '--'} \\\\" for r in b.itertuples()]
    budget = r"""\begin{table}[t]
  \caption{Margin budget for a never-recalibrated threshold, Yambda rec, 75\% (Sec.~\ref{sec:res-budget}):
  initial margin $m_0$, drift per week $d$ (units of $\alpha$), predicted weeks to the mean crossing $m_0/d$,
  crossing of a line fitted to the served risk, first week above $\alpha$.}
  \label{tab:budget}
  \centering
  \small
  \setlength{\tabcolsep}{3pt}
  \begin{tabular}{@{}lccccc@{}}
    \toprule
    Seed & $m_0$ & $d$ & Predicted & Observed & First week \\
    \midrule
""" + "\n".join("    " + r for r in rows) + r"""
    \bottomrule
  \end{tabular}
\end{table}
"""
    write("budget", budget)


def main():
    weekly_table()
    margin_table()
    size_table()
    recipe_table()
    age_table()
    population_table()
    appendix_tables()


if __name__ == "__main__":
    main()
