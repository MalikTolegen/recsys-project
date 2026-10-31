# R6: a per-week promise instead of an average one

**Question.** CRC promises risk ≤ α on average over calibration draws. Once its wasted margin is spent,
that shows: up to a third of weeks go above α (R2, F13). High-probability methods promise
P(risk of this week's threshold > α) ≤ δ for every deployment. Do they work for rare harm, and what do they
cost?

## Run

```bash
python 04_research/r6_high_probability/01_high_probability.py   # ~20 min
python 04_research/r6_high_probability/02_figure.py
```

Outputs in `outputs/`: `hp_rows.csv`, `hp_summary.csv`, `fig_high_probability.png`. Code in
`src/tcrc/highprob.py`, tested in `tests/test_crc.py::test_ltt_controls_risk_with_high_probability`.

## Methods

**Learn-then-Test (LTT), fixed-sequence** (Angelopoulos et al., 2021). For every threshold, test
"risk ≥ α" with a betting test (Waudby-Smith & Ramdas; the WSR bound of RCPS, Bates et al. 2021).
- Test from the strictest threshold downward, and stop at the first test that is not rejected.
- With probability ≥ 1 − δ, every accepted threshold has risk < α, *whether or not the loss is monotone*. So LTT can use the raw loss and skip the per-list monotonization that R2 found so costly.
- The betting test adapts to variance, which matters because 95% of lists have loss 0.

| Method | Promise | Loss |
|---|---|---|
| CRC, per-list (F7) / + recency (R1) | mean ≤ α (finite sample) | monotonized |
| CRC, aggregate (R2) | mean ≤ α (asymptotic only) | raw |
| RCPS, δ = 0.1 | each week, P(risk > α) ≤ δ | monotonized |
| LTT, δ = 0.1 / 0.2 | each week, P(risk > α) ≤ δ | raw |
| LTT, 4 weeks pooled | the same, but only if the 4 weeks were exchangeable | raw |

Settings: weekly redeployment (served Yambda 18-42, KuaiRand 2-7), and an exchangeable check on random
halves of one window (50 repetitions).

## Results

**Weekly redeployment** (`hp_summary.csv`; mean risk / α · weeks above α · nDCG@20):

| Dataset, reduction | CRC per-list | CRC + recency | CRC aggregate | RCPS δ=0.1 | **LTT δ=0.1** | LTT δ=0.2 | LTT pooled δ=0.1 |
|---|---|---|---|---|---|---|---|
| Yambda-rec, 25% | 0.67 · 0% · 0.727 | 0.69 · 0% · 0.729 | 0.93 · 24% · 0.749 | 0.57 · 0% · 0.712 | **0.81 · 8% · 0.741** | 0.83 · 16% · 0.743 | 0.89 · 16% · 0.748 |
| Yambda-rec, 50% | 0.64 · 0% · 0.676 | 0.68 · 0% · 0.685 | 0.91 · 16% · 0.718 | 0.52 · 0% · 0.639 | **0.74 · 0% · 0.695** | 0.82 · 16% · 0.707 | 0.92 · 20% · 0.719 |
| Yambda-rec, 75% | 0.60 · 0% · 0.527 | 0.67 · 0% · 0.553 | 0.81 · 8% · 0.590 | 0.40 · 0% · 0.438 | 0.53 · 0% · 0.498 | 0.67 · 0% · 0.550 | 0.87 · 16% · 0.603 |
| Yambda-organic, 50% | 0.52 · 8% · 0.492 | 0.64 · 8% · 0.550 | 0.67 · 12% · 0.547 | 0.10 · 0% · 0.175 | 0.13 · 0% · 0.206 | 0.42 · 4% · 0.427 | 0.74 · 16% · 0.578 |
| KuaiRand, 50% | 0.57 · 2% · 0.312 | 0.70 · 2% · 0.361 | 0.62 · 5% · 0.327 | 0.14 · 0% · 0.109 | 0.14 · 0% · 0.110 | 0.36 · 0% · 0.228 | 0.67 · 2% · 0.346 |

**Exchangeable check.** For RCPS and LTT, the share of repetitions above α stays within δ for every
dataset and target: at most 5% for δ = 0.1 and at most 13% for δ = 0.2. For comparison, CRC aggregate
reaches 26%.

1. **On Yambda-rec, LTT on the raw loss beats plain CRC while promising more.** At 25-50% reduction it
   gives a per-week guarantee *and* higher nDCG (0.695 against 0.676, and against 0.685 for our recency
   CRC, at 50%). The high-probability margin costs less than per-list monotonization, which LTT avoids.
   RCPS, which keeps monotonization, is worse than CRC (0.639). At 75% LTT falls behind (0.498 against
   0.527), because α is smaller there and the test needs more lists.
2. **There is a sample-size floor.** Certifying risk < α takes at least about log(1/δ)/α lists, even for a
   filter that removes everything. With δ = 0.1 that is about 520 lists on Yambda-rec and 1,800 on KuaiRand
   at 50%. Yambda-organic (~1,200 lists per week) and KuaiRand (rarest harm) are close to that floor, and
   LTT and RCPS collapse towards removing almost everything (nDCG 0.11-0.21 against 0.31-0.49 for CRC).
3. **Pooling past weeks restores the utility but breaks the per-week promise under drift.** LTT on 4
   equally weighted weeks is above α in 16-20% of Yambda weeks at δ = 0.1. A high-probability method that
   corrects for drift (weighted or online) is the missing piece.

## Open

- A recency-weighted LTT: is there a betting test for weighted, non-exchangeable data with a per-week
  guarantee? This would combine R1's pooling with this promise.
- Anytime-valid, online versions (Xu et al., NeurIPS 2024, in `docs/references.md`) fit weekly
  redeployment, and R8.
