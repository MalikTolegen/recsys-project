# R8: recalibrate on alarm instead of every week

**Question.** Weekly recency-weighted CRC keeps the promise with the best utility (F7), but it
recalibrates every week. Can a drift alarm decide *when* to recalibrate, with fewer recalibrations and
no loss in validity or utility? This is the "adaptive method that corrects for measured drift" of the
proposal. F15 says the harm-rate shift predicts the drift penalty, so it is the natural signal.

**Status.** Code written and smoke-tested on synthetic curves with drift. **Not yet run on the real
curves**: run the two scripts below on a machine with `data/processed/` (built by
`03_temporal_drift/01-08`) and commit `outputs/`.

## Run

```bash
python 04_research/r8_alarm/01_alarm_recalibration.py   # ~1-2 min; outputs/alarm_{rows,summary}.csv
python 04_research/r8_alarm/02_figure.py                # outputs/fig_alarm.png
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
| `alarm_risk_k{0.8,0.9,1}` | an anytime-valid betting test on the served lists' losses at the deployed threshold rejects "risk ≤ k · α" (δ_alarm = 0.1) |

The risk alarm is `tcrc.highprob.exceed_alarm` (unit test in `tests/test_crc.py`). Its false-alarm
probability is at most 0.1 over a whole deployment, however often it is checked. With k < 1 it fires
while some margin is left. c and k are fixed in advance and reported as a sensitivity analysis, not tuned
on the evaluation weeks (as decided for ρ in R1).

`alarm_summary.csv` adds two columns to the usual ones: `recal_rate` (share of served weeks preceded by a
recalibration) and `mean_age` (weeks since the threshold in use was calibrated).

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
