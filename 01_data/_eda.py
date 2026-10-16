"""Helpers shared by the EDA scripts: distribution summaries and Markdown tables."""
import numpy as np
import pandas as pd

QUANTILES = [0.25, 0.5, 0.75, 0.9, 0.99]
STAT_COLS = ["count", "mean", "std", "min", "p25", "median", "p75", "p90", "p99", "max"]


def summarize(values):
    """count / mean / std / min / quartiles / p90 / p99 / max of a 1-D array."""
    v = np.asarray(values, dtype=float)
    v = v[~np.isnan(v)]
    if len(v) == 0:
        return dict.fromkeys(STAT_COLS, np.nan)
    q = np.quantile(v, QUANTILES)
    return dict(count=len(v), mean=v.mean(), std=v.std(), min=v.min(), p25=q[0], median=q[1], p75=q[2],
                p90=q[3], p99=q[4], max=v.max())


def sql_summary(con, expr, source):
    """The same summary computed inside DuckDB (no data leaves the database)."""
    row = con.execute(f"""
        SELECT count({expr}), avg({expr}), stddev_pop({expr}), min({expr}),
               quantile_cont({expr}, [0.25, 0.5, 0.75, 0.9, 0.99]), max({expr})
        FROM {source}""").fetchone()
    q = row[4]
    return dict(count=row[0], mean=row[1], std=row[2], min=row[3], p25=q[0], median=q[1], p75=q[2],
                p90=q[3], p99=q[4], max=row[5])


def fmt(x):
    if isinstance(x, str):
        return x
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return ""
    if isinstance(x, (int, np.integer)) or float(x).is_integer():
        return f"{int(x):,}"
    return f"{x:,.4g}" if abs(x) < 1000 else f"{x:,.1f}"


def md_table(df):
    """A pandas DataFrame as a GitHub Markdown table (index dropped)."""
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(fmt(r[c]) for c in cols) + " |")
    return "\n".join(lines)


def stats_table(rows):
    """rows: {name: summary dict} -> DataFrame with a leading 'quantity' column."""
    df = pd.DataFrame(rows).T[STAT_COLS]
    df.insert(0, "quantity", df.index)
    return df.reset_index(drop=True)
