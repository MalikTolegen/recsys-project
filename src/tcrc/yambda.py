"""Direct access to the raw Yambda-500m parquet files through DuckDB views."""
import duckdb

from tcrc.paths import YAMBDA_DISLIKES, YAMBDA_LISTENS


def connect(database=":memory:", threads=None, memory_limit="10GB"):
    """Return a DuckDB connection with `listens` and `dislikes` views over the raw files.

    Each view adds a `day` column (float days since the start of the log). Queries only
    read the columns and row groups they need, so nothing is loaded up front.
    """
    con = duckdb.connect(database)
    con.execute("SET enable_progress_bar = false")
    con.execute(f"SET memory_limit = '{memory_limit}'")
    if threads is not None:
        con.execute(f"SET threads = {int(threads)}")
    for name, path in (("listens", YAMBDA_LISTENS), ("dislikes", YAMBDA_DISLIKES)):
        if not path.exists():
            raise FileNotFoundError(path)
        con.execute(
            f"CREATE VIEW {name} AS SELECT *, timestamp / 86400.0 AS day "
            f"FROM read_parquet('{path.as_posix()}')"
        )
    return con
