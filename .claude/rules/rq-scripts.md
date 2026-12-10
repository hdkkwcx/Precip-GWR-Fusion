---
paths:
  - "scripts/run_heavy_rain_event_evaluation.jl"
  - "scripts/run_heavy_rain_event_fy4b.jl"
  - "scripts/run_satellite_temporal_evaluation.jl"
  - "scripts/run_heavy_core_diagnostics.jl"
  - "scripts/plot_heavy_rain_events.py"
  - "scripts/plot_satellite_temporal_evaluation.py"
---

# RQ1/RQ2 scripts

Moved out of `CLAUDE.md`, which keeps a one-line pointer.

- The RQ1/RQ2 scripts (`run_heavy_rain_event_evaluation.jl`, `run_satellite_temporal_evaluation.jl`,
  `run_heavy_core_diagnostics.jl`) follow the benchmark's defaults: IMERG Uncal (`GPM_uncal`, suffix
  `_gpmuncal`; `--gpm-cal` for IMERG Final), and RQ2 leaves FY4B out (suffix `_nofy4b`;
  `--with-fy4b` restores its `all_products` sample). `--gpm-cal --with-fy4b` reproduces RQ2's
  original run. As in the benchmark, `--fy4b-file <path>` (with `--with-fy4b` in RQ2) scores a rebuilt
  FY4B series instead of the shipped one (suffix `_fy4bw3h0` for `fy4b_w3_h0.csv`); in RQ1 it selects
  the events on the hours the gauges and all three products share, and the core diagnostics then work
  on those windows. `--from YYYY-MM` starts the record at that month (suffix `_from<yyyymm>`, before
  `_block<N>d`). The paper runs all three, and `run_heavy_rain_event_fy4b.jl`, with
  `--fy4b-file output/fy4b_rebuild_2022_2024/fy4b_w3_h0.csv --from 2022-06` (RQ2 also `--with-fy4b
  --block-days 7`) and cites RQ2's `all_products` sample only.
