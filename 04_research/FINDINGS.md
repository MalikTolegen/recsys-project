# Findings

What we have established so far, one numbered entry each, so the report and slides can cite them as F1,
F2, ... Each entry links to the output that backs it. Add new findings at the end; never renumber. If a
finding is later revised, edit it and say so in [`LOG.md`](LOG.md).

## Replication of De Toni et al. (`02_replication_detoni2025/`)

**F1. The authors' results reproduce exactly.** Rerunning their code for LightGCL + Remove (10 runs × 25
targets) gives 250 of 250 points identical to their committed results.
Evidence: `02_replication_detoni2025/outputs/rerun/`, `rerun_vs_authors.csv`.

**F2. Our CRC implementation matches theirs.** Test risk within 1e-16 and thresholds within 1.3e-7 on all
10 runs. Their published nDCG pairs filtered predictions with unfiltered ratings; the correct value differs
by −0.061 to +0.173.
Evidence: `02_replication_detoni2025/outputs/validate_crc.csv`.

**F3. Their published risk plots are rescaled.** On raw risk, Replace with LightGCL misses 9 of 24
targets on average (worst gap 4.3 pp).
Evidence: `02_replication_detoni2025/outputs/summary.csv`, `fig_reproduction.png`.

**F4. Their reported shift is mostly a pipeline mismatch.** Calibration lists are built differently from
served lists, so calibration sees 0.89× the test risk. Built like deployment, Replace misses 1 of 24
targets instead of 9.
Evidence: `02_replication_detoni2025/outputs/mismatch_summary.csv`, `fig_mismatch.png`.

## Temporal drift (`03_temporal_drift/`)

**F5. A threshold's validity erodes with its age.** On Yambda recommendation-driven lists, realized risk
above a same-time reference is +0.4 to +0.9% of α for 1-week-old thresholds (not significant) and +7.9 /
+10.5 / +15.7% for 12-week-old ones (25 / 50 / 75% reduction; all CIs above 0). The frozen model's AUC falls
from 0.898 to 0.816 over the same period. KuaiRand shows no penalty (its model was trained on a random split).
Evidence: `03_temporal_drift/outputs/temporal_summary.csv`, `fig_temporal.png`, `yambda_model_weekly_auc.csv`.

**F6. The average promise still holds, because CRC is conservative.** Realized risk stays 26-40% below α;
the drift penalty eats into that margin. Why the margin is so large is open (see R2 in the roadmap).
Evidence: `03_temporal_drift/outputs/temporal_summary.csv`.

**F7. Weekly recalibration needs no inflation; recency weighting is best.** At 50% reduction (realized
risk / α, share of windows above α, nDCG@20):

| Method | Yambda rec | KuaiRand |
|---|---|---|
| CRC on last week | 0.64 · 0% · 0.676 | 0.57 · 2% · 0.312 |
| Recency-weighted CRC (last 4 weeks) | 0.68 · 0% · 0.685 | 0.70 · 2% · 0.361 |
| Inflation w = 2 (papers' constant) | 0.33 · 0% · 0.550 | 0.29 · 0% · 0.201 |
| Rolling Risk Control | 0.91 · 20% · 0.602 | 1.13 · 85% · 0.474 |
| Oracle | 0.98 · 0% · 0.726 | 0.98 · 0% · 0.457 |

A learned inflation stays at w ≈ 1.03-1.10. Rolling Risk Control is above α in 16-100% of windows across
datasets and targets.
Evidence: `03_temporal_drift/outputs/corrections_summary.csv`, `fig_corrections.png`.

## Literature (see [`literature.md`](literature.md))

**F8. Our recency-weighted CRC is a known method with a known guarantee.** It is a special case of
non-exchangeable CRC (ICLR 2024), whose bound explains why recency helps. We must cite it.

**F9. Our conservativeness is not explained by finite samples.** The CRC paper's lower bound allows a
shortfall of only about 0.08% of B at our n, against the 26-40% we see (F6).
