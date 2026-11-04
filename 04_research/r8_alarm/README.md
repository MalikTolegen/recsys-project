# R8: recalibrate on alarm instead of every week

**Question.** Weekly recency-weighted CRC keeps the promise with the best utility (F7), but it
recalibrates every week. Can a drift alarm decide *when* to recalibrate, with fewer recalibrations and
no loss in validity or utility? This is the "adaptive method that corrects for measured drift" of the
proposal. F15 says the harm-rate shift predicts the drift penalty, so it is the natural signal.

**Status.** First real run on 2026-11-04 (see LOG): the first risk alarm never fired, so it was
replaced by a week-level change detector and a matched-risk reference was added. Second run done the
same day; results in LOG, findings not written up yet.

## Run

```bash
python 04_research/r8_alarm/01_alarm_recalibration.py   # ~1-2 min; outputs/alarm_{rows,summary}.csv
python 04_research/r8_alarm/02_figure.py                # outputs/fig_alarm.png
python 04_research/r8_alarm/03_timeline.py              # outputs/fig_alarm_timeline.png (when the alarm fires)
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

## What to look for

1. **Does any alarm match `weekly_recency`** (mean risk / α, share of weeks above α, nDCG) with a much lower
   `recal_rate`? If yes, that is the result: recalibration can be event-driven.
2. **Alarm vs fixed schedule at the same budget.** If `every_m4` does as well as an alarm with a similar
   `recal_rate`, the alarm adds nothing beyond "recalibrate sometimes".
3. **`frozen`** gives the cost of never recalibrating; F5 suggests it stays below α on average but loses
   margin over time.
4. **Harm vs risk alarm.** The harm alarm needs no threshold and is cheap; the risk alarm targets the promise
   itself and has a false-alarm guarantee.

## Open

- Recalibrating only on alarm means fewer, older thresholds, so validity rests on the alarm. A formal
  per-deployment statement (alarm + CRC) is not worked out yet.
- In a real deployment the risk alarm only sees flags on served items (censoring, see the proposal).
