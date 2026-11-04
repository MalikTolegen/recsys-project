# References

PDFs of the three base papers can be kept in `docs/papers/` (git-ignored, so they are not redistributed).

## Base papers (De Toni et al.)

| Paper | Venue | Code (cloned into `external/` by `01_data/03_get_authors_repos.py`) |
|---|---|---|
| [You Don't Bring Me Flowers: Mitigating Unwanted Recommendations Through Conformal Risk Control](https://doi.org/10.1145/3705328.3748054) | RecSys 2025 (Best Full Paper) | [geektoni/mitigating-harm-recsys](https://github.com/geektoni/mitigating-harm-recsys) |
| [Towards Mitigating Unwanted Recommendations with Risk-Controlling Recommender Systems](https://doi.org/10.1145/3816736) | ACM TORS 2026 | [geektoni/risk-controlling-recommender-systems](https://github.com/geektoni/risk-controlling-recommender-systems) |
| [With a Little Help From My Friends: Collective Manipulation in Risk-Controlling Recommender Systems](https://arxiv.org/abs/2603.28476) | arXiv 2026 | [geektoni/collective-action-recsys](https://github.com/geektoni/collective-action-recsys) |

## Datasets

| Dataset | Paper | Where |
|---|---|---|
| Yambda-500m (Yandex Music) | [Ploshkin et al., RecSys 2025](https://doi.org/10.1145/3705328.3748163) | [huggingface.co/datasets/yandex/yambda](https://huggingface.co/datasets/yandex/yambda) |
| KuaiRand (Kuaishou) | [Gao et al., CIKM 2022](https://doi.org/10.1145/3511808.3557624) | [github.com/chongminggao/KuaiRand](https://github.com/chongminggao/KuaiRand), Zenodo [10439422](https://zenodo.org/records/10439422) |
| KuaiRand-Harm | De Toni et al., RecSys 2025 | inside `mitigating-harm-recsys/KuaiRand-Harm/` |

## Methods we build on or compare with

- Conformal risk control: [Angelopoulos et al., ICLR 2024](https://arxiv.org/abs/2208.02814)
- Conformal prediction under covariate shift: [Tibshirani et al., NeurIPS 2019](https://proceedings.neurips.cc/paper/2019/hash/8fb21ee7a2207526da55a679f0332de2-Abstract.html)
- Conformal prediction beyond exchangeability (weighted / recency calibration): [Barber et al., Annals of Statistics 2023](https://doi.org/10.1214/23-AOS2276)
- Adaptive conformal inference: [Gibbs & Candès, NeurIPS 2021](https://proceedings.neurips.cc/paper/2021/hash/0d441de75945e5acbc865406fc9a2559-Abstract.html)
- Rolling Risk Control: [Feldman et al., TMLR 2023](https://arxiv.org/abs/2205.09095)
- Non-exchangeable conformal risk control (recency weights for CRC): [ICLR 2024](https://arxiv.org/abs/2310.01262)
- Conformal PID control for time series: [Angelopoulos et al., NeurIPS 2023](https://arxiv.org/abs/2307.16895)

Reading list for the research directions (notes in `04_research/literature.md`):
- Distribution-free inference under unknown temporal drift: [arXiv 2406.06516](https://arxiv.org/abs/2406.06516)
- Continuous monitoring of risk violations under unknown shift: [arXiv 2506.16416](https://arxiv.org/abs/2506.16416)
- E-detectors, sequential change detection with a false-alarm guarantee (R8 risk alarm): [Shin, Ramdas & Rinaldo, arXiv 2203.03532](https://arxiv.org/abs/2203.03532)
- Weighted conformal risk control under covariate shift: [arXiv 2501.11413](https://arxiv.org/abs/2501.11413)

Possible extensions (not in the current scope):
- Online conformal prediction with semi-bandit feedback: [Ge et al., ICML 2025](https://proceedings.mlr.press/v267/ge25a.html)
- Active, anytime-valid risk controlling prediction sets: [Xu et al., NeurIPS 2024](https://arxiv.org/abs/2406.10490)
