# Research log

Dated entries, newest first. One entry per meeting, decision, finished experiment or paper read: what
happened, what we decided, what changed in [`ROADMAP.md`](ROADMAP.md) or [`FINDINGS.md`](FINDINGS.md).

## 2026-11-18: project review and R14 checks

- Reviewed the whole project as a professor would. Main concerns: the stratified user sample, warm items and
  existing users only (drift is a lower bound), lists built from logged exposures, full feedback assumed,
  correlated weeks in the intervals, the harm model ranking users (F35), and no single mechanism or
  central claim.
- Ran the four cheap checks as R14 (`r14_review_checks/`):
  - **F37:** for the real user mix (69% never dislike) every conclusion keeps its direction but gets harder:
    α is 3x smaller, weekly misses appear for recency CRC (16% of weeks), the drift penalty is larger at
    25-50%. The final report must say F1-F36 describe the stratified sample.
  - **F38:** KuaiRand's harm score ranks items within users (0.57) and ours does not (0.52), which predicts
    the opposite directions of the ordering bug (F4 vs F34).
  - **F39:** block-bootstrap intervals barely change; neighbouring weeks are hardly correlated.
  - **F40:** margin divided by drift per week predicts when a frozen threshold's mean risk reaches α on
    Yambda rec.
- Still to state in the report as limitations (not run): new items and users excluded, lists built from
  logged exposures, full feedback, the dislike-to-listen matching, KuaiRand-Harm's selection of users who
  flag during the month.

## 2026-11-18: R13 done (sample size); R9-R13 complete

- Subsampled Yambda rec calibration weeks to 250-1,900 lists (`r13_sample_size/`). The finite-sample term
  matches B/(n+1) exactly; monotonization grows with n instead of staying flat (hypothesis rejected);
  recency's gain shrinks; LTT overtakes CRC past its floor; the drift penalty grows with n (F36).
- **All final-phase directions R9-R13 are done**, ahead of the 23 November freeze. Next: the final report.

## 2026-11-18: R12 done (pipeline mismatch on Yambda)

- Checked the journal (TORS) code: it builds calibration lists exactly like the RecSys code (harm-score
  ranking, unflagged replacements) and multiplies the risk by w.
- Rebuilt the mismatch on Yambda with our NCF scores (`r12_mismatch_yambda/`). **Unexpected:** ranking by
  the harm score gives riskier calibration lists (1.32x on rec), the opposite of KuaiRand (0.89x). Cause:
  our harm model separates users, not items within a user (within-user AUC 0.52, F35).
- **Qualified F4** (see F34): on Yambda only Replace's labelling bug causes misses, and w = 1.2 does not fix
  them. The progress report and slide 12 say the papers' shift is "mostly a bug"; the final report should
  say this is shown on KuaiRand and, on Yambda, for Replace.

## 2026-11-18: R11 done (seeds and canonical build)

- Retraining seed 2026 on the laptop reproduces the existing model bit for bit; it is the canonical build.
  Rerunning every Yambda analysis on it reproduces 09, 10, R2, R4, R6, R9 and R10 exactly. R5 and R8,
  first run on other machines, change slightly; **F19 revised** (never recalibrating at 75%: 20% of weeks
  above α, not 32%).
- Trained seeds 1-4 and reran everything (`r11_seeds/run_all.sh`, ~45 min per seed). The overnight run
  stopped at seed 2 when the laptop slept; resumed the next morning.
- F33: every conclusion holds in all five seeds. Final-report tables with spreads are in
  `r11_seeds/outputs/report_tables.md`.
- **Decided:** the final report quotes the canonical seed and the seed spread, e.g. "0.685 (0.687 ± 0.005
  over 5 seeds)", and gives Wilson intervals for shares of weeks above α.

## 2026-11-17: R10 done (no refill)

- Added `refill=False` to `tcrc.crc.list_curves` / `build_curves` with a unit test (13 tests pass).
- No refill reproduces the earlier private-workspace result (0.90α, nDCG 0.721 on Yambda rec at 50%)
  and gives plain CRC an exact guarantee at the utility of aggregate monotonization (F31).
- **Hypothesis rejected:** no refill does not keep weeks below α better than aggregate monotonization;
  it is above α in 24% of Yambda rec weeks (F32).
- **Decided** (rule fixed in `02_compare.py` before evaluation): the recommended recipe stays refill +
  recency CRC, plus retraining every 4 weeks (F30); no refill + plain CRC is the option for a
  mean-only promise.

## 2026-11-17: R9 done (model ageing)

- Trained two new harm-model arms on Yambda (`r9_model_ageing/`): B never ages (cross-fitted on a random
  split of all weeks) and C retrained every 4 weeks. Checked that the new curve code reproduces
  `03_temporal_drift/08`'s curves exactly from the old scores.
- **Revised F5** (see F29): the ageing model explains a quarter to a half of the 12-week penalty on
  Yambda rec; the rest remains with a model that never ages. The progress report and slide 13 say
  "the ageing harm model is the likely cause"; the final report must say "a partial cause".
- F30: retraining every 4 weeks adds +0.013 to +0.066 nDCG under weekly recalibration with no change in
  validity, more than recency weighting.
- Open: what drives the remaining penalty (score distribution of later candidates?).

## 2026-11-15: project review, final-phase plan

- Reviewed the proposal, F1-F28 and the roadmap against the final deadline (28 November).
- **Decided** to stop adding methods and to deepen the existing results: R9 (is the ageing model the
  cause?), R10 (filter without refill, one recommended recipe), R11 (seeds, one canonical rebuild,
  intervals), R12 (pipeline mismatch on Yambda), R13 (results against sample size). Details in
  [`FINAL_PLAN.md`](FINAL_PLAN.md).
- **Decided** not to use a GPU. LightGCL on Yambda (D1) and a run on all users (D2) become future work;
  self-censored feedback (D3) stays a stated limitation.
- **Decided** an experiment freeze on 23 November; 24-27 November for writing and number checks.
- Open: owners for R9-R13 (roadmap table); which machine produces the final numbers (R11).

## 2026-11-08: progress report finalized

- The submitted progress report is `docs/progress/overleaf/` (trimmed scope: reproduction, calibration
  age, weekly recalibration, CRC margin). The earlier long draft (`docs/progress/progress.tex` and its
  `figures/`) was removed; it stays in git history.

## 2026-11-06: progress report drafted

- Wrote `docs/progress/progress.tex` (ICML style, due 11/8): task, why it is hard, related work, method,
  setup, preliminary results (F1-F28) and future directions, with 7 figures in `docs/progress/figures/`.
- Scope: temporal drift only; self-censored feedback is listed as a future direction.
- Future directions until the final report: a drift-aware per-week method (recency-weighted LTT),
  self-censoring, robustness across model seeds, and consolidating the findings into the 8-page paper.

## 2026-11-06: R7 done, Replace floor explained, proposal number fixed

- **R7** (`r7_adaptive_window/`): adapted the adaptive rolling window of Han, Huang & Wang (2024) to CRC.
  It detects drift in at most 8% of weeks, so it pools everything and inherits pooling's week-level
  misses (F28). Decided: keep R1's fixed recency weights.
- **Replace floor** (`replace_floor/`): re-shown safe tracks are disliked too (0.45% vs 0.89% on Yambda
  rec), capping Replace at a 50% reduction on Yambda rec and 27% on organic (F27). Open issue closed.
- **Proposal:** Rolling Risk Control's share of windows above α corrected from 20-100% to 16-100% in
  `docs/proposal/proposal.tex`. The slides never stated it; slide 5 still quotes the pre-fix drift
  numbers (+0.5-1.3% of α at one week; now +0.4-0.9%).

## 2026-11-06: R5 done (tail guarantees); merged main

- Ran R5 (`r5_tail_guarantees/`) on Lourenco's machine and committed the outputs. Its rebuilt Yambda model
  differs slightly from the one behind F1-F22 (see `03_temporal_drift/README.md`); KuaiRand is identical.
- A bad list has more than m of 20 flagged items (m ∈ {0, 1, 2}): a per-list threshold at α would mean any
  flagged item. β_m = (1 - ρ) × the unfiltered share of bad lists in the first window. Added
  `tcrc.crc.bad_list_loss` with a unit test.
- The mean promise leaves 1.18β of Yambda-rec lists with any flagged item, above β in every week (F24), but
  only 0.25-0.51β of lists with three or more (F25): the two promises protect different things. Tail CRC's
  margin is 1.5-8.6% of β, so no collapse as in F22, but β is only 7-8 bad lists a week on organic and
  KuaiRand and the weekly share exceeds β in about a quarter of weeks (F26).
- Merged main into `r5-tail`: kept Malik's R4 run and write-up (F21-F22) over the duplicate R4 run from
  Lourenco's machine, which reached the same conclusions; R5 findings keep the numbers F24-F26.

## 2026-11-05: R4 merged; R8 addendum for LTT

- Merged Lourenco's `r4-groups` branch into main after running it on the real curves (F21-F22).
- Added `r8_alarm/05_ltt_schedules.py`: R8's schedules with LTT instead of recency CRC. A monthly schedule
  is not enough for LTT (12% of weeks above α at 50%, against 4% weekly), F23.
- A separate, earlier R8 attempt (cumulative monitor, `tcrc.monitor`) was dropped: Lourenco's R8 covers it
  with a better detector. Its one extra result (LTT on growing windows) is part of the addendum.
- Noted in `03_temporal_drift/README.md` that the model (step 07) is not bit-identical across machines.

## 2026-11-05: R4 run on the real curves

- Ran `r4_group_guarantees/01_group_crc.py` and `02_figure.py` on the real Yambda curves (all 11 tests pass).
- One threshold leaves the heavy group at 1.21α, above α in 76% of weeks (F21). A threshold per group fixes
  it on Yambda rec for 0.075 nDCG; the strictest threshold for all costs 0.14 (F22).
- On Yambda organic each group has ~300 lists per week, so CRC's finite-sample term is 63-96% of α and the
  per-group filter removes almost everything (F22; same floor as F17).

## 2026-11-05: R4 started (per-group guarantees)

- The per-group risks already in `03_temporal_drift/outputs/corrections_rows.csv` show the problem: with
  recency CRC on Yambda rec at 50%, the heavy dislikers (>1 %) get 1.21α on average and are above α in 76%
  of weeks, while the mean over all lists is 0.68α.
- Wrote `r4_group_guarantees/01_group_crc.py` and `02_figure.py` (one threshold, own threshold per group,
  strictest for all, per-group oracle) and `tcrc.crc.crc_index_by_group` with a unit test.
- Smoke-tested on synthetic curves only. Next: run on the real curves.

## 2026-11-04: harm concentration confirmed (R8)

- Ran `04_check_concentration.py` on the real curves (Lourenco's machine; `concentration.csv` committed
  from the printed table, rounded to 4 decimals). Only 3.4-7.1% of lists contain any flag, the top 1% of
  lists hold 52-64% of flags, dispersion 3.9-7.1. Confirms F20's explanation; F20 and the report draft
  updated with these numbers.

## 2026-11-04: R8 done, findings written

- Committed the second run's outputs (from Lourenco's machine) and wrote F18-F20 and the report draft in
  `r8_alarm/README.md`. Added `04_check_concentration.py` to confirm on the real lists that harm is
  concentrated, which F20's explanation of the alarm delay relies on. Not run on real data yet.
- **Decided** to stop tuning R8: a fixed 4-week schedule is the recommendation; alarms are a backstop.

## 2026-11-04: R8 second run (e-detector), bet sizing checked

- Second run on the real curves. Every schedule lies on the weekly risk-utility curve
  (`ndcg_vs_ref` between -0.012 and +0.013): when to recalibrate does not change the trade-off.
  Recalibrating every 4 weeks keeps the same validity as every week (Yambda-rec 0% of weeks above α at
  50% and 75%) with 17-24% of the recalibrations. The harm alarm never fires on Yambda-rec at c >= 0.2.
- The risk alarm fires once: Yambda-rec at 75%, k = 0.8, at the end of week 38, after frozen had been
  above α for three weeks (36-38). Risk then drops to about 0.75α.
- Tried sizing the bets from the calibration lists' dispersion E[x^2]/E[x] instead of assuming
  independent flags. In simulations with harm concentrated in heavy users it changed the detection
  delay by less than half a week, in either direction, so it was not kept. The delay grows with how
  concentrated harm is (1.5 / 3 / 6 weeks to detect a 25% rise when 10 / 3 / 1% of users carry the
  harm): a weekly sample carries little information about rare, concentrated harm (compare F17).
- Added `r8_alarm/03_timeline.py` (weekly risk of frozen, alarm, every 4 weeks, every week).

## 2026-11-04: R8 first real run, risk alarm rebuilt

- First run on the real curves (Lourenco's machine). Baselines match F7 exactly on KuaiRand and closely on
  Yambda (rec recency nDCG 0.687 vs 0.685; organic 0.668α / 0.541 vs 0.641α / 0.550), so the rebuilt
  Yambda model differs slightly from the one behind F7. Compare R8 rows only with each other.
- The risk alarm never fired: it pooled every list since the last recalibration, so late drift was
  diluted (on Yambda-rec at 75% the pooled mean was 0.86α while the last weeks were 1.05-1.20α).
  Replaced it with `tcrc.highprob.RiskDetector`, a week-level Shiryaev-Roberts e-detector. Simulated on
  the frozen risk path it fires around week 37-38 on Yambda-rec at 75% (k = 0.8 / 0.9).
- The harm alarm with c = 0.2 / 0.3 never fired on Yambda-rec, although the frozen threshold broke α in
  32% of weeks at 75%: the raw harm rate stays flat while the model ages. To check on the second run.
- Frozen had the best nDCG only by spending margin; added `ref_s*` points and `ndcg_vs_ref` to compare
  at matched risk.

## 2026-11-03: R8 started (recalibrate on alarm)

- Wrote `r8_alarm/01_alarm_recalibration.py` and `02_figure.py`: the same recency CRC recalibration,
  triggered every week, every 2 or 4 weeks, never, by a harm-rate alarm (F15), or by an anytime-valid
  betting alarm on the served risk at the deployed threshold.
- Added `tcrc.highprob.exceed_alarm` with a unit test (false-alarm rate, power, and that appending a week
  continues the same test).
- Smoke-tested end to end on synthetic drifting curves only; no real results yet. Next: run on
  `data/processed/` and add findings.

## 2026-11-01: R6 done (high-probability guarantees)

- Added `src/tcrc/highprob.py`: fixed-sequence Learn-then-Test with the WSR betting test, valid for
  non-monotone losses, with a unit test of its δ-level validity.
- On Yambda-rec, LTT on the raw loss gives a per-week guarantee with more utility than plain or recency CRC
  at 25-50% reduction (F16). With few lists or very rare harm it collapses to removing almost everything,
  and pooling stale weeks breaks its promise (F17).
- Every RCPS / LTT run stays within δ in the exchangeable check.
- Open: a drift-aware (weighted or online) high-probability method, which links to R8.

## 2026-11-01: R3 done (drift proxy)

- Estimated TV lower bounds between every (calibration, served) window pair with a classifier on list
  curves, label-free and with labels (`r3_drift_proxy/`).
- On Yambda the classifier sees no drift at all, although the penalty grows with age; on KuaiRand it sees
  large drift but there is no penalty (F14). The TV bound is right about the mechanism and useless as a
  measurement.
- The shift in unfiltered harm rate predicts the penalty beyond age on Yambda (F15).
- **Decided** that the report presents the TV bound as an explanation, not a tool, and argues for
  monitoring drift in the risk itself. Raised R8 (recalibrate on alarm) to priority 3.

## 2026-11-01: R2 done (conservativeness)

- Split CRC's safety margin into four exact parts (`r2_conservativeness/01_decompose_gap.py`). On
  Yambda-rec, 0.27α of the 0.36α margin is per-list monotonization; elsewhere the finite-sample term
  dominates (F12).
- Added `crc_index(..., monotone="aggregate")` (CRC paper, App. A) with a unit test. It recovers most of the
  lost utility on Yambda-rec and keeps mean risk below α in every test, but up to 36% of weeks go above α
  (F13).
- **Revised F9 again.** R1 computed the finite-sample term from the first window, which has more lists;
  averaged over served windows it is 10% / 37% / 37% of α, not 5% / 21% / 43%.
- **Decided** to raise R6 (high-probability guarantees) to priority 2: once the wasted margin is gone, CRC's
  average-only promise shows in the share of weeks above α.

## 2026-10-31: R1 done (non-exchangeable CRC)

- Read Farinhas et al., *Non-exchangeable CRC* (method, theorem, experiments). Our recency-weighted CRC
  is exactly their rule; added a unit test against their formula
  (`tests/test_crc.py::test_weighted_crc_matches_nonexchangeable_crc`).
- Swept 17 weighting schemes (`r1_nonexchangeable_crc/`). They all lie on one risk-utility curve (F10).
  Flat pooling of all past weeks breaks week-level promises under drift (F11).
- **Revised F9.** We had compared CRC's finite-sample term with B instead of α. Since harm is rare, α is tiny
  and the term is 5-43% of α, so finite samples can account for the conservativeness on KuaiRand but for
  little of it on Yambda-rec. R2 now focuses on Yambda-rec.
- **Decided** to keep 4 windows with ρ = 0.5 (fixed before the sweep) as the main method and report the
  sweep as a sensitivity analysis, because choosing ρ on the evaluation weeks would void the guarantee.
- Found an open issue: on Yambda, Replace cannot reach 50% / 75% reductions even with the oracle (see the
  roadmap).

## 2026-10-31: CRC paper read, research plan set

- Read Angelopoulos et al., *Conformal Risk Control* (ICLR 2024) in full; notes in
  [`literature.md`](literature.md).
- It gives theory for two results we already have. Prop. 3 (drift bound) explains why the drift penalty
  grows with a threshold's age (F5). Thm. 2 (lower bound) shows our conservativeness is not a
  finite-sample effect (F9; revised in the R1 entry above).
- Found that our recency-weighted CRC is a special case of *Non-exchangeable CRC* (ICLR 2024) (F8).
- **Decided** the priority order: R1 reframe our method around the non-exchangeable bound, R2 the
  conservativeness check, R3 the drift-proxy experiment, then R4-R5 group and tail guarantees if there is
  time. Dropped weighted CRC with estimated weights and the adversarial / U-statistic variants.
- Open: the proposal says Rolling Risk Control is above α in "20-100%" of windows; the deterministic
  pipeline gives 16-100%. Update the proposal and slides.

## 2026-10-17: shared workspace

- Built this repository: data download and EDA (`01_data/`), replication (`02_replication_detoni2025/`),
  temporal drift experiments (`03_temporal_drift/`). Findings F1-F7 come from these folders.
- Made the pipeline deterministic (a tie-break for exposures in the same 5-second bin); numbers changed
  only at the decimal level, except Rolling Risk Control's share of windows above α (see
  `03_temporal_drift/README.md`).
