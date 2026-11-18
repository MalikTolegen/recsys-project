# R12: does the pipeline mismatch (F4) also appear on Yambda?

**Question.** F4 shows on KuaiRand that calibration lists built as in the released code see only 0.89× the
test risk, and that building them like served lists removes the misses the papers corrected with
inflation. The journal version introduces those inflation constants on Yambda. Does the same mechanism
appear there?

**Status.** Done 2026-11-18: F34-F35 in `FINDINGS.md`. **It qualifies F4:** the mismatch exists in the
journal code, but on Yambda (with our harm model) its ordering part makes calibration *more* conservative,
not less. Only the Replace part, counting replacements as unflagged, causes misses there.

## Run

```bash
python 04_research/r12_mismatch_yambda/01_mismatch.py      # ~35 min: rec and organic, 10 random splits
python 04_research/r12_mismatch_yambda/02_figure.py        # outputs/fig_mismatch_yambda.png
python 04_research/r12_mismatch_yambda/03_within_user.py   # ~2 min: outputs/within_user.csv
```

## Step 1: the journal code builds calibration the same way

In `external/risk-controlling-recommender-systems` (the TORS code, used for Yambda):

- calibration lists are ranked by the harm score: `src/calibration.py`, `process_gammas`, line 152
  (`argsort(-predictions)` with the harm scores passed as `predictions`, `ranker.py` line 289);
- served lists are ranked by the ranker: `src/utils.py`, lines 147 and 310;
- replacements count as unflagged in calibration (`calibration.py` line 112) but carry their second-view
  flag when served (`utils.py` line 221);
- the calibration risk is multiplied by `weight_calibration` (`calibration.py` line 168; w = 1.2 in their
  Yambda runs);
- interactions are split at random, 70/30 test/calibration, stratified on the flag (`ranker.py` line 149).

## Step 2: the mechanism on Yambda

The authors' Yambda scores are not released, so we use our frozen NCF scores (canonical seed). This tests
the mechanism on Yambda, not their exact numbers.

- **Candidates:** first exposures on warm items in weeks 13-42 (outside the model's training weeks), rec or
  organic, pooled over weeks per user (a random split ignores time).
- **Split:** 10 random 70/30 test/calibration splits stratified on the flag; users need ≥ 20 pairs on both
  sides, so the same users are in both, as in the released code.
- **Safe pool (Replace):** the user's prefix pairs not flagged, played share > 0.9 and seen again; outcome =
  second-view flag (as `03_temporal_drift/08`).
- **Variants:** as `02_replication_detoni2025/04_pipeline_mismatch.py` (released / built as served /
  built as served + monotone CRC), plus the released construction with w = 1.2 and w = 2.

## Results

Targets missed on average over 10 splits (of 24; for Replace only the targets a threshold can reach),
with the calibration / test ratio of unfiltered risk:

| | Yambda rec | Yambda organic |
|---|---|---|
| Calibration / test risk: released | **1.32** | 1.08 |
| Calibration / test risk: built as served | 1.09 | 1.08 |
| Remove, released (w = 1) | 0 | 1 (worst 1.5 pp) |
| Remove, built as served, no monotonization | 4 (worst 1.6 pp) | 1 (worst 2.1 pp) |
| Remove, built as served + monotone CRC | **0** | **0** |
| Replace, released (w = 1) | 4 of ~7 reachable (worst 12.6 pp) | all ~2 reachable (worst 16 pp) |
| Replace, released, w = 1.2 / w = 2 | 4 / 2 (worst 10.5 / 7.2 pp) | all / all |
| Replace, built as served (± monotone) | **0** | **0** |

(KuaiRand, F4: calibration / test 0.89 released, 1.07 built as served; Replace misses 9 → 1.)

- **The ordering part reverses direction on Yambda.** Ranking calibration lists by the harm score gives
  *riskier* lists than the ranker's top 20 (1.32× on rec), so for Remove the released calibration is
  conservative. On KuaiRand it was the other way.
- **Why: our harm model ranks users, not items within a user** (`within_user.csv`). Its AUC is 0.87
  over all pairs but 0.52 within one user's candidates (rec; organic 0.79 / 0.53). The ranker is slightly
  better within a user (0.54). So a user's top 20 by harm score is close to a random 20 of their candidates
  (0.81% flagged), riskier than the ranker's top 20 (0.68%). Which way the ordering bug pushes depends on
  the harm model, so it cannot be predicted for the authors' unreleased Yambda scores.
- **The replacement part causes misses on Yambda too.** Counting replacements as unflagged makes Replace
  miss reachable targets by up to 12.6 points on rec and 16 on organic. The journal's w = 1.2 removes none
  of these misses; w = 2 removes half on rec. Built as served, Replace misses nothing it can reach.
- **The selection rule matters as well.** Without monotonization, calibration built as served misses 4
  Remove targets on rec (by at most 1.6 points); with monotone CRC it misses none (as F4 on KuaiRand).
- Replace can reach at most a 33% (rec) / 11% (organic) reduction here, lower than F27's 50% / 27%,
  because this safe pool holds only prefix-period items.

## What this changes

- F4 stays as stated for KuaiRand. The general sentence "the reported shift is mostly a pipeline
  mismatch" must be narrowed for Yambda: there, our reconstruction shows the replacement-labelling bug
  (Replace), not the ordering bug, as the source of misses, and w = 1.2 does not fix it.
- F35 (harm score mostly ranks users) also explains F21: one global threshold filters heavy dislikers'
  lists much harder than others'.

## Limits

- Our NCF scores, not the authors' (not released). One canonical seed.
- Yambda lists pooled over 30 weeks per user are long (median 130 calibration pairs), so the two
  orderings differ more than on KuaiRand.
