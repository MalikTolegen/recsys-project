# R9: is the ageing harm model the cause of the drift penalty?

**Question.** On Yambda a threshold's drift penalty grows with its age (F5) while the frozen harm model
loses accuracy (AUC 0.898 to 0.816). The progress report and slides called the ageing model "the likely
cause", based only on KuaiRand, whose model was trained on a random split and shows no penalty. KuaiRand
differs from Yambda in many other ways, so this run changes one thing on the same data: the harm model.

**Status.** Done 2026-11-17: F29-F30 in `FINDINGS.md`. **It revises the explanation in F5**: the ageing
model is a partial cause, not the cause.

## Run

```bash
python 04_research/r9_model_ageing/01_train_arms.py B        # ~2 min: two cross-fitted models
python 04_research/r9_model_ageing/01_train_arms.py C        # ~18 min: seven refreshed models
python 04_research/r9_model_ageing/02_build_curves.py A      # check: reproduces 08's curves exactly
python 04_research/r9_model_ageing/02_build_curves.py B      # ~4 min
python 04_research/r9_model_ageing/02_build_curves.py C      # ~6 min
python 04_research/r9_model_ageing/03_evaluate.py            # ~10 min: penalty, AUC, weekly redeployment
python 04_research/r9_model_ageing/04_figure.py              # outputs/fig_model_ageing.png
```

Scores and curves go to `data/processed/yambda/r9/` (git-ignored). Logs and results are in `outputs/`.

## Design

Three harm models on the same Yambda lists. The ranker, the candidate lists, the threshold grid procedure,
the architecture, loss, optimizer, seed and epochs (2) are those of `03_temporal_drift/07-08`; only the
weeks the harm model has seen change.

| Arm | Harm model | Weekly flag AUC (rec), weeks 13-17 → 38-42 |
|---|---|---|
| A, frozen | Trained on weeks 0-12 (the existing model) | 0.898 → 0.816 |
| B, never ages | Cross-fitted on a random pair-level split of all 43 weeks: post-prefix pairs in two folds, each scored by the model trained on the prefix plus the other fold | 0.924 → 0.901 |
| C, refreshed | Retrained every 4 weeks (r = 17, 21, ..., 41) on weeks 0..r-2; serves weeks r..r+3, calibrated on weeks r-1..r+2, never in its training data | 0.900 → 0.867 |

- `02_build_curves.py A` rebuilds A's curves through the new code and compares them with
  `03_temporal_drift/08`'s: identical (rec and organic). So B and C differ from A only in the score.
- B's two folds give almost the same score scale (largest gap between prefix-score quantiles: 0.006).
- Items are A's warm items in every arm, so items new after week 12 stay excluded, as before.

Measured:
1. **Drift penalty** against threshold age, with `09_temporal_validity.py`'s paired, size-matched
   reference (A and B; C's model changes every 4 weeks, so no threshold older than its model is served).
2. **Weekly redeployment** as in `10_corrections.py` (served weeks 18-42): plain CRC on the previous week
   with the model in production. Plain CRC, not recency CRC, because C's older weeks are in its training
   data.

## Results

**Drift penalty after 12 weeks** (% of α, 95% bootstrap CI over calibration weeks; Remove):

| | 25% reduction | 50% | 75% |
|---|---|---|---|
| Yambda rec, A frozen | +7.9 [5.0, 10.5] | +10.5 [6.3, 14.5] | +15.7 [8.5, 22.7] |
| Yambda rec, B never ages | +5.7 [3.3, 7.9] | +6.9 [4.3, 9.6] | +7.1 [1.9, 12.4] |
| Yambda organic, A frozen | +10.1 [4.2, 16.5] | +16.1 [9.0, 23.6] | +2.5 [0.0, 5.4] |
| Yambda organic, B never ages | +4.0 [-2.4, 10.7] | +11.1 [5.2, 17.5] | +1.9 [0.0, 5.0] |

At one week both arms are near 0 (rec: +0.1 to +0.9%).

- **The ageing model explains part of the penalty, not all of it.** Removing the ageing cuts the
  12-week penalty by a quarter to a half on Yambda rec (by more at stricter targets), but B's penalty is
  still clearly above 0 at 25% and 50%. Organic at 75% is flat in both arms: CRC serves near-empty lists.
- **The rest is drift in what the filter lets through.** It is not a rise in overall harm: the
  unfiltered harm rate on rec is flat or falling (0.92% in weeks 14-18, 0.88% in weeks 39-42), and the
  share of heavy dislikers among lists is constant (24-25%). Yet one threshold calibrated on weeks 13-17
  and kept fixed goes from 0.67α to 0.80α in weeks 38-42 even with B's model (A: 0.65α to 0.95α). Within
  the same age, the shift in unfiltered harm rate between calibration and served week still predicts B's
  penalty (mean Spearman 0.44; A: 0.34), as in F15.
- **The KuaiRand contrast did not isolate the model.** KuaiRand's absence of penalty is not explained by
  its fresh model alone; its data simply drift differently over one month.

**Weekly redeployment, plain CRC** (mean realized risk / α · share of weeks above α · nDCG@20):

| Yambda rec | 25% | 50% | 75% |
|---|---|---|---|
| A frozen | 0.67 · 0% · 0.727 | 0.64 · 0% · 0.676 | 0.60 · 0% · 0.527 |
| C retrained every 4 weeks | 0.67 · 0% · 0.740 | 0.65 · 0% · 0.703 | 0.63 · 0% · 0.593 |
| B never ages (reference, not deployable) | 0.64 · 0% · 0.741 | 0.62 · 0% · 0.708 | 0.60 · 0% · 0.616 |

On organic all arms are above α in 0-8% of weeks (one week is 4 points), and C again gains nDCG
(0.492 → 0.548 at 50%).

- **Retraining is for utility, recalibration is for validity.** Under weekly recalibration every arm keeps
  the mean promise with the same share of weeks above α; retraining the harm model every 4 weeks adds
  +0.013 / +0.027 / +0.066 nDCG on rec, far more than recency weighting (+0.009 at 50%, F7), and gets close
  to the never-ageing reference.
- C's worst week is higher at 50% (0.95α against 0.77α for A): a fresh model's threshold is calibrated
  on one week, so CRC's margin varies more from block to block. No week exceeds α.

## Limits

- One seed per arm (R11 adds seeds).
- B is not a deployable model: it has seen half of every week, including later weeks. It is the
  "what if the model never aged" reference, as the KuaiRand model is.
- Items new after week 12 are excluded in every arm. A refreshed model could also score them, which would
  change the lists; that is outside this comparison.
- What exactly shifts in the filtered lists (B's remaining penalty) is open. Candidates: the score
  distribution of later candidates, or harm moving to items the model rates safe.
