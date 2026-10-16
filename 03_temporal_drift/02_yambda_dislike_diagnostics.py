"""Diagnostics on raw Yambda-500m: event volumes by `is_organic`, and how dislike
events line up in time with listen events of the same (user, item).

Writes 03_temporal_drift/outputs/yambda_diagnostics.json.
"""
import json
import time

from tcrc import yambda
from tcrc.paths import DUCKDB_TMP, OUT_TEMPORAL

OUT = OUT_TEMPORAL
OUT.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
TMP = DUCKDB_TMP
TMP.mkdir(parents=True, exist_ok=True)

t0 = time.time()
con = yambda.connect(threads=2, memory_limit="3GB")
con.execute(f"SET temp_directory = '{TMP.as_posix()}'")
res = {}

res["listens_by_organic"] = con.sql(
    "SELECT is_organic, count(*) AS events, count(DISTINCT uid) AS users FROM listens GROUP BY 1 ORDER BY 1").fetchall()
res["dislikes_by_organic"] = con.sql(
    "SELECT is_organic, count(*) AS events, count(DISTINCT uid) AS users FROM dislikes GROUP BY 1 ORDER BY 1").fetchall()
print("volumes done", round(time.time() - t0), "s", flush=True)

# Listens of (user, item) pairs that were ever disliked: small enough to materialize.
con.execute("""
    CREATE TEMP TABLE lp AS
    SELECT l.uid, l.item_id, l.timestamp, l.played_ratio_pct, l.is_organic
    FROM listens l SEMI JOIN (SELECT DISTINCT uid, item_id FROM dislikes) d USING (uid, item_id)
""")
res["listens_of_disliked_pairs"] = con.sql("SELECT count(*) FROM lp").fetchone()[0]
print("pair listens materialized", round(time.time() - t0), "s", flush=True)

# For each dislike: gap to the latest listen of the same pair at or before it, and whether
# any listen of the pair exists at all (before or after).
con.execute("""
    CREATE TEMP TABLE dl AS
    SELECT d.uid, d.item_id, d.timestamp, d.is_organic,
           d.timestamp - p.timestamp AS gap_prev,
           p.played_ratio_pct AS prev_played,
           EXISTS (SELECT 1 FROM lp x WHERE x.uid = d.uid AND x.item_id = d.item_id) AS pair_has_listen
    FROM dislikes d ASOF LEFT JOIN lp p
      ON d.uid = p.uid AND d.item_id = p.item_id AND d.timestamp >= p.timestamp
""")
res["dislike_alignment"] = dict(zip(
    ["dislikes", "exact_same_ts", "prev_within_5min", "prev_within_1h", "prev_any_time",
     "no_prev_but_later_listen", "pair_never_listened"],
    con.sql("""
        SELECT count(*),
               count(*) FILTER (WHERE gap_prev = 0),
               count(*) FILTER (WHERE gap_prev BETWEEN 0 AND 300),
               count(*) FILTER (WHERE gap_prev BETWEEN 0 AND 3600),
               count(*) FILTER (WHERE gap_prev IS NOT NULL),
               count(*) FILTER (WHERE gap_prev IS NULL AND pair_has_listen),
               count(*) FILTER (WHERE NOT pair_has_listen)
        FROM dl""").fetchone()))
res["gap_prev_quantiles_s_(excluding_0)"] = con.sql("""
    SELECT quantile_cont(gap_prev, [0.1, 0.25, 0.5, 0.75, 0.9]) FROM dl WHERE gap_prev > 0""").fetchone()[0]
res["prev_played_pct_when_gap_le_5min"] = con.sql("""
    SELECT quantile_cont(prev_played, [0.25, 0.5, 0.75]) FROM dl WHERE gap_prev BETWEEN 0 AND 300""").fetchone()[0]
res["dislikes_per_pair"] = con.sql("""
    SELECT n, count(*) FROM (SELECT count(*) AS n FROM dislikes GROUP BY uid, item_id) GROUP BY n ORDER BY n LIMIT 5""").fetchall()
res["seconds"] = round(time.time() - t0)

(OUT / "yambda_diagnostics.json").write_text(json.dumps(res, indent=2, default=str))
print(json.dumps(res, indent=2, default=str))
