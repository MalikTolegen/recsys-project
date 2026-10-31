# R3: does the drift penalty track a measurable distance between weeks?

**Question.** The CRC drift bound (CRC paper, Prop. 3; non-exchangeable CRC, R1) says a threshold calibrated
on week t and served on week t+h can exceed α by at most B · TV(week t, week t+h). If we can measure
that distance, does it explain the drift penalty of F5, and does it explain more than the threshold's age?

## Run

```bash
python 04_research/r3_drift_proxy/01_drift_distance.py   # ~25 min (about 1,800 classifier fits)
python 04_research/r3_drift_proxy/02_correlate.py
python 04_research/r3_drift_proxy/03_figure.py
```

Outputs in `outputs/`: `distance_rows.csv` (one row per window pair), `pairs.csv` (joined with the drift
penalty of `03_temporal_drift/09`), `correlation_summary.csv`, `fig_drift_proxy.png`. Remove strategy;
the same (t, h) pairs as `03_temporal_drift/09` (Yambda h = 1-12, KuaiRand all later windows, 10 runs).

## Distances

CRC sees a list only through its curves, so we estimate TV between the distributions of list curves in two
windows. A classifier that tells their lists apart with balanced held-out accuracy acc proves TV ≥ 2·acc − 1.
We subtract the same value for random halves of one window, which removes classifier noise. Proxies:

| Proxy | Uses | Needs the served week's labels? |
|---|---|---|
| age h | weeks between calibration and serving | no |
| TV, label-free | items served at 25 thresholds (from harm scores only) | no |
| TV, with labels | the same plus flagged items served at those thresholds | yes |
| base-rate shift | log(unfiltered risk of served week / calibration week) | yes |

## Results

Spearman correlation with the drift penalty, 95% CI from a bootstrap over calibration windows
(`correlation_summary.csv`). "Within age" removes each age's mean first, so it measures what a proxy adds
beyond the age.

| Dataset, 50% reduction | Age | TV, label-free (within age) | TV, with labels (within age) | Base-rate shift (within age) |
|---|---|---|---|---|
| Yambda-rec | 0.37 [0.26, 0.49] | −0.09 [−0.21, 0.04] | −0.07 [−0.21, 0.08] | **0.32** [0.15, 0.50] |
| Yambda-organic | 0.31 [0.21, 0.40] | 0.06 [−0.06, 0.19] | 0.15 [0.03, 0.28] | **0.45** [0.25, 0.61] |
| KuaiRand | −0.33 [−0.41, −0.23] | **0.50** [0.40, 0.62] | 0.45 [0.36, 0.56] | −0.03 [−0.15, 0.10] |

At 25% reduction the picture is the same (base-rate shift 0.51 on Yambda-rec, 0.66 on organic). At 75% all
correlations shrink, because the penalty is noisier there.

1. **On Yambda the classifier cannot tell weeks apart, yet the penalty grows with age.** The TV lower bound
   is about 0 at every age, up to 12 weeks (figure, left). That is not a contradiction. Harm is rare, so the
   distance that matters is tiny. At 50% on Yambda-rec, α = 0.0045, and a 5% penalty needs only TV ≈ 0.0002,
   about a hundred times below what ~2,500 lists per week can resolve (noise around 0.01-0.02).
2. **On KuaiRand the classifier sees large distances (0.04-0.13), but there is no penalty.** The mean
   penalty is −10% of α at 50%. As a bound, B · TV / α is 37-108 (median), which says nothing useful.
   KuaiRand's windows differ in ways the risk does not care about. Within age, larger distances still go
   with larger penalties (0.50), so the direction is right.
3. **The cheap, risk-specific proxy works where drift hurts.** On Yambda, the shift in the unfiltered harm
   rate explains the penalty beyond the age (0.32 / 0.45 at 50%). It needs the served week's labels, which
   arrive late. Last week's shift, or a running risk monitor, is the deployable version (R8).
4. **For the report:** the TV bound explains the mechanism (stale weeks cost validity, as F5 and F11
   show), but it cannot be used to measure or predict the penalty. Generic distribution distances
   either miss risk-relevant drift (rare harm) or are dominated by drift the risk ignores. Measure drift
   *in the risk itself*.

## Open

- Use a risk-targeted distance, sup over λ of |risk_t(λ) − risk_v(λ)|. This is what the bound actually
  uses before it is relaxed to B · TV; it should be estimated from lagged labels.
- Test whether last week's base-rate shift (available at deployment time) predicts this week's penalty.
  This links to R8 (recalibrate on alarm).
