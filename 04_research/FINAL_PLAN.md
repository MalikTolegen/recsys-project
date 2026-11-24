# Final-phase plan (15 to 28 November 2026)

What we still do before the final report, why, and what we leave as future work. Written 2026-11-15 after
a review of the proposal, all findings (F1-F28) and the roadmap. The short version is in
[`ROADMAP.md`](ROADMAP.md); this file has the reasoning and the steps.

**Deadline: 28 November 2026** (final report and full project). **Experiment freeze: 23 November.** No new
results enter the report after the freeze; 24-27 November are for writing and checking numbers.

## 1. Where the project stands

Every question of the proposal has an answer:

| Question | Answer so far | Findings |
|---|---|---|
| Does the reference method reproduce, and is its calibration-test "shift" real? | It reproduces exactly; the shift is mostly a pipeline mismatch | F1-F4 |
| Does a threshold lose validity as it ages? | Yes, slowly: +8 to +16% of α after 12 weeks on Yambda | F5, F6 |
| Which recalibration keeps the promise at the lowest cost? | Weekly or monthly CRC with recency weights; no inflation; online control fails single weeks | F7, F10, F11, F18, F19, F28 |
| Why is CRC so conservative? | Per-list monotonization and the finite-sample term, because harm is rare | F9, F12, F13 |
| Can we promise more than the mean? | Per week, per group and per tail are possible when there are enough lists | F16, F17, F21-F26 |
| Can drift be measured and corrected? | No: the drift that matters is below the noise of a week | F14, F15, F20, F28 |

**Decision: we stop adding methods.** The comparison already covers plain, weighted and inflated CRC,
online control, two high-probability methods, adaptive windows, alarms, schedules, groups and tails.
One more method would add a table row, not an insight.

**What is weak is depth.** Five gaps could each draw a fair objection from a reader:

| Gap | Why it matters | Closed by |
|---|---|---|
| "The ageing harm model causes the drift penalty" is inferred from the KuaiRand contrast, never tested | It is the central explanation of F5, and KuaiRand differs from Yambda in many other ways | R9 |
| The report compares methods but never says "do this" | A project needs a positive result; our best fix is not in this repository | R10 |
| Every Yambda number comes from one trained model, and R4, R5 and R8 were run on rebuilt models that differ slightly | Differences of 0.01 nDCG or 4 points of "weeks above α" may be noise | R11 |
| The pipeline mismatch (F4) is shown on KuaiRand only | The inflation constants were introduced for Yambda in the journal version | R12 |
| All results use about 2,400 lists per week; a platform has millions | Half of our conservativeness story depends on sample size | R13 |

## 2. The five directions

All five run on a laptop CPU. Each gets its own folder under `04_research/` with a `README.md`, as R1-R8.
Owners are assigned in the roadmap table.

### R9. Is the ageing harm model the cause of the drift penalty?

- **Question.** On Yambda the drift penalty grows with a threshold's age (F5) while the frozen harm model
  loses accuracy (AUC 0.898 to 0.816). Is the model's age the cause, or does the data drift by itself?
- **Why.** The report and slides say "the ageing model is the likely cause". The only evidence is that
  KuaiRand, whose model was trained on a random split, shows no penalty. KuaiRand is another platform,
  another content type and only one month long. The clean test changes one thing on the same data.
- **Design.** Three harm models on Yambda, evaluated on the same lists:
  - *A, frozen* (what we have): trained on weeks 0-12.
  - *B, never ages*: trained on a random sample of (user, item) pairs from all 43 weeks, as the KuaiRand
    model was. Lists are built only from pairs the model did not train on.
  - *C, refreshed*: retrained every 4 weeks on all data up to that week.
  The ranker stays the frozen one in all arms, so only the harm model changes. Rerun
  `03_temporal_drift/09_temporal_validity.py` (drift penalty against age) for each arm.
- **What each outcome means.**
  - B has no penalty: the ageing model is the cause. The claim becomes a result.
  - B has the same penalty as A: the data itself drifts, and retraining the model would not help. The
    explanation in the report must change.
  - C against A answers a practical question: is it better to retrain the harm model or to recalibrate
    the threshold? If C removes the penalty, a platform that retrains monthly can recalibrate rarely.
- **Care.** Arm B must hold out the evaluated pairs, which thins the lists (lists need at least 20 first
  exposures). Use one hold-out split for all three arms so they are compared on identical lists, and
  report how many lists per week remain.
- **Cost.** Arm B: one training run (about 20 min). Arm C: about 8 runs (about 3 h). Reruns of step 09:
  minutes each.
- **Done when.** A figure like `fig_temporal.png` with three arms, a short table at h = 1 and h = 12, and
  one new finding.
- **Feeds.** Results section on calibration age; the "ageing model" sentences in abstract and summary.
- **Outcome (done 2026-11-17, F29-F30).** The second outcome, partly: with a model that never ages the
  12-week penalty on Yambda rec falls from +7.9 / +10.5 / +15.7% to +5.7 / +6.9 / +7.1% of α but stays
  above 0. The ageing model is a partial cause; the rest is drift in what the filter lets through.
  Arm C: retraining every 4 weeks adds +0.013 to +0.066 nDCG under weekly recalibration with unchanged
  validity. **For the final report:** replace "the ageing harm model is the likely cause" (progress
  report, slide 13) with "a partial cause", and add F30 as a practical recommendation. Details in
  [`r9_model_ageing/README.md`](r9_model_ageing/README.md).

### R10. A filter that needs no monotonization, and one recommended recipe

- **Question.** Can we recover the utility CRC loses to per-list monotonization (F12) with a serving rule
  whose loss is monotone by construction? And which full recipe should a platform use?
- **Why.** F12 shows three quarters of CRC's margin on Yambda rec is monotonization. It is needed because
  removing an item lets a lower-ranked one into the top 20. If the filter removes items *inside* the fixed
  top 20 and does not refill, a stricter threshold can only remove items, so the loss is monotone and CRC
  needs no monotonization. An earlier run in a private workspace (not in this repository) gave 0.90α and
  nDCG 0.719 against 0.64α and 0.676 on Yambda rec at 50%, close to the oracle's 0.726. That number must be
  reproduced here before it is cited.
- **Steps.**
  1. Add the no-refill rule to `src/tcrc/crc.py` (curves for "top 20, then filter") with a unit test that
     its loss curves are monotone for every list.
  2. Compare under weekly redeployment, on all three datasets and targets:
     refill + per-list monotonization (current), refill + aggregate monotonization (F13),
     no-refill + plain CRC, no-refill + recency weights, no-refill + Learn-then-Test.
  3. Report the price: no-refill lists are shorter. Report list size next to nDCG.
  4. Pick one recipe as "recommended". Fix the selection rule before looking at the evaluated weeks (use
     the tuning windows 14-17), otherwise the choice is tuned on test data.
- **Hypothesis.** No-refill removes the monotonization share of the margin (0.27α on Yambda rec) and keeps
  0% of weeks above α better than aggregate monotonization does (16% in F13), because its guarantee is
  exact, not asymptotic.
- **Cost.** No training. Curves rebuild in minutes.
- **Done when.** One table (methods × datasets), one finding, and a "recommended pipeline" paragraph.
- **Feeds.** Planned experiment 1 of the progress report; the positive result of the final report.
- **Outcome (done 2026-11-17, F31-F32).** First half confirmed: no refill gives plain CRC 0.90α and nDCG
  0.721 on Yambda rec at 50% (against 0.676) with an exact guarantee. The hypothesis is rejected: it is
  above α in 24% of weeks, like aggregate monotonization. The pre-registered recipe rule picks refill +
  recency CRC. **For the final report:** present the recipe as a choice by promise (mean only: no refill
  + plain CRC; no visible weekly misses: refill + recency CRC + retraining; per week: LTT). Details in
  [`r10_no_refill/README.md`](r10_no_refill/README.md).

### R11. Seeds, one canonical rebuild, and intervals

- **Question.** Do the main results hold across model seeds, and how wide are their intervals?
- **Why.** The progress report promises this under Robustness. Today every Yambda number comes from one
  trained harm model and one ranker. Training is not bit-identical across machines, so R4, R5 and R8 were
  run on models that differ slightly from the one behind F1-F22 (nDCG 0.687 against 0.685). The final
  report should not mix numbers from different models.
- **Steps.**
  1. Add a `--seed` argument to `03_temporal_drift/07_train_models.py`; train seeds 0-4 (harm model and
     ranker), each into its own folder under `data/processed/`.
  2. For each seed rerun steps 08-10 and the scripts behind every table and figure of the final report
     (R2 margin, R6, R4, R5, R8, plus R9 and R10 once they exist). Write to `outputs/seed_<k>/`.
  3. Report mean and standard deviation over seeds. For "share of weeks above α", add an interval over
     weeks (Wilson or a bootstrap over weeks), since one week is 4 points.
  4. **One machine produces every final number.** Record its name and the date in `LOG.md`.
- **Cost.** About 20 min of training per seed (two models), plus reruns; one night in total on one laptop.
  Training jobs must not overlap with R9's on the same machine.
- **Done when.** Every table in the final report has seed spreads, and no number comes from an older model.
- **Feeds.** All results tables. **This must finish before writing starts**, because it moves most numbers
  slightly.
- **Outcome (done 2026-11-18, F33).** Seed 2026 retrains bit for bit on the laptop, so the existing numbers
  are the canonical build; only R5 and R8 changed (F19: 20% instead of 32%). Seeds 1-4 confirm every
  conclusion. **For the final report:** take every Yambda number from
  [`r11_seeds/outputs/report_tables.md`](r11_seeds/outputs/report_tables.md) (canonical value with seed
  mean ± sd), and give Wilson intervals for shares of weeks above α.

### R12. Does the pipeline mismatch also appear on Yambda?

- **Question.** F4 shows on KuaiRand that calibration lists built as in the released code see only 0.89× the
  test risk. Does the same construction produce a gap on Yambda?
- **Why.** The journal version introduces the inflation constants on Yambda. If we claim "inflation was
  mostly fixing a pipeline artifact", we should show the artifact on the dataset where inflation was used.
- **Steps.**
  1. Read the authors' Yambda script in `external/` and confirm it builds calibration lists the same way
     as `ranker_kuairand.py` (ranked by the harm score; replacements counted as unflagged).
  2. Make a random interaction-level split of our Yambda sample, as the authors do. Build calibration
     lists both ways (released, and as served) with our NCF scores, as in
     `02_replication_detoni2025/04_pipeline_mismatch.py`.
  3. Report the calibration / test risk ratio and the number of missed targets for both.
- **Limit to state.** We use our NCF scores, not the authors' Yambda scores (not released). This tests the
  mechanism on Yambda, not their exact numbers.
- **Cost.** No training if the frozen models are reused on a random split of the scored pairs; otherwise one
  training run.
- **Done when.** A two-row table next to the KuaiRand one, and F4 extended or qualified.
- **Feeds.** Reproduction and audit section.
- **Outcome (done 2026-11-18, F34-F35).** The mechanism exists in the journal code, but on Yambda its
  ordering part makes calibration more conservative (1.32x), because our harm model ranks users rather
  than items within a user (within-user AUC 0.52). Replace's labelling part still causes misses, which
  w = 1.2 does not fix. **For the final report:** keep "mostly a pipeline mismatch" for KuaiRand; for
  Yambda say the replacement-labelling bug causes Replace's misses and the ordering effect depends on
  the harm model. Add F35 to the discussion. Details in
  [`r12_mismatch_yambda/README.md`](r12_mismatch_yambda/README.md).

### R13. How do the results change with sample size?

- **Question.** Which of our findings depend on having about 2,400 lists per week, and which would remain
  on a platform with millions?
- **Why.** The finite-sample term B/(n+1) is 10-37% of α for us and close to zero at platform scale. The
  sample-size floor of per-week guarantees (F17) also disappears. Monotonization is a bias, not noise, so
  it should *not* shrink with n. A reader will ask which conclusions survive; we can answer with a trend
  instead of a guess. (The direct test, a run on all users, is deferred: see D2.)
- **Steps.**
  1. Subsample each week's lists to n = 300, 600, 1,200 and 2,400 (several random draws each) on Yambda rec.
  2. At each n, recompute the margin decomposition (R2), plain and recency CRC, Learn-then-Test, and the
     drift penalty.
  3. Plot each quantity against n and against the formulas (B/(n+1); the floor log(1/δ)/α).
  4. State what the trend implies at 10^5 and 10^6 lists, and mark it clearly as extrapolation.
- **Hypotheses.** The finite-sample share falls as 1/n; the monotonization share stays flat; the gain of
  recency weighting over plain CRC shrinks with n; Learn-then-Test overtakes CRC once n passes its floor.
- **Cost.** No training.
- **Done when.** One figure (quantities against n) and one finding.
- **Feeds.** Conservativeness section and Limitations.
- **Outcome (done 2026-11-18, F36).** Confirmed: the finite-sample part follows B/(n+1) exactly, recency's
  gain shrinks with n, LTT overtakes CRC past its floor. Rejected: monotonization does not stay flat, it
  grows to about 0.27α and dominates from about 1,000 lists on. New: the drift penalty grows with n.
  **For the final report:** a short "what changes at platform scale" paragraph (no refill and per-week
  methods matter more, recency weighting less, drift is no longer absorbed), marked as extrapolation.
  Details in [`r13_sample_size/README.md`](r13_sample_size/README.md).

### R14. Review checks (added 2026-11-18, done, F37-F40)

A professor-style review of the whole project raised concerns that cheap analyses could settle before
the report. Results and what they change are in [`r14_review_checks/README.md`](r14_review_checks/README.md):
population weights (F37: every conclusion holds in direction, all get harder for the real user mix),
KuaiRand's within-user AUC (F38: explains the opposite bug directions), block bootstrap (F39: intervals
hold), margin budget (F40: one mechanism linking drift, margin and breaks).

**For the final report, from the review:**
- One central claim in the abstract: CRC's guarantee survives drift on average because of a margin of
  about a third of α (finite sample + monotonization), not because of robustness; drift spends that
  margin (F40), and at platform scale or for the real user mix (F36, F37) there is less of it.
- A revisions paragraph: what the progress report claimed versus the final evidence (F4, F5, F19).
- Mark each claim as guaranteed (theory), measured, or extrapolated.
- Effect sizes in user terms next to % of α (e.g. at the 50% target on Yambda rec, α = 0.45% of items, so
  +10% of α is 0.009 extra disliked songs per 20-song list: one per about 110 lists; for the population mix,
  α = 0.15%, one per about 330 lists).
- Limitations led by external validity: stratified sample (with F37's table), warm items and existing users
  only (drift is a lower bound), lists built from logged exposures, full feedback assumed (censoring), the
  dislike-to-listen matching, KuaiRand-Harm's selection on future flags.

## 3. Schedule

| Dates | Work |
|---|---|
| 15-18 Nov | R9 (ageing test, then the refreshed arm); R10 (no-refill filter, recipe) |
| 16-19 Nov | R11 (seeds, canonical rebuild, intervals) |
| 18-20 Nov | R12 (mismatch on Yambda); R13 (sample-size trend) |
| 21-22 Nov | Buffer. Optional: D2-lite (30,000 users) or D1 on a free hosted GPU |
| **23 Nov** | **Experiment freeze** |
| 24-26 Nov | Final report, figures, slides |
| 27 Nov | Read-through; check every number against `outputs/` |
| 28 Nov | Submit |

If time runs short, cut in this order: R13, R12. R9, R10 and R11 are not optional.

After a direction finishes: add its finding to `FINDINGS.md`, set its status in `ROADMAP.md`, and add a
dated entry to `LOG.md`.

## 4. Deferred: future work and limitations

We decided on 2026-11-15 not to use a GPU for this project. The items below are out of scope for the final
report. Each should appear in its Limitations or Future work section, with the reason.

### D1. A second harm model (LightGCL) on Yambda

- **Why it matters.** The authors use graph models (LightGCL and others); we use NCF on Yambda. A reader
  may ask whether the drift penalty and the margin decomposition are specific to NCF.
- **Why deferred.** On a 4-core CPU, LightGCL needs 12-25 s per training step on our sample (four
  full-graph sparse products per step), which is days per epoch.
- **How to do it.** Train LightGCL on weeks 0-12 of the 10,000-user sample on one GPU with 16-24 GB,
  export scores in the format of `07_train_models.py`, and rerun steps 08-10. `src/tcrc/models.py` has a
  wrapper to start from. A free hosted GPU may be enough; untested.
- **What we expect.** A better harm model lowers the cost in nDCG at every target. Drift should remain,
  since any frozen model ages; how fast is the open question.
- **In the report.** "Yambda results use one model family (NCF); R11 covers seeds, not architectures."

### D2. A run on all users

- **Why it matters.** It is the direct test of R13: with about ten times more lists per week, the
  finite-sample term and the sample-size floors almost vanish.
- **Why deferred.** Training and scoring on all 98,824 users (134.5M pairs) does not fit a 16 GB laptop in
  reasonable time.
- **How to do it.** Drop the 10,000-user sampling in `06_yambda_sample.py` (keep the eligibility rules),
  train on a GPU or a large-memory machine, rebuild the curves in chunks. A 30,000-user version (D2-lite)
  may fit a laptop: about one hour of training.
- **In the report.** "Sample-size effects are extrapolated from subsamples (R13), not measured at scale."

### D3. Self-censored feedback

- **Why it matters.** We assume every flag is known at recalibration. A deployed filter only sees flags on
  the items it shows, so each recalibration works on censored data. The proposal lists this as an extension.
- **Status.** Studied in an earlier private workspace (recalibration with a small share of unfiltered
  lists, with a validity proof and experiments), but not ported: on 2026-10-17 the team narrowed the scope
  to temporal drift.
- **Why deferred.** It is a second storyline and would not fit the page limit next to the drift results.
- **In the report.** Stated as the main limitation of the offline replay, as in the progress report.

### D4. Rerun of the authors' other seven configurations

- **Why it matters.** F1 reruns one of eight (model, strategy) combinations. The other seven are analysed
  from the authors' committed result files, not rerun.
- **Why deferred.** About 80 minutes per combination on a laptop (about 10 hours in total) and it changes
  no conclusion.
- **How to do it.** `02_replication_detoni2025/01_run_authors_experiment.sh` with `MODELS` and `METHODS`
  set; it is resumable. Can run overnight if a machine is free after the freeze items.

### D5. A third dataset

- **Why it matters.** Real model ageing is observed on one dataset (Yambda); KuaiRand is one month long.
- **Why deferred.** It needs a public log with timestamps, explicit negative feedback and several months of
  data, plus the full preprocessing pipeline. We found no second dataset that qualifies.
