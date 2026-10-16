"""Per-window drift statistics on first exposures (new-to-user items).

Windows: Yambda weekly (43), KuaiRand daily (32). Reporting groups are fixed from a
prefix period only (Yambda: weeks 0-12, KuaiRand: days 0-6), using the TORS Table 1
bins on the user's prefix flag rate; users absent from the prefix are "new".

usage: python 03_temporal_drift/04_window_stats.py [yambda|kuairand ...]
Writes 03_temporal_drift/outputs/<dataset>_windows.csv and <dataset>_groups.csv.
"""
import sys
import time

import duckdb

from tcrc.paths import DUCKDB_TMP, OUT_TEMPORAL, PROCESSED

K = 20  # top-k list length; a user needs >= K candidates in a window to form one
OUT = OUT_TEMPORAL
OUT.mkdir(parents=True, exist_ok=True)
CONFIG = {
    "yambda": dict(source=(PROCESSED / "yambda" / "pairs" / "*.parquet").as_posix(), window_s=7 * 86400,
                   prefix=13, has_organic=True),
    "kuairand": dict(source=(PROCESSED / "kuairand" / "pairs.parquet").as_posix(), window_s=86400,
                     prefix=7, has_organic=False),
}
# TORS Table 1 bins on the per-user flag rate (in %), plus users with no prefix flags / no prefix activity.
GROUP_CASE = """CASE WHEN g.rate IS NULL THEN 'new' WHEN g.rate = 0 THEN '0'
                     WHEN g.rate <= 0.1 THEN '(0,0.1]' WHEN g.rate <= 0.3 THEN '(0.1,0.3]'
                     WHEN g.rate <= 1 THEN '(0.3,1]' ELSE '>1' END"""


def run(name, source, window_s, prefix, has_organic):
    t0 = time.time()
    con = duckdb.connect()
    con.execute("SET enable_progress_bar = false; SET threads = 2; SET memory_limit = '3GB'")
    DUCKDB_TMP.mkdir(parents=True, exist_ok=True)
    con.execute(f"SET temp_directory = '{DUCKDB_TMP.as_posix()}'")
    organic = "organic1" if has_organic else "NULL::BOOLEAN"
    con.execute(f"""
        CREATE TEMP TABLE p AS
        SELECT uid, item_id, floor(t1 / {window_s})::INT AS w, flag1, {organic} AS organic1
        FROM read_parquet('{source}')
    """)
    con.execute("CREATE TEMP TABLE item_first AS SELECT item_id, min(w) AS w_item FROM p GROUP BY item_id")
    con.execute(f"""
        CREATE TEMP TABLE grp AS
        SELECT uid, 100.0 * avg(flag1::INT) AS rate FROM p WHERE w < {prefix} GROUP BY uid
    """)
    con.execute("""
        CREATE TEMP TABLE uw AS
        SELECT uid, w, count(*) AS n, sum(flag1::INT) AS f FROM p GROUP BY uid, w
    """)
    windows = con.sql(f"""
        WITH per_window AS (
            SELECT p.w, count(*) AS new_pairs, avg(p.flag1::INT) AS flag_rate_pooled,
                   avg(p.organic1::INT) AS organic_share,
                   avg(p.flag1::INT) FILTER (WHERE p.organic1) AS flag_rate_organic,
                   avg(p.flag1::INT) FILTER (WHERE NOT p.organic1) AS flag_rate_rec,
                   avg((i.w_item = p.w)::INT) AS share_item_first_seen_this_window,
                   avg((i.w_item >= {prefix})::INT) AS share_item_unseen_in_prefix
            FROM p JOIN item_first i USING (item_id) GROUP BY p.w
        ),
        users AS (
            SELECT w, count(*) AS active_users,
                   count(*) FILTER (WHERE n >= {K}) AS eligible_users,
                   avg(f::DOUBLE / n) FILTER (WHERE n >= {K}) AS flag_rate_user_mean_eligible,
                   avg((f > 0)::INT) FILTER (WHERE n >= {K}) AS share_eligible_with_flag,
                   median(n) FILTER (WHERE n >= {K}) AS median_new_items_eligible
            FROM uw GROUP BY w
        )
        SELECT * FROM per_window JOIN users USING (w) ORDER BY w
    """).df()
    groups = con.sql(f"""
        SELECT u.w, {GROUP_CASE} AS grp, count(*) AS eligible_users,
               avg(u.f::DOUBLE / u.n) AS flag_rate_user_mean
        FROM uw u LEFT JOIN grp g USING (uid)
        WHERE u.n >= {K} GROUP BY ALL ORDER BY 1, 2
    """).df()
    OUT.mkdir(parents=True, exist_ok=True)
    windows.to_csv(OUT / f"{name}_windows.csv", index=False)
    groups.to_csv(OUT / f"{name}_groups.csv", index=False)
    if has_organic:
        # Sanity check against TORS: users with >= 1% flag rate on organic first exposures.
        tors = con.sql("""
            SELECT count(*) FROM (SELECT uid, avg(flag1::INT) AS r FROM p WHERE organic1 GROUP BY uid)
            WHERE r >= 0.01 AND r < 1""").fetchone()[0]
        print(f"[{name}] users with organic flag rate in [1%, 100%): {tors:,} (TORS subset: 6,034)")
    print(f"[{name}] {len(windows)} windows, {time.time() - t0:.0f}s")
    print(windows.round(4).to_string(index=False))


if __name__ == "__main__":
    for name in sys.argv[1:] or ["kuairand", "yambda"]:
        run(name, **CONFIG[name])
