"""Every filesystem location the project uses, in one place.

Layout (relative to the repository root):
  data/raw/            downloaded datasets (not in git)     -> 01_data/01_* and 02_*
  data/processed/      derived tables and curves (not in git)
  external/            the original authors' repositories (not in git) -> 01_data/03_*
  0X_*/outputs/        small result tables and figures of each stage (in git)
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
DUCKDB_TMP = PROCESSED / "duckdb_tmp"
EXTERNAL = ROOT / "external"
REPOS = EXTERNAL  # older name, kept so that code written against `REPOS` still works

# Stage outputs
OUT_DATA = ROOT / "01_data" / "outputs"
OUT_REPLICATION = ROOT / "02_replication_detoni2025" / "outputs"
OUT_TEMPORAL = ROOT / "03_temporal_drift" / "outputs"

# Yambda-500m, flat format (Hugging Face: yandex/yambda). `timestamp` is in seconds,
# binned to 5 s; the log spans 300.9 days (43 weeks).
YAMBDA_500M = RAW / "yambda" / "flat" / "500m"
YAMBDA_LISTENS = YAMBDA_500M / "listens.parquet"
YAMBDA_DISLIKES = YAMBDA_500M / "dislikes.parquet"
SECONDS_PER_DAY = 86_400

# KuaiRand-Pure (Zenodo 10439422): standard and randomly exposed logs.
KUAIRAND_PURE = RAW / "kuairand-pure" / "KuaiRand-Pure" / "data"

# The authors' code (pinned commits in 01_data/03_get_authors_repos.py).
HARM_REPO = EXTERNAL / "mitigating-harm-recsys"            # De Toni et al., RecSys'25
TORS_REPO = EXTERNAL / "risk-controlling-recommender-systems"  # De Toni et al., TORS'26

# KuaiRand-Harm (RecSys'25 preprocessing), its train/calibration splits and the
# authors' precomputed model scores.
KUAIRAND_HARM_CSV = HARM_REPO / "KuaiRand-Harm" / "training" / "single_and_repeated_interactions_is_click.csv.gzip"
KUAIRAND_SPLITS = HARM_REPO / "methods" / "kuairand" / "training"
KUAIRAND_SCORES = HARM_REPO / "methods" / "kuairand" / "results"
