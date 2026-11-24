# Research roadmap

Where the project is going. Update the **Status** column whenever a direction moves; record what
happened in [`LOG.md`](LOG.md) and any result worth keeping in [`FINDINGS.md`](FINDINGS.md).

**Project question.** A risk-controlling recommender (De Toni et al.) promises that a filter's harm stays
below α. That promise assumes calibration and serving data are exchangeable. Does it survive temporal drift,
and which recalibration method keeps it with the least loss in utility?

**Status values:** `idea` → `planned` → `in progress` → `done` (or `dropped`, with the reason).

## Directions

| ID | Direction | Priority | Status | Owner | Folder |
|---|---|---|---|---|---|
| R1 | Frame recency-weighted CRC as non-exchangeable CRC and use its bound | 1 | done (report text drafted) | | `04_research/r1_nonexchangeable_crc/` |
| R2 | Why is CRC 26-40% below α? (conservativeness check) | 2 | done | | `04_research/r2_conservativeness/` |
| R3 | Does the drift penalty track a measurable distribution distance? | 3 | done | | `04_research/r3_drift_proxy/` |
| R4 | Per-group guarantees (one threshold per reporting group, take the max) | 4 | done |  | `04_research/r4_group_guarantees/` |
| R5 | Per-user tail guarantees (quantile risk control) | 4 | done |  | `04_research/r5_tail_guarantees/` |
| R6 | High-probability baseline (RCPS / Learn-then-Test) for "share of windows above α" | 2 (raised after R2) | done | | `04_research/r6_high_probability/` |
| R7 | Data-driven window size instead of a fixed 4 weeks | 5 | done | | `04_research/r7_adaptive_window/` |
| R8 | Recalibrate on alarm (risk monitoring) instead of every week | 3 (raised after R3) | done |  | `04_research/r8_alarm/` |
| R9 | Is the ageing harm model the cause of the drift penalty? (never-ageing and refreshed models on Yambda) | 1 | done (F29-F30) | | `04_research/r9_model_ageing/` |
| R10 | Filter without refill (monotone by construction) and one recommended recipe | 1 | done (F31-F32) | | `04_research/r10_no_refill/` |
| R11 | Model seeds, one canonical rebuild, intervals on every table | 1 | done (F33) | | `04_research/r11_seeds/` |
| R12 | Pipeline mismatch (F4) on Yambda | 2 | done (F34-F35) | | `04_research/r12_mismatch_yambda/` |
| R13 | Results against sample size (subsampled lists) | 3 | done (F36) | | `04_research/r13_sample_size/` |
| R14 | Review checks: population weights, KuaiRand within-user AUC, block bootstrap, margin budget | 1 | done (F37-F40) | | `04_research/r14_review_checks/` |

**Final phase (15-28 November).** R1-R8 are done. R9-R13 deepen the existing results before the final
report; no new methods are added. Motivation, design, steps, schedule (experiment freeze on 23 November)
and the deferred items D1-D5 are in [`FINAL_PLAN.md`](FINAL_PLAN.md). Put your name in the Owner column
when you take a direction.

Directions R1-R5 reuse the loss curves built by `03_temporal_drift/08_build_curves.py`. None of them needs
new data or downloads.

## R1. Non-exchangeable CRC

- **Why.** Our best method, recency-weighted CRC on the last 4 weeks (finding F7), is a special case of
  [Non-exchangeable CRC](https://arxiv.org/abs/2310.01262) (ICLR 2024). That paper bounds the expected risk
  by α + B · Σ w̃ᵢ · TV(calibration week i, serving week). We should cite it and present our method through it.
- **Steps.**
  1. Read the paper; note the exact conditions. Weights must be fixed before seeing the data; our
     "last 4 weeks" rule satisfies this.
  2. Check that our `crc_index(..., sample_weights=...)` computes the same threshold as their algorithm.
  3. Compare a few fixed weighting schemes (uniform over 4 weeks, geometric decay, last week only).
- **Done when.** Methods text rewritten around the bound; weighting comparison table.
- **Result (2026-10-31).** Steps 1-3 done: see `r1_nonexchangeable_crc/README.md` and F9-F11.
  Follow-ups: tune ρ on the tuning windows; the bound stays qualitative until R3.

## R2. Conservativeness check

- **Why.** Thm. 2 of the [CRC paper](https://arxiv.org/abs/2208.02814) says that with i.i.d. data and a
  loss without jumps, CRC is below α by at most 2B/(n+1). Because α is tiny, that is about 10% of α on
  Yambda-rec, 43% on Yambda-organic and 85% on KuaiRand (F9). On Yambda-rec we observe 0.64α, and the
  oracle reaches 0.98α with nDCG 0.726 against 0.676 for CRC (F7), so focus on Yambda-rec.
- **Candidate causes.** The loose bound B = 1 (a list's loss rarely exceeds a few flagged items in 20), jumps
  in the loss (lists of 20 items), a coarse threshold grid, the monotonization step, drift between
  calibration and serving week.
- **Steps.**
  1. On a same-week i.i.d. split, measure realized risk / α. If it is near 1, the gap comes from drift; if
     not, it comes from the loss or the method.
  2. Repeat with a finer grid and without monotonization; plot the empirical risk curve near λ̂.
- **Done when.** The gap is split into its causes, and any fix that recovers utility is tested on F7's setup.
- **Result (2026-11-01).** Done: see `r2_conservativeness/README.md`, F12-F13. Follow-ups: a monotone-by-
  construction serving rule (filter without backfill), and the two 2026 papers on non-monotone CRC.

## R3. Drift proxy

- **Why.** Prop. 3 of the CRC paper bounds the risk by α + B · Σ TV(calibration, serving). If the distance
  between weeks grows with the threshold's age, it explains the drift penalty (F5).
- **Steps.** For each (calibration week, serving week) pair, train a small classifier to tell them apart
  and use its accuracy as a stand-in for TV. Correlate it with the drift penalty from
  `03_temporal_drift/outputs/temporal_rows.csv`.
- **Done when.** Scatter plot of penalty against proxy, with a correlation and CI.
- **Result (2026-11-01).** Done: see `r3_drift_proxy/README.md`, F14-F15. Generic TV proxies fail; the
  harm-rate shift works. Follow-up: a risk-targeted distance from lagged labels, which feeds R8.

## R4-R8 (later)

- **R4.** Yambda already has 4 reporting groups. Prop. 5 of the CRC paper: calibrate one threshold per
  group and take the largest. Measure what a per-group promise costs in nDCG.
- **R4 (in progress 2026-11-05, `r4_group_guarantees/`).** Under recency CRC the heavy dislikers get 1.21α
  and are above α in 76% of weeks (Yambda rec, 50%). Compares one threshold, own threshold per group and
  the strictest for all. Smoke-tested on synthetic curves; waiting for a run on the real curves.
- **R4 result (2026-11-05).** Done: see `r4_group_guarantees/README.md`, F21-F22. A threshold per group
  fixes the heavy group on Yambda rec (cost 0.075 nDCG); with ~300 lists per group (Yambda organic) the
  finite-sample term makes it filter almost everything.
- **R5.** Prop. 4 of the CRC paper: "at most β of users see harm above α". Run CRC on the indicator loss
  1{Lᵢ(λ) > α}.
- **R5 (2026-11-05/06, `r5_tail_guarantees/`).** "Above α" would mean "any flagged item" (α is far below one
  item in 20), so a bad list is one with more than m of 20 flagged items, m ∈ {0, 1, 2}, and
  β_m = (1 - ρ) × the unfiltered share of bad lists.
- **R5 result (2026-11-06).** Done: see `r5_tail_guarantees/README.md`, F24-F26. The mean promise misses
  lists with any flagged item but is stricter than needed for very bad lists; tail CRC avoids R4's data
  problem (F22) but weekly counts are small on organic and KuaiRand.
- **R6 (done 2026-11-01, `r6_high_probability/`, F16-F17).** Follow-up: a recency-weighted or online
  high-probability method.
- **R6.** CRC controls risk on average over calibration draws, not week by week. RCPS / Learn-then-Test
  give a per-deployment guarantee, the fair comparison for "share of windows above α".
- **R7 (done 2026-11-06, `r7_adaptive_window/`, F28).** The adaptive window almost never detects drift and
  pools everything; keep R1's fixed recency weights.
- **R7.** [Distribution-free inference under unknown temporal drift](https://arxiv.org/abs/2406.06516)
  chooses the window size from the data.
- **R8.** [Continuous monitoring of risk violations under unknown shift](https://arxiv.org/abs/2506.16416).
  Method not read yet.
- **R8 (in progress 2026-11-03, `r8_alarm/`).** Recalibrate with recency CRC only when a harm-rate alarm
  (F15) or an anytime-valid risk alarm fires; compared with weekly, fixed-schedule and frozen thresholds.
  Smoke-tested on synthetic curves; waiting for a run on the real curves.
- **R8 result (2026-11-04).** Done: see `r8_alarm/README.md`, F18-F20. A fixed 4-week schedule is enough;
  alarms are too slow when harm is rare and concentrated (confirmed on the real lists, F20).
- **R8 addendum (2026-11-05).** For LTT (R6) a monthly schedule is not enough; recalibrate it weekly (F23,
  `r8_alarm/05_ltt_schedules.py`).

## Open issues found along the way

| Issue | Found | Notes |
|---|---|---|
| On Yambda, Replace cannot reach 50% and 75% reductions, even with the oracle threshold. | 2026-10-31, R1 | **Resolved 2026-11-06** (`replace_floor/`, F27): re-shown "safe" tracks are disliked too (0.45% vs 0.89% on Yambda rec), so the reduction is capped at 50% (rec) and 27% (organic). Not a calibration problem. |

## Dropped or out of scope

| Direction | Why |
|---|---|
| Weighted CRC with estimated density-ratio weights (CRC paper, Prop. 2) | The guarantee needs known weights; estimated ones void it. The paper leaves estimation open. |
| Adversarial and U-statistic risks (CRC paper, Props. 6-7) | Outside the temporal-drift scope. |
| D1: LightGCL as a second harm model on Yambda | Needs a GPU; we decided on 2026-11-15 not to use one. Future work, see [`FINAL_PLAN.md`](FINAL_PLAN.md). |
| D2: run on all 98,824 users | Does not fit a 16 GB laptop. R13 extrapolates from subsamples instead. |
| D3: self-censored feedback | Second storyline; scope narrowed to temporal drift on 2026-10-17. Stated as a limitation. |
| D4: rerun of the authors' other 7 configurations | About 10 h of CPU and no change in conclusions; optional after the freeze items. |
| D5: a third dataset | No other public log with timestamps, explicit negative feedback and months of data found. |
