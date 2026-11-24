"""R14 step 0: how many eligible Yambda users fall in each reporting group?

03_temporal_drift/06 draws 2,500 users from each of four reporting groups (prefix flag rate 0 /
(0, 0.3] / (0.3, 1] / > 1 %), so the sample over-represents rare groups. This counts the eligible
population with exactly 06's rules (>= 50 prefix first exposures, not every one flagged) to get the
weights that turn sample averages into population averages.

usage: python 04_research/r14_review_checks/00_group_population.py
Writes outputs/group_population.csv (group, eligible users, population share, sampled, weight)
"""
import importlib.util
from pathlib import Path

import duckdb
import pandas as pd

from tcrc.paths import DUCKDB_TMP, PROCESSED, ROOT

OUT = Path(__file__).resolve().parent / "outputs"
_spec = importlib.util.spec_from_file_location("s06", ROOT / "03_temporal_drift" / "06_yambda_sample.py")
s06 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(s06)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("SET enable_progress_bar = false; SET threads = 2; SET memory_limit = '3GB'")
    DUCKDB_TMP.mkdir(parents=True, exist_ok=True)
    con.execute(f"SET temp_directory = '{DUCKDB_TMP.as_posix()}'")
    prefix_end = s06.PREFIX_WEEKS * s06.WEEK
    pop = con.sql(f"""
        WITH p AS (
            SELECT uid, 100.0 * avg(flag1::INT) AS rate
            FROM read_parquet('{s06.SRC}') WHERE t1 < {prefix_end} GROUP BY uid
            HAVING count(*) >= {s06.MIN_PREFIX_PAIRS} AND avg(flag1::INT) < 1)
        SELECT CASE WHEN rate = 0 THEN '0' WHEN rate <= 0.3 THEN '(0,0.3]'
                    WHEN rate <= 1 THEN '(0.3,1]' ELSE '>1' END AS grp, count(*) AS eligible
        FROM p GROUP BY grp ORDER BY grp""").df()
    sampled = pd.read_parquet(PROCESSED / "yambda" / "sample" / "users.parquet").groupby("grp").size()
    pop["sampled"] = pop.grp.map(sampled)
    pop["population_share"] = pop.eligible / pop.eligible.sum()
    pop["sample_share"] = pop.sampled / pop.sampled.sum()
    pop["weight"] = pop.population_share / pop.sample_share  # list weight that restores population shares
    pop.to_csv(OUT / "group_population.csv", index=False)
    print(pop.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
