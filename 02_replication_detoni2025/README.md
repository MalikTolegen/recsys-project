# 02_replication_detoni2025: replicating De Toni et al. (RecSys'25)

The paper calibrates a filtering threshold with conformal risk control (CRC) so that the expected share of
"not interested" items in a user's top-20 stays below α. Their headline experiment is on KuaiRand-Harm:
10 random splits, 4 harm-score models (LightGCL, GFormer, SiReN, SIGformer), an NCF ranker, two strategies
("Remove" filters items; "Replace" fills the freed slots with previously watched, unflagged videos) and
25 reduction targets. The same experiment is TORS'26 Fig. 5a.

Needs `01_data/03_get_authors_repos.py` and `01_data/04_build_kuairand_harm_splits.py` first.

| Step | Script | What it does | Time |
|---|---|---|---|
| 1 | `01_run_authors_experiment.sh` | Runs the authors' **unmodified** `ranker_kuairand.py` with their precomputed scores, same flags as their experiment script. | ~80 min per (model, strategy); ~10 h for all 8 |
| 2 | `02_compare_with_authors.py` | Compares our rerun with their committed result CSVs point by point. Checks the guarantee on the **raw** measured risk and on the risk **as plotted in the paper** (min-max rescaled per run by their plotting code). | seconds |
| 3 | `03_validate_our_crc.py` | Re-implements their pipeline with our own CRC code (`src/tcrc/crc.py`) and checks it matches theirs. It also reproduces their nDCG formula next to the correct one. | ~1 min per run |
| 4 | `04_pipeline_mismatch.py` | Asks whether the calibration-test "shift" they observe comes from how the pipeline builds calibration lists. | ~5 min |

```bash
MODELS=lightgcl METHODS=remove bash 02_replication_detoni2025/01_run_authors_experiment.sh   # one configuration
python 02_replication_detoni2025/02_compare_with_authors.py
python 02_replication_detoni2025/03_validate_our_crc.py 0 1 2 3 4 5 6 7 8 9
python 02_replication_detoni2025/04_pipeline_mismatch.py
```

`01_run_authors_experiment.sh` reads `RUNS`, `MODELS`, `METHODS`, `CORES` and `PYTHON` from the environment.
For example, `RUNS=1 MODELS=lightgcl METHODS=remove` is a ~8-minute smoke test.

## Results so far (`outputs/`)

**1. Exact reproduction.** Rerunning the authors' code for LightGCL + Remove (10 runs × 25 targets) gives
**250 of 250 points identical** to their committed results: threshold, risk, nDCG, Recall and list size
all differ by exactly 0 (`rerun_vs_authors.csv`). The other 7 configurations have not been rerun yet.
They are cheap to add with the script above.

**2. The published risk plots are rescaled** (`summary.csv`, `fig_reproduction.png`). The authors'
plotting code min-max rescales each run's measured risk before plotting "empirical reduction". On their own
committed results:

| Strategy / model | Targets above α on average, raw risk | As plotted | Worst average gap |
|---|---|---|---|
| Replace, LightGCL | 9 / 24 | 8 / 24 | 4.3 pp (t = 2.2) |
| Replace, GFormer | 7 / 24 | 3 / 24 | 2.8 pp (t = 1.9) |
| Replace, SiReN / SIGformer | 1 / 24 | 0 / 24 | the α = 0 target |
| Remove, all models | 0 / 24, except SiReN 1 / 24 (the α = 0 target) | 0 / 24 | |

**3. Our CRC code reproduces theirs** (`validate_crc.csv`, all 10 runs). Against their committed LightGCL +
Remove results, our implementation matches:
- test risk within 1e-16;
- thresholds within 1.3e-7 (float32 precision of their scores).

Re-implementing their nDCG formula reproduces their published nDCG to within 5e-5. That formula pairs the
*filtered* predictions with the *unfiltered* ratings, so the published nDCG is misaligned. The correct
value differs by **−0.061 to +0.173** (per-run mean +0.019 to +0.038).

**4. Their reported shift is mostly a pipeline mismatch** (`mismatch_summary.csv`, `fig_mismatch.png`). In the
released code, calibration lists are ranked by the harm score while served lists are ranked by the NCF
ranker, and replaced items count as unflagged only during calibration. On their own *random* splits
(exchangeable by construction):

| Calibration | Calibration / test unfiltered risk | Replace: targets above α (of 24) | Replace: points above target |
|---|---|---|---|
| released pipeline | 0.89 | 9 (worst 4.2 pp, t = 2.1) | 39.6% |
| built like deployment | 1.07 | 1 (the α = 0 target) | 14.2% |
| built like deployment + monotone CRC | 1.07 | 1 (the α = 0 target) | 4.2% |

Remove never misses a target in any variant. Building calibration exactly like deployment removes every
mid-range violation, at a cost of about 0.05 nDCG. This matters for `03_temporal_drift/`: all temporal
experiments calibrate the same way as they serve.
