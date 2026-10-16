# 04_research: the class project's own research

Space for the research beyond the data-science groundwork in `01_data/`, `02_replication_detoni2025/`
and `03_temporal_drift/`, e.g. the adaptive recalibration method of the proposal
(`docs/proposal/proposal.tex`).

Suggested conventions, so that the folder stays readable for everyone:

- One subfolder per idea or person, e.g. `04_research/recency_weighting/`, with its own short `README.md`
  (question, how to run, result in one paragraph).
- Reuse the shared code in `src/tcrc/` (CRC, curves, data access, paths) instead of copying it. If you
  need a new reusable function, add it there with a test in `tests/`.
- Read inputs from `data/processed/` (built by `03_temporal_drift/01-08`) and write results to the
  subfolder's own `outputs/`. Never write into `data/raw/` or `external/`.
- Keep committed outputs small (CSV summaries, PNG figures). Large arrays (`.npz`, `.parquet`) are
  git-ignored on purpose.
- Use notebooks for exploration if you like, but move anything others need to rerun into a script.
