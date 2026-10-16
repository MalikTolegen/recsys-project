"""Shared code for the DS.50035 project: conformal risk control (CRC) for recommendation
filters under temporal drift.

  paths     every file location (data, external repos, stage outputs)
  yambda    DuckDB views over the raw Yambda-500m files
  kuairand  KuaiRand-Harm splits and the authors' precomputed scores
  crc       per-list loss / utility curves and the CRC threshold
  evaluate  window-level evaluation helpers (oracle threshold, null band)
  models    the authors' NCF / LightGCL classes, CPU-compatible
"""
