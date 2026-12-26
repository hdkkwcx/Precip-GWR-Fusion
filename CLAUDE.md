# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Description

Satellite precipitation correction in Julia: GWR / MGWR (geographically weighted regression,
mixed/multiscale GWR) applied to FY4B, GPM and GSMaP satellite precipitation against rain gauges.

The Julia package is named `MixedGWR` (see `Project.toml`) — `using MixedGWR`, not the repo
directory name.

## Data safety

`data/`, `output/` and `reports/` (when present, see below) are gitignored, so git commands that reach
ignored files reach the dataset and the run results, and git cannot restore their current contents.
**Never run `git clean -x` or `git stash --all`**: `git clean -xfd` deletes all of `data/`, `output/`
and `reports/` outright, and `git stash --all` strips them off disk. Use `git clean -fd` (no `-x`) or
`git stash -u` instead; `git clean -xdn` is a dry run and is fine.

`.claude/settings.json` denies `Edit`/`Write` into `data/` — results go to `output/`.

## `reports/` was removed

The user deleted `reports/` (the draft paper, the interim reports and two notes) on 2026-12-19. Until it is
restored (README.md, "Reproduce the paper"), `make_paper.jl`, `check_paper_provenance.py`,
`export_paper_numbers.py`, `trace_fy4b_process.jl`, `plot_fy4b_process.py` and `/paper-check` stop with a
missing file. That is expected, not a bug: do not restore the folder unless asked. The scripts stay for a
future paper, and every `reports/` path below means the restored folder.

Two kinds of script recreate part of the folder when run, which does not mean the paper is back. The plot
scripts that copy into `reports/Interim_results/` create it and write there. `export_paper_numbers.py`
creates an empty `reports/paper/numbers/` and then stops, because `reports/paper/sources.toml` is missing.
So check for `sources.toml`, not for the folder, to tell whether the paper is restored.

## Commands

```sh
julia --project=. -e 'using Pkg; Pkg.instantiate()'   # resolve dependencies
julia --project=. -e 'using Pkg; Pkg.test()'          # full suite (test/runtests.jl)
julia --project=. test/test-study-area.jl             # one file; each is self-contained
julia --project=. scripts/run_mger_smoke_202206.jl    # scripts/run_*.jl, verify_*.jl are the entry points
julia --project=. scripts/make_paper.jl               # paper status; --run rebuilds what is stale (needs reports/)
julia --project=. scripts/trace_fy4b_process.jl       # FY4B from raw files to the paper's numbers (needs reports/)
```

One-time setup for the paper workflow:

```sh
python3.13 -m venv ~/.venvs/mixedgwr-plot && ~/.venvs/mixedgwr-plot/bin/pip install -r scripts/requirements-plot.txt
export MIXEDGWR_PYTHON=~/.venvs/mixedgwr-plot/bin/python  # make_paper.jl draws the figures with it (in ~/.zshrc)
ln -s ../../scripts/hooks/pre-commit .git/hooks/pre-commit # idle while reports/ is gitignored
```

That venv redraws the paper's figures byte for byte (checked on Fig. 4). `/paper-check` and
`/merge-branch` (`.claude/skills/`) are the read-only paper check and the repo's merge-and-push
routine.

`runtests.jl` runs `test-interpolation-benchmark.jl` in its own Julia process and `include`s the
other files one after another alongside it. A new test file must still load everything it uses,
and gets an `include` line there. `test/test-speed.jl` is a standalone benchmark, not in
`runtests.jl`.

`test-gwmodel.jl`, `test-solver.jl` and `test-ST_GWR.jl` use `data/prcp_st174_shiyan.csv`. They
run together from `test-shiyan-fixture.jl`, and are skipped with a warning when that fixture is
absent (`HAS_SHIYAN_DATA` in `test/main_pkgs.jl`), e.g. on a fresh checkout or CI. Only `test-gwmodel.jl` needs R: it checks
`GWR` against R's `GWmodel` via `RCall`, so it needs R with `GWmodel` installed. CI installs no R.

CI (`.github/workflows/CI.yml`) runs only when started by hand: `gh workflow run CI`, then
`gh run watch`. A push or a PR does not trigger it, so run the tests locally before committing.

### Threads and reproducibility

- Run the interpolation benchmark with `-t 4`, **not** `-t auto` and not single-threaded:
  `julia -t 4 --project=. scripts/run_interpolation_benchmark.jl full --nested-covariates`.
  Each hour-fit task allocates ~1.6 MB, and past a few threads that allocation contention makes
  the loop slower (on the 24-core box, 4 threads beat 8 and 24; single-threaded is ~3x slower).
  The output does not depend on the thread count. On new hardware, re-derive the best count with
  `scripts/profile_hour_fit.jl`.
- **Never call `BLAS.set_num_threads`.** `tps` factorizes a dense (n+3)×(n+3) system, and threaded
  LU changes its RMSE in the last digits, which propagates into `metrics_pooled.csv`,
  `paired_comparisons.csv` and `claim_assessment.csv`. The BLAS thread count is part of what makes
  published numbers reproducible. Its default follows Julia's `Sys.CPU_THREADS` (on this Mac, the 2
  performance cores), so it differs between machines: runs record `julia_threads`, `blas_threads`,
  `cpu` and `cpu_threads` in their provenance, so two runs can be checked against each other.
- If `ci_high` in `paired_comparisons.csv` moves only in its last digit or two, and nothing else
  changes, that is benign floating-point non-associativity, not a regression. See the comment on
  `_daily_bootstrap_delta` in `src/benchmark/InterpolationBenchmarkBootstrap.jl`.

## Architecture

### `src/` layout: the directory decides how a file is loaded

```
src/
  MixedGWR.jl      package entry point (path fixed by Project.toml)
  load_modules.jl  the loader every script and test goes through
  core/            files `include`d into `module MixedGWR` — kernels, weights, station distances,
                   local solvers, mixed/multiscale GWR, metrics
  sources/         one standalone module per data source or ingest stage
  selection/       standalone modules: the variable-selection searches
  models/          standalone modules: the estimators, plus CovariateGroups (shared vocabulary)
  benchmark/       the InterpolationBenchmark fragments + standalone evaluation/diagnostic modules
  mger/            the MGERPipeline fragments + MGERDataPrep
  util/            TableIO, RunProvenance — domain-free plumbing shared across tiers
```

Three loading disciplines:

1. **`core/`** files define no module of their own. `src/MixedGWR.jl` `include`s them, and they
   are reached via `using MixedGWR`. Never `include` them from anywhere else.
2. **Standalone modules** (every `PascalCase.jl` in `sources/`, `selection/`, `models/`,
   `benchmark/`, `mger/`, `util/`, except `MGERPipeline.jl` and the `InterpolationBenchmark*.jl`
   files) each define their own `module X`, and are loaded only through `load_standalone_modules`.
3. **`MGERPipeline.jl` and `InterpolationBenchmark.jl` are not modules.** They are top-level
   fragments evaluated into `Main` by `load_pipeline`, after `using MixedGWR`. Each one includes
   its own fragment files, which share one namespace, so include order only needs to put shared
   consts and structs first.

Lowercase subdirectories inside a tier (`benchmark/diagnostics/`, `benchmark/no_rain/`,
`models/dem/`, `models/joint/`, `mger/pipeline/`, `selection/era5/`, `selection/joint/`,
`sources/fy4b/`, …) hold fragments `include`d into their parent module or pipeline. Never load
them on their own. `MGERConfig` stays in `MGERPipeline.jl` because it is `load_pipeline`'s
sentinel.

Adding a file: a reusable GWR primitive (anything two modules would otherwise each copy) goes in
`core/`, plus an `include` line in `src/MixedGWR.jl`. Anything else becomes a standalone module in
the matching directory, and the loader finds it by name with no registration.

Do not create `src/data/`. `.gitignore`'s bare `data/` pattern matches at any depth, so files there
would be silently untracked. (`docs` is ignored only at the top level, as `/docs/`.)

### Loading `src/` from a script or test

There is exactly one idiom:

```julia
include(joinpath(ROOT, "src", "load_modules.jl"))
load_pipeline("InterpolationBenchmark")            # MGERPipeline / InterpolationBenchmark
load_standalone_modules("BenchmarkDiagnostics")    # any module; dependencies load first
using Main.BenchmarkDiagnostics
```

- Never `include` a standalone module file directly. A second `include` compiles a second,
  type-incompatible copy of the module.
- Do **not** add `pushfirst!(LOAD_PATH, joinpath(ROOT, "src"))`. It makes `using MixedGWR` load a
  second copy of the package, which is a hard error on Julia 1.11.
- `locate_src_file` resolves a file by basename across all of `src/` and refuses when a name
  matches zero files or two. So every basename, fragments included, must be unique. Watch for
  leftover copies after moving a file.
- Inside a standalone module, reach a sibling with `using Main.X`. If you also need qualified
  calls, add `using Main: X`, because `using Main.X: a, b` does not bind `X`.

### Interpolation benchmark invariants

- Opt-in flags add methods or products without moving any existing metric row; the end-to-end
  test asserts this. An option that changes rows by design gets its own output suffix.
- A product's position in the run's product list sets its covariate-selection seed (`run_seed` in
  `InterpolationBenchmarkFold.jl`), so runs are only directly comparable on the same product list.
- By default the CLI scores uncalibrated IMERG (`GPM_uncal`, suffix `_gpmuncal`; `--gpm-cal` for
  calibrated `GPM`) and leaves FY4B out (suffix `_nofy4b`; `--with-fy4b` restores it).
  `benchmark_config`'s keywords default the same way; the verify scripts that reproduce the
  calibrated, FY4B baselines pass `gpm_uncal=false, fy4b=true` explicitly.
- The paper's `benchmark` step runs `--with-fy4b --fy4b-file
  output/fy4b_rebuild_2022_2024/fy4b_w3_h0.csv --fy4b-qm --fy4b-qm-adaptive`.
- `hurdle_gwr` (`InterpolationBenchmarkHurdle.jl`) is deliberately disabled and absent from
  `BENCHMARK_RUNS`.
- Every flag's details (FY4B_QM and its options, the fusion variants, `--matched-products`, the
  final run's two configurations) are in `.claude/rules/benchmark-fy4b-flags.md`, which loads when a
  benchmark or FY4B file is opened. Every FY4B try is listed, in words
  only, in `git show 529c9c9^:paper/fy4b_tries.csv`; the numbers and commits are in the removed register,
  `git show 11e1d61:Projects_Pending_Handover/fy4b_tries.md`.

## Working rules

- `scripts/` handles the process flow and calls into `src/`. Reusable algorithms live in `src/`.
  Do not put one-off experiment workflows in `src/`.
- `src/` takes data and configuration as parameters and never reads fixed local absolute paths.
- Directories: `data/raw/` holds raw data (do not modify), `data/processed/` holds cleaned or
  matched data, `output/` holds all program results (never write results back to `data/`),
  and a paper (`reports/paper/`) or written report goes in `reports/` (gitignored). Never create scratch
  scripts, data or images in the repo root.
- `scripts/gee/` holds the Earth Engine exports, and `scripts/archive/` the closed experiments the paper
  does not use. Never move a script that `reports/paper/sources.toml` runs: its recorded path is compared
  with the step's command, so the result would show as CHANGED. Comments in `src/` and the paper's scripts
  still name archived scripts as `scripts/<name>`, because editing those files flags paper steps too.
- `output/`'s top level holds only what the paper or a live script uses; `output/README.md` lists it.
  A log goes in `output/logs/`, and a closed experiment's folder in `output/archive/` (scripts still
  look at the top level, so move it back to rerun one: `output/archive/MOVED.csv`). Never rename or
  move a folder that `reports/paper/sources.toml` names: the paper's provenance records its path.
- Only modify code relevant to the current task. Avoid unrelated refactoring, keep existing
  function names and parameters unless the task needs a change, and never delete existing
  functionality. If you notice other problems, point them out instead of fixing them.
- Prefer simple, concise implementations that match the surrounding code.
- A script whose outputs reach the paper records its provenance (`start_provenance` /
  `finish_provenance!`), and every figure, table and cited number gets a step in
  `reports/paper/sources.toml`; the paper never types a result. Details: `.claude/rules/paper-provenance.md`;
  `/paper-check` checks it.
- The RQ1/RQ2 scripts (`run_heavy_rain_event_evaluation.jl`, `run_satellite_temporal_evaluation.jl`,
  `run_heavy_core_diagnostics.jl`) follow the benchmark's defaults; their options and the paper's
  commands are in `.claude/rules/rq-scripts.md`.
