# R4: does the promise hold for every group of users?

**Question.** Our main method (weekly recency CRC, F7) promises the mean risk over all lists. Users differ
a lot, and harm is concentrated in heavy dislikers (F20). Does the promise hold within each group of
users, and what does it cost in list quality to make it hold for every group?

**Why we expect a problem.** In `03_temporal_drift/outputs/corrections_rows.csv` (recency CRC, Yambda rec,
50% reduction) the heavy dislikers (`>1` %) get 1.21α on average and are above α in 76% of weeks, while
the mean over all lists is 0.68α with no week above α.

**Status.** Done (run of 2026-11-05 on the real curves): F21-F23 in `FINDINGS.md`, report text below.
Optional follow-ups (two groups, longer window) not run.

## Run

```bash
python 04_research/r4_group_guarantees/01_group_crc.py   # ~1 min; outputs/group_{rows,summary}.csv
python 04_research/r4_group_guarantees/02_figure.py      # outputs/fig_groups.png
python 04_research/r4_group_guarantees/03_margin.py      # outputs/margin.csv (CRC's margin / α per group)
```

## Design

- **Groups:** a user's flag rate in weeks 0-12 (`03_temporal_drift/06_yambda_sample.py`): never (`0`),
  rare (`(0,0.3]` %), regular (`(0.3,1]` %), heavy (`>1` %); 2,500 users drawn per group. The sample is
  stratified, so "all users" weights the four groups about equally, not as in the full population.
- **Promise:** the same α for every group, α = (1 - ρ) × the unfiltered risk of the first window over all
  lists, ρ ∈ {25, 50, 75%} (as in `03_temporal_drift/10_corrections.py`).
- **Deployment:** at the end of window t, recency CRC on windows t-3..t (weights 0.5^age), served on t+1;
  served weeks 18-42. Remove strategy. KuaiRand has no user groups.

| Method | Threshold |
|---|---|
| `none` | no filter (each group's unfiltered risk) |
| `single` | one threshold from all lists (current main method, F7) |
| `group_own` | one CRC threshold per group, each group served with its own (CRC paper, Prop. 5) |
| `group_max` | the strictest of the group thresholds, for everyone (Prop. 5) |
| `oracle_group` | per group, the loosest threshold meeting α on the served week's own labels (utility ceiling) |

The per-group thresholds use `tcrc.crc.crc_index_by_group` (unit test in `tests/test_crc.py`).

`group_summary.csv` has one row per (dataset, ρ, method, group), with group `all` for every list of the
week, plus `empty_lists` (share of lists the filter empties) and `worst_group_share_above_alpha`.

## What to look for

1. **The problem:** under `single`, the heavy group's share of weeks above α (expected: most weeks).
2. **The fix:** under `group_own` and `group_max`, every group's share of weeks above α. Each group has
   about a quarter of the lists, so the thresholds are more cautious; check whether drift hits them harder.
3. **The cost:** nDCG per group and for all users. Expected: `group_own` costs little overall (light users
   gain, heavy users lose), `group_max` costs every group a lot.
4. **The heavy group's lists:** `empty_lists` and nDCG against `oracle_group` show how much protecting them
   costs them.

## Results (`outputs/`, run of 2026-11-05)

Yambda rec, 50% reduction; each cell is mean realized risk / α · weeks above α · nDCG@20.

| Method | never | rare | regular | heavy | all users |
|---|---|---|---|---|---|
| no filter | 0.29 · 0% · 0.776 | 0.33 · 0% · 0.765 | 0.88 · 16% · 0.761 | 6.31 · 100% · 0.726 | 1.95 · 100% · 0.757 |
| one threshold (current) | 0.29 · 0% · 0.776 | 0.33 · 0% · 0.765 | 0.87 · 16% · 0.756 | **1.23 · 68%** · 0.452 | 0.68 · 0% · 0.687 |
| own threshold per group | 0.29 · 0% · 0.775 | 0.33 · 0% · 0.765 | 0.60 · 0% · 0.614 | 0.64 · 0% · 0.306 | 0.47 · 0% · 0.614 |
| strictest for all | 0.28 · 0% · 0.774 | 0.32 · 0% · 0.751 | 0.55 · 0% · 0.583 | 0.17 · 0% · 0.124 | 0.33 · 0% · 0.557 |
| per-group oracle | 0.29 · 0% · 0.776 | 0.33 · 0% · 0.765 | 0.84 · 0% · 0.743 | 0.96 · 0% · 0.403 | 0.61 · 0% · 0.672 |

Yambda organic, 50%: one threshold 0.67 · 8% · 0.541 overall (regular 1.09 · 56%); own threshold per group
0.15 · 0% · 0.215 overall; per-group oracle 0.70 · 0% · 0.561. CRC's margin is 66-100% of α per group on
organic against 17-25% on rec (`margin.csv`), so per-group CRC must empty most lists there.

## Text for the report (draft)

**Does the promise hold for every user?** The promise CRC gives is about the average over all lists. Users
differ a lot, and harm is concentrated in a few of them (F20), so an average can be kept while some users
are let down. We grouped Yambda users by how often they disliked songs in the first 13 weeks (never, rare,
regular, heavy) and measured each group's risk under our weekly recalibration.

**The average hides the heavy dislikers.** At 50% reduction on Yambda rec, the average over all users stays
at 0.68α with no week above α, but heavy dislikers receive 1.23α and are above α in 68% of weeks. Light
users sit far below α and pull the average down.

**Protecting every group is cheap in principle.** CRC can give one threshold per group, each with its own
guarantee [Angelopoulos et al., Prop. 5]. With these thresholds every group stays below α in every week. An
oracle that sets each group's threshold exactly at α with hindsight shows what this protection really
costs: overall nDCG falls only from 0.687 to 0.672.

**CRC charges much more.** With CRC's per group thresholds overall nDCG falls to 0.614. CRC adds a safety
margin of about one over the number of calibration lists, and splitting users into four groups gives each
group a quarter of the data, so each threshold is far more cautious than needed. Regular users end at 0.60α
and heavy users at 0.64α, where about 0.85α and 0.95α would still be safe. On Yambda organic, which has half
as many lists and rarer harm, this margin takes up 66 to 100% of α in each group. CRC can then only keep the
promise by emptying most lists, and overall nDCG falls from 0.541 to 0.215. Giving everyone the strictest
group threshold is worse on both datasets.

So a promise per group is worth asking for, because the single promise systematically fails the users most
affected by unwanted recommendations. With rare harm, however, it needs either much more data per group or a
method that is less conservative than CRC.

**Figure Y.** Risk (left, relative to the promise α, red line; numbers give the share of weeks above α) and
list quality (right) per user group at 50% reduction. With one threshold for all users (blue), heavy
dislikers on Yambda rec are above the promise in 68% of weeks. A threshold per group (orange) protects every
group but lowers list quality, mostly for regular and heavy users; on Yambda organic the groups are too small
and most lists are emptied. The strictest threshold for everyone (red) costs the most.

