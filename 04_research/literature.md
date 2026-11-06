# Literature notes

Notes on papers beyond the three De Toni et al. base papers (those are listed in
[`docs/references.md`](../docs/references.md)). Per paper: what it says, what it means for us, and how far
we have read it. **Read status:** `full` · `skimmed` · `abstract only` · `not read`.

## Conformal Risk Control (Angelopoulos et al., ICLR 2024)

[arXiv 2208.02814](https://arxiv.org/abs/2208.02814) · read status: **full**

The method De Toni et al. use. Beyond the basic algorithm,
λ̂ = inf{λ : (n/(n+1))·R̂ₙ(λ) + B/(n+1) ≤ α}, which needs a monotone loss bounded by B:

| Result | What it says | Use for us |
|---|---|---|
| Thm. 1 | E[L(λ̂)] ≤ α under exchangeability | The promise we test over time |
| Thm. 2 | With i.i.d. data and no jumps in the loss, E[L(λ̂)] ≥ α − 2B/(n+1) | Our 26-40% gap cannot be finite-sample (F9, R2) |
| Prop. 1, Cor. 1 | A non-monotone loss can break the guarantee; monotonizing restores it | Monotonization may cost utility (R2) |
| Prop. 2 | Weighted CRC under covariate shift, with known weights | Out of scope: our weights would be estimated |
| Prop. 3 | Under any shift, E[L] ≤ α + B·Σ TV(Zᵢ, Zₙ₊₁), with a matching lower bound | Explains the drift penalty growing with age (R3) |
| Prop. 4 | Quantile risk: control a tail of the loss, not its mean | Per-user tail guarantee (R5) |
| Prop. 5 | Several risks: take the largest of the individual thresholds | Per-group guarantee (R4) |
| Props. 6-7 | Adversarial and U-statistic risks | Out of scope |

- The guarantee holds in expectation over calibration draws. For a per-deployment guarantee the paper
  points to RCPS (Bates et al., 2021) and Learn-then-Test (Angelopoulos et al., 2021) (R6).
- All experiments are i.i.d. (segmentation, COCO, ImageNet, QA). Temporal deployment is not studied, which
  is the gap our project fills.

## Non-exchangeable conformal risk control (ICLR 2024)

Farinhas, Zerva, Ulmer, Martins. [arXiv 2310.01262](https://arxiv.org/abs/2310.01262) · read status: **skimmed** (method, theorem, experiments)

- **Rule:** λ̂ = inf{λ : (N_w/(N_w+1)) R̂_w(λ) + B/(N_w+1) ≤ α}, with weights wᵢ ∈ [0, 1], N_w = Σ wᵢ,
  test point weight 1. Equal to our `crc_index(..., sample_weights=w)`.
- **Bound:** for any data, E[L] ≤ α + (B − A) Σᵢ w̃ᵢ d_TV(Z, Zⁱ), with w̃ᵢ = wᵢ/(N_w+1) and Zⁱ the sequence with
  point i swapped for the test point. Upper bound only. Needs fixed (data-independent) weights; data-dependent
  weights are discussed only informally.
- **Choosing weights:** minimize the gap plus an entropy penalty, giving w̃ᵢ ∝ exp(−β·TVᵢ). If TV grows
  linearly with age, that is geometric decay ρ^(age), our scheme.
- **Experiments:** synthetic changepoints and drift, ELEC2 electricity, open-domain QA. Decay 0.99 per point;
  standard CRC exceeds α under drift, theirs does not.
- **For us:** F8, R1 (`r1_nonexchangeable_crc/README.md`).

## CRC with non-monotone losses

- **CRC paper, App. A:** monotonizing the mean risk instead of each sample. Asymptotic risk control
  proven, finite-sample validity open; Prop. 1's counterexample does not apply. We use it in R2 (F13).
- [Conformal risk control for non-monotonic losses](https://arxiv.org/abs/2602.20151) (Angelopoulos, 2026),
  read status: **abstract only**. Guarantees from algorithmic stability; they loosen as stability drops.
- [Conformal risk control under non-monotone losses](https://arxiv.org/abs/2604.01502) (Aldirawi, Li, Guo,
  2026), read status: **abstract only**. Grid selection as model selection; excess risk about
  √(log m / n), which is larger than our α.

## Further reading

| Paper | Read status | Why it matters |
|---|---|---|
| [Distribution-free inference under unknown temporal drift](https://arxiv.org/abs/2406.06516) (Han, Huang & Wang, 2024) | skimmed (method, theorems, experiments) | Adaptive rolling window for a conformal quantile: estimate each window's drift bias by comparing it with shorter windows (Goldenshluger-Lepski style), pick argmin bias + noise; oracle inequality up to logs. On real data it is comparable to, not better than, the best fixed window. Adapted to CRC in R7 (F28). |
| [Continuous monitoring of risk violations under unknown shift](https://arxiv.org/abs/2506.16416) (Timans, Verma et al., UAI 2025) | skimmed (method) | Betting monitor of H0: risk ≤ ε at every step (aGRAPA bets, anytime-valid false alarms ≤ δ); leaves what to do after an alarm open. R8 uses a week-level e-detector instead (Shin et al.). |
| [Conformal PID Control for time series](https://proceedings.neurips.cc/paper_files/paper/2023/file/47f2fad8c1111d07f83c91be7870f8db-Paper-Conference.pdf) (NeurIPS 2023) | not read | The online family Rolling Risk Control belongs to. Background for why online methods only control the long-run average. |
| [Weighted CRC under covariate shift](https://arxiv.org/abs/2501.11413) (2025) | title only | Generalization of weighted CRC. Check whether it covers estimated weights. |
