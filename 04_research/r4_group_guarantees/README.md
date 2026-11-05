# R4: does the promise hold for every group of users?

**Question.** Our main method (weekly recency CRC, F7) promises the mean risk over all lists. Users differ
a lot, and harm is concentrated in heavy dislikers (F20). Does the promise hold within each group of
users, and what does it cost in list quality to make it hold for every group?

**Why we expect a problem.** In `03_temporal_drift/outputs/corrections_rows.csv` (recency CRC, Yambda rec,
50% reduction) the heavy dislikers (`>1` %) get 1.21α on average and are above α in 76% of weeks, while
the mean over all lists is 0.68α with no week above α.

**Status.** Code written and smoke-tested on synthetic curves with four groups. **Not yet run on the real
curves.**

## Run

```bash
python 04_research/r4_group_guarantees/01_group_crc.py   # ~1 min; outputs/group_{rows,summary}.csv
python 04_research/r4_group_guarantees/02_figure.py      # outputs/fig_groups.png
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
