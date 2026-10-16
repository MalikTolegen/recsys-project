"""Quick EDA of Yambda-500m (listens + dislikes): schema, sizes, per-user / per-track activity
distributions, weekly volumes. Runs inside DuckDB, so the 3.7 GB file is never loaded into RAM.

usage: python 01_data/05_eda_yambda.py          (~2-4 min on a laptop)
-> 01_data/outputs/eda_yambda.md, eda_yambda_distributions.csv, eda_yambda_weekly.csv,
   fig_eda_yambda_weekly.png, fig_eda_yambda_per_user.png
"""
import sys
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _eda import md_table, sql_summary, stats_table  # noqa: E402

from tcrc import yambda  # noqa: E402
from tcrc.paths import DUCKDB_TMP, OUT_DATA, YAMBDA_DISLIKES, YAMBDA_LISTENS  # noqa: E402

DESCRIPTION = {  # from the dataset card (huggingface.co/datasets/yandex/yambda) and our checks
    "uid": "user id",
    "timestamp": "seconds since the start of the log, binned to 5 s",
    "item_id": "track id",
    "is_organic": "1 = organic (user-initiated), 0 = recommendation-driven",
    "played_ratio_pct": "share of the track that was played, in %",
    "track_length_seconds": "track duration in seconds",
}
WEEK = 7 * 86400


def main():
    t0 = time.time()
    OUT_DATA.mkdir(parents=True, exist_ok=True)
    DUCKDB_TMP.mkdir(parents=True, exist_ok=True)
    con = yambda.connect()
    con.execute(f"SET temp_directory = '{DUCKDB_TMP.as_posix()}'")
    md = ["# Yambda-500m: quick EDA", "",
          f"Source files: `{YAMBDA_LISTENS.name}` ({YAMBDA_LISTENS.stat().st_size / 1e9:.2f} GB), "
          f"`{YAMBDA_DISLIKES.name}` ({YAMBDA_DISLIKES.stat().st_size / 1e6:.1f} MB).", ""]

    # 1. schema
    for table in ("listens", "dislikes"):
        cols = con.execute(f"DESCRIBE SELECT * EXCLUDE (day) FROM {table}").fetchall()
        n = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        nulls = con.execute("SELECT " + ", ".join(f"count(*) - count({c[0]})" for c in cols) + f" FROM {table}").fetchone()
        sample = con.execute(f"SELECT * EXCLUDE (day) FROM {table} LIMIT 1").fetchone()
        schema = pd.DataFrame({"column": [c[0] for c in cols], "type": [c[1] for c in cols],
                               "nulls": nulls, "example": [str(v) for v in sample],
                               "meaning": [DESCRIPTION.get(c[0], "") for c in cols]})
        md += [f"## `{table}`: {n:,} rows, {len(cols)} columns", "", md_table(schema), ""]

    # 2. overall sizes
    ov = {}
    for table in ("listens", "dislikes"):
        r = con.execute(f"""SELECT count(*), count(DISTINCT uid), count(DISTINCT item_id),
                                   min(timestamp), max(timestamp), avg(is_organic) FROM {table}""").fetchone()
        ov[table] = dict(rows=r[0], users=r[1], items=r[2], span_days=(r[4] - r[3]) / 86400,
                         span_weeks=(r[4] - r[3]) / WEEK, organic_share=r[5])
    users_any = con.execute("SELECT count(*) FROM (SELECT uid FROM listens UNION SELECT uid FROM dislikes)").fetchone()[0]
    overview = pd.DataFrame(ov).T.reset_index().rename(columns={"index": "table"})
    md += ["## Overall", "", md_table(overview), "",
           f"Distinct users with any event: **{users_any:,}**. "
           f"Dislikes per listen: **{ov['dislikes']['rows'] / ov['listens']['rows']:.4%}**.", ""]

    # 3. distributions
    con.execute("CREATE TEMP TABLE u_l AS SELECT uid, count(*) n, count(DISTINCT item_id) n_items FROM listens GROUP BY uid")
    con.execute("CREATE TEMP TABLE u_d AS SELECT uid, count(*) n FROM dislikes GROUP BY uid")
    con.execute("CREATE TEMP TABLE i_l AS SELECT item_id, count(*) n FROM listens GROUP BY item_id")
    con.execute("CREATE TEMP TABLE i_d AS SELECT item_id, count(*) n FROM dislikes GROUP BY item_id")
    con.execute("""CREATE TEMP TABLE u_all AS
                   SELECT coalesce(l.uid, d.uid) uid, coalesce(l.n_items, 0) n_items, coalesce(d.n, 0) n_dis
                   FROM u_l l FULL JOIN u_d d USING (uid)""")
    share_disliker = con.execute("SELECT avg((n_dis > 0)::int) FROM u_all").fetchone()[0]
    rows = {
        "listens per user": sql_summary(con, "n", "u_l"),
        "distinct tracks listened per user": sql_summary(con, "n_items", "u_l"),
        "dislikes per user (all users)": sql_summary(con, "n_dis", "u_all"),
        "dislikes per user (users with >= 1)": sql_summary(con, "n", "u_d"),
        "dislikes / distinct tracks per user (users with listens)":
            sql_summary(con, "n_dis::double / n_items", "u_all WHERE n_items > 0"),
        "listens per track": sql_summary(con, "n", "i_l"),
        "dislikes per track (tracks with >= 1)": sql_summary(con, "n", "i_d"),
        "played_ratio_pct per listen": sql_summary(con, "played_ratio_pct", "listens"),
        "track_length_seconds per listen": sql_summary(con, "track_length_seconds", "listens"),
    }
    dist = stats_table(rows)
    dist.to_csv(OUT_DATA / "eda_yambda_distributions.csv", index=False)
    md += ["## Distributions", "", md_table(dist), "",
           f"Users with at least one dislike: **{share_disliker:.1%}**.", ""]

    # 4. weekly volumes
    weekly = con.execute(f"""
        WITH l AS (SELECT (timestamp // {WEEK}) w, count(*) listens, count(DISTINCT uid) active_users,
                          avg(is_organic) organic_share FROM listens GROUP BY 1),
             d AS (SELECT (timestamp // {WEEK}) w, count(*) dislikes FROM dislikes GROUP BY 1)
        SELECT l.w AS week, listens, coalesce(dislikes, 0) dislikes, active_users, organic_share,
               coalesce(dislikes, 0)::double / listens AS dislikes_per_listen
        FROM l LEFT JOIN d USING (w) ORDER BY 1""").df()
    weekly.to_csv(OUT_DATA / "eda_yambda_weekly.csv", index=False)
    md += ["## Weekly volumes (first and last 3 weeks; full table in `eda_yambda_weekly.csv`)", "",
           md_table(pd.concat([weekly.head(3), weekly.tail(3)])), ""]

    # 5. figures
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.4))
    axes[0].plot(weekly.week, weekly.listens / 1e6, marker="o", ms=3)
    axes[0].set(title="listens per week (millions)", xlabel="week")
    axes[1].plot(weekly.week, weekly.dislikes_per_listen * 100, marker="o", ms=3, color="#c0392b")
    axes[1].set(title="dislikes per listen (%)", xlabel="week")
    axes[2].plot(weekly.week, weekly.organic_share * 100, marker="o", ms=3, color="#27ae60")
    axes[2].set(title="organic share of listens (%)", xlabel="week")
    for ax in axes:
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT_DATA / "fig_eda_yambda_weekly.png", dpi=140)

    per_user = con.execute("SELECT n_items, n_dis FROM u_all").df()
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
    bins = np.logspace(0, np.log10(per_user.n_items.max() + 1), 50)
    axes[0].hist(per_user.n_items[per_user.n_items > 0], bins=bins)
    axes[0].set(xscale="log", yscale="log", title="distinct tracks listened per user", xlabel="tracks", ylabel="users")
    d = per_user.n_dis[per_user.n_dis > 0]
    axes[1].hist(d, bins=np.logspace(0, np.log10(d.max() + 1), 50), color="#c0392b")
    axes[1].set(xscale="log", yscale="log", title="dislikes per user (users with >= 1)", xlabel="dislikes")
    fig.tight_layout()
    fig.savefig(OUT_DATA / "fig_eda_yambda_per_user.png", dpi=140)
    md += ["## Figures", "", "![weekly](fig_eda_yambda_weekly.png)", "", "![per user](fig_eda_yambda_per_user.png)", ""]

    (OUT_DATA / "eda_yambda.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md[:40]))
    print(f"done ({time.time() - t0:.0f}s) -> {OUT_DATA / 'eda_yambda.md'}")


if __name__ == "__main__":
    main()
