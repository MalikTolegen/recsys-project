# R1: recency-weighted CRC as non-exchangeable CRC

**Question.** Our recency-weighted CRC (F7) is a special case of *Non-exchangeable conformal risk
control* (Farinhas et al., [arXiv 2310.01262](https://arxiv.org/abs/2310.01262)). What does that paper's
guarantee say about our method, and which weights work best?

## Run

```bash
python 04_research/r1_nonexchangeable_crc/01_weighting_schemes.py   # ~2 min, needs 03_temporal_drift/08
python 04_research/r1_nonexchangeable_crc/02_figure.py
```

Outputs in `outputs/`: `weighting_rows.csv` (one row per scheme, target and served window),
`weighting_summary.csv`, `fig_weighting.png`.

## 1. The method and its guarantee

At the end of window t we calibrate on lists from windows t, t-1, ..., each list weighted by
wᵢ = ρ^(age), and serve the threshold on window t+1:

  λ̂ = inf{λ : Σᵢ wᵢ Lᵢ(λ) / (N_w + 1) + B / (N_w + 1) ≤ α},  N_w = Σᵢ wᵢ.

This is exactly the rule of Farinhas et al., and our `crc_index(..., sample_weights=w)` computes it
(`tests/test_crc.py::test_weighted_crc_matches_nonexchangeable_crc`). Their theorem gives, for any data,
exchangeable or not:

  E[L(λ̂)] ≤ α + B · Σᵢ w̃ᵢ · d_TV(Z, Zⁱ),  w̃ᵢ = wᵢ / (N_w + 1),

with Zⁱ the data with list i swapped for the test list. If lists are independent, d_TV(Z, Zⁱ) ≤
2 d_TV(Zᵢ, Z_test), so the gap is at most 2B times a weighted average distance between calibration weeks
and the served week.

**Conditions, checked for our setup.**

| Condition | Ours |
|---|---|
| Weights fixed in advance (not chosen from the data), wᵢ ∈ [0, 1] | ρ^(age) depends only on time and is ≤ 1. The scheme used in F7 (4 windows, ρ = 0.5) was fixed before this sweep. |
| Loss non-increasing in λ, bounded by B | Monotonized loss (an upper bound on the raw loss, so the guarantee carries over); flagged items / 20 ≤ 1 = B. |
| Independent lists (only for the simplified 2·TV form) | Only approximately: the same users appear in several weeks. The general form needs no independence. |

**What the bound means for choosing weights.** There are two terms.
- **Drift:** old weeks are far from the served week, so weight on them raises the bound.
- **Finite sample:** the B/(N_w + 1) term in the rule. It makes CRC conservative and shrinks as more lists are pooled.

The paper picks weights by trading these off with an entropy penalty. When drift grows linearly with
age, that gives geometric weights ρ^(age), which is our scheme.

## 2. Results (Remove strategy)

**The finite-sample term is not small here.** Harm is rare, so α is tiny against B = 1. B/(n + 1) for one
window of lists is about **10% of α on Yambda-rec and 37% on Yambda-organic and KuaiRand** (50% reduction,
averaged over served windows; see R2). Pooling windows shrinks it, which is why it pays.

**Drift is visible on Yambda-rec.** At the served week's own CRC threshold, older weeks are less risky than
the served week: 0.99× at 1 week old, 0.96× at 3 weeks, 0.90× at 7 weeks. Old data therefore makes the
threshold too permissive. Yambda-organic and KuaiRand show no consistent direction.

**Weighting sweep** (`weighting_summary.csv`, `fig_weighting.png`), served Yambda weeks 18-42 and KuaiRand
windows 2-7. Cell: mean realized risk / α · windows above α · nDCG@20. Pool = how many past windows are
used, ρ = weight per window of age.

| Dataset, reduction | Last window (plain CRC) | 4 windows, ρ = 0.5 (F7) | 4, ρ = 0.75 | 8, ρ = 0.75 | All past, ρ = 1 |
|---|---|---|---|---|---|
| Yambda-rec, 50% | 0.64 · 0% · 0.676 | 0.68 · 0% · 0.685 | 0.69 · 0% · 0.688 | 0.70 · 0% · 0.690 | 0.75 · 4% · 0.700 |
| Yambda-rec, 75% | 0.60 · 0% · 0.527 | 0.67 · 0% · 0.553 | 0.70 · 0% · 0.562 | 0.72 · 0% · 0.570 | 0.79 · 16% · 0.589 |
| Yambda-organic, 50% | 0.52 · 8% · 0.492 | 0.64 · 8% · 0.550 | 0.69 · 12% · 0.569 | 0.71 · 12% · 0.577 | 0.75 · 16% · 0.591 |
| KuaiRand, 50% | 0.57 · 2% · 0.312 | 0.70 · 2% · 0.361 | 0.75 · 2% · 0.376 | 0.76 · 2% · 0.379 | 0.80 · 5% · 0.391 |
| KuaiRand, 75% | 0.25 · 0% · 0.110 | 0.50 · 2% · 0.185 | 0.59 · 3% · 0.207 | 0.61 · 3% · 0.210 | 0.69 · 8% · 0.229 |

1. **Every scheme lies on one risk-utility curve** (figure). Wider and flatter weights move risk towards α
   and raise nDCG. They do not give more utility at the same risk; they decide how much of CRC's safety
   margin is spent.
2. **The two terms of the bound show up as predicted.** Pooling helps most where the finite-sample term is
   large (KuaiRand: nDCG 0.312 → 0.379 at 50%). Pooling with flat weights over all past weeks starts to
   break the promise where drift is strong (Yambda-rec 75%: 16% of weeks above α).
3. **The mean promise always holds** (all means ≤ 0.82α). Week-level misses grow with pooling, most on
   Yambda-organic, where even plain CRC misses 8% of weeks at 50% (worst 1.29α).
4. **Our F7 scheme (4 windows, ρ = 0.5) is a sound middle choice.** 4-8 windows with ρ = 0.75 gain
   another +0.003 to +0.018 nDCG with the same week-level misses. Since those were picked after seeing the
   evaluation weeks, we keep ρ = 0.5 as the main method and report the sweep as a sensitivity analysis.

## 3. Text for the report (draft)

> We recalibrate weekly with non-exchangeable CRC (Farinhas et al., 2024), weighting each calibration list
> by ρ^a, where a is its age in weeks (ρ = 0.5, last 4 weeks; fixed in advance). The method guarantees
> E[L] ≤ α + B Σᵢ w̃ᵢ d_TV(Z, Zⁱ) for any data, so weight on stale weeks costs validity in proportion to
> their distance from the served week, while pooling reduces the conservative B/(N_w + 1) term of CRC.
> Because harm is rare, that term is 10-37% of α for one week of lists. Pooling therefore raises
> utility, and with geometric weights the gain comes with few or no extra violations. Flat weights over all past
> weeks break the promise in up to 16% of weeks under drift (Yambda), as the bound predicts.

## Open

- The bound is qualitative until the distances are estimated (R3).
- On Yambda-rec the realized risk (0.64α) is still far below what the finite-sample term explains
  (≥ 0.81α under the i.i.d., no-jumps conditions of Thm. 2 of the CRC paper). R2 traces the rest to
  per-list monotonization.
- Tune ρ on the tuning windows (Yambda 14-17) instead of fixing it, to make a data-driven choice
  legitimate.
