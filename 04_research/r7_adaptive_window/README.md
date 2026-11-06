# R7: choose the calibration window from the data

**Question.** R1 fixed the calibration pool in advance (last 4 weeks, weights 0.5^age). Can the data
choose how many past weeks to pool, using few weeks after a change and many while nothing changes?

## Run

```bash
python 04_research/r7_adaptive_window/01_adaptive_window.py   # ~1 min; outputs/window_{rows,summary}.csv
```

## Method

Adapted from the adaptive rolling window of Han, Huang & Wang ([arXiv 2406.06516](https://arxiv.org/abs/2406.06516)),
which chooses how many past periods to pool for a conformal quantile under unknown drift. At the end of
each week, for every candidate window of the last k weeks (k = 1, 2, 4, 8, 16, all; equal weights):

1. compute the CRC threshold g_k on that window;
2. compare its risk on every shorter window with its risk on the whole window;
3. count the part of the difference that noise cannot explain (Bernstein noise level, δ = 0.1) as drift
   bias;
4. serve the window that minimizes estimated bias + noise.

The paper's rule targets a quantile; we apply it to CRC's risk, with its simplified practical constants.
The window is chosen from the data, so non-exchangeable CRC's finite-sample bound (fixed weights) no
longer applies exactly.

## Results (`window_summary.csv`)

Each cell: mean realized risk / α · weeks above α · nDCG@20.

| Dataset, reduction | 1 week | recency, 4 weeks (R1) | 4 weeks | 16 weeks | all weeks | **adaptive** |
|---|---|---|---|---|---|---|
| Yambda rec, 50% | 0.64 · 0% · 0.676 | 0.68 · 0% · 0.685 | 0.70 · 0% · 0.690 | 0.74 · 0% · 0.698 | 0.75 · 4% · 0.700 | 0.74 · 0% · 0.698 |
| Yambda rec, 75% | 0.60 · 0% · 0.527 | 0.67 · 0% · 0.553 | 0.72 · 0% · 0.569 | 0.78 · 12% · 0.586 | 0.79 · 16% · 0.589 | 0.79 · 12% · 0.588 |
| Yambda organic, 50% | 0.52 · 8% · 0.492 | 0.64 · 8% · 0.550 | 0.72 · 12% · 0.579 | 0.76 · 16% · 0.591 | 0.75 · 16% · 0.591 | 0.75 · 16% · 0.591 |
| Yambda organic, 75% | 0.26 · 0% · 0.220 | 0.51 · 4% · 0.353 | 0.69 · 8% · 0.414 | 0.81 · 24% · 0.453 | 0.82 · 28% · 0.458 | 0.82 · 28% · 0.458 |
| KuaiRand, 50% | 0.57 · 2% · 0.312 | 0.70 · 2% · 0.361 | 0.79 · 3% · 0.388 | 0.80 · 5% · 0.391 | 0.80 · 5% · 0.391 | 0.80 · 5% · 0.391 |

1. **The adaptive rule almost never sees drift.** The estimated bias is positive in at most 8% of weeks
   (Yambda rec), and never on Yambda organic or KuaiRand, so the rule picks the longest window in 88-100%
   of weeks. It behaves like pooling all past weeks.
2. **So it inherits pooling's trade-off (F10, F11).** It gives the highest nDCG (Yambda rec 50%: 0.698
   against 0.685 for R1's recency CRC) but puts more weeks above α where drift matters: 12% on Yambda rec
   and 28% on Yambda organic at 75%, against 0% and 4% for recency CRC.
3. **Why: the drift that matters is below the noise.** A shift of a few percent of α in the risk is far
   smaller than the noise of a week's risk estimate, so a data-driven test cannot detect it in time.
   This is the same reason the TV classifier (F14) and the risk alarms (F18, F20) miss it.
4. **For the report:** a data-driven window does not beat a window fixed in advance. Keep R1's recency
   weights (4 weeks, 0.5^age), which use the time order itself as the drift signal.
