---
paths:
  - "scripts/run_interpolation_benchmark.jl"
  - "scripts/*fy4b*"
  - "scripts/run_claim_reassessment.jl"
  - "scripts/run_gauge_satellite_fusion.jl"
  - "src/benchmark/**"
  - "src/models/Satellite*.jl"
  - "src/models/HumidityGate.jl"
  - "src/sources/fy4b/**"
  - "test/test-interpolation-benchmark.jl"
  - "test/test-fy4b-methods-formulas.jl"
---

# Interpolation benchmark invariants: the per-flag details

Every FY4B try is listed, in words only, in `git show 529c9c9^:paper/fy4b_tries.csv` (`reports/` was
removed on 2026-12-19). The numbers and commits are in the removed register:
`git show 11e1d61:Projects_Pending_Handover/fy4b_tries.md`.

`scripts/trace_fy4b_process.jl` traces FY4B from the raw files to the paper's numbers, checked; then
`scripts/plot_fy4b_process.py` draws the page (`list_fy4b_raw_files.jl` first lists the raw drive),
and `scripts/plot_fy4b_methods.py` the page of formulas, each checked by
`test/test-fy4b-methods-formulas.jl`. The first two need `reports/paper/` restored (README.md).

- Opt-in flags (`--satellite-wet-blend`, `--blend-axis`, `--blend-dry-band`, `--fused-anchor`,
  `--fused-anchor-lagnbr`, `--stacked-blend`, `--fy4b-qm`) add methods or products without moving
  any existing metric row; the end-to-end test asserts this.
- `--fy4b-file <path>` (with `--with-fy4b`) scores a FY4B series rebuilt by
  `scripts/prepare_fy4b_rebuild.jl` instead of the shipped one. `--fy4b-qm` then adds `FY4B_QM`:
  that rebuild's FY4B, pixel-shifted and quantile-mapped per regime inside each fold on training
  stations only (`SatelliteCalibration`). The rebuild's 1-, 3- and 24-hour raw files are
  gauge-corrected and never read. Blended methods are scored on the shared mask but
  never join `MASK_METHODS`. The flags themselves are documented where they are parsed in
  `scripts/run_interpolation_benchmark.jl`.
- Three options of `FY4B_QM` change rows by design and so get their own suffix, as `--fy4b-file`
  does. `--fy4b-qm-adaptive` (`_fy4bqmadapt`) applies the season-by-regime map, month by month,
  only as strongly as the fold's training gauges support, and changes only `FY4B_QM`'s rows.
  `--fy4b-qm-crossed` (`_qmcrossed`) fits `FY4B_QM` out of time as well: each 7-day time fold's
  hours take the shift, map and strength fitted on the training gauges of the other time folds, a
  day either side left out (`SatelliteCalibration.calibrate_crossed`). It changes only `FY4B_QM`'s
  rows. `--fy4b-qm-fusion`
  (`_qmfusion`) feeds each fold's `FY4B_QM` to the fused anchors and the agreement bands instead
  of the plain FY4B, so `MERGED_*` and every blend row move; the real products' raw and
  unblended rows do not. With `--fy4b-qm-crossed` as well, the fusion fits gauge-hours that never
  shaped the correction at that hour; `scripts/archive/compare_fy4b_fusion_same_hours.jl --crossed`
  compares that run against the paper run.
- A product's position in the run's product list sets its covariate-selection seed (`run_seed` in
  `InterpolationBenchmarkFold.jl`), so adding or removing a product moves the other products'
  selection. Runs are only directly comparable on the same product list. `--fy4b-out-of-fusion`
  (`_fy4bnofusion`, with `--with-fy4b`) keeps FY4B in the list and on the common hours but out of
  the fused anchors and the agreement bands, so it differs from `--fy4b-qm-fusion` in the fusion
  alone; `scripts/archive/compare_fy4b_fusion_same_hours.jl` compares the two.
- `--fy4b-qm-rh-gate` (`_qmrhgate`, with `--fy4b-qm`) appends `FY4B_QM_RH`: each fold's `FY4B_QM`
  set to 0 where ERA5-Land humidity is too low (`HumidityGate`), with the cut cross-fitted over
  gauges and 7-day time folds. Appended last and kept out of the fusion, so no other row moves. It
  needs the joint covariates' ERA5, which the end-to-end test cannot load, so
  `scripts/archive/compare_fy4b_humidity_gate.jl` checks that against the paper run cell by cell instead.
- `--fy4b-twostage` (`_fy4btwostage`, with `--fy4b-qm`) appends `FY4B_TS_E`: FY4B's two-stage series,
  the chance of rain times the mean wet amount of each hour's context class, counted per fold on
  training stations (`SatelliteTwoStage`). Appended after `FY4B_QM_RH` and kept out of the fusion, so
  no other row moves; the end-to-end test asserts it, and
  `scripts/archive/compare_fy4b_two_stage_benchmark.jl` checks it against the paper run cell by cell. Its
  tables are not held out in time, so it is refused with `--fy4b-qm-crossed`.
- `--fy4b-confirm-fusion` (`_fy4bconfirm`, with `--with-fy4b`) feeds the fused anchors and the
  agreement bands a FY4B kept only where GPM or GSMaP also calls the cell wet, and 0 where FY4B is
  wet alone (`SatelliteFusion.confirmed_by_others`). It reads no gauge and fits nothing, so only
  `MERGED_*` and the agreement blends move. `scripts/archive/compare_fy4b_fusion_same_hours.jl --confirmed`
  judges it against the paper run by try 15's stricter rule (5% shared over 15 tries; try 16, the
  two-stage series, came later).
- By default the CLI scores uncalibrated IMERG (`GPM_uncal`, output suffix `_gpmuncal`).
  `--gpm-cal` scores calibrated `GPM` instead. `benchmark_config`'s `gpm_uncal` keyword defaults
  to `true` as well; the verify scripts pass `gpm_uncal=false` to reproduce the calibrated baselines.
- By default the CLI also leaves FY4B out (output suffix `_nofy4b`, before `_gpmuncal`). That
  removes it from the merges and the agreement-envelope bands, and widens the common grid to all
  26,304 hours of 2022–2024. `--with-fy4b` restores it, on 13,471 common hours with the shipped FY4B
  file, or 20,087 with the rebuilt series the paper uses (`--fy4b-file`).
  `benchmark_config`'s `fy4b` keyword defaults to `false` as well; the verify scripts pass `fy4b=true`.
- The paper's main comparison has three products on one matched sample: its `benchmark` step runs
  `--with-fy4b --fy4b-file output/fy4b_rebuild_2022_2024/fy4b_w3_h0.csv --fy4b-qm --fy4b-qm-adaptive`
  (plain FY4B in the merges and bands, FY4B_QM appended last). The run still scores each product on
  its own mask; `--matched-products` on `run_claim_reassessment.jl`, `run_gauge_satellite_fusion.jl`,
  `compare_fy4b_quality.jl`, `check_fy4b_qm_time_holdout.jl` and `screen_fy4b_clt.jl` rescores on
  the cells every product of the run is scored on (`BenchmarkDiagnostics.matched_evaluation_mask`,
  folder suffix `_matched`) and stops if a method failed a whole fold. Claims and fusion read a
  rebuilt-FY4B run only with the same `--fy4b-file`; the three FY4B scripts take the run folder.
- The final run has two configurations, which differ only in the FY4B the merges and the agreement
  bands read: the `benchmark` step (plain FY4B) and `benchmark_qmfusion` (the same command plus
  `--fy4b-qm-fusion`, each fold's FY4B_QM). Product list, hours, folds, seeds and tuning hours are
  the same, and only FY4B is mapped to gauges. `scripts/compare_fy4b_fusion_configs.jl` (step
  `fy4b_fusion_configs`) scores both on the held-out gauge-hours in both runs' matched samples,
  pooled over the whole record, with prediction coverage beside the scores. It errors unless every
  field the fusion never reaches is identical in the two runs. It applies no rule: the pair was
  judged as try 13.
- `hurdle_gwr` (`InterpolationBenchmarkHurdle.jl`) is deliberately disabled and absent from
  `BENCHMARK_RUNS`.
