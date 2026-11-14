# 04_research: the class project's own research

Space for the research beyond the data-science groundwork in `01_data/`, `02_replication_detoni2025/`
and `03_temporal_drift/`, e.g. the adaptive recalibration method of the proposal
(`docs/proposal/proposal.tex`).

## Tracking files: start here

| File | What it holds | When to update it |
|---|---|---|
| [`ROADMAP.md`](ROADMAP.md) | The research question, every direction (R1, R2, ...) with priority, status and owner | When a direction is added, starts, finishes or is dropped |
| [`FINAL_PLAN.md`](FINAL_PLAN.md) | The plan for 15-28 November: directions R9-R13 with motivation and steps, the schedule, and what is deferred to future work (D1-D5) | When the plan or the schedule changes |
| [`FINDINGS.md`](FINDINGS.md) | Established results (F1, F2, ...) with the outputs that back them | When an experiment gives a result worth citing |
| [`LOG.md`](LOG.md) | Dated diary: meetings, decisions, experiments, papers read | After every work session that changes something |
| [`literature.md`](literature.md) | Notes per paper: what it says, what it means for us, read status | After reading a paper |

Cite findings as F1, F2, ... and directions as R1, R2, ... in commits, the report and slides, so everything
can be traced back here.

## Conventions

- One subfolder per direction, named after its roadmap ID, e.g. `04_research/r2_conservativeness/`, with
  its own short `README.md` (question, how to run, result in one paragraph).
- Reuse the shared code in `src/tcrc/` (CRC, curves, data access, paths) instead of copying it. If you
  need a new reusable function, add it there with a test in `tests/`.
- Read inputs from `data/processed/` (built by `03_temporal_drift/01-08`) and write results to the
  subfolder's own `outputs/`. Never write into `data/raw/` or `external/`.
- Keep committed outputs small (CSV summaries, PNG figures). Large arrays (`.npz`, `.parquet`) are
  git-ignored on purpose.
- Use notebooks for exploration if you like, but move anything others need to rerun into a script.
