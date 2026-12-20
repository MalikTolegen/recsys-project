# R5: promise the share of bad lists, not the mean risk

**Question.** The promises in R1-R4 are about the mean risk. Harm is very unevenly spread: on Yambda rec
without a filter only 7.1% of lists contain any flagged item, and the 1% worst lists hold half of all flags,
about 9 of 20 items (`r8_alarm/outputs/concentration.csv`). Does the mean promise also keep the number of
bad lists down, and what does it cost to promise that directly?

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

## Results (`outputs/`)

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
