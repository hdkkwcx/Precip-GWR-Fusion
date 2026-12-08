// Brief report: satellite precipitation where gauges are sparse, and what gauge–satellite fusion adds.
// Figures and numbers: scripts/plot_brief_report.py; event fields: scripts/run_heavy_rain_event_fusion.jl.
// Compile from this folder: typst compile brief_report.typ

#let N = json("tables/numbers.json")
#let val(key) = N.at(key).replace("-", "−")
#let mag(key) = N.at(key).replace("-", "")

#set document(title: "Correcting satellite precipitation against rain gauges with GWR / MGWR: brief report")
#set page(paper: "a4", margin: (x: 1.7cm, top: 1.4cm, bottom: 1.4cm), numbering: "1")
#set text(font: "Libertinus Serif", size: 10pt)
#set par(justify: true, leading: 0.5em, spacing: 0.6em)
#set list(spacing: 0.45em)
#show heading.where(level: 1): it => block(above: 0.9em, below: 0.45em, text(size: 11.5pt, weight: "bold", it.body))
#show figure.caption: set text(size: 8.5pt)
#show figure: set block(above: 0.6em, below: 0.6em)

#align(center)[
  #text(size: 14pt, weight: "bold")[Correcting satellite precipitation against rain gauges with GWR / MGWR] \
  #text(size: 10pt)[Brief report: FY4B, GPM and GSMaP against 237 hourly gauges, and what gauge–satellite fusion adds]
]

#grid(columns: (1fr, 6.2cm), column-gutter: 0.5cm, align: horizon,
  [
    *Data.* 237 hourly gauges in the Shiyan study area (Fig. 1), June 2022 – December 2024. FY4B, GPM
    (IMERG, uncalibrated) and GSMaP sampled at the gauges, on the hours all three share.

    *Methods.*
    - Skill: _r_, RMSE, relative bias, POD, CSI; 7-day block bootstrap.
    - Interpolation (gauges only): IDW, ADW, TPS, GWR.
    - Correction: MGWR. Fusion: agreement blend MGWR, satellite-wet blend MGWR.
    - Combining products: mean merge, OLS merge.
    - Validation: balanced spatial 5-fold cross-validation; Holm correction.
  ],
  figure(image("figures/fig1_map.png", width: 100%),
    caption: [Gauges by local relief; stars: event peaks.]),
)

= 1  Spatial: six heavy-rain days (more than three gauges above 50 mm)

#figure(image("figures/fig2_events.png", width: 100%),
  caption: [(a) The localized storm of 2023-07-31: event rain at each gauge, and _r_ of each field against the gauges.
  (b, c) All six events and their mean. Fusion = OLS merge of the three products + agreement blend MGWR.])

- GPM and GSMaP place the rain about equally well (mean _r_ #val("event_r_GPM") and #val("event_r_GSMaP"));
  FY4B is weaker (#val("event_r_FY4B")) and loses the pattern on event 4.
- GSMaP overestimates the amounts: mean RMSE #val("event_rmse_GSMaP") mm, against #val("event_rmse_GPM") mm for GPM.
- Satellites see small storms the gauges miss: on event 5 ADW reaches _r_ #val("strip_r_ADW"), GPM
  #val("strip_r_GPM"). Fusion has the best mean (_r_ #val("event_r_Fusion"), RMSE #val("event_rmse_Fusion") mm).

= 2  Temporal: wet hours by intensity, season and region

#figure(image("figures/fig3_temporal.png", width: 100%),
  caption: [Wet hours only (gauge ≥ 0.1 mm/h, #N.n_wet_hours gauge-hours). Relative bias = (satellite − gauge) / gauge.])

- All three underestimate wet-hour rain (#val("rb_wet_FY4B")% FY4B, #val("rb_wet_GPM")% GPM,
  #val("rb_wet_GSMaP")% GSMaP). Above 20 mm/h each misses #mag("rb_severe_GSMaP")–#mag("rb_severe_GPM")% of
  the rain, although most of those hours are flagged wet (POD #N.pod_severe_FY4B–#N.pod_severe_GSMaP).
- Winter rain is almost invisible (POD #N.pod_djf_FY4B, #N.pod_djf_GPM, #N.pod_djf_GSMaP); detection is best in
  summer and autumn.
- The relief regions differ by at most #N.rb_region_gap_GSMaP points in bias: terrain does not change the skill here.

= 3  Fusion: held-out gauges, #N.n_matched million gauge-hours

#figure(image("figures/fig4_fusion.png", width: 100%),
  caption: [(a) RMSE raw, after MGWR and after agreement blend MGWR; lines: gauge-only interpolation.
  (b, c) Gain of agreement blend MGWR over ADW.])

- *Best interpolation:* ADW (RMSE #N.rmse_adw mm/h). IDW is #val("idw_vs_adw")% worse, GWR #val("gwr_vs_adw")%,
  TPS #val("tps_vs_adw")%. No raw product beats ADW.
- *Best fusion:* agreement blend MGWR beats ADW with GPM (+#val("gain_blend_GPM")%), the mean merge
  (+#val("gain_blend_Mean")%) and the OLS merge (+#val("gain_blend_OLS")%). The lowest RMSE is the OLS merge
  with satellite-wet blend MGWR (+#val("gain_best")%). MGWR alone beats ADW with no single product.
- *Where it helps:* far from gauges (OLS merge +#val("near_blend_OLS")% within 20 km, +#val("far_blend_OLS")% at
  50–100 km) and in heavy hours (≥ 8 mm/h: +#val("gain_blend_ge8_FY4B") to +#val("gain_blend_ge8_Mean")%).
- *Three products vs one:* the OLS merge is #val("ols_vs_gpm_raw")% better than raw GPM, but adds only
  #val("ols_vs_gpm_blend")% [#val("ols_vs_gpm_blend_lo"), #val("ols_vs_gpm_blend_hi")] once fused; the mean
  merge adds nothing significant. GPM carries most of the signal.

= 4  Flood forecasting (outlook)

Fusion helps most where floods start, in heavy hours and far from gauges, yet the satellites still miss
over 80% of the most intense rain. Testing the effect on discharge needs hourly discharge and basin
outlines, which the project does not have yet.
