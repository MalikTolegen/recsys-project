# R4: does the promise hold for every group of users?

**Question.** Our main method (weekly recency CRC, F7) promises the mean risk over all lists. Users differ
a lot, and harm is concentrated in heavy dislikers (F20). Does the promise hold within each group of
users, and what does it cost in list quality to make it hold for every group?

**Why we expect a problem.** In `03_temporal_drift/outputs/corrections_rows.csv` (recency CRC, Yambda rec,
50% reduction) the heavy dislikers (`>1` %) get 1.21α on average and are above α in 76% of weeks, while
the mean over all lists is 0.68α with no week above α.

**Status.** Run on the real curves on 2026-11-05 (results below, F21-F22).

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

## Results (`outputs/`, run of 2026-11-05)

Served Yambda weeks 18-42; each cell is mean realized risk / α · weeks above α · nDCG@20
(`group_summary.csv`).

**Yambda rec, 50% reduction**

| Method | never | rare | regular | heavy | all users |
|---|---|---|---|---|---|
| no filter | 0.29 · 0% · 0.776 | 0.33 · 0% · 0.765 | 0.88 · 16% · 0.761 | 6.43 · 100% · 0.726 | 1.98 · 100% · 0.757 |
| one threshold (current) | 0.29 · 0% · 0.776 | 0.33 · 0% · 0.765 | 0.87 · 16% · 0.755 | **1.21 · 76% · 0.443** | 0.68 · 0% · 0.685 |
| own threshold per group | 0.29 · 0% · 0.773 | 0.33 · 0% · 0.765 | 0.60 · 4% · 0.606 | 0.65 · 4% · 0.301 | 0.47 · 0% · 0.610 |
| strictest for all | 0.28 · 0% · 0.772 | 0.30 · 0% · 0.736 | 0.54 · 0% · 0.565 | 0.17 · 0% · 0.119 | 0.33 · 0% · 0.546 |
| per-group oracle | 0.29 · 0% · 0.776 | 0.33 · 0% · 0.765 | 0.84 · 0% · 0.741 | 0.96 · 0% · 0.395 | 0.61 · 0% · 0.669 |

**Yambda organic, 50% reduction**

| Method | never | rare | regular | heavy | all users |
|---|---|---|---|---|---|
| one threshold (current) | 0.44 · 8% · 0.688 | 0.54 · 12% · 0.686 | **1.06 · 60% · 0.590** | 0.48 · 12% · 0.174 | 0.64 · 8% · 0.550 |
| own threshold per group | 0.08 · 0% · 0.176 | 0.30 · 0% · 0.533 | 0.22 · 0% · 0.150 | 0.08 · 0% · 0.038 | 0.19 · 0% · 0.252 |
| per-group oracle | 0.38 · 0% · 0.677 | 0.53 · 0% · 0.679 | 0.91 · 0% · 0.544 | 0.93 · 0% · 0.337 | 0.68 · 0% · 0.569 |

1. **One threshold keeps the promise on average, not for every group.** On Yambda rec the heavy dislikers
   get 1.21α and are above α in 76% of weeks at 50% reduction (1.73α and 100% of weeks at 25%). Which group
   fails depends on the target: at 75% it is the regular group (1.10α, 60% of weeks), and on Yambda organic
   at 50% it is the regular group too (1.06α, 60%).
2. **An own threshold per group fixes it on Yambda rec, at a cost paid by the risky groups.** Every group
   stays at 0-4% of weeks above α. Overall nDCG falls from 0.685 to 0.610, mostly in the heavy (0.443 →
   0.301) and regular groups (0.755 → 0.606); the never and rare groups lose nothing. The per-group oracle
   reaches 0.669, so a third of the cost is the price of the guarantee and the rest is CRC's margin (R2).
3. **The strictest threshold for everyone is never worth it.** It protects every group, but it costs all
   users 0.14 nDCG and gives the heavy group almost empty lists (nDCG 0.119).
4. **Per-group guarantees need enough lists per group.** Each group has a quarter of the lists, so CRC's
   finite-sample term B/(N_w + 1) grows from 5% to 17-25% of α on Yambda rec, and from 20% to 63-96% on
   Yambda organic (about 250-380 lists per group and week). There, per-group CRC filters almost everything,
   even for users who never dislike (nDCG 0.688 → 0.176), and fails completely at 75%. This is the same
   sample-size floor as F17.

## Text for the report (draft)

> One threshold for everyone keeps the promise on average, but not for the users who dislike most: on
> Yambda rec, heavy dislikers see 1.21α and exceed the promise in 76% of weeks. Calibrating one threshold
> per user group (CRC paper, Prop. 5) restores the promise for every group at a cost of 0.075 nDCG@20,
> borne by the heavy and regular groups. Per-group promises split the calibration data, so they need
> enough lists per group: with about 300 lists per group and week (Yambda organic) CRC's finite-sample
> term alone is close to α, and the per-group filter removes almost everything.

## Open

- Pool more weeks per group (R1) or use LTT (R6) where groups are large enough, to shrink the finite-sample
  term.
- A promise per group is also a fairness statement: report it next to the overall promise in the final
  results table.
