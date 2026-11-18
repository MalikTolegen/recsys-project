# R13: how do the results change with sample size?

**Question.** Our weeks have about 2,400 lists; a platform has millions. Which findings depend on the
sample size, and which would remain at platform scale? A run on all users (D2) needs more memory than the
laptop has, so we measure the trend from below and extrapolate with the formulas where they are exact.

**Status.** Done 2026-11-18: F36 in `FINDINGS.md`.

## Run

```bash
python 04_research/r13_sample_size/01_sample_size.py   # ~15 min
python 04_research/r13_sample_size/02_figure.py        # outputs/fig_sample_size.png
```

## Design

Yambda rec, canonical model, weekly redeployment (served weeks 18-42), as in F7. **Only the calibration
side changes:** each calibration week keeps n random lists (5 draws per n), the served week is evaluated on
all its lists, and α stays fixed from the full first week. n = 250, 500, 1,000, 1,900 (the smallest week has
1,959 lists) and the full weeks (2,396 on average).

At each n: the exact margin decomposition of plain CRC (R2), plain CRC, recency CRC, aggregate
monotonization, Learn-then-Test (δ = 0.1), no refill + plain CRC (R10), the oracle, and the drift penalty
with calibration size n on both sides (n ≤ 1,000 so that test lists remain).

## Results (50% reduction unless stated)

**Margin of plain CRC, units of α**

| Lists per week | Finite sample (measured / B/(n+1)) | Monotonization | Grid | Shift |
|---|---|---|---|---|
| 250 | 0.89 / 0.89 | 0.02 | 0.02 | −0.06 |
| 500 | 0.44 / 0.45 | 0.15 | 0.03 | −0.04 |
| 1,000 | 0.22 / 0.22 | 0.23 | 0.02 | −0.03 |
| 1,900 | 0.12 / 0.12 | 0.26 | 0.01 | −0.02 |
| full (~2,400) | 0.10 / 0.09 | 0.27 | 0.01 | −0.02 |

**nDCG@20 (weeks above α)**

| Lists per week | Plain CRC | Recency CRC | No refill + CRC | LTT δ = 0.1 | Oracle |
|---|---|---|---|---|---|
| 250 | 0.325 (0%) | 0.587 (0%) | 0.385 (0%) | 0 (0%) | 0.726 |
| 500 | 0.584 (0%) | 0.649 (0%) | 0.651 (2%) | 0 (0%) | 0.726 |
| 1,000 | 0.651 (0%) | 0.674 (0%) | 0.706 (10%) | 0.610 (0%) | 0.726 |
| 1,900 | 0.672 (0%) | 0.683 (0%) | 0.719 (22%) | 0.685 (1%) | 0.726 |
| full | 0.676 (0%) | 0.685 (0%) | 0.721 (24%) | 0.695 (0%) | 0.726 |

**Drift penalty at 12 weeks, % of α:** +0.4 (250 lists), +6.4 (500), +9.2 (1,000), +10.5 (full, F5).

The plan's hypotheses:

- **Finite-sample share falls as 1/n: confirmed**, it matches B/(n+1) to the second decimal.
- **Monotonization stays flat: rejected, it grows.** It is small when lists are tiny (the cushion already
  forces a strict threshold that empties most lists) and grows to about 0.27α as n rises. It does not shrink
  with more data, because it is a bias of the per-list envelope, not noise. From about 1,000 lists on it is
  the largest part of the margin.
- **Recency weighting's gain shrinks with n: confirmed.** +0.26 nDCG over plain CRC at 250 lists, +0.07 at
  500, +0.02 at 1,000, +0.01 at full size. Pooling past weeks buys sample size; with enough lists it buys
  little.
- **Learn-then-Test overtakes CRC past its floor: confirmed.** Below log(1/δ)/α ≈ 514 lists (50%) LTT
  certifies nothing and serves empty lists; from about 1,900 lists it beats plain CRC (0.685 against 0.672).
- **New: the drift penalty grows with n.** With few lists the cushion empties the lists and there is little
  left for drift to change; with more lists the threshold is looser and its age matters (+0.4% → +10.5%).

## Extrapolation to platform scale

The finite-sample term is exact, so it extrapolates safely:

| Lists per week | B/(n+1) at 25% / 50% / 75% reduction, units of α |
|---|---|
| ~2,400 (ours) | 0.06 / 0.09 / 0.19 |
| 10,000 | 0.015 / 0.022 / 0.045 |
| 100,000 | 0.0015 / 0.0022 / 0.0045 |
| 1,000,000 | 0.0001 / 0.0002 / 0.0004 |

The rest is extrapolated from the trend and should be read as such:

- At platform scale the cushion vanishes. **Per-list monotonization stays** (about a quarter of α on Yambda
  rec) and becomes nearly all of plain CRC's margin, so no refill (R10) matters more, not less.
- With less margin, drift is absorbed less: the 12-week penalty (+10% of α) would no longer be hidden, so
  recalibration frequency (R8) and per-week methods (R6) matter more at scale.
- Learn-then-Test's sample-size floor (about 340 / 510 / 1,030 lists at 25 / 50 / 75%) is irrelevant at
  platform scale; a per-week guarantee becomes cheap.
- Recency weighting adds little once a single week has many thousands of lists.

## Limits

- Subsampling one sample of 10,000 users; a real platform's users and items also differ (D2 in
  `FINAL_PLAN.md` is the direct test).
- Yambda rec only. One canonical seed.
- The drift penalty below 1,000 lists is noisy (sd 1-3 points over draws).
