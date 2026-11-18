#!/usr/bin/env bash
# R11: train every seed, rerun every Yambda analysis on it, then aggregate. Resumable per seed and step:
# a step is skipped when its output exists. Seed 2026 is the existing model (checked bit-identical).
# usage: bash 04_research/r11_seeds/run_all.sh            (PYTHON=... to choose the interpreter)
set -euo pipefail
cd "$(dirname "$0")/../.."
PY=${PYTHON:-python}
export PYTHONPATH=src
OUT=04_research/r11_seeds/outputs
DATA=data/processed/yambda/seeds
SEEDS=${SEEDS:-"2026 1 2 3 4"}

for s in $SEEDS; do
  mkdir -p "$OUT/seed_$s"
  if [ ! -f "$DATA/s$s/curves/organic_norefill.npz" ]; then
    "$PY" -u 04_research/r11_seeds/01_train_seed.py "$s" > "$OUT/seed_$s/train.log" 2>&1
  fi
  if [ ! -f "$OUT/seed_$s/norefill_summary.csv" ]; then
    "$PY" -u 04_research/r11_seeds/02_evaluate_seed.py "$s" > "$OUT/seed_$s/evaluate.log" 2>&1
  fi
  if [ ! -f "$OUT/seed_$s/r9_weekly_summary.csv" ]; then
    "$PY" -u 04_research/r11_seeds/03_r9_seed.py "$s" C > "$OUT/seed_$s/r9.log" 2>&1
  fi
  echo "seed $s done $(date +%H:%M)"
done
"$PY" 04_research/r11_seeds/04_aggregate.py
echo "all done $(date +%H:%M)"
