# R2: why is CRC so far below α?

**Question.** Plain CRC's realized risk is 0.52-0.67α at 50% reduction (F6, F7), while the oracle reaches
0.98α with more utility. Where does the safety margin go, and can we get it back without losing the
guarantee?

## Run

```bash
python 04_research/r2_conservativeness/01_decompose_gap.py    # ~1 min
python 04_research/r2_conservativeness/02_monotonization.py   # ~5 min
python 04_research/r2_conservativeness/03_figure.py
```

Outputs in `outputs/`: `gap_{rows,summary}.csv`, `mono_{rows,summary}.csv`, `fig_conservativeness.png`.
Remove strategy throughout; served Yambda weeks 18-42, KuaiRand windows 2-7 (10 runs).

## 1. Where the margin goes

CRC picks the first grid index g with n/(n+1)·M̄_cal(g) + B/(n+1) ≤ α, where M is the per-list monotonized
loss (each list's curve replaced by its running maximum over larger thresholds) and R is the raw loss that
is actually served. The margin splits exactly into four parts:

  1 − R̄_srv(g)/α = grid + finite-sample + monotonization + shift.

Weekly redeployment, plain CRC on the last window, 50% reduction (`gap_summary.csv`, share of α):

| Dataset | Total margin | Monotonization | Finite-sample B/(n+1) | Grid | Calibration vs served week |
|---|---|---|---|---|---|
| Yambda-rec | 0.36 | **0.27** | 0.10 | 0.01 | −0.02 |
| Yambda-organic | 0.48 | 0.13 | **0.37** | 0.01 | −0.03 |
| KuaiRand | 0.43 | 0.03 | **0.37** | 0.02 | 0.01 |

- **Yambda-rec: three quarters of the margin is monotonization.** Under Remove, filtering an item lets a
  lower-ranked candidate into the top 20, so a list's loss can rise with the threshold. Only 4.9% of lists
  have a non-monotone curve. Because harm is rare, though, the few lists where a flagged item would enter
  at a stricter threshold (2.6% at the chosen threshold) raise the monotonized mean risk by about half
  over the raw mean risk.
- **Yambda-organic and KuaiRand: the finite-sample term dominates.** α is tiny against B = 1, so
  B/(n+1) is about 37% of α with one window of lists (~1,200-2,400). Only more calibration data (R1's
  pooling) or a smaller loss bound would reduce it.
- **The threshold grid costs 1-2% of α**, so a finer grid is not worth it.
- **Drift works against the margin, slightly.** Served weeks are a little riskier than calibration
  weeks (negative shift), as R1 found for Yambda-rec.

## 2. Aggregate monotonization

The CRC paper (App. A) also defines a rule that monotonizes the *mean* risk instead of each list. It
takes the first threshold from which every stricter one satisfies the bound (`crc_index(...,
monotone="aggregate")`). Its guarantee is asymptotic only: the paper proves risk control as n → ∞, says
finite-sample validity is open, and notes that its counterexample for non-monotone losses does not apply.
The average raw curve is almost monotone here (it rises in 1 of 201 grid steps on Yambda-rec), so this
rule is nearly the authors' released rule ("raw").

**Weekly redeployment, 50% reduction** (`mono_summary.csv`; mean realized risk / α · weeks above α ·
nDCG@20):

| Dataset | Per-list (current) | Aggregate | Raw (released code) | Aggregate + R1 recency pool | Oracle |
|---|---|---|---|---|---|
| Yambda-rec | 0.64 · 0% · 0.676 | 0.91 · 16% · 0.718 | 0.92 · 20% · 0.719 | 0.96 · 32% · 0.723 | 0.98 · 0.726 |
| Yambda-organic | 0.52 · 8% · 0.492 | 0.67 · 12% · 0.547 | 0.68 · 16% · 0.551 | 0.82 · 20% · 0.600 | 0.97 · 0.633 |
| KuaiRand | 0.57 · 2% · 0.312 | 0.62 · 5% · 0.327 | 0.62 · 5% · 0.330 | 0.77 · 7% · 0.384 | 0.98 · 0.457 |

Across all targets the aggregate rule keeps mean risk at 0.25-0.96α and puts 0-36% of weeks above α
(table in `mono_summary.csv`).

**Exchangeable check** (random halves of the same window, 50 repetitions per window). For every rule,
dataset and target, no window's average risk exceeds α (worst: 0.96α, aggregate, Yambda-rec, 25%). At
50% on Yambda-rec, single repetitions exceed α in 18% of cases with the aggregate rule and in 0.6% with
the per-list rule.

1. **On Yambda-rec, aggregate monotonization recovers most of the utility CRC gives up:** nDCG 0.718
   against 0.676, with the oracle at 0.726. On the other datasets the gain is small, because their margin
   is the finite-sample term.
2. **The mean promise survives in every test.** That includes exchangeable splits down to 600 lists and
   weekly redeployment under drift. This is evidence, not a proof: the finite-sample guarantee is open.
3. **The 0% of weeks above α in F7 was a side effect of the wasted margin, not a property of CRC.** CRC
   promises risk ≤ α on average over calibration draws. Once the margin is spent, that promise shows: one
   week in six is above α on Yambda-rec, one in three with recency pooling. A per-week promise needs a
   high-probability method (R6), which moves R6 up the roadmap.

## Open

- A monotone-by-construction serving rule, for example filtering without backfill, would keep the
  finite-sample guarantee without the monotonization cost, at some utility cost from shorter lists. That
  needs new curves from `03_temporal_drift/08`.
- Read the two 2026 papers on CRC with non-monotone losses ([2602.20151](https://arxiv.org/abs/2602.20151),
  stability-based; [2604.01502](https://arxiv.org/abs/2604.01502), finite-grid). They may give the aggregate
  rule a finite-sample bound. A √(log m / n)-type excess is useless here, since it is larger than α itself.
