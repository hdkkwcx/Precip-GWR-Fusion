#!/usr/bin/env julia

# Gauge-only and gauge-satellite fusion fields on the RQ1 heavy-rain events, beside the three raw
# products, for the brief report (`reports/Interim_results/brief/`).
#
#   julia --project=. scripts/run_heavy_rain_event_fusion.jl \
#     --fy4b-file output/fy4b_rebuild_2022_2024/fy4b_w3_h0.csv --from 2022-06
#
# The events are the six RQ1 selected with the same flags (`run_heavy_rain_event_evaluation.jl`); none
# is selected again. Sources:
# - FY4B, GPM_uncal and GSMaP, read as RQ1 reads them;
# - ADW and FUSED_3: out-of-fold fields of the paper's benchmark run (balanced spatial folds, so each
#   gauge's value comes from the fold that held it out): gauge-only ADW, and the OLS merge of the three
#   products + agreement-blend MGWR. GPM_uncal + agreement-blend MGWR is left out: one fold lacks it
#   for two hours of 2022-06-26 and of 2023-08-26, which would shorten those events' windows.
#
# Each event is scored over the hours the gauges and all five sources share (`event_hours`), which
# must be RQ1's own window, and the FY4B, GPM and GSMaP rows must reproduce RQ1's; both are checked
# before anything is written. Writes RQ1's folder plus `_fusion`: event_metrics.csv,
# event_metrics_summary.csv, station_event_totals.csv, provenance.csv.

# RQ1's script, for its inputs, analysis window, `OUTDIR` and `summarize_metrics`; its `main` does not run.
include(joinpath(@__DIR__, "run_heavy_rain_event_evaluation.jl"))

const BENCHMARK_DIR = joinpath(ROOT, "output",
    "interpolation_benchmark_full_joint_covariates_nested_mgwrintercept_only_satwetblend_blendagrenv_" *
    "fusedanchor_fy4bw3h0_fy4bqm_fy4bqmadapt_gpmuncal", "balanced_spatial")
const OOF_FILES = [
    "ADW" => joinpath(BENCHMARK_DIR, "merged_ols", "oof_adw.csv"),
    "FUSED_3" => joinpath(BENCHMARK_DIR, "merged_ols", "oof_blend_agrenv_mgwr.csv"),
]
const FUSION_DIR = OUTDIR * "_fusion"
# RQ1's metrics the raw products' rows must reproduce.
const CHECKED_METRICS = [:n, :r, :Bias, :RMSE, :CSI_50]

"""Fail unless each raw product's row equals RQ1's `common_hours` row for the same event."""
function check_against_rq1(metrics::DataFrame, rq1::DataFrame)
    for row in eachrow(metrics[in.(metrics.product, Ref(PRODUCTS)), :])
        match = rq1[(rq1.window .== "common_hours") .& (rq1.event_day .== row.event_day) .&
            (rq1.product .== row.product), :]
        nrow(match) == 1 || error("RQ1 has $(nrow(match)) rows for $(row.event_day) $(row.product)")
        for column in CHECKED_METRICS
            a, b = row[column], match[1, column]
            isequal(a, b) || isapprox(a, b; rtol=1e-9) ||
                error("$(row.event_day) $(row.product) $column: $a here, $b in RQ1")
        end
    end
    return nothing
end

function fusion_events_main()
    FY4B_FILE === nothing && throw(ArgumentError("give RQ1's --fy4b-file <path> (and --from YYYY-MM)"))
    events_file = joinpath(OUTDIR, "selected_events.csv")
    rq1_file = joinpath(OUTDIR, "event_metrics.csv")
    provenance = start_provenance(ROOT, FUSION_DIR; inputs=[
        joinpath(STUDY_DATA, "hubei_obs_hourly_2022_2025_JunSep.csv"),
        (joinpath(STUDY_DATA, file) for (_, file) in PRODUCT_FILES)..., last.(OOF_FILES)...,
        joinpath(STUDY_DATA, "station_meta.csv"), events_file, rq1_file])
    events = CSV.read(events_file, DataFrame)
    events.day = Date.(string.(events.day))
    rq1 = CSV.read(rq1_file, DataFrame)
    rq1.event_day = Date.(string.(rq1.event_day))

    println("Reading hourly tables ...")
    obs_times, obs_ids, Y_obs, products, lonlat = load_inputs()
    for (source, path) in OOF_FILES
        times, ids, Y = read_hourly_wide(path)
        products[source] = align_to_reference(obs_times, obs_ids, times, ids, Y)
    end
    sources = vcat(PRODUCTS, first.(OOF_FILES))

    days, obs_daily = daily_totals(obs_times, Y_obs)
    day_column = Dict(day => k for (k, day) in enumerate(days))
    metric_rows = NamedTuple[]
    station_rows = NamedTuple[]
    for event in eachrow(events)
        hours = event_hours(obs_times, Y_obs, products, event.day)
        hours.common_hours == event.common_hours ||
            error("$(event.day): $(hours.common_hours) common hours with the fused fields, $(event.common_hours) in RQ1")
        totals = event_station_totals(Y_obs, products, hours.hour_idx)
        for source in sources
            scores = spatial_metrics(totals.obs, totals.sat[source], lonlat)
            push!(metric_rows, merge((; event_day=event.day, event_type=event.event_type, product=source,
                window="common_hours", hours=length(hours.hour_idx)), scores))
            for i in findall(totals.keep)
                push!(station_rows, (;
                    event_day=event.day, event_type=event.event_type, window="common_hours", product=source,
                    station_id=obs_ids[i], lon=lonlat[i, 1], lat=lonlat[i, 2],
                    obs_24h_mm=obs_daily[i, day_column[event.day]],
                    obs_mm=totals.obs[i], sat_mm=totals.sat[source][i],
                    diff_mm=totals.sat[source][i] - totals.obs[i],
                ))
            end
        end
    end
    metrics = DataFrame(metric_rows)
    stations = DataFrame(station_rows)
    check_against_rq1(metrics, rq1)
    lonlat_by_id = Dict(id => (lonlat[i, 1], lonlat[i, 2]) for (i, id) in enumerate(obs_ids))
    summary = summarize_metrics(metrics, stations, lonlat_by_id)

    write_csv_atomic(joinpath(FUSION_DIR, "event_metrics.csv"), metrics)
    write_csv_atomic(joinpath(FUSION_DIR, "event_metrics_summary.csv"), summary)
    write_csv_atomic(joinpath(FUSION_DIR, "station_event_totals.csv"), stations)
    show(select(metrics, :event_day, :product, :hours, :n, :r, :RMSE, :Bias); allrows=true, allcols=true)
    println("\n\nMean over the six events:")
    show(select(summary[summary.statistic .== "mean_over_events", :], :product, :n_events, :r, :RMSE, :Bias);
        allrows=true, allcols=true)
    write_csv_atomic(joinpath(FUSION_DIR, "provenance.csv"), finish_provenance!(provenance, ROOT))
    println("\n\nWrote $(relpath(FUSION_DIR, ROOT))")
    return FUSION_DIR
end

if abspath(PROGRAM_FILE) == @__FILE__
    fusion_events_main()
end
