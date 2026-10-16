# 01_data: get the data, then look at it

Run from the repository root, in order. Steps 1-4 download or prepare the inputs; steps 5-6 are the quick EDA.

| Step | Script | What it does | Time / size |
|---|---|---|---|
| 1 | `01_download_yambda.py` | Yambda-500m `listens` + `dislikes` from Hugging Face, SHA-256 verified, resumable | 3.7 GB |
| 2 | `02_download_kuairand_pure.py` | KuaiRand-Pure from Zenodo, MD5 verified, unpacked | 47 MB (240 MB unpacked) |
| 3 | `03_get_authors_repos.py` | Clones De Toni et al.'s repositories at the verified commits. **KuaiRand-Harm and the authors' precomputed model scores come with the RecSys'25 repository.** | ~1 min |
| 4 | `04_build_kuairand_harm_splits.py` | Regenerates the authors' 10 train / test+calibration splits with their own code and checks they match the scored pairs | ~2 min |
| 5 | `05_eda_yambda.py` | EDA of Yambda (DuckDB, never loads the 3.7 GB into RAM) | ~2 min |
| 6 | `06_eda_kuairand.py` | EDA of KuaiRand-Harm and KuaiRand-Pure | ~1 min |

```bash
python 01_data/01_download_yambda.py
python 01_data/02_download_kuairand_pure.py
python 01_data/03_get_authors_repos.py
python 01_data/04_build_kuairand_harm_splits.py
python 01_data/05_eda_yambda.py
python 01_data/06_eda_kuairand.py
```

Already have the files somewhere? Steps 1-3 take `--from-local PATH` and hard-link or clone the local copy instead of downloading.

Everything lands in `data/raw/` and `external/`, which git ignores. Only the EDA outputs below are committed.

## EDA outputs (`outputs/`)

- [`eda_yambda.md`](outputs/eda_yambda.md): schema, sizes, distributions (per user, per track), weekly volumes. The same numbers are in `eda_yambda_distributions.csv` and `eda_yambda_weekly.csv`.
- [`eda_kuairand.md`](outputs/eda_kuairand.md): schema of KuaiRand-Harm and the KuaiRand-Pure logs, feedback rates, distributions. The numbers are also in `eda_kuairand_distributions.csv`.
- Figures: `fig_eda_yambda_weekly.png`, `fig_eda_yambda_per_user.png`, `fig_eda_kuairand_daily.png`.

## What the data looks like (from the EDA)

**Yambda-500m** (music streaming, Yandex)
- 466.5M listens and 1.13M dislikes from 98,824 users (92,085 with listens) on 2.80M tracks, over 300.9 days (43 weeks).
- `listens` has `uid, timestamp, item_id, is_organic, played_ratio_pct, track_length_seconds`; `dislikes` has the first four.
- `timestamp` is in seconds since the log start, binned to 5 s.
- `is_organic`: 1 = user-initiated, 0 = recommendation-driven. It is about 51% of listens and 53% of dislikes.
- Per user: median 3,075 listens (IQR 996-7,279) over 1,117 distinct tracks. 60% of users have at least one dislike; their median is 4.
- Dislikes are rare: 0.24% of listens overall. The weekly rate is 0.25-0.27% in weeks 0-7, higher in weeks 8-13 (peak 0.44% in week 11) and 0.21-0.25% from week 15 on.
- Weekly listens almost double over the log (7.6M → 14-15M), so later weeks have more data.

**KuaiRand-Harm** (short video, Kuaishou; the version De Toni et al. use)
- 3,467,270 (user, video) pairs from 5,657 users on 117,695 videos, Apr 7 – May 8, 2022.
- Only clicked interactions are kept (`is_click` = 1 everywhere).
- `is_hate` ("the user hated this video", the papers' "not interested" flag) is 0.26% of pairs.
- 35% of users ever flag. Flags are concentrated: median 0 per user, p99 = 25, max 532.
- 5% of pairs have a second exposure (`*_y` columns), used by the papers' Replace strategy.

**KuaiRand-Pure**
- About 27k users, logs restricted to the 7,583 candidate-pool videos.
- Two standard logs (1.14M interactions on Apr 8-21, 0.30M on Apr 22 – May 8) and one log of randomly exposed videos (1.19M, Apr 22 – May 8).
- Random exposures are flagged more often (0.11% vs 0.08%) and clicked less (18% vs 45%) than recommended ones.
- `video_features_statistic_pure.csv` aggregates the whole period, so do not use it as a model feature.
