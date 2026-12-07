// Brief report: satellite precipitation where gauges are sparse, and what gauge–satellite fusion adds.
// Figures and tables: scripts/plot_brief_report.py; event fields: scripts/run_heavy_rain_event_fusion.jl.
// Compile from this folder: typst compile brief_report.typ

#let N = json("tables/numbers.json")
#let E = json("tables/events.json")
#let M = json("tables/methods.json")
#let val(key) = N.at(key).replace("-", "−")
#let fix(s) = s.replace("-", "−")

#set document(title: "Satellite rainfall and gauge–satellite fusion: brief report")
#set page(paper: "a4", margin: (x: 1.8cm, top: 1.6cm, bottom: 1.6cm), numbering: "1")
#set text(font: "Libertinus Serif", size: 10pt)
#set par(justify: true, leading: 0.55em, spacing: 0.75em)
#set heading(numbering: none)
#show heading.where(level: 1): it => block(above: 1.0em, below: 0.5em, text(size: 12pt, weight: "bold", it.body))
#show figure.caption: set text(size: 8.5pt)
#show figure: set block(above: 0.8em, below: 0.8em)
#set table(stroke: none, inset: (x: 3.5pt, y: 2.4pt))
#show table: set text(size: 8pt)

#align(center)[
  #text(size: 15pt, weight: "bold")[Can satellites see the rain the gauges miss?] \
  #v(0.15em)
  #text(size: 10.5pt)[FY4B, GPM and GSMaP against 237 hourly gauges, and what gauge–satellite fusion adds]
]
#v(0.4em)

#grid(columns: (1fr, 7.6cm), column-gutter: 0.6cm,
  [
    *Data.* 237 hourly rain gauges in the Shiyan study area (109.4–111.6°E, 31.2–33.4°N, Fig. 1), June 2022 –
    December 2024. Products: FY4B, GPM (IMERG, uncalibrated) and GSMaP, sampled at the gauges. Every
    comparison uses the hours all three products and the gauges share.

    *Methods (names only).*
    - Skill: Pearson _r_, RMSE, relative bias, POD, CSI; 7-day block bootstrap.
    - Gauge-only interpolation: IDW, ADW, TPS, GWR.
    - Satellite correction: MGWR.
    - Fusion: agreement blend MGWR, satellite-wet blend MGWR.
    - Combining products: mean merge, OLS merge.
    - Validation: balanced spatial 5-fold cross-validation (held-out gauges); Holm correction.

    *Answers in brief.*
    + *Space.* GPM and GSMaP place heavy-rain cores (mean event _r_ #E.rows.last().r_GPM_uncal and
      #E.rows.last().r_GSMaP); FY4B is weaker (#E.rows.last().r_FY4B). GSMaP's amounts are too large.
    + *Time.* All three miss most of the rain in intense hours (#fix(N.rb_severe_GSMaP) to
      #fix(N.rb_severe_GPM)% at ≥20 mm/h) and nearly all winter rain; relief makes little difference.
    + *Fusion.* Agreement blend MGWR beats the best gauge-only method (ADW) by up to #val("gain_blend_OLS")%,
      and by #val("far_blend_OLS")% at gauges 50–100 km from the nearest neighbour.
    + *Three products vs one.* Merging helps the raw field (+#val("ols_vs_gpm_raw")% over GPM) but adds only
      #val("ols_vs_gpm_blend")% once fused: GPM carries most of the signal.
  ],
  figure(image("figures/fig1_map.png", width: 100%),
    caption: [Study area, gauges by local relief, and the peak gauge of each heavy-rain event (1–6).]),
)

= 1  Spatial pattern on heavy-rain days

Six events with more than three gauges above 50 mm in one 08–08 day: four widespread, two localized
(Fig. 2, Table 1). Each source is accumulated over the hours all sources share (21–23 h).

*Answer.* The satellites capture the large-scale structure of most storms but not reliably: on event 2 all
three reach _r_ ≥ 0.80, while on event 1, where rain fell almost uniformly, no source (gauge interpolation
included) reproduces the gauge pattern. GPM is the most dependable product (lowest RMSE of the three,
#E.rows.last().rmse_GPM_uncal mm). GSMaP places the rain as well as GPM but overestimates it
(RMSE #E.rows.last().rmse_GSMaP mm; #E.rows.at(3).rmse_GSMaP mm on event 4). FY4B is the weakest and loses the pattern on event 4.
On the localized event 5 the gauges alone fail (ADW _r_ #fix(E.rows.at(4).r_ADW)) while GPM finds the core
(#E.rows.at(4).r_GPM_uncal): this is where satellites add what sparse gauges cannot. Fusion has the best
mean of all sources (_r_ #E.rows.last().r_FUSED_3, RMSE #E.rows.last().rmse_FUSED_3 mm).

#figure(
  table(columns: 13, align: (center, left, center) + (right,) * 10,
    table.hline(),
    table.header(
      table.cell(rowspan: 2)[*\#*], table.cell(rowspan: 2)[*Day*], table.cell(rowspan: 2)[*Gauges \ >50 mm*],
      table.cell(colspan: 5, align: center)[*Spatial _r_*], table.cell(colspan: 5, align: center)[*RMSE (mm)*],
      table.hline(start: 3, end: 8, stroke: 0.4pt), table.hline(start: 8, end: 13, stroke: 0.4pt),
      ..(E.labels.map(l => [#l.replace(" (gauges)", "").replace(" (3 products)", "")]) * 2),
    ),
    table.hline(stroke: 0.5pt),
    ..E.rows.map(r => (
      [#r.id], [#r.day], [#r.n_heavy],
      ..E.sources.map(s => [#fix(r.at("r_" + s))]),
      ..E.sources.map(s => [#r.at("rmse_" + s)]),
    )).flatten(),
    table.hline(),
  ),
  caption: [Spatial agreement per event and the mean over the six. Fusion = OLS merge (3) + agreement blend MGWR.],
)

#figure(image("figures/fig2_events.png", width: 100%),
  caption: [Event rain at each gauge. ADW and Fusion are out-of-fold: each gauge is estimated with its fold
  held out. Fusion = OLS merge of the three products + agreement blend MGWR. Panel text: spatial _r_ and
  RMSE (mm) against the gauges.])

= 2  Temporal skill: intensity, season and region

Wet hours only (gauge ≥ 0.1 mm/h; #N.n_wet_hours gauge-hours), in the hourly rain classes of the code base.

*Answer.* All three products underestimate wet-hour rain (relative bias #val("rb_wet_FY4B")% FY4B,
#val("rb_wet_GPM")% GPM, #val("rb_wet_GSMaP")% GSMaP), and the deficit grows with intensity: above 20 mm/h each
loses more than 80% of the rain, although they still flag most of those hours as wet (POD
#N.pod_severe_FY4B–#N.pod_severe_GSMaP). Light rain is the opposite case: GSMaP overestimates it
(#val("rb_light_GSMaP")%), and FY4B detects only #N.pod_light_FY4B of light hours. Detection is highest in summer
and autumn; winter is nearly invisible (POD #N.pod_djf_FY4B FY4B, #N.pod_djf_GPM GPM, #N.pod_djf_GSMaP
GSMaP). The two relief regions differ by at most #N.rb_region_gap_GSMaP points in bias, so terrain does
not change the satellite skill at the scale of this network. Hourly wet-hour _r_ stays low
(#N.r_wet_FY4B–#N.r_wet_GPM).

#figure(image("figures/fig3_temporal.png", width: 100%),
  caption: [Wet-hour skill by gauge rain class, season and relief region. Relative bias = (satellite −
  gauge) / gauge over the class.])

= 3  Gain from gauge–satellite fusion

Held-out gauges, #N.n_matched million gauge-hours, every method on the same cells.

#figure(image("figures/fig4_fusion.png", width: 100%),
  caption: [(a) RMSE of each product raw, after MGWR and after agreement blend MGWR; vertical lines:
  gauge-only interpolation. (b, c) Gain of agreement blend MGWR over ADW by gauge rain class and by distance
  to the nearest training gauge.])

#figure(
  table(columns: 6, align: (left, right, right, right, right, left),
    table.hline(),
    table.header([*Method*], [*RMSE (mm/h)*], [*r*], [*CSI ≥ 8 mm/h*], [*Gain vs ADW (%)*], [*95% CI*]),
    table.hline(stroke: 0.5pt),
    ..M.enumerate().map(((i, r)) => {
      let first = i == 0 or M.at(i - 1).family != r.family
      let head = if not first { () } else if i == 0 { (table.cell(colspan: 6)[_#(r.family)_],) } else {
        (table.hline(stroke: 0.3pt), table.cell(colspan: 6)[_#(r.family)_])
      }
      head + ([#h(0.6em)#r.name], [#r.RMSE], [#r.r], [#r.CSI_8],
        if r.sig [*#fix(r.gain)*] else [#fix(r.gain)], [#fix(r.ci)])
    }).flatten(),
    table.hline(),
  ),
  caption: [Methods ranked against ADW. Bold: significant after Holm correction.],
)

*Answer.*
- *Interpolation.* ADW is the best gauge-only method (RMSE #N.rmse_adw mm/h); IDW is #val("idw_vs_adw")% worse,
  GWR #val("gwr_vs_adw")% and TPS #val("tps_vs_adw")%. No raw product beats it at the gauges.
- *Fusion.* MGWR alone corrects much of each product's error but stays behind ADW for every single product.
  Agreement blend MGWR is the fusion that pays: it beats ADW with GPM (+#val("gain_blend_GPM")%), the mean merge
  (+#val("gain_blend_Mean")%) and the OLS merge (+#val("gain_blend_OLS")%); the lowest RMSE overall is the OLS
  merge with satellite-wet blend MGWR (+#val("gain_best")%). FY4B and GSMaP alone give no significant gain.
- *Where it helps.* The gain grows with distance from the nearest gauge (OLS merge +#val("near_blend_OLS")%
  within 20 km, +#val("far_blend_OLS")% at 50–100 km) and in heavy hours (≥ 8 mm/h: +#val("gain_blend_ge8_FY4B")%
  to +#val("gain_blend_ge8_Mean")%). At 2–4 mm/h it disappears.
- *Three products vs one.* The OLS merge is #val("ols_vs_gpm_raw")% better than GPM as a raw field (the mean
  merge #val("mean_vs_gpm_raw")% worse), and #val("ols_vs_gpm_mgwr")% better after MGWR. After the agreement
  blend the OLS merge adds only #val("ols_vs_gpm_blend")% [#val("ols_vs_gpm_blend_lo"),
  #val("ols_vs_gpm_blend_hi")] over GPM, and the mean merge #val("mean_vs_gpm_blend")% (not significant).
  Combining is worth it only through the OLS merge, and only slightly.

= 4  Outlook: flood forecasting

Fusion helps most where flood forecasting needs it: in heavy hours and far from gauges, i.e. in ungauged
headwaters. Its limits are equally clear: every product loses more than 80% of the rain in the most intense
hours, and fusion lowers the error there by only a few percent. Whether the corrected rain improves discharge
simulation cannot be tested yet: the project has no river-discharge or basin data. With hourly discharge at
hydrological stations and their basin outlines, the next step is: basin-mean rain from gauges only (ADW),
each product and the fused field; its lagged correlation with discharge; and a rainfall–runoff model driven
by each, scored by NSE, KGE and peak timing.
