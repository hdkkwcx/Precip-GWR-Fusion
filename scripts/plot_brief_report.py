"""Figures and tables of the brief report (`reports/Interim_results/brief/brief_report.typ`).

    "$MIXEDGWR_PYTHON" scripts/plot_brief_report.py

Reads finished runs only (nothing is fitted here):
- the six heavy-rain events with gauge-only and fusion fields beside the raw products
  (`scripts/run_heavy_rain_event_fusion.jl`, RQ1's folder plus `_fusion`) and RQ1's `selected_events.csv`;
- the wet-hour scores by intensity class, season and relief region (`run_satellite_temporal_evaluation.jl`);
- the fusion scores on the matched sample (`run_gauge_satellite_fusion.jl --matched-products`);
- the DEM and gauge list of `plot_study_area_map.py`, whose readers it reuses.

Writes `reports/Interim_results/brief/figures/*.png` and `reports/Interim_results/brief/tables/numbers.json`.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LightSource, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

from plot_provenance import write_plot_provenance
from plot_study_area_map import (AXIS, DEM, ELEVATION, INK, INK_SECONDARY, LANDFORM, MUTED, REGION_LABELS,
                                 REGION_MARKERS, REGIONS, STATIONS, SURFACE, read_dem, read_gauges, scale_bar)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
EVENT_DIR = OUT / "heavy_rain_events_fy4bw3h0_gpmuncal_from202206"
EVENT_FUSION_DIR = OUT / "heavy_rain_events_fy4bw3h0_gpmuncal_from202206_fusion"
TEMPORAL_DIR = OUT / "satellite_temporal_evaluation_fy4bw3h0_gpmuncal_from202206_block7d"
FUSION_DIR = OUT / "gauge_satellite_fusion_fy4bw3h0_fy4bqm_fy4bqmadapt_gpmuncal_matched_block7d"
REPORT = ROOT / "reports" / "Interim_results" / "brief"
FIG_DIR = REPORT / "figures"
TABLE_DIR = REPORT / "tables"

GRID = "#e1e0d9"
PRODUCTS = ["FY4B", "GPM_uncal", "GSMaP"]
COLORS = {"FY4B": "#2a78d6", "GPM_uncal": "#eb6834", "GSMaP": "#1baf7a", "MERGED_OLS": INK}
MARKERS = {"FY4B": "s", "GPM_uncal": "o", "GSMaP": "^", "MERGED_OLS": "D"}
LABELS = {"FY4B": "FY4B", "GPM_uncal": "GPM", "GSMaP": "GSMaP", "MERGED_MEAN": "Mean merge (3)",
          "MERGED_OLS": "OLS merge (3)", "ADW": "ADW (gauges)", "FUSED_3": "Fusion (3 products)", "Gauge": "Gauge"}
METHODS = {"raw": "Raw", "mgwr": "MGWR", "blend_agrenv_mgwr": "Agreement blend MGWR",
           "blend_mgwr": "Satellite-wet blend MGWR", "adw": "ADW", "idw": "IDW", "tps": "TPS", "gwr": "GWR"}
CLASSES = ["light", "moderate", "heavy", "rainstorm", "severe_rainstorm"]
CLASS_LABELS = ["0.1–2", "2–4", "4–8", "8–20", "≥20"]
SEASONS = ["MAM", "JJA", "SON", "DJF"]
TEMPORAL_REGIONS = ["all", "relief_lt500", "relief_500_1000"]
# Event rain (mm), one scale for every map: a light-grey point below 5 mm, then blue dots that grow with the rain.
RAIN_LEVELS = [0, 5, 10, 25, 50, 100, np.inf]
RAIN_COLORS = ["#d6d5cf", "#84b9f3", "#519ced", "#257de0", "#1757ac", "#0e3d7e"]
RAIN_SIZES = [2.5, 8, 13, 19, 27, 38]
RAIN_CLASS_LABELS = ["<5", "5–10", "10–25", "25–50", "50–100", "≥100"]
# The event shown as maps: the localized storm whose core falls between gauges.
STRIP_EVENT = "2023-07-31"
# Score grid of the six events: darker = better on one violet ramp (no product's colour, not the rain's blue).
SCORE_CMAP = mpl.colors.LinearSegmentedColormap.from_list("score", ["#f1eefb", "#b9acf0", "#6a4ce2", "#2f1d86"])
SCORE_RANGE = {"r": (0.0, 0.9), "RMSE": (45.0, 10.0)}  # (worst, best): the shade saturates outside

mpl.rcParams.update({"axes.grid": False, "legend.frameon": False})


def read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def num(text: str) -> float:
    return float(text) if text not in ("", "NaN", "nan") else float("nan")


def tidy(ax: plt.Axes) -> None:
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(length=2, pad=1.5, labelsize=6)
    ax.grid(axis="y", color=GRID, linewidth=0.5)
    ax.set_axisbelow(True)


def save(fig: plt.Figure, name: str) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"{name}.png", dpi=300)
    plt.close(fig)
    print(f"wrote {FIG_DIR / name}.png")


def station_lonlat() -> dict[str, tuple[float, float]]:
    return {row["station_id"]: (float(row["lon"]), float(row["lat"])) for row in read_csv(STATIONS)}


# ---------------------------------------------------------------------------------------------- map

def fig1_map(events: list[dict]) -> None:
    elevation, extent = read_dem(DEM)
    west, east, south, north = extent
    mid_lat = (south + north) / 2
    rows = elevation.shape[0]
    dy = np.radians((north - south) / rows) * 6371.0 * 1000
    top = 500 * np.ceil(np.nanmax(elevation) / 500)
    norm = Normalize(0, top)
    shaded = LightSource(azdeg=315, altdeg=45).shade(np.nan_to_num(elevation, nan=0.0), cmap=ELEVATION, norm=norm,
                                                       blend_mode="soft", vert_exag=2, dx=dy * np.cos(np.radians(mid_lat)), dy=dy)
    gauges = read_gauges()
    lonlat = station_lonlat()

    fig = plt.figure(figsize=(3.4, 3.55))
    ax = fig.add_axes([0.13, 0.2, 0.7, 0.77])
    ax.imshow(shaded, extent=extent, origin="upper", interpolation="bilinear", zorder=1)
    handles = []
    for region in REGIONS:
        members = [g for g in gauges if g["region"] == region]
        ax.scatter([g["lon"] for g in members], [g["lat"] for g in members], marker=REGION_MARKERS[region], s=7,
                   facecolors=INK, edgecolors=SURFACE, linewidths=0.4, zorder=3)
        handles.append(Line2D([], [], linestyle="none", marker=REGION_MARKERS[region], markersize=3.5,
                              markerfacecolor=INK, markeredgecolor=SURFACE,
                              label=f"{REGION_LABELS[region]} ({len(members)})"))
    for k, event in enumerate(events, start=1):
        lon, lat = lonlat[event["peak_station_id"]]
        ax.scatter(lon, lat, marker="*", s=70, facecolors="#ec4647", edgecolors=SURFACE, linewidths=0.6, zorder=4)
        ax.annotate(str(k), (lon, lat), xytext=(4, 3), textcoords="offset points", fontsize=6.5, color=INK,
                    fontweight="bold", zorder=5)
    handles.append(Line2D([], [], linestyle="none", marker="*", markersize=7, markerfacecolor="#ec4647",
                          markeredgecolor=SURFACE, label="Event peak gauge (1–6)"))
    scale_bar(ax, west + 0.08, south + 0.07, 50)
    ax.set_xlim(west, east)
    ax.set_ylim(south, north)
    ax.set_aspect(1 / np.cos(np.radians(mid_lat)), adjustable="box")
    xticks = np.arange(np.ceil(west * 2) / 2, east + 1e-9, 0.5)
    yticks = np.arange(np.ceil(south * 2) / 2, north + 1e-9, 0.5)
    ax.set_xticks(xticks, [f"{x:g}°E" for x in xticks])
    ax.set_yticks(yticks, [f"{y:g}°N" for y in yticks])
    ax.tick_params(length=2, pad=1.5, labelsize=5.5)
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=2, fontsize=5.5,
              handletextpad=0.2, columnspacing=0.8)
    bar = fig.add_axes([0.86, 0.35, 0.025, 0.5])
    colorbar = fig.colorbar(mpl.cm.ScalarMappable(norm=norm, cmap=ELEVATION), cax=bar, ticks=np.arange(0, top + 1, 500))
    colorbar.outline.set_linewidth(0.5)
    colorbar.ax.tick_params(length=2, labelsize=5.5)
    colorbar.set_label("Elevation (m)", fontsize=6, color=INK_SECONDARY)
    save(fig, "fig1_map")


# ------------------------------------------------------------------------------------------ events

def fig2_events(events: list[dict], totals: list[dict], metrics: list[dict], summary: list[dict]) -> None:
    """One event as maps (the localized storm the gauges miss), then r and RMSE of all six as a score grid."""
    sources = ["FY4B", "GPM_uncal", "GSMaP", "ADW", "FUSED_3"]
    k_shown = next(k for k, e in enumerate(events) if e["day"] == STRIP_EVENT)
    score = {(m["event_day"], m["product"]): m for m in metrics}
    rows = {s: [t for t in totals if t["event_day"] == STRIP_EVENT and t["product"] == s] for s in sources}
    lon = np.array([float(p["lon"]) for p in rows["FY4B"]])
    lat = np.array([float(p["lat"]) for p in rows["FY4B"]])
    west, east, south, north = lon.min() - 0.06, lon.max() + 0.06, lat.min() - 0.06, lat.max() + 0.06
    aspect = 1 / np.cos(np.radians((south + north) / 2))

    short = {"Gauge": "Gauge", "FY4B": "FY4B", "GPM_uncal": "GPM", "GSMaP": "GSMaP", "ADW": "ADW", "FUSED_3": "Fusion"}
    map_w, gap, title_h, row_gap = 1.17, 0.1, 0.19, 0.03
    map_h = map_w * aspect * (north - south) / (east - west)
    cell_w, cell_h, label_w, header_h, foot_h = 0.46, 0.175, 1.55, 0.37, 0.22
    n_rows = len(events) + 1.3  # the mean row sits a little apart
    width = 6.5
    height = 0.27 + 2 * (title_h + map_h) + row_gap + header_h + n_rows * cell_h + foot_h
    fig = plt.figure(figsize=(width, height))
    box = lambda x, y, w, h: fig.add_axes([x / width, y / height, w / width, h / height])
    fig.text(0.02 / width, 1 - 0.04 / height, f"a  Event {k_shown + 1}, {STRIP_EVENT} ({events[k_shown]['event_type']}): "
             "rain over the common hours", fontsize=8, va="top", fontweight="bold")
    x0, top = 0.9, height - 0.27
    for j, source in enumerate(["Gauge"] + sources):
        row, col = divmod(j, 3)
        ax = box(x0 + col * (map_w + gap), top - title_h - map_h - row * (map_h + title_h + row_gap), map_w, map_h)
        points = rows["FY4B"] if source == "Gauge" else rows[source]
        values = np.array([num(p["obs_mm"] if source == "Gauge" else p["sat_mm"]) for p in points])
        level = np.digitize(values, RAIN_LEVELS[1:-1])
        order = np.argsort(values)
        ax.scatter(lon[order], lat[order], s=np.take(RAIN_SIZES, level[order]), c=np.take(RAIN_COLORS, level[order]),
                   edgecolors=SURFACE, linewidths=0.3, zorder=3)
        ax.set_xlim(west, east)
        ax.set_ylim(south, north)
        ax.set_aspect(aspect)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_color(AXIS)
            spine.set_linewidth(0.6)
        note = f"max {values.max():.0f} mm" if source == "Gauge" else f"r {num(score[(STRIP_EVENT, source)]['r']):.2f}"
        ax.set_title(short[source], loc="left", fontsize=7.5, pad=2.5)
        ax.set_title(note.replace("-", "−"), loc="right", fontsize=7.5, pad=2.5, color=INK_SECONDARY)
    handles = [Line2D([], [], linestyle="none", marker="o", markersize=np.sqrt(size), markerfacecolor=color,
                      markeredgecolor=SURFACE, markeredgewidth=0.3, label=label)
               for size, color, label in zip(RAIN_SIZES, RAIN_COLORS, RAIN_CLASS_LABELS)]
    fig.legend(handles=handles, title="Event rain (mm)", title_fontsize=7.5, fontsize=7.5, labelspacing=0.8,
               alignment="left", loc="center left",
               bbox_to_anchor=((x0 + 3 * map_w + 2 * gap + 0.25) / width, (top - title_h - map_h) / height))

    mean = {r["product"]: r for r in summary if r["statistic"] == "mean_over_events"}
    grid_top = top - 2 * (title_h + map_h) - row_gap - header_h
    ys = np.array([k + (0.3 if k == len(events) else 0) for k in range(len(events) + 1)])
    for j, (metric, title) in enumerate((("r", "b  Spatial r"), ("RMSE", "c  RMSE (mm)"))):
        table = np.array([[num(score[(e["day"], s)][metric]) for s in sources] for e in events]
                         + [[num(mean[s][metric]) for s in sources]])
        worst, best = SCORE_RANGE[metric]
        good = np.clip((table - worst) / (best - worst), 0, 1)
        x_left = label_w + j * (len(sources) * cell_w + 0.3)
        ax = box(x_left, grid_top - n_rows * cell_h, len(sources) * cell_w, n_rows * cell_h)
        for i, y in enumerate(ys):
            pick = np.argmax(table[i]) if metric == "r" else np.argmin(table[i])
            for k in range(len(sources)):
                ax.add_patch(Rectangle((k, y), 1, 1, facecolor=SCORE_CMAP(good[i, k]), edgecolor=SURFACE, linewidth=1.5))
                text = f"{table[i, k]:.2f}" if metric == "r" else f"{table[i, k]:.1f}"
                ax.text(k + 0.5, y + 0.53, text.replace("-", "−"), ha="center", va="center", fontsize=7.5,
                        color=SURFACE if good[i, k] > 0.55 else INK, fontweight="bold" if k == pick else "normal")
        ax.set_xlim(0, len(sources))
        ax.set_ylim(n_rows, 0)
        ax.xaxis.tick_top()
        ax.set_xticks(np.arange(len(sources)) + 0.5, [short[s] for s in sources], fontsize=7.5)
        ax.set_yticks([])
        ax.tick_params(length=0, pad=2, colors=INK, labelcolor=INK)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.text(0, -1.0, title, fontsize=8, fontweight="bold", va="bottom")
        if j == 0:  # event labels in three left-aligned columns: number, day, type
            to_data = lambda inches: -inches / cell_w
            for i, y in enumerate(ys):
                cells = ([f"{i + 1}", events[i]["day"], events[i]["event_type"]] if i < len(events)
                         else ["", "Mean of 6", ""])
                for x, text in zip((1.5, 1.38, 0.72), cells):
                    ax.text(to_data(x), y + 0.53, text, ha="left", va="center", fontsize=7.5, color=INK,
                            fontweight="bold" if i == len(events) else "normal", clip_on=False)
    fig.text(0.5, 0.06 / height, "Darker = better; bold = best of the row. ADW and Fusion: each gauge held out. "
             "Shading stops at r 0 and 0.9, and at RMSE 45 and 10 mm.", ha="center", va="bottom", fontsize=6.8,
             color=INK_SECONDARY)
    save(fig, "fig2_events")


# ---------------------------------------------------------------------------------------- temporal

def fig3_temporal(table: list[dict]) -> None:
    rows = {(r["product"], r["season"], r["region"], r["gauge_class"]): r for r in table
            if r["sample"] == "all_products"}
    panels = [
        ("Gauge rain class (mm/h)", CLASS_LABELS, [("all", "all", c) for c in CLASSES]),
        ("Season (wet hours)", SEASONS, [(s, "all", "all_wet") for s in SEASONS]),
        ("Relief region (wet hours)", ["All", "<500 m", "500–1000 m"], [("all", g, "all_wet") for g in TEMPORAL_REGIONS]),
    ]
    metrics = [("RB_pct", "Relative bias (%)"), ("POD_rain", "Wet hours detected (POD)")]
    fig, axes = plt.subplots(2, 3, figsize=(6.5, 3.3), sharey="row",
                             gridspec_kw={"width_ratios": [5, 4, 3], "wspace": 0.08, "hspace": 0.22,
                                          "left": 0.09, "right": 0.995, "top": 0.84, "bottom": 0.12})
    for j, (title, ticks, keys) in enumerate(panels):
        x = np.arange(len(keys))
        for i, (metric, ylabel) in enumerate(metrics):
            ax = axes[i, j]
            for k, product in enumerate(PRODUCTS):
                cells = [rows[(product, *key)] for key in keys]
                y = np.array([num(c[metric]) for c in cells])
                lo = np.array([num(c[f"{metric}_lo"]) for c in cells])
                hi = np.array([num(c[f"{metric}_hi"]) for c in cells])
                xs = x + (k - 1) * 0.18
                ax.errorbar(xs, y, yerr=[y - lo, hi - y], fmt="none", ecolor=COLORS[product], elinewidth=0.7,
                            capsize=0, alpha=0.8, zorder=2)
                ax.plot(xs, y, linestyle="-" if j == 0 else "none", color=COLORS[product], linewidth=1,
                        marker=MARKERS[product], markersize=3.6, markeredgecolor=SURFACE, markeredgewidth=0.4, zorder=3)
            if metric == "RB_pct":
                ax.axhline(0, color=INK_SECONDARY, linewidth=0.6, zorder=1)
            ax.set_xticks(x, ticks if i == len(metrics) - 1 else [""] * len(x))
            ax.set_xlim(-0.5, len(keys) - 0.5)
            tidy(ax)
            if j == 0:
                ax.set_ylabel(ylabel, fontsize=6.3)
            if i == len(metrics) - 1:
                ax.set_xlabel(title, fontsize=6.3)
    axes[1, 0].set_ylim(0, 1)
    handles = [Line2D([], [], color=COLORS[p], marker=MARKERS[p], markersize=4, markeredgecolor=SURFACE,
                      label=LABELS[p]) for p in PRODUCTS]
    fig.legend(handles=handles, loc="upper center", ncol=3, fontsize=6.5, bbox_to_anchor=(0.5, 0.995))
    fig.text(0.5, 0.875, "Bars: 95% interval, 7-day blocks resampled. Relief ≥1000 m (11 gauges) not shown.",
             ha="center", fontsize=5.8, color=INK_SECONDARY)
    save(fig, "fig3_temporal")


# ------------------------------------------------------------------------------------------ fusion

def fig4_fusion(summary: list[dict], strata: list[dict]) -> None:
    rows = {(r["product"], r["method"]): r for r in summary if r["scheme"] == "balanced_spatial"}
    anchors = ["FY4B", "GSMaP", "GPM_uncal", "MERGED_MEAN", "MERGED_OLS"]
    adw = num(rows[("GPM_uncal", "adw")]["RMSE"])
    fig, axes = plt.subplots(1, 3, figsize=(6.5, 2.45),
                             gridspec_kw={"width_ratios": [1.35, 1.25, 0.8], "wspace": 0.42, "left": 0.12,
                                          "right": 0.975, "top": 0.8, "bottom": 0.2})
    ax = axes[0]
    y = np.arange(len(anchors))
    for name, style in (("idw", ":"), ("tps", "--"), ("gwr", "-.")):
        value = num(rows[("GPM_uncal", name)]["RMSE"])
        ax.axvline(value, color=MUTED, linewidth=0.7, linestyle=style, zorder=1)
    ax.axvline(adw, color=INK_SECONDARY, linewidth=1.1, zorder=1)
    for method, marker, face, dy in (("raw", "o", SURFACE, 0.2), ("mgwr", "o", MUTED, 0.0),
                                     ("blend_agrenv_mgwr", "D", INK, -0.2)):
        values = [num(rows[(a, method)]["RMSE"]) for a in anchors]
        ax.scatter(values, y + dy, marker=marker, s=20, facecolors=face, edgecolors=INK if face == SURFACE else SURFACE,
                   linewidths=0.6, zorder=3, label=METHODS[method])
    ax.set_yticks(y, [LABELS[a] for a in anchors])
    ax.set_ylim(-0.6, len(anchors) - 0.3)
    ax.set_xlabel("RMSE (mm/h), held-out gauges", fontsize=6.3)
    tidy(ax)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, linewidth=0.5)
    gauge_lines = [Line2D([], [], color=INK_SECONDARY, linewidth=1.1, label="ADW"),
                   Line2D([], [], color=MUTED, linewidth=0.7, linestyle=":", label="IDW"),
                   Line2D([], [], color=MUTED, linewidth=0.7, linestyle="--", label="TPS"),
                   Line2D([], [], color=MUTED, linewidth=0.7, linestyle="-.", label="GWR")]
    first = ax.legend(loc="lower left", bbox_to_anchor=(-0.42, 1.02), ncol=3, fontsize=5.5, handletextpad=0.2,
                      columnspacing=0.7)
    ax.add_artist(first)
    ax.legend(handles=gauge_lines, title="Gauges only", title_fontsize=5.5, loc="upper right",
              bbox_to_anchor=(1.0, 1.0), fontsize=5, handlelength=1.6, labelspacing=0.2)
    ax.set_title("a  Raw, corrected and fused", loc="left", fontsize=6.5, pad=16)

    shown = ["FY4B", "GPM_uncal", "GSMaP", "MERGED_OLS"]
    by = {(r["product"], r["group"], r["level"]): r for r in strata
          if r["scheme"] == "balanced_spatial" and r["method"] == "blend_agrenv_mgwr"}
    for ax, group, levels, ticks, title in (
        (axes[1], "rain_intensity", ["no_rain"] + CLASSES, ["<0.1"] + CLASS_LABELS, "b  By gauge rain (mm/h)"),
        (axes[2], "nearest_train_km", ["0_20", "20_50", "50_100"], ["0–20", "20–50", "50–100"],
         "c  By distance (km)"),
    ):
        x = np.arange(len(levels))
        for product in shown:
            values = [100 * num(by[(product, group, level)]["RMSE_improvement_vs_adw"]) for level in levels]
            ax.plot(x, values, color=COLORS[product], marker=MARKERS[product], markersize=3.4, linewidth=1,
                    markeredgecolor=SURFACE, markeredgewidth=0.4, label=LABELS[product])
        ax.axhline(0, color=INK_SECONDARY, linewidth=0.6)
        ax.set_xticks(x, ticks)
        tidy(ax)
        ax.set_title(title, loc="left", fontsize=6.5, pad=16)
    axes[1].set_ylabel("RMSE gain over ADW (%)", fontsize=6.3)
    axes[1].legend(loc="lower left", bbox_to_anchor=(-0.05, 1.02), ncol=4, fontsize=5.5, handletextpad=0.2,
                   columnspacing=0.7)
    fig.text(0.5, 0.02, "b, c: Agreement blend MGWR on each anchor. Positive = better than gauges alone.",
             ha="center", fontsize=5.8, color=INK_SECONDARY)
    save(fig, "fig4_fusion")


# ----------------------------------------------------------------------------------- cited numbers

def cited_numbers(event_metrics: list[dict], event_summary: list[dict], temporal: list[dict], summary: list[dict],
                  strata: list[dict], anchors: list[dict], versus: list[dict]) -> dict:
    t = {(r["product"], r["season"], r["region"], r["gauge_class"]): r for r in temporal
         if r["sample"] == "all_products"}
    s = {(r["product"], r["method"]): r for r in summary if r["scheme"] == "balanced_spatial"}
    by = {(r["product"], r["method"], r["level"]): r for r in strata if r["scheme"] == "balanced_spatial"}
    a = {(r["method"], r["product"]): r for r in anchors if r["baseline_product"] == "GPM_uncal"}
    v = {(r["product"], r["method"], r["stratum"]): r for r in versus}
    pct = lambda x: f"{100 * x:.1f}"
    n = {}
    for source in ("FY4B", "GPM_uncal", "GSMaP", "ADW", "FUSED_3"):
        key = LABELS[source].split(" ")[0]
        mean = next(r for r in event_summary if r["product"] == source and r["statistic"] == "mean_over_events")
        n[f"event_r_{key}"] = f"{num(mean['r']):.2f}"
        n[f"event_rmse_{key}"] = f"{num(mean['RMSE']):.1f}"
        shown = next(r for r in event_metrics if r["event_day"] == STRIP_EVENT and r["product"] == source)
        n[f"strip_r_{key}"] = f"{num(shown['r']):.2f}"
    for p in PRODUCTS:
        key = LABELS[p]
        n[f"rb_wet_{key}"] = f"{num(t[(p, 'all', 'all', 'all_wet')]['RB_pct']):.0f}"
        n[f"rb_light_{key}"] = f"{num(t[(p, 'all', 'all', 'light')]['RB_pct']):.0f}"
        n[f"rb_severe_{key}"] = f"{num(t[(p, 'all', 'all', 'severe_rainstorm')]['RB_pct']):.0f}"
        n[f"pod_light_{key}"] = f"{num(t[(p, 'all', 'all', 'light')]['POD_rain']):.2f}"
        n[f"pod_severe_{key}"] = f"{num(t[(p, 'all', 'all', 'severe_rainstorm')]['POD_rain']):.2f}"
        n[f"rb_djf_{key}"] = f"{num(t[(p, 'DJF', 'all', 'all_wet')]['RB_pct']):.0f}"
        n[f"pod_djf_{key}"] = f"{num(t[(p, 'DJF', 'all', 'all_wet')]['POD_rain']):.2f}"
        n[f"r_wet_{key}"] = f"{num(t[(p, 'all', 'all', 'all_wet')]['r']):.2f}"
        regions = [num(t[(p, 'all', g, 'all_wet')]["RB_pct"]) for g in ("relief_lt500", "relief_500_1000")]
        n[f"rb_region_gap_{key}"] = f"{abs(regions[0] - regions[1]):.1f}"
    n["n_wet_hours"] = f"{int(t[('GPM_uncal', 'all', 'all', 'all_wet')]['n']):,}"
    n["rmse_adw"] = f"{num(s[('GPM_uncal', 'adw')]['RMSE']):.3f}"
    for p in ("FY4B", "GPM_uncal", "GSMaP", "MERGED_MEAN", "MERGED_OLS"):
        key = LABELS[p].split(" ")[0]
        n[f"gain_blend_{key}"] = pct(num(v[(p, "blend_agrenv_mgwr", "overall")]["relative_improvement"]))
        n[f"gain_mgwr_{key}"] = pct(num(v[(p, "mgwr", "overall")]["relative_improvement"]))
        n[f"gain_blend_ge8_{key}"] = pct(num(v[(p, "blend_agrenv_mgwr", "8_plus")]["relative_improvement"]))
        n[f"vs_raw_blend_{key}"] = pct(num(s[(p, "blend_agrenv_mgwr")]["RMSE_improvement_vs_raw"]))
        n[f"far_blend_{key}"] = pct(num(by[(p, "blend_agrenv_mgwr", "50_100")]["RMSE_improvement_vs_adw"]))
        n[f"near_blend_{key}"] = pct(num(by[(p, "blend_agrenv_mgwr", "0_20")]["RMSE_improvement_vs_adw"]))
    n["gain_best"] = pct(num(v[("MERGED_OLS", "blend_mgwr", "overall")]["relative_improvement"]))
    n["idw_vs_adw"] = pct(-num(s[("GPM_uncal", "idw")]["RMSE_improvement_vs_adw"]))
    n["tps_vs_adw"] = pct(-num(s[("GPM_uncal", "tps")]["RMSE_improvement_vs_adw"]))
    n["gwr_vs_adw"] = pct(-num(s[("GPM_uncal", "gwr")]["RMSE_improvement_vs_adw"]))
    n["ols_vs_gpm_raw"] = pct(num(a[("raw", "MERGED_OLS")]["relative_improvement"]))
    n["mean_vs_gpm_raw"] = pct(-num(a[("raw", "MERGED_MEAN")]["relative_improvement"]))
    n["ols_vs_gpm_mgwr"] = pct(num(a[("mgwr", "MERGED_OLS")]["relative_improvement"]))
    n["ols_vs_gpm_blend"] = pct(num(a[("blend_agrenv_mgwr", "MERGED_OLS")]["relative_improvement"]))
    n["ols_vs_gpm_blend_lo"] = pct(num(a[("blend_agrenv_mgwr", "MERGED_OLS")]["relative_ci_low"]))
    n["ols_vs_gpm_blend_hi"] = pct(num(a[("blend_agrenv_mgwr", "MERGED_OLS")]["relative_ci_high"]))
    n["mean_vs_gpm_blend"] = pct(num(a[("blend_agrenv_mgwr", "MERGED_MEAN")]["relative_improvement"]))
    n["mean_vs_gpm_blend_p"] = f"{num(a[('blend_agrenv_mgwr', 'MERGED_MEAN')]['pvalue_holm']):.2f}"
    n["n_matched"] = f"{int(s[('GPM_uncal', 'adw')]['n']) / 1e6:.2f}"
    return n


def main() -> None:
    events = read_csv(EVENT_DIR / "selected_events.csv")
    events = [e for e in events if e.get("selected", "true") == "true"]
    events.sort(key=lambda e: (e["event_type"] != "widespread", e["day"]))
    totals = read_csv(EVENT_FUSION_DIR / "station_event_totals.csv")
    event_metrics = read_csv(EVENT_FUSION_DIR / "event_metrics.csv")
    event_summary = read_csv(EVENT_FUSION_DIR / "event_metrics_summary.csv")
    temporal = read_csv(TEMPORAL_DIR / "intensity_class_metrics.csv")
    summary = read_csv(FUSION_DIR / "method_summary.csv")
    strata = read_csv(FUSION_DIR / "stratified_summary.csv")
    anchors = read_csv(FUSION_DIR / "anchor_comparison.csv")
    versus = read_csv(FUSION_DIR / "fusion_vs_gauge_only.csv")

    fig1_map(events)
    fig2_events(events, totals, event_metrics, event_summary)
    fig3_temporal(temporal)
    fig4_fusion(summary, strata)
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    numbers = cited_numbers(event_metrics, event_summary, temporal, summary, strata, anchors, versus)
    (TABLE_DIR / "numbers.json").write_text(json.dumps(numbers, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {TABLE_DIR / 'numbers.json'}")
    write_plot_provenance(FIG_DIR, ROOT, inputs=(
        DEM, STATIONS, LANDFORM, EVENT_DIR / "selected_events.csv", EVENT_FUSION_DIR / "station_event_totals.csv",
        EVENT_FUSION_DIR / "event_metrics.csv", EVENT_FUSION_DIR / "event_metrics_summary.csv",
        TEMPORAL_DIR / "intensity_class_metrics.csv", FUSION_DIR / "method_summary.csv",
        FUSION_DIR / "stratified_summary.csv", FUSION_DIR / "anchor_comparison.csv",
        FUSION_DIR / "fusion_vs_gauge_only.csv"))


if __name__ == "__main__":
    main()
