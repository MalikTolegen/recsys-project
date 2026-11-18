# R11: model seeds, one canonical rebuild, and intervals

**Question.** Do the Yambda results hold across model seeds, and how wide are their intervals? Before
R11, every Yambda number came from one trained model, and R5 and R8 were run on rebuilds from other
machines that differ slightly.

**Status.** Done 2026-11-18: F33 in `FINDINGS.md`. Every conclusion holds in all five seeds. F19 revised
(see below). The final report's Yambda numbers come from `outputs/report_tables.md`.

## Run

```bash
bash 04_research/r11_seeds/run_all.sh          # ~1 h per new seed on a 4-core laptop; resumable
python 04_research/r11_seeds/05_report_tables.py
```

| Step | Script | What it does |
|---|---|---|
| 1 | `01_train_seed.py SEED` | `03_temporal_drift/07` with the seed changed (harm model and ranker, epochs chosen on week 12), then the Remove curves of 08 and the no-refill curves of R10 |
| 2 | `02_evaluate_seed.py SEED` | Calls the unchanged `evaluate()` / `summarize()` of 09, 10, R2, R4, R5, R6, R8 and R10 on that seed's curves |
| 3 | `03_r9_seed.py SEED C` | R9's arms B (never ages) and C (retrained every 4 weeks) with the seed and the seed's ranker |
| 4 | `04_aggregate.py` | Per analysis: mean, sd, min, max over seeds; 95% Wilson interval over weeks for the canonical seed |
| 5 | `05_report_tables.py` | `outputs/report_tables.md`: the headline tables of the final report as "canonical (mean ± sd)" |

Scores, curves and row files go to `data/processed/yambda/seeds/s<SEED>/` (git-ignored). Per-seed
summaries and logs are in `outputs/seed_<SEED>/`; the combined tables are `outputs/<analysis>_seeds.csv`.

Seeds: **2026** (the existing model, called canonical below) and **1, 2, 3, 4**. The seed sets the
model initialisation and the batch order (and arm B's fold split in step 3). Data, sample, lists and
everything else are fixed. KuaiRand uses the authors' fixed scores and has no seed.

## Canonical build (checked 2026-11-17)

All final numbers come from one machine: the 4-core laptop that built F1-F4, F5-F7, F9-F17, F21-F22 and
F27-F32. Retraining seed 2026 there reproduces the existing model **bit for bit** (largest score
difference 0), and its curves are identical to `03_temporal_drift/08`'s.

Rerunning every analysis on seed 2026 with this driver reproduces the committed summaries exactly
(largest difference 0) for 09, 10, R2, R4, R6, R9 and R10. Two analyses were originally run on other
machines and change slightly on the canonical build:

- **R5 tails** (F24-F26): nDCG changes by at most 0.026; at 50% on Yambda rec the mean promise leaves
  1.20β of lists with any flagged item (1.18β before) and the tail promise m = 0 gives nDCG 0.592 (0.600).
- **R8 schedules** (F18-F20): **never recalibrating at 75% on Yambda rec is above α in 20% of weeks, not
  32%**; the other schedules move by at most one week (4 points) and 0.005 nDCG.

The final report should use the canonical numbers (seed 2026 column of `outputs/*_seeds.csv`).

## Results

Full tables: [`outputs/report_tables.md`](outputs/report_tables.md). Each cell is "canonical (mean ± sd
over 5 seeds)". Selected rows, Yambda rec at 50% reduction unless stated:

| Result | Canonical (mean ± sd) |
|---|---|
| Recency CRC, nDCG@20 (F7) | 0.685 (0.687 ± 0.005) |
| Recency CRC, weeks above α (F7) | 0% (0 ± 0%), Wilson [0, 13]% |
| Rolling Risk Control, weeks above α (F7) | 20% (28 ± 7%) |
| Drift penalty at 12 weeks, % of α (F5) | +10.5 (+9.4 ± 0.9) |
| Margin: monotonization / finite sample, units of α (F12) | 0.27 / 0.09 (0.25 ± 0.02 / 0.09 ± 0.00) |
| LTT δ = 0.1, nDCG@20 (F16) | 0.695 (0.694 ± 0.003) |
| No refill + plain CRC, nDCG@20 / weeks above α (F31-F32) | 0.721 / 24% (0.722 ± 0.002 / 18 ± 5%) |
| Penalty at 12 weeks, frozen vs never-ageing model (F29) | +10.5 vs +6.9 (+9.4 ± 0.9 vs +5.8 ± 0.7) |
| Retrained every 4 weeks, nDCG@20 (F30) | 0.703 (0.704 ± 0.002), frozen 0.676 (0.679 ± 0.006) |
| Heavy dislikers under one threshold, weeks above α (F21) | 76% (82 ± 12%) |
| Never recalibrating at 75%, weeks above α (F19) | 20% (29 ± 6%) |

- **Stable on Yambda rec.** nDCG of CRC methods: sd ≤ 0.006. Drift penalty at 12 weeks: sd 0.9-1.6 points
  of α. Margin parts: sd ≤ 0.02α.
- **Less stable on organic** (half the lists): nDCG sd 0.013-0.02. The canonical model has the best
  week-12 validation AUC of the five seeds (0.817 against 0.807-0.815), so its organic utility is 0.01-0.02
  above the seed mean.
- **Shares of weeks above α are the noisiest numbers.** They move by up to 7-9 points across seeds, and with
  25 served weeks a canonical 0% has a 95% Wilson interval of [0, 13]%. The report should give intervals.
- **R9 holds in every seed.** On Yambda rec the never-ageing model's 12-week penalty is smaller than the
  frozen model's in all 15 seed-target pairs and above 0 in all of them. Ageing accounts for about a fifth of
  the penalty at 25% reduction and about half at 75%. Retraining every 4 weeks raises nDCG in every seed
  (+0.009 to +0.071).
- **Model training itself is stable:** the harm model picks 2-3 epochs, the ranker 5-8; the weekly AUC of
  every seed falls from about 0.89 (weeks 13-17) to about 0.81 (weeks 38-42).

## Limits

- Five seeds of one architecture (NCF); a second architecture is future work (D1 in `FINAL_PLAN.md`).
- The R8 addendum on LTT schedules (F23, `r8_alarm/05_ltt_schedules.py`) was not rerun per seed.
- Seeds change initialisation and batch order only; the 10,000-user sample is fixed (`06_yambda_sample.py`,
  seed 2026).
