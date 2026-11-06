# R5: promise the share of bad lists, not the mean risk

**Question.** Every promise so far is about the mean risk. Harm is very unevenly spread: on Yambda rec
without a filter only 7.1% of lists contain any flagged item, and the 1% worst lists hold half of all flags,
about 9 of 20 items (`r8_alarm/outputs/concentration.csv`). Does the mean promise also keep the number of
bad lists down, and what does it cost to promise that directly?

**Status.** Done (run of 2026-11-06 on the real curves): F24-F26 in `FINDINGS.md`, report text below.
Run on Lourenco's machine: its rebuilt Yambda model differs slightly from the one behind F1-F22, so the
mean promise reads nDCG 0.687 here against 0.685 in R4 (KuaiRand is identical).

## Run

```bash
python 04_research/r5_tail_guarantees/01_tail_crc.py   # ~2 min; outputs/tail_{rows,summary}.csv
python 04_research/r5_tail_guarantees/02_figure.py     # outputs/fig_tail.png (m = 1)
python 04_research/r5_tail_guarantees/02_figure.py 0   # outputs/fig_tail_m0.png; also 2
python 04_research/r5_tail_guarantees/03_figure_by_m.py # outputs/fig_tail_by_m.png (report figure, Yambda rec)
python 04_research/r5_tail_guarantees/03_figure_by_m.py kuairand   # same for another dataset
```

## Design

- **Bad list:** more than m flagged items of k = 20, m ∈ {0, 1, 2}. Not "more than α": α is far below one
  item in 20 (5%), so that would mean "any flagged item".
- **Tail promise:** share of bad lists ≤ β_m, with β_m = (1 - ρ) × the unfiltered share of bad lists in the
  first window, ρ ∈ {25, 50, 75%} (the same reductions as for α).
- **Method:** CRC on the 0/1 loss 1{list bad at m} (`tcrc.crc.bad_list_loss`, unit test in `tests/`)
  controls the expected share of bad lists (CRC paper, Prop. 4 style). Its margin B/(W+1) is compared
  with β, which is about ten times larger than α, so the data problem of R4 (F22) should not appear.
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

## Results (`outputs/`, run of 2026-11-06)

50% reduction; each cell is bad lists / β · weeks above β · mean risk / α · weeks above α · nDCG@20.

| Yambda rec | m = 0 (1 or more) | m = 1 (2 or more) | m = 2 (3 or more) |
|---|---|---|---|
| mean promise | **1.18 · 100%** · 0.68 · 0% · 0.687 | 0.67 · 0% · 0.68 · 0% · 0.687 | 0.41 · 0% · 0.68 · 0% · 0.687 |
| tail promise | 0.73 · 0% · 0.41 · 0% · 0.600 | 0.69 · 0% · 0.69 · 0% · 0.687 | 0.68 · 0% · **0.95 · 36%** · 0.723 |

| m = 2 | Yambda rec | Yambda organic | KuaiRand |
|---|---|---|---|
| mean promise | 0.41 · 0% · 0.68 · 0% · 0.687 | 0.51 · 12% · 0.67 · 8% · 0.541 | 0.25 · 2% · 0.70 · 2% · 0.361 |
| tail promise | 0.68 · 0% · 0.95 · 36% · 0.723 | 0.78 · 28% · 0.87 · 32% · 0.596 | 0.64 · 18% · 1.24 · 70% · 0.527 |

CRC's margin / β at m = 1: 1.5% (rec), 6.6% (organic), 8.6% (KuaiRand). β corresponds to about 35 / 8 / 7
bad lists per week at m = 1.

## Text for the report (draft)

**Does the promise protect the users with the worst lists?** The promises so far concern the average share
of disliked items. Harm is very uneven: on Yambda rec without a filter only 7% of lists contain any disliked
song, and the 1% worst lists hold half of all dislikes. We therefore also tested a promise about the worst
lists: "at most β of users receive a list with more than m disliked songs out of 20", for m = 0 (any disliked
song), 1 and 2. CRC controls this share directly when each list's loss is 1 if it is bad and 0 otherwise
[Angelopoulos et al.]. We set β so that the promise halves the share of bad lists, as α halves the mean.

**The mean promise misses users who see any disliked song.** With the mean promise, the share of Yambda rec
users who see at least one disliked song is 18% above the halved target in every week. Promising this share
directly keeps it below target in every week, at a cost of 0.09 nDCG.

**Against very bad lists it is stricter than needed.** Lists with two or more disliked songs are already at
half to two thirds of the target, and lists with three or more at a quarter to a half. A promise on those
lists alone would keep much better lists (nDCG on KuaiRand 0.53 against 0.36), but then the average share of
disliked items rises above α in many weeks. The two promises protect different things and neither implies
the other. The reason is again that dislikes cluster: the mean promise mostly cleans up the few lists full of
disliked songs, half of which belong to the heaviest dislikers, and leaves the many lists with a single one.

**No shortage of data on average, but noisy weeks.** Because β is about ten times larger than α, CRC's
safety margin is small next to it (2 to 9% of β) and lists are not emptied, unlike the per group promise.
The promise holds on average, but on the smaller datasets β amounts to only about 8 bad lists a week, so the
weekly share varies by chance and exceeds β in about a quarter of weeks.

A platform therefore has to say which promise it means: an average share of unwanted items, or the number of
users who see them. Promising the average does not protect the users who see a disliked item at all.

**Figure Z.** Yambda rec, 50% reduction. Left: share of bad lists relative to the tail promise β (red line),
for three definitions of a bad list. Middle: mean risk relative to α. Right: list quality. Numbers give the
share of weeks above the line. The mean promise (blue) leaves too many lists with any disliked song (m = 0)
but more than halves the very bad lists (m = 2). The tail promise (orange) fixes the first at a cost in list
quality; for the second it keeps better lists but lets the mean risk rise.

