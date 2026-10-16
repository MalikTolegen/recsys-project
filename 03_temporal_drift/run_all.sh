#!/bin/bash
# Run the whole temporal-drift stage in order (~1 h on a 4-core laptop, most of it in 07).
# Needs 01_data/ steps 1, 3 and 4 first (Yambda, the authors' repos, the KuaiRand-Harm splits).
#
# usage (from the repository root, with the project's Python environment active):
#   bash 03_temporal_drift/run_all.sh
#   FROM=08 bash 03_temporal_drift/run_all.sh        # resume from step 08
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PY="${PYTHON:-python}"
FROM="${FROM:-01}"

step() {   # step <number> <script> [args...]
  local n="$1"; shift
  if [[ "$n" < "$FROM" ]]; then return; fi
  echo "$(date +%H:%M:%S) step $n: $*"
  "$PY" -W ignore "$HERE/$@"
}

step 01 01_build_yambda_pairs.py
step 02 02_yambda_dislike_diagnostics.py
step 03 03_build_kuairand_pairs.py
step 04 04_window_stats.py yambda kuairand
step 05 05_plot_drift.py
step 06 06_yambda_sample.py
step 07 07_train_models.py
step 08 08_build_curves.py yambda rec
step 08 08_build_curves.py yambda organic
step 08 08_build_curves.py kuairand
step 09 09_temporal_validity.py
step 10 10_corrections.py
step 11 11_figures.py
echo "$(date +%H:%M:%S) temporal-drift stage finished; results in $HERE/outputs/"
