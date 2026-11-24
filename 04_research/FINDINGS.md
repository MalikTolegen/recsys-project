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
*(Qualified 2026-11-18 by F34: shown on KuaiRand. On Yambda, with our harm model, the ordering part of
the mismatch makes calibration more conservative; only Replace's labelling part causes misses there.)*

## Temporal drift (`03_temporal_drift/`)

**F5. A threshold's validity erodes with its age.** On Yambda recommendation-driven lists, realized risk
above a same-time reference is +0.4 to +0.9% of α for 1-week-old thresholds (not significant) and +7.9 /
+10.5 / +15.7% for 12-week-old ones (25 / 50 / 75% reduction; all CIs above 0). The frozen model's AUC falls
from 0.898 to 0.816 over the same period. KuaiRand shows no penalty (its model was trained on a random split).
*(Revised 2026-11-17 by F29: the ageing model explains only part of this penalty; the KuaiRand contrast
does not isolate the model.)*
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
identical). Compare R8 rows with each other. *(2026-11-18: rerun on the canonical build, see F33 and
`r11_seeds/outputs/alarm_seeds.csv`; only F19's 32% changes beyond one week.)*

**F18. When you recalibrate does not change the risk-utility trade-off.** Every schedule (weekly,
every 2 or 4 weeks, never, on alarm) lies on the curve traced by weekly recency CRC at scaled targets:
nDCG at the same mean risk differs by −0.012 to +0.013. A schedule with higher nDCG has only spent more of
CRC's safety margin, as never recalibrating does (Yambda-rec 50%: 0.75α and nDCG 0.701, against 0.68α and
0.687 weekly).
Evidence: `04_research/r8_alarm/outputs/alarm_summary.csv` (`ndcg_vs_ref`), `fig_alarm.png`.

**F19. Recalibrating every 4 weeks is as safe as every week.** With 17-24% of the recalibrations it gives
the same share of weeks above α as weekly recency CRC on every dataset and target (Yambda-rec 0% at 25, 50
and 75%; Yambda-organic 4-8%; KuaiRand 2%), because CRC's margin (realized risk 0.65-0.75α) absorbs a
month of drift. Never recalibrating breaks the promise only on Yambda-rec at 75%: above α in 20% of weeks
(weeks 33, 38, 39, 41, 42), from 15 weeks after calibration on. *(Revised 2026-11-18: 32% on the earlier
rebuild; 20% on the canonical build, 29 ± 6% over five seeds, F33.)*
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

**F21. One threshold keeps the promise on average but not for every group of users.** With recency CRC on
Yambda rec at 50% reduction, heavy dislikers get 1.21α and are above α in 76% of weeks (1.73α and 100% at
25%), while the mean over all lists is 0.68α with no week above α. Which group fails depends on the target
and dataset (regular group at 75%: 1.10α, 60% of weeks; Yambda organic at 50%: 1.06α, 60%).
Evidence: `04_research/r4_group_guarantees/outputs/group_summary.csv`, `fig_groups.png`.

**F22. A threshold per group restores every group's promise if each group has enough lists.** On Yambda
rec every group stays at 0-4% of weeks above α, and overall nDCG falls from 0.685 to 0.610 (per-group
oracle 0.669), paid by the heavy and regular groups. The strictest threshold for everyone costs 0.14 nDCG.
On Yambda organic (about 300 lists per group and week) CRC's finite-sample term is 63-96% of α, and the
per-group filter removes almost everything, even for users who never dislike (nDCG 0.688 → 0.176).
Evidence: same files.

## R8 addendum: schedules for LTT (`04_research/r8_alarm/05_ltt_schedules.py`)

**F23. The per-week method needs weekly recalibration.** With Learn-then-Test (R6) on Yambda rec at 50%
reduction, recalibrating every 4 weeks puts 12% of weeks above α (more than its δ = 0.1) against 4% weekly;
never recalibrating puts 24% above. LTT keeps less margin than CRC, so F19's monthly schedule does not carry
over. The risk alarm (k = 0.8) fires once and reaches 8%. Pooling past weeks puts 16-48% above.
Evidence: `04_research/r8_alarm/outputs/ltt_schedule_summary.csv`.

## R5: tail guarantees (`04_research/r5_tail_guarantees/`)

Setup: weekly recency CRC as in F7, Remove, all three datasets. A list is "bad at m" when it has more than
m flagged items of 20 (m = 0: any; 1: two or more; 2: three or more). The tail promise is share of bad
lists ≤ β_m = (1 - ρ) × the unfiltered share in the first window, obtained with CRC on the 0/1 loss
1{bad at m}. Numbers below at 50% reduction. R5 was run on Lourenco's machine, whose rebuilt Yambda model
differs slightly from the one behind F1-F22 (mean promise on Yambda-rec at 50%: nDCG 0.687 here, 0.685 in
F22; KuaiRand is identical). *(2026-11-18: rerun on the canonical build, see F33 and
`r11_seeds/outputs/tail_seeds.csv`; nDCG moves by at most 0.026, e.g. tail m = 0 gives 0.592, not 0.600.)*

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
CRC (F22). The promise holds on average (0.69 / 0.76 / 0.80β at m = 1), but β corresponds to only about
35 / 8 / 7 bad lists per week, so the weekly share is noisy and the tail promise is above β in 0 / 24 / 27% of
weeks. CRC promises the average over weeks (compare F13, F17).
Evidence: `tail_summary.csv` (`margin_over_beta_m1`, `empty_lists`), `tail_rows.csv`.

## Open issue: the Replace floor (`04_research/replace_floor/`)

**F27. On Yambda, Replace's "safe" items are not safe, which caps its reduction.** Re-shown safe tracks are
disliked at 0.45% against 0.89% for new candidates on Yambda rec (0.36% against 0.40% on organic). A list
made only of safe items keeps half the unfiltered risk, so Replace can reach at most a 50% reduction on
Yambda rec and 27% on organic, with any threshold, the oracle included. On KuaiRand safe items are
almost never flagged (99% reachable). Replace results on Yambda at 50% and 75% are infeasible by
construction, not calibration failures.
Evidence: `04_research/replace_floor/outputs/replace_floor.csv`.

## R7: adaptive window (`04_research/r7_adaptive_window/`)

**F28. A data-driven window does not beat a fixed one, because it cannot see the drift.** An adaptive
rolling window (adapted from Han, Huang & Wang, 2024) finds drift bias in at most 8% of weeks and picks the
longest window in 88-100% of weeks, so it behaves like pooling every past week: highest nDCG (Yambda rec
50%: 0.698 against 0.685 for recency CRC) but more weeks above α where drift matters (75% reduction: 12% on
Yambda rec and 28% on Yambda organic, against 0% and 4% for recency CRC). Same cause as F14 and F18: the
drift that matters is far below the noise of a week's risk estimate.
Evidence: `04_research/r7_adaptive_window/outputs/window_summary.csv`.

## R9: model ageing (`04_research/r9_model_ageing/`)

Setup: same Yambda lists, ranker and pipeline as F5; only the harm model changes. A = frozen after week 12
(the existing model); B = never ages (cross-fitted on a random pair-level split of all 43 weeks, as the
KuaiRand model); C = retrained every 4 weeks on all earlier weeks. One seed per arm.

**F29. The ageing harm model explains only part of the drift penalty.** With a model that never ages (B),
the 12-week penalty on Yambda rec is +5.7 / +6.9 / +7.1% of α (25 / 50 / 75% reduction; all CIs above 0),
against +7.9 / +10.5 / +15.7% for the frozen model; on organic at 50%, +11.1% against +16.1%. B's weekly
AUC stays at 0.90-0.92 while A's falls to 0.82. The remaining drift is in what the filter lets through, not
in overall harm or user mix: the unfiltered harm rate is flat (0.92% to 0.88%) and heavy dislikers stay
24-25% of lists, yet one threshold fixed from weeks 13-17 rises from 0.67α to 0.80α with B (0.65α to 0.95α
with A). Within the same age, the harm-rate shift still predicts B's penalty (Spearman 0.44). This revises
F5: KuaiRand's missing penalty is not explained by its fresh model alone.
Evidence: `04_research/r9_model_ageing/outputs/penalty_summary.csv`, `auc_weekly.csv`, `fig_model_ageing.png`.

**F30. Retraining the harm model buys utility; recalibration keeps validity.** Under weekly plain CRC on
Yambda rec, retraining every 4 weeks (C) raises nDCG from 0.727 / 0.676 / 0.527 to 0.740 / 0.703 / 0.593
(25 / 50 / 75%), close to the never-ageing reference (0.741 / 0.708 / 0.616) and more than recency
weighting adds (+0.009 at 50%, F7). The mean risk (0.63-0.67α) and the share of weeks above α (0% on rec,
0-8% on organic in every arm) do not change. C's worst week is higher at 50% (0.95α against 0.77α).
Evidence: `04_research/r9_model_ageing/outputs/weekly_summary.csv`.

## R10: no refill (`04_research/r10_no_refill/`)

Setup: weekly redeployment as F7, same lists and scores. "No refill" takes the ranker's top 20 first and
then drops items below the threshold without moving lower-ranked items up, so the loss is monotone by
construction. Numbers at 50% reduction (realized risk / α, share of windows above α, nDCG@20).

**F31. No refill recovers CRC's monotonization margin with an exact guarantee and no cost at the best
threshold.** Plain CRC goes from 0.64α / 0.676 to 0.90α / 0.721 on Yambda rec (organic 0.492 to 0.553,
KuaiRand 0.312 to 0.416), the same utility as aggregate monotonization (0.718, F13), but with plain CRC's
finite-sample guarantee instead of an asymptotic one. The oracle is as good or better without refill (0.729
against 0.726 on Yambda rec, 0.532 against 0.457 on KuaiRand).
Evidence: `04_research/r10_no_refill/outputs/compare_summary.csv`, `fig_no_refill.png`.

**F32. Without the wasted margin, CRC's mean-only promise shows in single weeks, so the recommended recipe
depends on the promise.** No-refill CRC is above α in 24% of Yambda rec weeks (12% organic, 3% KuaiRand);
with recency weights 28 / 24 / 17%. Learn-then-Test barely gains from no refill (0.699 against 0.695).
A selection rule fixed before evaluation (finite-sample methods with no tuning window above α, highest
tuning nDCG) picks refill + recency CRC (F7). For a mean-only promise, no refill + plain CRC gives
+0.045 to +0.104 nDCG.
Evidence: same files, `outputs/recipe.txt`.

## R11: seeds and canonical build (`04_research/r11_seeds/`)

Setup: the Yambda recommender (harm model and ranker) retrained with five seeds (2026 = the existing,
"canonical" model, and 1-4); every Yambda analysis rerun on each seed. KuaiRand has no seed. Numbers are
"canonical (mean ± sd over seeds)".

**F33. Every conclusion holds in all five seeds; seed spreads are small on Yambda rec, larger on organic,
and the share of weeks above α is the least stable number.** Retraining seed 2026 on the laptop reproduces
the existing model bit for bit, so F1-F32 use one canonical build (R5 and R8 were rerun on it). On Yambda
rec the nDCG of CRC methods varies by sd ≤ 0.006 (recency CRC at 50%: 0.685, 0.687 ± 0.005), the drift
penalty at 12 weeks by 0.9-1.6 points (50%: +10.5, +9.4 ± 0.9% of α) and the margin parts by ≤ 0.02α.
On organic nDCG varies more (sd 0.013-0.02), and the canonical model, which has the best week-12
validation AUC of the five (0.817 against 0.807-0.815), sits 0.01-0.02 above the mean. Shares of weeks above
α move by up to 7-9 points: Rolling Risk Control 20% (28 ± 7%), no-refill CRC 24% (18 ± 5%), never
recalibrating at 75% 20% (29 ± 6%), heavy dislikers under one threshold 76% (82 ± 12%). With 25 served weeks a
canonical 0% has a 95% Wilson interval of [0, 13]%. F29-F30 hold in every seed: the never-ageing model's
12-week penalty is smaller than the frozen model's in all 15 seed-target pairs on rec and still above 0 in
all of them (ageing accounts for about a fifth of it at 25% and half at 75%), and retraining every 4 weeks
raises nDCG in every seed (+0.009 to +0.071).
Evidence: `04_research/r11_seeds/outputs/*_seeds.csv`, `report_tables.md`.

## R12: pipeline mismatch on Yambda (`04_research/r12_mismatch_yambda/`)

Setup: the journal (TORS) code builds calibration as the RecSys code does (lists ranked by the harm score,
replacements counted as unflagged, risk multiplied by w), checked in `external/risk-controlling-recommender-
systems`. Rebuilt on our Yambda sample with our canonical NCF scores (the authors' Yambda scores are not
released): weeks 13-42 pooled per user, 10 random 70/30 test/calibration splits stratified on the flag.

**F34. On Yambda the mismatch exists but its ordering part pushes the other way; only Replace's labelling
part causes misses.** Calibration lists ranked by the harm score are riskier than served lists (calibration /
test risk 1.32 on rec, against 1.09 built as served; organic 1.08 for both), so Remove with the released
construction misses no target on rec (organic: 1, by 1.5 pp). Counting replacements as unflagged makes
Replace miss reachable targets (rec: 4 of about 7, worst 12.6 pp; organic: all of about 2, worst 16 pp); the
journal's w = 1.2 removes none of them and w = 2 half on rec. Built as served with monotone CRC, nothing
reachable is missed. Without monotonization, calibration built as served misses 4 Remove targets on rec (by
at most 1.6 pp). F4's claim holds for KuaiRand; on Yambda the direction of the ordering effect depends on the
harm model.
Evidence: `04_research/r12_mismatch_yambda/outputs/mismatch_summary.csv`, `fig_mismatch_yambda.png`.

**F35. Our NCF harm model mostly ranks users, not items within a user.** Its flag AUC is 0.87 over all
Yambda rec pairs (weeks 13-42) but 0.52 within one user's candidates (organic: 0.79 and 0.53); the ranker
is slightly better within a user (0.54). A user's top 20 by harm score is close to a random 20 of their
candidates (0.81% flagged against 0.68% for the ranker's top 20). This is why F34's ordering effect points
the other way from KuaiRand, and why one global threshold filters heavy dislikers' lists much harder than
others' (F21).
Evidence: `04_research/r12_mismatch_yambda/outputs/within_user.csv`.

## R13: sample size (`04_research/r13_sample_size/`)

Setup: Yambda rec, canonical model, weekly redeployment as F7; each calibration week subsampled to n lists
(5 draws), served weeks evaluated on all lists, α fixed. n = 250, 500, 1,000, 1,900 and full (~2,400).

**F36. With more lists the finite-sample cushion vanishes but monotonization does not, so at platform
scale CRC's waste is mostly monotonization and drift is no longer hidden.** At 50% reduction the
finite-sample part of plain CRC's margin falls exactly as B/(n+1) (0.89α at 250 lists, 0.10α at full size;
0.002α at 100,000 lists by the formula), while per-list monotonization grows from 0.02α to 0.27α and is the
largest part from about 1,000 lists on. Recency weighting's gain over plain CRC shrinks from +0.26 nDCG
(250 lists) to +0.01 (full). Learn-then-Test certifies nothing below its floor log(1/δ)/α ≈ 514 lists and
beats plain CRC from about 1,900 lists (0.685 against 0.672). The 12-week drift penalty grows with n
(+0.4% of α at 250 lists, +9.2% at 1,000, +10.5% at full size), because with few lists the cushion already
empties the lists. Extrapolated: at platform scale the filter without refill (F31) and per-week methods
(F16) gain in value, and recency weighting loses it.
Evidence: `04_research/r13_sample_size/outputs/size_summary.csv`, `drift_summary.csv`, `fig_sample_size.png`.

## R14: review checks (`04_research/r14_review_checks/`)

**F37. The stratified sample makes the problem look easier than it is for the real user mix.** Our Yambda
sample has 25% of users in each reporting group; in the eligible population 69% never dislike and 5.9% are
heavy dislikers. Reweighting each list by its group (weights fixed in advance; unweighted it reproduces F5,
F7 and F12 exactly) keeps the direction of every conclusion but makes all of them harder: on Yambda rec at
50%, α falls from 0.0045 to 0.0015, the finite-sample part of the margin rises from 0.10α to 0.29α, plain CRC
gives 0.55α with 8% of weeks above α and nDCG 0.586 (oracle 0.684), recency CRC 0.67α with 16% of weeks
above α and 0.631, and the 12-week drift penalty is +17 / +15 / +11% of α at 25 / 50 / 75% (sample: +7.9 /
+10.5 / +15.7). On organic at 50% the population α (0.0008) is below CRC's finite-sample term, and plain CRC
removes almost everything (nDCG 0.05). Every number in F1-F36 describes the stratified sample.
Evidence: `04_research/r14_review_checks/outputs/group_population.csv`, `population_summary.csv`,
`population_penalty_margin.csv`.

**F38. The direction of the ordering bug is predicted by how well the harm score ranks items within a
user.** The authors' KuaiRand LightGCL score is weak overall (AUC 0.586) but almost all of its skill is
within users (0.572, against 0.521 for the ranker), so each user's top 20 by harm score is safer than by
the ranker (0.18% against 0.23% flagged) and released calibration sees less risk (0.89x, F4). Our Yambda NCF
score is the opposite (0.866 overall, 0.518 within users; F35), and released calibration sees more (1.32x,
F34).
Evidence: `04_research/r14_review_checks/outputs/kuairand_within_user.csv`.

**F39. The drift-penalty intervals hold when neighbouring weeks are allowed to be correlated.** A
moving-block bootstrap over calibration weeks (blocks of 4 and 8) gives intervals close to the original
i.i.d. ones (Yambda rec, 12 weeks, 50%: [+7.1, +14.3] against [+6.1, +14.8]), because the penalties of
neighbouring calibration weeks are hardly correlated (lag-1 autocorrelation -0.3 to +0.2 on rec). Every
interval that excluded 0 still does, including R9's never-ageing model (F29).
Evidence: `04_research/r14_review_checks/outputs/block_bootstrap.csv`.

**F40. A margin budget, margin divided by drift per week, predicts when a never-recalibrated threshold's
mean risk reaches α.** With the margin measured on the first 4 served weeks and the drift slope from the
separate paired design, it predicts no crossing within 25 weeks at 25% and 50% on Yambda rec (none observed)
and 15-26 weeks at 75% (observed trend: 17-22 weeks; rank agreement Spearman 0.94 over the 11 cases that
cross within 60 weeks). It is slightly late because the frozen threshold drifts about 1.5x faster than the
half-size measurement (consistent with F36), and single weeks break earlier (6-16 weeks) because weekly risk
fluctuates by about 0.1α. It links F5, F12, F19 and F36: drift spends CRC's margin, and as the finite-sample
part vanishes at scale the budget shrinks (extrapolated mean break at 75%: about 7-11 weeks). On organic the
drift slope is too small and noisy for the model to say much.
Evidence: `04_research/r14_review_checks/outputs/margin_budget.csv`.
