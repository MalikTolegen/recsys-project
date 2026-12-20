# 03_temporal_drift: do CRC thresholds calibrated on past weeks stay valid on future weeks?

A deployed filter is calibrated on past data and serves future users. We replay both datasets in time
order, calibrate the CRC threshold on past windows, apply it to later windows, and measure:
- realized risk / α, i.e. how far each threshold is from its promise;
- the share of windows above α;
- the utility kept (nDCG@20, Recall@20).

We then compare standard CRC with recalibration methods (rolling windows, recency weighting, a learned
drift correction, the papers' fixed inflation constants, Rolling Risk Control).

Needs `01_data/` steps 1, 3 and 4 (Yambda, the authors' repositories, the KuaiRand-Harm splits).

## Run

```bash
bash 03_temporal_drift/run_all.sh            # everything, in order (~1 h; FROM=08 resumes at step 08)
```

| Step | Script | What it does | Output |
|---|---|---|---|
| 01 | `01_build_yambda_pairs.py` | One row per (user, track): first and second exposure with timestamps; each dislike attached to the latest listen of that track | `data/processed/yambda/pairs/` |
| 02 | `02_yambda_dislike_diagnostics.py` | How dislikes line up in time with listens (why we attach them as in 01) | `outputs/yambda_diagnostics.json` |
| 03 | `03_build_kuairand_pairs.py` | KuaiRand-Harm in the same per-pair schema | `data/processed/kuairand/pairs.parquet` |
| 04 | `04_window_stats.py` | Per-window drift statistics: flag rates, new items and users, reporting groups | `outputs/<dataset>_windows.csv`, `_groups.csv` |
| 05 | `05_plot_drift.py` | Drift overview figure | `outputs/drift_overview.png` |
| 06 | `06_yambda_sample.py` | Stratified sample of 10k Yambda users (2,500 per reporting group) and training data from weeks 0-12 | `data/processed/yambda/sample/` |
| 07 | `07_train_models.py` | Trains the frozen recommender on weeks 0-12: an NCF harm model (risk score) and an NCF ranker | `outputs/yambda_model_*.csv`, scores |
| 08 | `08_build_curves.py` | For every (window, user) list: loss, nDCG, Recall over a grid of thresholds | `data/processed/<dataset>/curves/` |
| 09 | `09_temporal_validity.py` | Calibrate on window t, serve window t+h, against a same-time reference of equal size | `outputs/temporal_{rows,summary}.csv` |
| 10 | `10_corrections.py` | Weekly redeployment with each recalibration method | `outputs/corrections_{rows,summary}.csv` |
| 11 | `11_figures.py` | Figures of 09 and 10 | `outputs/fig_temporal.png`, `fig_corrections.png` |

Each script's docstring states its exact design choices.

**Rebuilding after a code change:** step 01 is resumable. It skips any chunk already in
`data/processed/yambda/pairs/`, so after editing it, delete that folder (and `dislikes_attached.parquet`)
before rerunning. The pipeline is deterministic: two full rebuilds give byte-identical training data.
Exposures that share a 5-second timestamp bin are ordered by a fixed tie-break.

## Setup in one paragraph

- **Yambda** (main):
  - The recommender is trained on weeks 0-12 and then frozen.
  - Weeks 13-42 are weekly windows of about 2.5k recommendation-driven lists of 20 first exposures each.
  - The same is done for organic plays as a check.
- **KuaiRand-Harm:** the authors' precomputed scores, cut into 4-day windows (a short-horizon check; its model was trained on a random split, so it is "always fresh").
- **Target:** α = (1 - ρ) × the unfiltered risk of the first window, for promised reductions ρ ∈ {25, 50, 75%}, held fixed over time.
- **Calibration:** built exactly like serving (see `02_replication_detoni2025/`, finding 4).

## Results (`outputs/`)

**The world drifts** (`drift_overview.png`, `yambda_model_weekly_auc.csv`). The frozen harm model's flag AUC
falls from **0.898** (weeks 13-17) to **0.816** (weeks 38-42) on recommendation-driven listens, and from
0.834 to 0.745 on organic ones. By week 42, about 30% of candidate items and 31% of eligible users were never
seen in training.

**A threshold's validity erodes with its age** (`temporal_summary.csv`, `fig_temporal.png`). The drift
penalty is realized risk above a same-time, equal-size reference, in % of α (95% bootstrap CI):

| Yambda, recommendation-driven | 1 week old | 12 weeks old | 12-week-old calibrations worse than the reference |
|---|---|---|---|
| 25% reduction | +0.9% [-1.2, 3.0] | **+7.9%** [5.0, 10.5] | 83% |
| 50% reduction | +0.6% [-1.5, 2.7] | **+10.5%** [6.3, 14.5] | 89% |
| 75% reduction | +0.4% [-3.3, 4.2] | **+15.7%** [8.5, 22.7] | 83% |

- **Yambda organic** behaves the same way (+16.1% [9.0, 23.6] at 12 weeks, 50% reduction).
- **KuaiRand** goes the other way: old thresholds become stricter (-17.2% [-22.4, -12.1] after four windows, 50% reduction). Its model never ages, but that alone does not explain the sign (`04_research/r9_model_ageing/`).
- **The average promise still holds:** realized risk stays 26-40% below α, because CRC is conservative. The penalty eats into that safety margin rather than breaking the promise on average.

**Recalibrating every week** (`corrections_summary.csv`, `fig_corrections.png`), 50% reduction. Each cell
is mean realized risk / α · share of windows above α · nDCG@20:

| Method | Yambda rec | KuaiRand |
|---|---|---|
| standard CRC on last week | 0.64 · 0% · 0.676 | 0.57 · 2% · 0.312 |
| papers' inflation w = 1.2 / 2 / 3 | 0.53 / 0.33 / 0.23 · 0% · 0.646 / 0.550 / 0.467 | 0.48 / 0.29 / 0.19 · 0% · 0.279 / 0.201 / 0.153 |
| learned inflation ("lagged", w ≈ 1.03-1.10) | 0.63 · 0% · 0.671 | 0.53 · 3% · 0.299 |
| **recency-weighted CRC (last 4 weeks)** | 0.68 · 0% · **0.685** | 0.70 · 2% · **0.361** |
| Rolling Risk Control (online) | 0.91 · 20% · 0.602 | 1.13 · **85%** · 0.474 |
| oracle (uses the served week's labels) | 0.98 · 0% · 0.726 | 0.98 · 0% · 0.457 |

- **Weekly recalibration needs no inflation.** The learned w is close to 1, and the papers' w = 2 costs 0.11-0.13 nDCG@20.
- **Recency-weighted CRC** keeps the promise with the best utility of the valid methods.
- **Rolling Risk Control** controls only the long-run average: across datasets and targets it is above α in 16-100% of windows.

**Replace on Yambda is capped** (`04_research/replace_floor/`, F27). Re-shown "safe" tracks are disliked
too, so Replace cannot go below about half the unfiltered risk on Yambda rec (a 27% reduction on organic),
whatever the threshold. Its Yambda results at 50% and 75% are infeasible by construction; the tables above
use Remove.

**Reproducibility note.** These numbers come from the deterministic pipeline in this repository. An earlier
version did not fix the order of exposures sharing a 5-second timestamp (0.14% of training rows). Its numbers
differ only at the decimal level (e.g. +16.2% instead of +15.7% at 12 weeks, 75% reduction), with one
exception: Rolling Risk Control's share of windows above α, which is sensitive to small data changes,
moved from 28 / 28 / 48% to 16 / 20 / 44% on Yambda rec.

**Across machines.** The data steps (01-06) give byte-identical outputs, but training the model (07) is
not bit-identical across machines (CPU threads, library versions). A rebuild on another machine gives
slightly different numbers, e.g. recency CRC on Yambda rec at 50%: nDCG 0.687 instead of 0.685
(`04_research/r8_alarm/`). Compare results from the same build.
