# R8: recalibrate on alarm instead of every week

**Question.** Weekly recency-weighted CRC keeps the promise with the best utility (F7), but it
recalibrates every week. Can a drift alarm decide *when* to recalibrate, with fewer recalibrations and
no loss in validity or utility?

## Run

```bash
python 04_research/r8_alarm/01_alarm_recalibration.py   # ~1-2 min; outputs/alarm_{rows,summary}.csv
python 04_research/r8_alarm/02_figure.py                # outputs/fig_alarm.png
python 04_research/r8_alarm/03_timeline.py              # outputs/fig_alarm_timeline.png (when the alarm fires)
python 04_research/r8_alarm/04_check_concentration.py   # outputs/concentration.csv (is harm concentrated?)
```

## Design

Same setup as `03_temporal_drift/10_corrections.py` (weekly redeployment, Remove, Yambda served weeks
18-42, KuaiRand windows 2-7, α = (1 - ρ) × first-window risk). Every recalibration uses recency CRC on
the last 4 windows with weights 0.5^age (R1), so the methods differ **only in their schedule**:

| Method | Recalibrates when |
|---|---|
| `weekly_crc`, `weekly_recency` | every week (F7 baselines) |
| `frozen` | never after the first deployment |
| `every_m2`, `every_m4` | every 2 or 4 weeks (a fixed budget to compare alarms against) |
| `alarm_harm_c{0.1,0.2,0.3}` | the unfiltered harm rate of the last week differs from the calibration windows' by more than c (relative, either direction) |
| `alarm_risk_k{0.8,0.9,1}` | a week-level change detector (Shiryaev-Roberts e-detector) on the served lists' losses at the deployed threshold rejects "risk ≤ k · α" (false alarm over the whole horizon ≤ 0.1) |
| `ref_s*` | not a schedule: recency CRC every week at s · α, to draw the weekly risk-utility curve |

The risk alarm is `tcrc.highprob.RiskDetector` (unit test in `tests/test_crc.py`). It starts a new bet
every week and sums them, so a rise after many safe weeks is not diluted; its bets are sized for risk
rises of 10% to 100% and mixed. The first version (`exceed_alarm`) pooled every week since the last
recalibration and never fired on the real data. With k < 1 the alarm fires while some margin is left. c and k are fixed in advance and reported as a sensitivity analysis, not tuned
on the evaluation weeks (as decided for ρ in R1).

`alarm_summary.csv` adds three columns to the usual ones: `recal_rate` (share of served weeks preceded by
a recalibration), `mean_age` (weeks since the threshold in use was calibrated) and `ndcg_vs_ref` (nDCG
minus the weekly curve's nDCG at the same mean risk; above 0 means better lists than weekly
recalibration at equal risk, about 0 means the schedule only spent margin).

## Results (`outputs/`)

50% reduction; each cell is mean realized risk / α · weeks above α · nDCG@20 · weeks recalibrated.

| Method | Yambda rec | Yambda organic | KuaiRand |
|---|---|---|---|
| recency CRC every week | 0.68 · 0% · 0.687 · 96% | 0.67 · 8% · 0.541 · 96% | 0.70 · 2% · 0.361 · 83% |
| every 4 weeks | 0.70 · 0% · 0.690 · 24% | 0.67 · 8% · 0.547 · 24% | 0.68 · 2% · 0.351 · 17% |
| harm alarm, c = 0.1 | 0.69 · 0% · 0.688 · 44% | 0.67 · 8% · 0.547 · 56% | 0.70 · 2% · 0.359 · 57% |
| risk alarm, k = 0.8 | 0.75 · 0% · 0.701 · 0% | 0.65 · 4% · 0.547 · 0% | 0.63 · 0% · 0.335 · 0% |
| never (frozen) | 0.75 · 0% · 0.701 · 0% | 0.65 · 4% · 0.547 · 0% | 0.63 · 0% · 0.335 · 0% |

At 50% no schedule breaks the promise on Yambda rec, so the risk alarm correctly stays quiet. The one
setting where waiting breaks it is Yambda rec at 75% (frozen above α in 32% of weeks here, 20% on the main build used in the report; every 4 weeks 0%;
risk alarm k = 0.8 16%, firing at the end of week 38). See `fig_alarm_timeline.png`.

## Addendum: schedules for the per-week method (LTT)

`05_ltt_schedules.py` (`outputs/ltt_schedule_{rows,summary}.csv`, ~3 min) repeats the schedule comparison
with Learn-then-Test on the raw loss (R6, δ = 0.1) instead of recency CRC. Yambda rec only: on Yambda
organic and KuaiRand LTT needs more lists than a week has (F17). Each cell is mean realized risk / α ·
weeks above α · nDCG@20 · weeks recalibrated.

| Schedule | 25% | 50% | 75% |
|---|---|---|---|
| every week | 0.79 · 4% · 0.740 · 96% | 0.74 · 4% · 0.695 · 96% | 0.52 · 0% · 0.496 · 96% |
| every 2 weeks | 0.79 · 4% · 0.740 · 48% | 0.77 · 8% · 0.698 · 48% | 0.53 · 0% · 0.495 · 48% |
| every 4 weeks | 0.80 · 4% · 0.740 · 24% | 0.78 · **12%** · 0.699 · 24% | 0.53 · 0% · 0.491 · 24% |
| never (frozen) | 0.81 · 0% · 0.743 · 0% | 0.93 · **24%** · 0.721 · 0% | 0.73 · **16%** · 0.572 · 0% |
| risk alarm, k = 0.8 | = frozen (no alarm) | 0.82 · 8% · 0.702 · 4% | = frozen (no alarm) |
| risk alarm, k = 1 | = frozen | = frozen | = frozen |
| every week, last 4 weeks pooled | 0.90 · 16% · 0.748 · 96% | 0.93 · 24% · 0.720 · 96% | 0.89 · 32% · 0.609 · 96% |
| every week, all past weeks | 0.96 · 32% · 0.751 · 96% | 1.01 · 44% · 0.728 · 96% | 1.05 · 48% · 0.644 · 96% |

1. **A monthly schedule is not enough for LTT.** At 50% reduction it puts 12% of weeks above α, more than
   LTT's own δ = 0.1, against 4% when recalibrated weekly. LTT keeps less margin than CRC, so it has less
   to absorb drift with (compare F19).
2. **The risk alarm helps a little where it fires.** With k = 0.8 at 50% it fires once and gives 8% of
   weeks above α with one recalibration, between monthly and weekly. Elsewhere it never fires (F20).
3. **Pooling past weeks breaks the per-week promise** (16-48% of weeks above α), as in R6 (F17).
4. LTT's bets depend on the order of the lists, so weekly numbers differ slightly from R6 (another random
   order): 4% of weeks above α at 50% here, 0% in R6.

**Recommendation.** Recalibrate CRC monthly (F19), but recalibrate LTT weekly.
