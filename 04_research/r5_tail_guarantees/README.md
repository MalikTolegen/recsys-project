# R5: promise the share of bad lists, not the mean risk

**Question.** Every promise so far is about the mean risk. Harm is very unevenly spread: on Yambda rec
without a filter only 7.1% of lists contain any flagged item, and the 1% worst lists hold half of all flags,
about 9 of 20 items (`r8_alarm/outputs/concentration.csv`). Does the mean promise also keep the number of
bad lists down, and what does it cost to promise that directly?

**Status.** Code written and smoke-tested on synthetic curves. **Not yet run on the real curves.**

## Run

```bash
python 04_research/r5_tail_guarantees/01_tail_crc.py   # ~2 min; outputs/tail_{rows,summary}.csv
python 04_research/r5_tail_guarantees/02_figure.py     # outputs/fig_tail.png (m = 1)
python 04_research/r5_tail_guarantees/02_figure.py 0   # outputs/fig_tail_m0.png; also 2
```

## Design

- **Bad list:** more than m flagged items of k = 20, m ∈ {0, 1, 2}. Not "more than α": α is far below one
  item in 20 (5%), so that would mean "any flagged item".
- **Tail promise:** share of bad lists ≤ β_m, with β_m = (1 - ρ) × the unfiltered share of bad lists in the
  first window, ρ ∈ {25, 50, 75%} (the same reductions as for α).
- **Method:** CRC on the 0/1 loss 1{list bad at m} (`tcrc.crc.bad_list_loss`, unit test in `tests/`)
  controls the expected share of bad lists (CRC paper, Prop. 4 style). Its margin B/(W+1) is compared
  with β, which is about ten times larger than α, so the data problem of R4 (F23) should not appear.
- **Deployment:** recency CRC on windows t-3..t, served on t+1, as in F7. Remove. Yambda served weeks
  18-42, KuaiRand windows 2-7 (runs 0-9).

| Method | Threshold |
|---|---|
| `none` | no filter |
| `mean` | CRC on the mean loss at α (current main method, F7) |
| `tail_m{m}` | CRC on the tail loss at β_m |
| `both_m{m}` | the stricter of `mean` and `tail_m{m}` (keeps both promises) |
| `oracle_m{m}` | loosest threshold meeting β_m on the served week's own labels (utility ceiling) |

Every method is scored on both promises. `tail_summary.csv` columns: `bad_m{m}_over_beta` and
`weeks_bad_m{m}_above_beta` (tail promise), `mean_risk_over_alpha` and `weeks_mean_above_alpha` (mean
promise), `ndcg`, `empty_lists`, `heavy_bad_m{m}` (Yambda heavy group, R4), `margin_over_beta_m1`.

## What to look for

1. **The problem:** under `mean`, is the share of bad lists above β_m (`bad_m*_over_beta` > 1)?
   If the mean promise already keeps it below β, the tail promise adds nothing at this level.
2. **The fix:** `tail_m{m}` keeps `weeks_bad_m{m}_above_beta` low, despite drift.
3. **The cost:** nDCG of `tail_m{m}` and `both_m{m}` against `mean`, and the gap to `oracle_m{m}`.
4. **No R4 collapse:** `margin_over_beta_m1` small and `empty_lists` low, also on Yambda organic.
5. **Who the bad lists belong to:** `heavy_bad_m{m}` against the overall share.
