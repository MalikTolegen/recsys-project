# R10: a filter that needs no monotonization, and one recommended recipe

**Question.** Three quarters of CRC's safety margin on Yambda rec comes from per-list monotonization
(F12). It is needed because removing an item lets a lower-ranked one into the top 20. If the filter
removes items *inside* the fixed top 20 and does not refill, a stricter threshold can only remove items,
the loss is monotone, and CRC needs no monotonization. Does that recover the utility, and which recipe
should a platform use?

**Status.** Done 2026-11-17: F31-F32 in `FINDINGS.md`. The plan's hypothesis (no refill keeps every week
below α better than aggregate monotonization) is **rejected**.

## Run

```bash
python 04_research/r10_no_refill/01_build_curves.py yambda rec        # ~1 min
python 04_research/r10_no_refill/01_build_curves.py yambda organic    # ~1 min
python 04_research/r10_no_refill/01_build_curves.py kuairand          # ~7 min, runs 0-9
python 04_research/r10_no_refill/02_compare.py                        # ~5 min
python 04_research/r10_no_refill/03_figure.py                         # outputs/fig_no_refill.png
```

The rule is `refill=False` in `tcrc.crc.list_curves` / `build_curves`, tested in
`tests/test_crc.py::test_no_refill_matches_brute_force_and_is_monotone` (against brute force, and the
loss never rises). The script asserts that every no-refill curve is monotone and that both rules cover the
same lists.

## Design

Same lists, scores, ranker and threshold grid as `03_temporal_drift/08`; only the serving rule changes.

| Rule | Served list at threshold λ |
|---|---|
| refill (Remove so far) | filter, then the ranker's top 20 of what is left |
| no refill | the ranker's top 20 first, then drop the items below λ; nothing moves up |

Calibration methods under weekly redeployment, as `03_temporal_drift/10` (served: Yambda weeks 18-42,
KuaiRand windows 2-7): plain CRC on the last window, recency CRC (4 windows, weights 0.5^age), aggregate
monotonization (R2, asymptotic only), Learn-then-Test on the raw loss (δ = 0.1, R6), oracle.

**Recipe rule, fixed in the script before looking at evaluated weeks:** among the methods with a
finite-sample guarantee (CRC, recency CRC, LTT under either rule), keep those with no tuning window above
α in any dataset and target (Yambda weeks 14-17, KuaiRand window 1), then take the highest mean tuning
nDCG.

## Results (served windows, 50% reduction)

Mean realized risk / α · share of windows above α · nDCG@20:

| Method | Yambda rec | Yambda organic | KuaiRand |
|---|---|---|---|
| refill, plain CRC (F7) | 0.64 · 0% · 0.676 | 0.52 · 8% · 0.492 | 0.57 · 2% · 0.312 |
| refill, recency CRC (F7) | 0.68 · 0% · 0.685 | 0.64 · 8% · 0.550 | 0.70 · 2% · 0.361 |
| refill, aggregate monotonization (F13) | 0.91 · 16% · 0.718 | 0.67 · 12% · 0.547 | 0.62 · 5% · 0.327 |
| refill, LTT δ = 0.1 (F16) | 0.74 · 0% · 0.695 | 0.13 · 0% · 0.206 | 0.14 · 0% · 0.110 |
| **no refill, plain CRC** | 0.90 · 24% · **0.721** | 0.65 · 12% · **0.553** | 0.65 · 3% · **0.416** |
| no refill, recency CRC | 0.95 · 28% · 0.726 | 0.84 · 24% · 0.605 | 0.80 · 17% · 0.470 |
| no refill, LTT δ = 0.1 | 0.74 · 4% · 0.699 | 0.12 · 0% · 0.206 | 0.16 · 0% · 0.151 |
| oracle, refill / no refill | 0.98 / 0.98 · 0% · 0.726 / 0.729 | 0.97 / 0.97 · 0% · 0.633 / 0.635 | 0.98 / 0.98 · 0% · 0.457 / 0.532 |

The same pattern holds at 25% and 75% (`outputs/compare_summary.csv`).

- **No refill recovers the margin, with an exact guarantee.** Plain CRC moves from 0.64α to 0.90α on
  Yambda rec and gains +0.045 nDCG (+0.061 organic, +0.104 KuaiRand). This reproduces the earlier
  private-workspace number (0.90α, 0.719). It matches aggregate monotonization (0.718), but aggregate
  monotonization has only an asymptotic guarantee, while no refill makes plain CRC's finite-sample
  guarantee apply as is (its loss is monotone, so per-list monotonization changes nothing).
- **No refill costs nothing at the best threshold.** The oracle is as good or better under no refill
  (0.729 against 0.726 on Yambda rec, 0.532 against 0.457 on KuaiRand): refilling pulls in lower-ranked
  items that carry harm, so it needs a stricter threshold.
- **But removing the waste exposes CRC's mean-only promise.** No-refill CRC is above α in 24% of Yambda
  rec weeks (12% organic, 3% KuaiRand); with recency weights 28 / 24 / 17%. This is F13's lesson again:
  the 0% of weeks above α under refill came from the wasted margin, not from a per-week guarantee.
  The plan's hypothesis is rejected: no refill behaves like aggregate monotonization here, not better.
- **Learn-then-Test gains almost nothing from no refill** (0.699 against 0.695 on Yambda rec), because
  it already works on the raw, non-monotone loss.
- **The recipe rule picks refill + recency CRC**, our existing method (F7): it is the only finite-sample
  method family with no tuning window above α. No-refill methods already exceed α in 25-50% of the four
  Yambda rec tuning weeks.

## What to recommend

The choice depends on which promise the platform makes:

| Promise | Recipe | Yambda rec, 50% |
|---|---|---|
| Mean over weeks only (what CRC guarantees) | no refill + plain CRC | 0.90α · 24% of weeks above · nDCG 0.721 |
| Mean, and no visible weekly misses | refill + recency CRC (+ retraining every 4 weeks, F30) | 0.68α · 0% · 0.685 (0.703 with C's model and plain CRC, F30) |
| Per week with probability 1 - δ | LTT (either rule) | 0.74α · 0-4% · 0.695-0.699 |

## Limits

- One model seed (R11).
- The recipe rule sees only 4 Yambda tuning weeks and 1 KuaiRand window, so it is a coarse screen.
- No refill shows shorter lists at the same threshold. Here the chosen thresholds are looser, so mean list
  size is similar or larger (Yambda rec 18.8 against 17.5 items at 50%).
