# Research log

Dated entries, newest first. One entry per meeting, decision, finished experiment or paper read: what
happened, what we decided, what changed in [`ROADMAP.md`](ROADMAP.md) or [`FINDINGS.md`](FINDINGS.md).

## 2026-10-31: R1 done (non-exchangeable CRC)

- Read Farinhas et al., *Non-exchangeable CRC* (method, theorem, experiments). Our recency-weighted CRC
  is exactly their rule; added a unit test against their formula
  (`tests/test_crc.py::test_weighted_crc_matches_nonexchangeable_crc`).
- Swept 17 weighting schemes (`r1_nonexchangeable_crc/`). They all lie on one risk-utility curve (F10).
  Flat pooling of all past weeks breaks week-level promises under drift (F11).
- **Revised F9.** We had compared CRC's finite-sample term with B instead of α. Since harm is rare, α is tiny
  and the term is 5-43% of α, so finite samples can account for the conservativeness on KuaiRand but for
  little of it on Yambda-rec. R2 now focuses on Yambda-rec.
- **Decided** to keep 4 windows with ρ = 0.5 (fixed before the sweep) as the main method and report the
  sweep as a sensitivity analysis, because choosing ρ on the evaluation weeks would void the guarantee.
- Found an open issue: on Yambda, Replace cannot reach 50% / 75% reductions even with the oracle (see the
  roadmap).

## 2026-10-31: CRC paper read, research plan set

- Read Angelopoulos et al., *Conformal Risk Control* (ICLR 2024) in full; notes in
  [`literature.md`](literature.md).
- It gives theory for two results we already have. Prop. 3 (drift bound) explains why the drift penalty
  grows with a threshold's age (F5). Thm. 2 (lower bound) shows our conservativeness is not a
  finite-sample effect (F9; revised in the R1 entry above).
- Found that our recency-weighted CRC is a special case of *Non-exchangeable CRC* (ICLR 2024) (F8).
- **Decided** the priority order: R1 reframe our method around the non-exchangeable bound, R2 the
  conservativeness check, R3 the drift-proxy experiment, then R4-R5 group and tail guarantees if there is
  time. Dropped weighted CRC with estimated weights and the adversarial / U-statistic variants.
- Open: the proposal says Rolling Risk Control is above α in "20-100%" of windows; the deterministic
  pipeline gives 16-100%. Update the proposal and slides.

## 2026-10-17: shared workspace

- Built this repository: data download and EDA (`01_data/`), replication (`02_replication_detoni2025/`),
  temporal drift experiments (`03_temporal_drift/`). Findings F1-F7 come from these folders.
- Made the pipeline deterministic (a tie-break for exposures in the same 5-second bin); numbers changed
  only at the decimal level, except Rolling Risk Control's share of windows above α (see
  `03_temporal_drift/README.md`).
