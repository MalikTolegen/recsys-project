# Does "Provably Safe" Recommendation Survive Time?

**Conformal risk control (CRC) for recommendation filters under temporal drift.**
Class project, DS.50035 Recommender System and Graph Machine Learning, KAIST, Fall 2026.

Recommendation filters can promise that, on average, at most a fraction α of a user's top-k list are items
the user would flag ("not interested", dislike). De Toni et al. (RecSys'25, TORS'26) calibrate such a filter
with conformal risk control, which guarantees the promise only when calibration and deployment data are
exchangeable. We test whether thresholds calibrated on past weeks stay valid on future weeks, and compare
standard CRC with adaptive recalibration under temporal drift. See the proposal in
[`docs/proposal/proposal.tex`](docs/proposal/proposal.tex).

**Team:** Malik Tolegen, Lourenco Zigue, Metin Mert Tutas, Hsing Yi Teng, Clara Arroyo Estevez.

> **Current phase (15-28 November 2026): final report.** Open tasks R9-R13, their owners, the schedule
> (experiment freeze on 23 November, deadline 28 November) and what is left as future work are in
> [`04_research/FINAL_PLAN.md`](04_research/FINAL_PLAN.md). Read it before starting new work.

## Repository map

```
recsys-project/
├── 01_data/                     download the datasets and the authors' code, quick EDA
├── 02_replication_detoni2025/   rerun and audit De Toni et al. (RecSys'25) on KuaiRand
├── 03_temporal_drift/           calibrate on past weeks, test on future weeks; recalibration methods
├── 04_research/                 our own research for the project (start here for new ideas)
├── src/tcrc/                    shared library: paths, data access, CRC curves and thresholds, models
├── tests/                       unit tests for src/tcrc (pytest)
├── docs/                        proposal (LaTeX), references; papers/ for local PDFs (git-ignored)
├── data/                        raw/ and processed/ data          (git-ignored, created by 01_data)
└── external/                    the original authors' repositories (git-ignored, created by 01_data)
```

Each numbered folder has a `README.md` with the run order, what each script does, and its results.
Scripts are numbered in the order they run. Each stage writes small result tables and figures to its
own `outputs/` folder; those are committed.

## Setup

Python 3.10, about 10 GB of free disk space, 16 GB RAM. No GPU is needed: everything was developed on a
4-core laptop CPU.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install -e .            # makes `import tcrc` work from every folder
pytest -q                   # 5 quick tests of the shared CRC code
```

## Run order

```bash
# 1. data (~10 min plus download time; 3.7 GB for Yambda)
python 01_data/01_download_yambda.py
python 01_data/02_download_kuairand_pure.py
python 01_data/03_get_authors_repos.py
python 01_data/04_build_kuairand_harm_splits.py
python 01_data/05_eda_yambda.py
python 01_data/06_eda_kuairand.py

# 2. replication of De Toni et al. (the full authors' rerun takes hours; see its README)
python 02_replication_detoni2025/02_compare_with_authors.py
python 02_replication_detoni2025/03_validate_our_crc.py 0 1 2 3 4 5 6 7 8 9
python 02_replication_detoni2025/04_pipeline_mismatch.py

# 3. temporal drift (~1 h, mostly 07_train_models.py)
#    see 03_temporal_drift/README.md for the full list of commands
```

## Conventions

- **Paths:** every path comes from [`src/tcrc/paths.py`](src/tcrc/paths.py). Scripts work from any working
  directory; never hard-code a path in a script.
- **Shared code:** anything two scripts need goes into `src/tcrc/`, with a test in `tests/`.
- **Data and external code are never committed.** `data/` and `external/` are recreated by `01_data/`.
  Large derived arrays (`*.parquet`, `*.npz`) are git-ignored everywhere.
- **Datasets:**
  - Yambda: Apache-2.0, from Hugging Face `yandex/yambda`.
  - KuaiRand: CC-BY-SA-4.0.
  - KuaiRand-Harm and the precomputed scores: from the authors' repository.

  Cite them as listed in [`docs/references.md`](docs/references.md).
