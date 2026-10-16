"""Stratified Yambda user sample and the frozen-recommender training data.

Users: at least MIN_PREFIX_PAIRS first exposures in the prefix (weeks 0-12) and not every one
flagged (as TORS; about half the raw ">1%" users are dislike-only accounts), grouped by their
prefix flag rate (TORS Table 1 bins merged to 0 / (0,0.3] / (0.3,1] / >1 %), 2,500 drawn per
group (seed 2026). Nothing after the prefix is used to select users.
Items: warm = at least MIN_ITEM_PAIRS prefix pairs among sampled users; later candidates on
other items are cold (excluded downstream, share reported).

Writes data/processed/yambda/sample/:
  users.parquet   uid, u (0-based index), grp, prefix_pairs, prefix_flags, prefix_rate_pct
  items.parquet   item_id, i (0-based index) for warm items
  train.txt       TORS format, space-separated, no header: u i is_hate fraction_play_time
                  is_hate_y fraction_play_time_y (prefix first exposures on warm items; second-
                  exposure fields blanked when that exposure falls after the prefix)
  pairs.parquet   all pairs of sampled users with u, i (null if cold), window w = week of t1
"""
import time

import duckdb

from tcrc.paths import DUCKDB_TMP, PROCESSED

PREFIX_WEEKS = 13
PER_GROUP = 2500
MIN_PREFIX_PAIRS = 50
MIN_ITEM_PAIRS = 5
SEED = 2026
WEEK = 7 * 86400
SRC = (PROCESSED / "yambda" / "pairs" / "*.parquet").as_posix()
OUT = PROCESSED / "yambda" / "sample"


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("SET enable_progress_bar = false; SET threads = 2; SET memory_limit = '3GB'")
    DUCKDB_TMP.mkdir(parents=True, exist_ok=True)
    con.execute(f"SET temp_directory = '{DUCKDB_TMP.as_posix()}'")
    prefix_end = PREFIX_WEEKS * WEEK

    con.execute(f"""
        CREATE TEMP TABLE prefix_users AS
        SELECT uid, count(*) AS prefix_pairs, sum(flag1::INT) AS prefix_flags,
               100.0 * avg(flag1::INT) AS prefix_rate_pct
        FROM read_parquet('{SRC}') WHERE t1 < {prefix_end} GROUP BY uid
        HAVING count(*) >= {MIN_PREFIX_PAIRS} AND avg(flag1::INT) < 1
    """)
    con.execute(f"""
        CREATE TEMP TABLE users AS
        WITH g AS (
            SELECT *, CASE WHEN prefix_rate_pct = 0 THEN '0' WHEN prefix_rate_pct <= 0.3 THEN '(0,0.3]'
                           WHEN prefix_rate_pct <= 1 THEN '(0.3,1]' ELSE '>1' END AS grp,
                      hash(uid, {SEED}) AS h
            FROM prefix_users
        )
        SELECT uid, (row_number() OVER (ORDER BY uid) - 1)::UINTEGER AS u, grp,
               prefix_pairs, prefix_flags, prefix_rate_pct
        FROM (SELECT *, row_number() OVER (PARTITION BY grp ORDER BY h) AS r FROM g)
        WHERE r <= {PER_GROUP}
    """)
    con.execute(f"""
        CREATE TEMP TABLE sp AS
        SELECT u.u, p.*, floor(p.t1 / {WEEK})::INT AS w
        FROM read_parquet('{SRC}') p JOIN users u USING (uid)
    """)
    con.execute(f"""
        CREATE TEMP TABLE items AS
        SELECT item_id, (row_number() OVER (ORDER BY item_id) - 1)::UINTEGER AS i
        FROM sp WHERE t1 < {prefix_end} GROUP BY item_id HAVING count(*) >= {MIN_ITEM_PAIRS}
    """)
    con.execute(f"COPY users TO '{(OUT / 'users.parquet').as_posix()}' (FORMAT parquet)")
    con.execute(f"COPY items TO '{(OUT / 'items.parquet').as_posix()}' (FORMAT parquet)")
    con.execute(f"""
        COPY (SELECT sp.u, it.i, sp.* EXCLUDE (u) FROM sp LEFT JOIN items it USING (item_id) ORDER BY sp.u, sp.t1)
        TO '{(OUT / 'pairs.parquet').as_posix()}' (FORMAT parquet, COMPRESSION zstd)
    """)
    # fraction_play_time as in the TORS notebook: played_ratio_pct / 100.
    con.execute(f"""
        COPY (
            SELECT sp.u, it.i, flag1::INT AS is_hate, played1 / 100.0 AS fraction_play_time,
                   CASE WHEN t2 < {prefix_end} THEN flag2::INT END AS is_hate_y,
                   CASE WHEN t2 < {prefix_end} THEN played2 / 100.0 END AS fraction_play_time_y
            FROM sp JOIN items it USING (item_id)
            WHERE sp.t1 < {prefix_end}
            ORDER BY sp.u, it.i
        ) TO '{(OUT / 'train.txt').as_posix()}' (HEADER false, DELIMITER ' ', NULLSTR '')
    """)

    print(con.sql("""SELECT grp, count(*) AS users, sum(prefix_pairs) AS prefix_pairs,
                            round(avg(prefix_rate_pct), 3) AS mean_rate_pct FROM users GROUP BY grp ORDER BY grp""").fetchall())
    train_rows, train_flags, n_users, n_items = con.sql(f"""
        SELECT count(*), sum(flag1::INT), count(DISTINCT u), count(DISTINCT item_id)
        FROM sp JOIN items USING (item_id) WHERE t1 < {prefix_end}""").fetchone()
    print(f"train: {train_rows:,} pairs ({train_flags:,} flagged) | {n_users:,} users | {n_items:,} warm items")
    print(con.sql(f"""
        SELECT count(*) AS post_prefix_pairs,
               round(avg((it.i IS NULL)::INT), 4) AS cold_share,
               count(*) FILTER (WHERE it.i IS NOT NULL AND NOT organic1) AS warm_rec_driven,
               count(*) FILTER (WHERE it.i IS NOT NULL AND organic1) AS warm_organic
        FROM sp LEFT JOIN items it USING (item_id) WHERE sp.t1 >= {prefix_end}""").fetchall())
    print(f"done ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
