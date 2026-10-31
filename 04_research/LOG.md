# Research log

Dated entries, newest first. One entry per meeting, decision, finished experiment or paper read: what
happened, what we decided, what changed in [`ROADMAP.md`](ROADMAP.md) or [`FINDINGS.md`](FINDINGS.md).

## 2026-10-31: CRC paper read, research plan set

- Read Angelopoulos et al., *Conformal Risk Control* (ICLR 2024) in full; notes in
  [`literature.md`](literature.md).
- It gives theory for two results we already have. Prop. 3 (drift bound) explains why the drift penalty
  grows with a threshold's age (F5). Thm. 2 (lower bound) shows our conservativeness is not a
  finite-sample effect (F9).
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
