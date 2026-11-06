# Open issue: Replace cannot reach 50% and 75% reductions on Yambda

**Question.** In `03_temporal_drift/outputs/corrections_summary.csv`, Replace on Yambda misses the 50%
and 75% targets for every method, even the oracle (realized risk 1.0-3.2α). Why?

## Run

```bash
python 04_research/replace_floor/01_replace_floor.py   # seconds; outputs/replace_floor.csv
```

## Answer: the "safe" replacement items are not safe

Replace fills each slot the filter frees with one of the user's safe items: a track consumed earlier,
not flagged, played past a cutoff, and shown again. Its outcome is the flag on that second exposure
(`03_temporal_drift/08_build_curves.py`). On Yambda these second exposures are disliked too, so a list
made only of safe items still carries risk. No threshold can push risk below that floor, and CRC
falls back to its strictest threshold.

Averages over all windows (`replace_floor.csv`):

| Dataset | Dislike rate, candidates | Dislike rate, safe items | Lowest reachable risk / first-window risk | Largest reachable reduction |
|---|---|---|---|---|
| Yambda rec | 0.89% | 0.45% | 0.50 (above 0.5 in 53% of weeks) | **50%** |
| Yambda organic | 0.40% | 0.36% | 0.73 (above 0.5 in every week) | **27%** |
| KuaiRand | 0.25% | ≈ 0% | 0.006 | 99% |

- **Yambda rec:** the 50% target sits exactly on the floor, so even the oracle is above α in about half
  of the weeks (1.0α on average); 75% is unreachable (2.0α).
- **Yambda organic:** re-shown tracks are almost as likely to be disliked as new ones, so only about a
  27% reduction is reachable; 50% and 75% give 1.6α and 3.2α.
- **KuaiRand:** re-shown safe items are essentially never flagged, so Replace can reach any target.
  Lists there have about 6 safe items on average, so at strict thresholds Replace partly empties lists.

This is a property of the data and of the safe-item rule, not of calibration or drift: the floor
shows up in every window, with the oracle too. The papers' Replace strategy assumes that previously
enjoyed items are safe (TORS, Property 1); on Yambda that assumption fails.

**Consequence for our results.** Every Replace result on Yambda at 50% or 75% is infeasible by
construction and should not be read as a calibration failure. The temporal findings (F5-F23) use
Remove, or report Replace only where the target is reachable.
