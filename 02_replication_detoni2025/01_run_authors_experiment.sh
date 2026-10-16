#!/bin/bash
# Rerun De Toni et al.'s KuaiRand remove-vs-replace experiment (RecSys'25 Figs. 3-4, TORS'26 Fig. 5a)
# with their UNMODIFIED ranker_kuairand.py and precomputed model scores.
# Same flags as external/mitigating-harm-recsys/experiments/run_experiment_replace_remove.sh,
# except --cores (default 4). Finished configurations are skipped, so the script can be restarted.
#
# Needs: 01_data/03_get_authors_repos.py and 01_data/04_build_kuairand_harm_splits.py first.
# Cost on a 4-core laptop: ~8 min per run, i.e. ~80 min per (model, strategy) with RUNS=10.
#
# usage (from the repository root, with the project's Python environment active):
#   bash 02_replication_detoni2025/01_run_authors_experiment.sh                       # all 8 configurations
#   MODELS=lightgcl METHODS=remove bash 02_replication_detoni2025/01_run_authors_experiment.sh
#   RUNS=1 MODELS=lightgcl METHODS=remove bash ...                                      # quick smoke test
# -> 02_replication_detoni2025/outputs/rerun/results_kuairand_<method>_<model>_harm_<RUNS>_..._all.csv
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
REPO="$ROOT/external/mitigating-harm-recsys"
PY="${PYTHON:-python}"
RUNS="${RUNS:-10}"
CORES="${CORES:-4}"
MODELS="${MODELS:-lightgcl gformer siren sigformer}"
METHODS="${METHODS:-remove hybrid}"    # hybrid = the papers' "Replace" strategy
OUT="$HERE/outputs/rerun"
LOGS="$HERE/outputs/logs"
mkdir -p "$OUT" "$LOGS"

cd "$REPO" || { echo "missing $REPO: run 01_data/03_get_authors_repos.py first"; exit 1; }
for model in $MODELS; do
  for method in $METHODS; do
    out="results_kuairand_${method}_${model}_harm_${RUNS}_0.0_0.3_100_False_all.csv"
    if [ -f "$OUT/$out" ]; then
      echo "skip $model $method (done)"
      continue
    fi
    echo "$(date +%H:%M) start $model $method"
    "$PY" -W ignore ranker_kuairand.py --runs "$RUNS" --score-model "$model" --score-type harm \
      --method "$method" --cores "$CORES" --beta 0.0 --epoch 100 > "$LOGS/${model}_${method}.log" 2>&1
    status=$?
    if [ $status -eq 0 ] && [ -f "$out" ]; then
      mv "$out" "$OUT/$out"
      echo "$(date +%H:%M) done $model $method"
    else
      echo "$(date +%H:%M) FAILED $model $method (exit $status), see outputs/logs/${model}_${method}.log"
    fi
  done
done
echo "$(date +%H:%M) all requested configurations finished"
