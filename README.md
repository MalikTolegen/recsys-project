# Does "Provably Safe" Recommendation Survive Time? Conformal Risk Control under Temporal Drift

Malik Tolegen, Lourenco Zigue, Metin Mert Tutaş, Clara Arroyo Estevez, Hsing Yi Teng (KAIST)

Code and results for the final report of Team 7, DS.50035 Recommender System and Graph Machine Learning,
Fall 2026.

A recommendation filter can promise that, on average, at most a fraction α of a user's top-20 list consists
of items the user would flag as unwanted. [De Toni et al.](https://doi.org/10.1145/3705328.3748054) calibrate
such a filter with conformal risk control (CRC), whose guarantee assumes that calibration and serving data are
exchangeable. A deployed filter calibrates on past weeks and serves future ones. We replay 30 weeks of Yandex
Music (Yambda) and one month of Kuaishou (KuaiRand) logs in time order and test whether the promise still
holds.

![Drift penalty against calibration age](03_temporal_drift/outputs/fig_temporal.png)

*Drift penalty: realized risk above a same-time reference of equal size, in % of α, against the age of the
calibration data (95% bootstrap intervals).*

## Main findings

- The average promise survives drift, because CRC keeps a safety margin of a third to half of α. Most of it
  comes from per-list monotonization and the finite-sample correction.
- On Yambda, drift uses up about 1% of α per week. A harm model that never ages removes only part of this.
- For recommended traffic, the margin divided by the drift rate estimates when a threshold that is never
  recalibrated breaks the promise. The estimate fails on organic traffic.
- Recency-weighted CRC, recalibrated every four weeks, was as safe as weekly recalibration and needed no
  inflation constants.
- A filter that does not refill lists recovers most of the margin on recommended traffic, but puts more single
  weeks above α.
- The calibration-test gap of the released code on KuaiRand comes largely from how it builds calibration lists.

Weekly recalibration on Yambda, recommended traffic, 50% reduction target, 25 served weeks:

| Method | Risk / α | Weeks above α | nDCG@20 |
|---|---|---|---|
| CRC on the last week | 0.64 | 0% | 0.676 |
| Recency-weighted CRC, last 4 weeks | 0.68 | 0% | 0.685 |
| CRC with inflation w = 2 | 0.33 | 0% | 0.550 |
| Rolling Risk Control | 0.91 | 20% | 0.602 |
| CRC without refill | 0.90 | 24% | 0.721 |
| Oracle (uses the served week's labels) | 0.98 | 0% | 0.726 |

These numbers use a user sample that over-represents frequent dislikers. With the real user mix, harm is three
times rarer and recency-weighted CRC is above α in 16% of weeks instead of none
([`r14_review_checks`](04_research/r14_review_checks/)). Results over five model seeds are in
[`report_tables.md`](04_research/r11_seeds/outputs/report_tables.md), and all numbered findings in
[`FINDINGS.md`](04_research/FINDINGS.md).

## Quick reproduction (about 1 minute, no dataset download)

[`reproduce/`](reproduce/) holds the per-list results of our models on Yambda (77,648 lists, 11.5 MB). The script
below calibrates every threshold again, week by week, with the same code as the full pipeline, and compares
the results with the numbers in the report.

```bash
git clone https://github.com/MalikTolegen/recsys-project.git
cd recsys-project
pip install numpy pandas
python reproduce/reproduce.py
```

Expected output (recomputed value, then the value in the report in brackets):

```
Method                              Risk / alpha    Weeks above %   nDCG@20
CRC on the last week                0.64 (0.64)     0 (0)           0.676 (0.676)
Recency-weighted CRC, last 4 weeks  0.68 (0.68)     0 (0)           0.685 (0.685)
CRC with inflation w = 2            0.33 (0.33)     0 (0)           0.550 (0.550)
Rolling Risk Control                0.91 (0.91)     20 (20)         0.602 (0.602)
CRC without refill                  0.90 (0.90)     24 (24)         0.721 (0.721)
Oracle                              0.98 (0.98)     0 (0)           0.726 (0.726)

Drift penalty of a 12-week-old threshold, % of alpha
25% reduction                       7.9 (7.9)
50% reduction                       10.5 (10.5)
75% reduction                       15.7 (15.7)

21 of 21 numbers match the report.
```

This check starts from saved model outputs. To rebuild those from the raw data, follow the sections below.

## Repository structure

```
├── reproduce/                   quick check of the headline results
├── 01_data/                     download the datasets and the original authors' code, data analysis
├── 02_replication_detoni2025/   rerun and audit of De Toni et al. (RecSys 2025) on KuaiRand
├── 03_temporal_drift/           models, temporal validity of thresholds, recalibration methods
├── 04_research/                 one folder per follow-up experiment, and FINDINGS.md
├── src/tcrc/                    shared library: data access, CRC curves and thresholds, models
├── tests/                       unit tests for src/tcrc
└── docs/references.md           papers and datasets
```

Each folder has a README with its run order, design and results. Result tables and figures are committed in
the `outputs/` folders. `data/` and `external/` are created by the scripts in `01_data/` and are not committed.

## Setup

Python 3.10, about 10 GB of free disk space and 16 GB of RAM. No GPU is needed; we used a 4-core laptop CPU.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
pytest -q
```

## Data

| Dataset | Source | License |
|---|---|---|
| Yambda-500m | [Hugging Face](https://huggingface.co/datasets/yandex/yambda) (3.7 GB) | Apache-2.0 |
| KuaiRand-Pure | [Zenodo](https://zenodo.org/records/10439422) (47 MB) | CC-BY-SA-4.0 |
| KuaiRand-Harm and model scores | [geektoni/mitigating-harm-recsys](https://github.com/geektoni/mitigating-harm-recsys) | see that repository |

```bash
python 01_data/01_download_yambda.py
python 01_data/02_download_kuairand_pure.py
python 01_data/03_get_authors_repos.py
python 01_data/04_build_kuairand_harm_splits.py
```

## Reproducing everything from the raw data

Run the main pipeline first (about 1 hour). It builds the weekly windows, trains the models and evaluates
every recalibration method. The other experiments reuse its output.

```bash
bash 03_temporal_drift/run_all.sh
```

The audit of the reference method on KuaiRand does not need Yambda. After `03_get_authors_repos.py` and
`04_build_kuairand_harm_splits.py` it takes about 4 minutes:

```bash
python 02_replication_detoni2025/04_pipeline_mismatch.py
```

| Result in the report | Code |
|---|---|
| Audit of the reference method, KuaiRand | [`02_replication_detoni2025/`](02_replication_detoni2025/) |
| Audit on Yambda, ranking within users | [`04_research/r12_mismatch_yambda/`](04_research/r12_mismatch_yambda/) |
| Drift penalty against threshold age | [`03_temporal_drift/09_temporal_validity.py`](03_temporal_drift/09_temporal_validity.py) |
| Harm models that never age or are retrained | [`04_research/r9_model_ageing/`](04_research/r9_model_ageing/) |
| Where the safety margin comes from | [`04_research/r2_conservativeness/`](04_research/r2_conservativeness/), [`r13_sample_size/`](04_research/r13_sample_size/) |
| Filter without refill | [`04_research/r10_no_refill/`](04_research/r10_no_refill/) |
| Margin budget and real user mix | [`04_research/r14_review_checks/`](04_research/r14_review_checks/) |
| Weekly comparison of recalibration methods | [`03_temporal_drift/10_corrections.py`](03_temporal_drift/10_corrections.py) |
| Weights for recency-weighted CRC | [`04_research/r1_nonexchangeable_crc/`](04_research/r1_nonexchangeable_crc/) |
| Promise for each single week (Learn then Test) | [`04_research/r6_high_probability/`](04_research/r6_high_probability/) |
| Schedules and alarms | [`04_research/r8_alarm/`](04_research/r8_alarm/) |
| Promise on the share of bad lists | [`04_research/r5_tail_guarantees/`](04_research/r5_tail_guarantees/) |
| Heavy dislikers and other user groups | [`04_research/r4_group_guarantees/`](04_research/r4_group_guarantees/) |
| Why Replace misses strict targets on Yambda | [`04_research/replace_floor/`](04_research/replace_floor/) |
| Five model seeds | [`04_research/r11_seeds/`](04_research/r11_seeds/) |

The data steps give identical files on every machine. Model training can differ slightly between machines, so
compare results from the same build.

## Citation

```bibtex
@misc{team7_2026_temporalcrc,
  title  = {Does "Provably Safe" Recommendation Survive Time? Conformal Risk Control under Temporal Drift},
  author = {Tolegen, Malik and Zigue, Lourenco and Tuta{\c{s}}, Metin Mert and Arroyo Estevez, Clara and Teng, Hsing Yi},
  year   = {2026},
  note   = {Final report, DS.50035 Recommender System and Graph Machine Learning, KAIST}
}
```

## Acknowledgements

This project builds on the code and precomputed scores released by De Toni et al. and on the Yambda and
KuaiRand datasets. Please cite the original papers when you use them; they are listed in
[`docs/references.md`](docs/references.md).

## License

Our code is released under the [MIT License](LICENSE), except [`src/tcrc/models.py`](src/tcrc/models.py), which
adapts code by De Toni et al. and stays under their GPL-3.0 license. Their repositories (downloaded to
`external/`) and the datasets keep their own licenses.
