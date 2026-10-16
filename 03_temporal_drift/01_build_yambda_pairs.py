"""Build the per-(user, item) exposure table for Yambda-500m with timestamps.

An *exposure* is a listen event, or a dislike with no earlier listen of the same
(user, item) (a "standalone" dislike: played = 0, flagged). Every other dislike is
attached to the latest listen of the same pair at or before it (any gap; the gap is kept
so a cutoff can be applied later). Unlike the TORS notebook, which merges a dislike only
when its timestamp equals a listen's (20% of dislikes), this keeps skip-then-dislike
events on the exposure they respond to.

Output, one row per (uid, item_id), for all users and both is_organic values:
  data/processed/yambda/dislikes_attached.parquet   every dislike and the listen it attaches to
  data/processed/yambda/pairs/part-XXX.parquet      n_exp, len_s, first exposure (t1, played1,
      organic1, standalone1, flag1, gap1), second exposure (t2, played2, organic2, flag2),
      flag_any, t_flag (time of the first flagged exposure). Times in seconds.
"""
import time

import pyarrow.parquet as pq

from tcrc import yambda
from tcrc.paths import DUCKDB_TMP, PROCESSED, YAMBDA_LISTENS

N_CHUNKS = 32
OUT = PROCESSED / "yambda"
PAIRS = OUT / "pairs"
TMP = DUCKDB_TMP


def uid_boundaries(n_chunks):
    """Chunk boundaries on uid, aligned to row groups (the file is sorted by uid)."""
    meta = pq.ParquetFile(YAMBDA_LISTENS).metadata
    names = [meta.row_group(0).column(j).path_in_schema for j in range(meta.num_columns)]
    col = names.index("uid")
    mins = [meta.row_group(i).column(col).statistics.min for i in range(meta.num_row_groups)]
    step = -(-len(mins) // n_chunks)
    bounds = sorted(set(mins[::step])) + [meta.row_group(meta.num_row_groups - 1).column(col).statistics.max + 1]
    return list(zip(bounds[:-1], bounds[1:]))


CHUNK_SQL = """
COPY (
  WITH ex AS (
    SELECT uid, item_id, timestamp AS ts, played_ratio_pct AS played, is_organic AS organic,
           track_length_seconds AS len_s, FALSE AS standalone
    FROM listens WHERE uid >= {lo} AND uid < {hi}
    UNION ALL
    SELECT uid, item_id, ts, 0, organic, NULL, TRUE
    FROM dl WHERE attach_ts IS NULL AND uid >= {lo} AND uid < {hi}
  ),
  fl AS (
    SELECT uid, item_id, attach_ts AS ts, min(gap) AS gap
    FROM dl WHERE attach_ts IS NOT NULL AND uid >= {lo} AND uid < {hi}
    GROUP BY ALL
  ),
  r AS (
    SELECT ex.*, (ex.standalone OR fl.gap IS NOT NULL) AS flag,
           CASE WHEN ex.standalone THEN 0 ELSE fl.gap END AS gap,
           -- played / organic break ties between exposures in the same 5-s bin, so the output is
           -- identical on every run (rows still tied are identical in every field used below).
           row_number() OVER (PARTITION BY ex.uid, ex.item_id
                              ORDER BY ex.ts, ex.standalone, ex.played, ex.organic) AS rn
    -- Pure equi-join (a non-equality term here makes DuckDB fall back to a nested-loop join).
    -- Standalone dislikes never match: no listen of their pair exists at or before them.
    FROM ex LEFT JOIN fl
      ON ex.uid = fl.uid AND ex.item_id = fl.item_id AND ex.ts = fl.ts
  )
  SELECT uid, item_id,
         count(*)::UINTEGER AS n_exp,
         max(len_s) AS len_s,
         max(ts) FILTER (WHERE rn = 1) AS t1,
         max(played) FILTER (WHERE rn = 1) AS played1,
         bool_or(organic = 1) FILTER (WHERE rn = 1) AS organic1,
         bool_or(standalone) FILTER (WHERE rn = 1) AS standalone1,
         bool_or(flag) FILTER (WHERE rn = 1) AS flag1,
         min(gap) FILTER (WHERE rn = 1) AS gap1,
         max(ts) FILTER (WHERE rn = 2) AS t2,
         max(played) FILTER (WHERE rn = 2) AS played2,
         bool_or(organic = 1) FILTER (WHERE rn = 2) AS organic2,
         bool_or(flag) FILTER (WHERE rn = 2) AS flag2,
         bool_or(flag) AS flag_any,
         min(ts) FILTER (WHERE flag) AS t_flag
  FROM r GROUP BY uid, item_id
) TO '{path}' (FORMAT parquet, COMPRESSION zstd)
"""


def main():
    PAIRS.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    con = yambda.connect(threads=2, memory_limit="3GB")
    con.execute(f"SET temp_directory = '{TMP.as_posix()}'")
    con.execute("SET preserve_insertion_order = false")

    # Listens of ever-disliked pairs (4.8M rows), then each dislike's latest preceding listen.
    con.execute("""
        CREATE TEMP TABLE lp AS
        SELECT l.uid, l.item_id, l.timestamp
        FROM listens l SEMI JOIN (SELECT DISTINCT uid, item_id FROM dislikes) d USING (uid, item_id)
    """)
    con.execute("""
        CREATE TEMP TABLE dl AS
        SELECT d.uid, d.item_id, d.timestamp AS ts, d.is_organic AS organic,
               p.timestamp AS attach_ts, d.timestamp - p.timestamp AS gap
        FROM dislikes d ASOF LEFT JOIN lp p
          ON d.uid = p.uid AND d.item_id = p.item_id AND d.timestamp >= p.timestamp
    """)
    con.execute(f"COPY dl TO '{(OUT / 'dislikes_attached.parquet').as_posix()}' (FORMAT parquet)")
    print(f"dislike attachment done ({time.time() - t0:.0f}s)", flush=True)

    for k, (lo, hi) in enumerate(uid_boundaries(N_CHUNKS)):
        path = PAIRS / f"part-{k:03d}.parquet"
        if path.exists():
            continue
        tmp_path = path.with_suffix(".tmp")
        con.execute(CHUNK_SQL.format(lo=lo, hi=hi, path=tmp_path.as_posix()))
        tmp_path.replace(path)
        print(f"chunk {k:02d} uid [{lo}, {hi}) done ({time.time() - t0:.0f}s)", flush=True)
    print(f"all chunks done ({time.time() - t0:.0f}s)", flush=True)


if __name__ == "__main__":
    main()
