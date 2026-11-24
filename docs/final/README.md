# Final report (due 28 November 2026)

Draft started 2026-11-24. LaTeX in the same self-contained two-column layout as the progress report
(`docs/progress/overleaf/`), compiled on Overleaf.

## Overleaf

Upload the whole `overleaf/` folder (keep the `Chapters/`, `Chapters/tables/` and `media/` subfolders),
set `main.tex` as the main document and compile with pdfLaTeX + BibTeX.

## Tables are generated, not typed

Every results table in `overleaf/Chapters/tables/` is written by `make_tables.py` from the committed result
files (canonical seed 2026 for Yambda, with the sd over five seeds). After any rerun:

```bash
python docs/final/make_tables.py      # regenerate the tables
python docs/final/check_tex.py        # braces, environments, refs, citations (no TeX needed)
```

Do not edit the files in `Chapters/tables/` by hand; change `make_tables.py` instead.

## Structure

| File | Content | Main findings |
|---|---|---|
| `0. Abstract`, `1. Introduction` | Task, why it is hard, central claim, contributions | |
| `2. Related work` | CRC, risk-controlling recommenders, non-exchangeable, online and high-probability risk control | |
| `3. Method` | Filter, CRC, baselines, no refill, drift penalty, margin decomposition, margin budget | |
| `4. Experimental setup` | Data (stratified sample), models, protocols, metrics, seeds | |
| `5. Results` | Audit; calibration age and its cause; weekly recalibration; the margin and how drift spends it; robustness | F1-F40 |
| `6. Discussion` | Recipe by promise, platform scale, revisions since the progress report, limitations | |
| `7. Conclusion`, `8. Members contribution` (to fill), `A. Appendix` | | |

Figures in `overleaf/media/` are copies of the committed figures in `0X_*/outputs/`.
