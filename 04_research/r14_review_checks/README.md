# R14: checks requested by the project review

**Why.** A professor-style review of the whole project (2026-11-18) raised four concerns that cheap
analyses can settle before the final report: the stratified user sample, the explanation of the opposite
mismatch directions (F34-F35), correlated weeks in the drift-penalty intervals, and the lack of one
mechanism linking drift, margin and breaks. No new training.

**Status.** Done 2026-11-18: F37-F40 in `FINDINGS.md`.

## Run

```bash
python 04_research/r14_review_checks/00_group_population.py     # ~5 min: eligible users per group
python 04_research/r14_review_checks/01_population.py           # ~5 min
python 04_research/r14_review_checks/02_kuairand_within_user.py # ~3 min
python 04_research/r14_review_checks/03_block_bootstrap.py      # seconds (needs 01 and R9)
python 04_research/r14_review_checks/04_margin_budget.py        # seconds (needs R11's seed rows)
```

## 1. The user population instead of the stratified sample (F37)

`03_temporal_drift/06` samples 2,500 users per reporting group. The eligible population (same rules:
≥ 50 prefix first exposures, not every one flagged) is very different:

| Group (prefix flag rate) | Eligible users | Population share | Sample share | List weight |
|---|---|---|---|---|
| 0% | 38,564 | 69.3% | 25% | 2.77 |
| (0, 0.3]% | 8,811 | 15.8% | 25% | 0.63 |
| (0.3, 1]% | 5,037 | 9.1% | 25% | 0.36 |
| > 1% | 3,272 | 5.9% | 25% | 0.24 |

`01_population.py` reweights every list by its group (weights fixed in advance, normalized to mean 1 per
calibration set): α from the weighted unfiltered risk, weighted CRC and recency CRC, weighted oracle,
weighted risk and nDCG, weighted drift penalty and margin decomposition. Unweighted, it reproduces F5, F7
and F12 exactly.

| Yambda rec, 50% reduction | Stratified sample (F5, F7, F12) | Population weights |
|---|---|---|
| α | 0.0045 | **0.0015** |
| Effective calibration size (Kish) | 2,396 | 1,122 |
| Plain CRC: risk / α · weeks above α · nDCG | 0.64 · 0% · 0.676 | 0.55 · **8%** · 0.586 |
| Recency CRC | 0.68 · 0% · 0.685 | 0.67 · **16%** · 0.631 |
| No refill + plain CRC | 0.90 · 24% · 0.721 | 0.78 · 24% · 0.656 |
| Oracle nDCG | 0.726 | 0.684 |
| Margin: finite sample / monotonization (units of α) | 0.10 / 0.27 | **0.29** / 0.19 |
| Drift penalty at 12 weeks, 25 / 50 / 75% | +7.9 / +10.5 / +15.7% | **+17.1 / +15.1 / +10.9%** |

On organic, the population α at 50% is 0.0008, below CRC's finite-sample term, so plain CRC removes
almost everything (nDCG 0.05 against 0.55 for the oracle).

- The **direction** of every conclusion holds: the mean promise holds, recency beats plain CRC in nDCG, no
  refill gives the best utility with more weekly misses, the drift penalty grows with age.
- The **magnitudes** change, and all in the harder direction: harm is 3× rarer, the finite-sample term
  triples relative to α, the gap to the oracle doubles (0.10 nDCG), the drift penalty is larger at 25-50%,
  and weekly misses appear even for recency CRC (16% of weeks).
- The stratified sample made the problem look easier. Every number in F1-F36 describes the stratified
  sample; the final report must say so and give this table.

## 2. KuaiRand's harm score ranks items within a user (F38)

`02_kuairand_within_user.py` repeats R12's diagnostic on the authors' scores (runs 0-9, mean ± sd):

| | KuaiRand, authors' LightGCL | Yambda rec, our NCF (F35) |
|---|---|---|
| Global AUC, harm score | 0.586 ± 0.006 | 0.866 |
| Within-user AUC, harm score | **0.572** ± 0.005 | **0.518** |
| Within-user AUC, ranker | 0.521 ± 0.006 | 0.544 |
| Flagged in each user's top 20 by harm score / by ranker | 0.18% / 0.23% | 0.81% / 0.68% |

The authors' score is weak overall but nearly all of its skill is within users, where it beats the ranker;
ours is the opposite. Ordering calibration lists by the harm score therefore makes them safer on KuaiRand
(0.89×, F4) and riskier on Yambda (1.32×, F34). The direction of that bug is predictable from the
within-user AUCs.

## 3. Correlated weeks in the drift-penalty intervals (F39)

`03_block_bootstrap.py` compares the original interval (i.i.d. bootstrap over calibration weeks) with a
moving-block bootstrap (blocks of 4 and 8 weeks). The intervals barely change, because the drift penalty
of neighbouring calibration weeks is hardly correlated: lag-1 autocorrelation −0.3 to +0.2 on Yambda rec.
At 12 weeks on Yambda rec (50%): [+6.1, +14.8] i.i.d., [+7.1, +14.3] with 4-week blocks. Every interval
that excluded 0 still does, including R9's never-ageing model (75%: [+0.7, +15.7] with 8-week blocks).
The original intervals stand.

## 4. A margin budget predicts when a frozen threshold breaks (F40)

`04_margin_budget.py` tests one mechanism behind F5, F12 and F19: a threshold starts with margin m0 and
drift adds d per week, so its mean risk reaches α after about m0 / d weeks. m0 and d are measured
separately from the outcome (m0 from the first 4 served weeks, d from the paired drift-penalty design),
then compared with R8's never-recalibrated threshold, 5 seeds × 2 traffic types × 3 targets.

| Yambda rec, 75% | Margin m0 | Drift d (α / week) | Predicted crossing (weeks) | Observed crossing (fitted) | First week above α |
|---|---|---|---|---|---|
| seed 2026 | 0.33 | 0.013 | 25 | 22 | 16 |
| seed 1 | 0.25 | 0.014 | 19 | 18 | 6 |
| seed 2 | 0.34 | 0.013 | 26 | 22 | 6 |
| seed 3 | 0.32 | 0.013 | 24 | 21 | 12 |
| seed 4 | 0.23 | 0.016 | 15 | 17 | 12 |

- **On Yambda rec it works.** At 25% and 50% the model predicts no crossing within the 25 served weeks, and
  none is observed in the fitted trend. At 75% it predicts 15-26 weeks against 17-22 observed. Where both
  cross within 60 weeks, predicted and observed crossings agree in rank (Spearman 0.94, 11 cases).
- **It is slightly late**, because the frozen threshold's risk rises about 1.5× faster than the drift
  penalty measured with half-week calibration sets, consistent with F36 (the penalty grows with
  calibration size).
- **Single weeks break earlier than the mean** (first week above α after 6-16 weeks at 75%), because
  weekly risk fluctuates by about 0.1α. The budget predicts the mean break; noise brings single breaks
  forward.
- **On organic it says little:** the drift slope there is small and noisy, and the occasional weeks above α
  come from noise, not from a trend.

**What it explains.** The margin is the budget that drift spends. With the stratified sample at 75%,
m0 ≈ 0.3α and d ≈ 0.013α / week gives about 20 weeks. At platform scale the finite-sample part of the
margin vanishes (F36: 0.19α of the 0.33α at 75%), which leaves about 0.14α and would bring the mean break
forward to about 7-11 weeks (extrapolated). With no refill (margin ≈ 0.1α) a frozen threshold has almost
no budget, which is why it misses single weeks so often (F32).
