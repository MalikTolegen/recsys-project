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
| Recency-weighted CRC (last 4 weeks, weights 0.5^age) | 0.68 · 0% · 0.685 | 0.70 · 2% · 0.361 |
| Inflation w = 2 (papers' constant) | 0.33 · 0% · 0.550 | 0.29 · 0% · 0.201 |
| Rolling Risk Control | 0.91 · 20% · 0.602 | 1.13 · 85% · 0.474 |
| Oracle | 0.98 · 0% · 0.726 | 0.98 · 0% · 0.457 |

A learned inflation stays at w ≈ 1.03-1.10. Rolling Risk Control is above α in 16-100% of windows across
datasets and targets.
Evidence: `03_temporal_drift/outputs/corrections_summary.csv`, `fig_corrections.png`.

## Literature (see [`literature.md`](literature.md))

**F8. Our recency-weighted CRC is a known method with a known guarantee.** It is a special case of
non-exchangeable CRC (ICLR 2024), whose bound explains why recency helps. We must cite it.

**F9. Finite samples explain part of our conservativeness, not all of it.** *(Revised 2026-10-31 and
2026-11-01, see LOG.)* Harm is rare, so α is tiny against B = 1, and CRC's B/(n+1) term is about 10% of α
on Yambda-rec and 37% on Yambda-organic and KuaiRand for one window of lists (50% reduction, averaged over
served windows). On Yambda-rec most of the remaining gap is per-list monotonization (F12).
Evidence: `04_research/r2_conservativeness/outputs/gap_summary.csv`.

## R1: non-exchangeable CRC (`04_research/r1_nonexchangeable_crc/`)

**F10. Weighting decides how much safety margin is spent, not the trade-off.** Across 17 weighting schemes
(1-30 past windows, decay 0.25-1), every scheme lies on one risk-utility curve. Wider and flatter weights
raise realized risk and nDCG together (KuaiRand 50%: 0.57α / 0.312 → 0.80α / 0.391). The mean promise
holds for all of them (≤ 0.82α).
Evidence: `04_research/r1_nonexchangeable_crc/outputs/weighting_summary.csv`, `fig_weighting.png`.

**F11. Stale data breaks week-level promises under drift, as the bound predicts.** On Yambda-rec, older
weeks are less risky at the same threshold (0.90× at 7 weeks old), so flat weights over all past weeks put
16% of weeks above α at 75% reduction, against 0% with geometric weights. Yambda-organic misses α in 8% of
weeks even with plain CRC (worst 1.29α at 50%), and up to 28% with flat pooling.
Evidence: same files.

## R2: conservativeness (`04_research/r2_conservativeness/`)

**F12. On Yambda-rec, three quarters of CRC's margin is per-list monotonization.** Weekly redeployment, 50%
reduction: the margin of 0.36α splits into 0.27α monotonization, 0.10α finite-sample term, 0.01α grid and
−0.02α drift. Only 4.9% of lists have a non-monotone loss curve, but harm is rare, so they raise the
monotonized mean risk by about half. On Yambda-organic and KuaiRand the finite-sample term dominates (0.37α).
The threshold grid costs 1-2% of α.
Evidence: `04_research/r2_conservativeness/outputs/gap_summary.csv`, `fig_conservativeness.png`.

**F13. Aggregate monotonization recovers the utility, and shows CRC's promise is about the mean, not every
week.** Monotonizing the mean risk (CRC paper, App. A; asymptotic guarantee only) gives Yambda-rec nDCG 0.718
against 0.676 (oracle 0.726) at 0.91α mean risk, but 16% of weeks above α (0% before). Mean risk stays
below α in every weekly and exchangeable test (worst 0.96α). The 0% of weeks above α in F7 came from the
wasted margin, so a per-week promise needs a high-probability method (R6).
Evidence: `04_research/r2_conservativeness/outputs/mono_summary.csv`.

## R3: drift proxy (`04_research/r3_drift_proxy/`)

**F14. The TV drift bound explains the mechanism but cannot measure the penalty.** A classifier finds no
distance between Yambda weeks (TV lower bound ≈ 0 up to 12 weeks apart), although the penalty grows with
age. Harm is rare, so a 5% penalty needs only TV ≈ 0.0002, far below what weekly samples resolve. On
KuaiRand the classifier finds large distances (0.04-0.13) but there is no penalty; the bound B · TV is
37-108α.
Evidence: `04_research/r3_drift_proxy/outputs/distance_rows.csv`, `correlation_summary.csv`, `fig_drift_proxy.png`.

**F15. Drift in the harm rate itself predicts the penalty beyond age.** On Yambda, the shift in unfiltered
harm rate between calibration and served week correlates with the penalty within the same age (Spearman
0.32 on rec and 0.45 on organic at 50%; 0.51 / 0.66 at 25%). Generic distances do not (−0.09 to 0.15).
Evidence: same files.

## R6: high-probability guarantees (`04_research/r6_high_probability/`)

**F16. With enough lists, a per-week guarantee costs less than CRC's per-list monotonization.** On
Yambda-rec at 50% reduction, Learn-then-Test on the raw loss (δ = 0.1) gives 0.74α mean risk, 0% of weeks
above α and nDCG 0.695. That beats plain CRC (0.676) and our recency CRC (0.685), which promise only the
mean. RCPS, which monotonizes, gets 0.639. The same holds at 25%, but not at 75%, where α is smaller.
Evidence: `04_research/r6_high_probability/outputs/hp_summary.csv`, `fig_high_probability.png`.

**F17. Rare harm sets a sample-size floor for per-week guarantees, and pooling under drift breaks them.**
Certifying risk < α needs at least about log(1/δ)/α lists (about 520 on Yambda-rec, 1,800 on KuaiRand at
50%). Near that floor (Yambda-organic, KuaiRand), LTT and RCPS remove almost everything (nDCG 0.11-0.21
against 0.31-0.49 for CRC). Pooling 4 equal weeks restores utility but puts 16-20% of Yambda weeks above
α at δ = 0.1.
Evidence: same files.

## R8: recalibrate on alarm (`04_research/r8_alarm/`)

Setup: weekly redeployment as in F7, Remove only. Every recalibration uses recency CRC (R1); the methods
differ only in *when* they recalibrate. Numbers come from a rebuilt Yambda model, which differs slightly
from the one behind F7 (recency CRC on Yambda-rec at 50%: nDCG 0.687 here, 0.685 in F7; KuaiRand is
identical). Compare R8 rows with each other.

**F18. When you recalibrate does not change the risk-utility trade-off.** Every schedule (weekly,
every 2 or 4 weeks, never, on alarm) lies on the curve traced by weekly recency CRC at scaled targets:
nDCG at the same mean risk differs by −0.012 to +0.013. A schedule with higher nDCG has only spent more of
CRC's safety margin, as never recalibrating does (Yambda-rec 50%: 0.75α and nDCG 0.701, against 0.68α and
0.687 weekly).
Evidence: `04_research/r8_alarm/outputs/alarm_summary.csv` (`ndcg_vs_ref`), `fig_alarm.png`.

**F19. Recalibrating every 4 weeks is as safe as every week.** With 17-24% of the recalibrations it gives
the same share of weeks above α as weekly recency CRC on every dataset and target (Yambda-rec 0% at 25, 50
and 75%; Yambda-organic 4-8%; KuaiRand 2%), because CRC's margin (realized risk 0.65-0.75α) absorbs a
month of drift. Never recalibrating breaks the promise only on Yambda-rec at 75%: above α in 32% of weeks,
all from week 33 on, 15 weeks after calibration.
Evidence: same files, `fig_alarm_timeline.png`.

**F20. Drift alarms do not beat a fixed schedule.** The harm-rate alarm (F15's signal) never fires on
Yambda-rec at c ≥ 0.2, not even while the frozen threshold breaks α: the unfiltered harm rate stays flat
while the model ages. The risk alarm, an e-detector on the served risk (false alarm over the horizon ≤ 0.1),
fires once, on Yambda-rec at 75% with k = 0.8, after three weeks above α (weeks 36-38); risk then falls to
about 0.75α. In simulation the delay grows with how concentrated harm is (1.5 / 3 / 6 weeks to detect a 25%
rise when 10 / 3 / 1% of users carry the harm) and sizing the bets from the data does not shorten it.
Rare, concentrated harm leaves little information per week (compare F17). On the real unfiltered lists
only 7.1% of Yambda-rec lists (3.4-3.7% on Yambda-organic and KuaiRand) contain any flagged item, and the
1% most affected lists hold 52-64% of all flags. The dispersion E[N^2]/E[N] of flags per list is 7.1 on
Yambda-rec (5.9 organic, 3.9 KuaiRand; 1 if flags were independent), so a week of about 2,400 lists is
worth about 340 independent ones for detecting a change, more concentrated than any simulated case.
Evidence: `alarm_rows.csv`, `fig_alarm_timeline.png`, `concentration.csv`, LOG 2026-11-04.

## R4: per-group guarantees (`04_research/r4_group_guarantees/`)

Setup: weekly recency CRC as in F7, Yambda only (KuaiRand has no user groups), Remove. Users are grouped
by their flag rate in weeks 0-12: never, rare (up to 0.3%), regular (0.3-1%), heavy (over 1%), 2,500
sampled per group, so "all users" weights the groups about equally. Same α for every group.

**F21. The average promise hides the users it fails.** With one threshold for all lists, Yambda-rec at 50%
reduction gives 0.68α over all users and no week above α, but heavy dislikers get 1.23α and are above α in
68% of weeks (regular 16%). Which group is let down depends on the target: at 25% heavy users are above α
in every week, at 75% regular users in 60% (Yambda-organic at 50%: regular 56%).
Evidence: `04_research/r4_group_guarantees/outputs/group_summary.csv`, `fig_groups.png`.

**F22. Protecting every group is cheap in principle but CRC charges four to five times more.** A threshold
per group (CRC paper, Prop. 5) keeps every group at 0.64α or below with no week above α on Yambda-rec at
50%, but overall nDCG falls from 0.687 to 0.614 (regular 0.756 → 0.614, heavy 0.452 → 0.306; never and
rare unchanged, as the single threshold barely filtered them). The per-group oracle, which meets α exactly
in each group, keeps 0.672: the price of protecting every group is 0.015, and CRC's per-group caution adds
0.058 (regular users at 0.60α and heavy at 0.64α where 0.84α and 0.96α would be safe). Giving everyone the
strictest group threshold is worse still (0.557). Same pattern at 25% (0.731 / 0.700 oracle / 0.673 own) and
75% (0.556 / 0.577 / 0.456).
Evidence: same files.

**F23. With small groups and rare harm, per-group CRC collapses.** CRC's finite-sample margin B/(W+1)
must fit inside α. Splitting the lists into four groups divides W by four: on Yambda-rec at 50% the margin
is 5% of α for all lists and 17-25% per group, on Yambda-organic (half the lists, half the α) 21% and
66-100%. Per-group CRC on organic then empties most lists: overall nDCG 0.215 against 0.541 with one
threshold, and never users fall from 0.688 to 0.139 although unfiltered they are already at 0.46α. At 75%
the margin exceeds α in every group on organic and 99% of lists are emptied. Same root cause as F9 and F17.
Evidence: `group_summary.csv` (`empty_lists`), `margin.csv`.

## R5: tail guarantees (`04_research/r5_tail_guarantees/`)

Setup: weekly recency CRC as in F7, Remove, all three datasets. A list is "bad at m" when it has more than
m flagged items of 20 (m = 0: any; 1: two or more; 2: three or more). The tail promise is share of bad
lists ≤ β_m = (1 - ρ) × the unfiltered share in the first window, obtained with CRC on the 0/1 loss
1{bad at m}. Numbers below at 50% reduction.

**F24. The mean promise does not halve the number of users who see any disliked item.** With the mean
promise, the share of lists with at least one flagged item is 1.18β on Yambda-rec and above β in every week
(Yambda-organic 0.86β and 32% of weeks, KuaiRand 0.84β and 12%). The tail promise at m = 0 brings it to
0.73β with no week above β on Yambda-rec, at a cost of 0.087 nDCG (0.687 → 0.600; mean risk 0.41α).
Evidence: `04_research/r5_tail_guarantees/outputs/tail_summary.csv`, `fig_tail_by_m.png`, `fig_tail_m0.png`.

**F25. Against very bad lists the mean promise is stricter than needed, and the two promises do not imply
each other.** With the mean promise, lists with two or more flagged items are at 0.50-0.67β and lists with
three or more at 0.25-0.51β. A tail promise at m = 2 alone keeps much better lists (nDCG 0.723 / 0.596 /
0.527 against 0.687 / 0.541 / 0.361 on Yambda-rec / organic / KuaiRand) but lets the mean risk rise to
0.95α / 0.87α / 1.24α (above α in 36 / 32 / 70% of weeks). Keeping both promises costs what the stricter one
costs. Reason: flags cluster in few lists (F20; heavy dislikers hold 51% of the Yambda-rec lists with two or
more flags while making up 25% of users), so the mean falls mostly by cleaning the worst lists while lists
with a single flag remain.
Evidence: same files, `fig_tail_m2.png`.

**F26. Tail promises avoid R4's data problem, but weekly counts are small.** β is about ten times α, so
CRC's margin B/(W+1) is only 1.5 / 6.6 / 8.6% of β (m = 1) and few lists are emptied (1-7%), unlike per-group
CRC (F23). The promise holds on average (0.69 / 0.76 / 0.80β at m = 1), but β corresponds to only about
35 / 8 / 7 bad lists per week, so the weekly share is noisy and the tail promise is above β in 0 / 24 / 27% of
weeks. CRC promises the average over weeks (compare F13, F17).
Evidence: `tail_summary.csv` (`margin_over_beta_m1`, `empty_lists`), `tail_rows.csv`.
