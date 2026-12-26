# Mixed Geographically Weighted Regression (MGWR) in Julia

[![CI](https://github.com/hdkkwcx/Precip-GWR-Fusion/actions/workflows/CI.yml/badge.svg)](https://github.com/hdkkwcx/Precip-GWR-Fusion/actions/workflows/CI.yml)

> Translated from R package GWmodel

## Examples

- Spatial: the `"GWR"` testset in [test/test-gwmodel.jl](test/test-gwmodel.jl), which compares against
  R's `GWmodel` and is the only test that needs R

- SpatioTemporal: [test/test-ST_GWR.jl](test/test-ST_GWR.jl), which checks `ST_GWR_fast!` against `ST_GWR`

Both read the Shiyan fixture `data/prcp_st174_shiyan.csv` and run from
[test/test-shiyan-fixture.jl](test/test-shiyan-fixture.jl), which skips them when it is absent.
The original `example/` scripts were removed in commit `3b06d88`; recover one with
`git show 3b06d88^:example/ex01_spatial.jl`.

## Project layout

The package is `MixedGWR`; the research project around it corrects FY4B, GPM and GSMaP satellite
precipitation against rain gauges.

| Folder | Holds |
|---|---|
| `src/` | Reusable code: the GWR library (`core/`: kernels, distances, local solvers, mixed/multiscale GWR, metrics), data sources, variable selection, models, evaluation (`benchmark/`), the MGER pipeline and shared utilities (`util/`). See `CLAUDE.md` for how each tier is loaded. |
| `scripts/` | Entry points, grouped by prefix: `download_*` fetch raw data (with the Earth Engine exports in `gee/`), `prepare_*` build `data/processed/`, `run_*` are the analyses, `verify_*` regression gates, `plot_*` the figures, and `make_paper.jl` rebuilds the paper. `archive/` holds closed experiments the paper does not use; a comment that still says `scripts/<name>` for one of them means `scripts/archive/<name>`. |
| `test/` | `julia --project=. -e 'using Pkg; Pkg.test()'` |
| `data/` | Research inputs (gitignored): `raw/`, `processed/`, and a few older files at the top level. |
| `output/` | Every program result, one folder per run, with its provenance (gitignored). |
| `reports/` | Removed on 2026-12-19, and gitignored. It held the draft paper (`paper/`), the interim reports (`Interim_results/`) and two FY4B notes (`NOWAY/`); see below to restore it. |
| `reference_code/` | Git submodule with the earlier code this project grew from; kept for reference, never loaded. |

## Reproduce the paper

The draft paper was removed on 2026-12-19, so restore it before using the commands below. Git last held it
at `529c9c9^`, at the top level; the newest `sources.toml` was saved outside the repository.

```sh
mkdir -p reports && git archive 529c9c9^ paper | tar -x -C reports   # likewise Interim_results, NOWAY
cp ~/Documents/GGGG_reports_keep/sources.toml reports/paper/
"$MIXEDGWR_PYTHON" scripts/export_paper_numbers.py                   # then check_paper_provenance.py passes
```

```sh
julia --project=. scripts/make_paper.jl                # what is reused, what would rerun (changes nothing)
julia --project=. scripts/make_paper.jl --only fig06b  # one figure or table and the steps behind it
julia --project=. scripts/make_paper.jl --run          # on a clean tree: rerun stale steps, refresh reports/paper/
```

`reports/paper/sources.toml` is the record: every figure and cited number names the step that makes it,
and every step its exact command, its inputs and what it needs. The dry run lists all of them,
including the data steps (which it never runs) and their inputs. In short, with `<fy4b>` for
`--fy4b-file output/fy4b_rebuild_2022_2024/fy4b_w3_h0.csv` (the rebuilt FY4B, the paper's third
product) and each plot script given the folder of the run it draws:

| Paper | Step chain |
|---|---|
| Fig. 1 | `plot_study_area_map.py` (from `data/dem_ShiYan_1km.tif`, see `scripts/download_dem_shiyan.jl`) |
| Figs. 2-3 | `run_heavy_rain_event_evaluation.jl <fy4b> --from 2022-06` → `plot_heavy_rain_events.py` |
| Fig. 4 | `run_satellite_temporal_evaluation.jl --with-fy4b <fy4b> --from 2022-06 --block-days 7` → `plot_satellite_temporal_evaluation.py` |
| Figs. 6-7, Table 3 | `run_interpolation_benchmark.jl full … --with-fy4b <fy4b> --fy4b-qm --fy4b-qm-adaptive` → `run_claim_reassessment.jl` → `run_gauge_satellite_fusion.jl` (both given the run folder and `<fy4b> --matched-products --block-days 7`) → `plot_gauge_satellite_fusion.py` |

Figure numbers are still a draft. A figure's number lives in its `reports/paper/figures/` file name and its
`id` in `sources.toml`, not in the script names. `python scripts/check_paper_provenance.py` checks
that everything in the paper traces back to committed code.

A result made before its code changed is reported as CHANGED and never rerun on its own. After
changing analysis code, rerun the affected steps with `--run --force <step>`, or, if the change
cannot move the result, record that review as the step's `reviewed` commit in `sources.toml`.

## References

1. <https://github.com/GWmodel-Lab/GWmodel>

2. <https://github.com/rpkgs/GWmodel>

## License

MIT, see [LICENSE](LICENSE). The `reference_code/` submodule is a separate repository and is not
covered by it.
