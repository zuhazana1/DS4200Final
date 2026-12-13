"""
Two charts for the question: should Bluebikes put new stations closer to the T or further away?

  1. distance_bands.html   Average trips per station, by distance to the nearest T stop.
                           Static chart (the project needs at least one static chart).
  2. distance_scatter.html One dot per station: distance to the T vs. trips started.
                           Drag across the scatter to select a distance range; the bar
                           chart on the right shows members vs. casual riders for those
                           stations. Double-click to reset.


"""

import altair as alt
import pandas as pd

from chart_style import (AWAY_COLOR, MIXED_COLOR, NEAR_AWAY, NEAR_AWAY_SCALE, NEAR_COLOR,
                         REF_COLOR, save_chart)   # also turns on the shared project theme

NEAR_METERS = 400

BANDS = [-1, 200, 400, 800, 1600, float("inf")]
BAND_LABELS = ["0–200 m", "200–400 m", "400–800 m", "800–1,600 m", "1,600 m+"]

# ---------- data: one row per Bluebikes station in Boston / Cambridge ----------
stations = pd.read_csv("clean/stations.csv")
stations = stations[stations["neighborhood"].notna()].copy()   # Boston + Cambridge only

trips = pd.read_csv("clean/trips_2025_sample.csv")
trips["rider_type"] = trips["rider_type"].str.capitalize()     # member -> Member

# Trips started at each station, split by rider type. Stations with no sampled
# trips stay in with 0, because a station nobody uses still counts.
counts = (trips.groupby(["start_station", "rider_type"]).size()
               .unstack(fill_value=0).reindex(columns=["Member", "Casual"], fill_value=0))
stations["Member"] = stations["station_name"].map(counts["Member"]).fillna(0).astype(int)
stations["Casual"] = stations["station_name"].map(counts["Casual"]).fillna(0).astype(int)
stations["trips"] = stations["Member"] + stations["Casual"]
stations["group"] = stations["near_transit"].map(NEAR_AWAY)
stations["band"] = pd.cut(stations["dist_to_t_m"], bins=BANDS, labels=BAND_LABELS).astype(str)

matched = stations["trips"].sum()
print(f"{len(stations)} stations, {matched:,} of {len(trips):,} sampled trips matched to a station")

# Long format (one row per station x rider type) for the dropdown and the linked bars
long = stations.melt(
    id_vars=["station_id", "station_name", "neighborhood", "dist_to_t_m", "band",
             "near_transit", "group", "nearest_t_station"],
    value_vars=["Member", "Casual"], var_name="rider_type", value_name="rider_trips")


# ---------- chart 1 (static): average trips per station by distance band ----------
band_table = (stations.groupby("band", observed=True)
                      .agg(avg_trips=("trips", "mean"), sd=("trips", "std"),
                           stations=("trips", "size"))
                      .reindex(BAND_LABELS).reset_index())
band_table["side"] = ["Near"] * 2 + ["Away"] * 3          # 0-200 and 200-400 m are "near the T"
band_table["group"] = band_table["side"].map(NEAR_AWAY)
# two-line axis labels: the band, then how many stations are in it
band_table["axis_label"] = band_table["band"] + "|" + band_table["stations"].astype(str) + " stations"
# one standard deviation above and below the average; trips can't go below 0
band_table["sd_low"] = (band_table["avg_trips"] - band_table["sd"]).clip(lower=0)
band_table["sd_high"] = band_table["avg_trips"] + band_table["sd"]

bars = alt.Chart(band_table).mark_bar(cornerRadiusEnd=3, width=56).encode(
    x=alt.X("axis_label:N", title="Distance from station to nearest T stop", sort=None,
            axis=alt.Axis(labelAngle=0, labelExpr="split(datum.label, '|')", labelPadding=6)),
    y=alt.Y("avg_trips:Q", title="Average trips started per station (sample)",
            scale=alt.Scale(domain=[0, 60])),
    color=alt.Color("group:N", title=None, scale=NEAR_AWAY_SCALE,
                    legend=alt.Legend(orient="top", labelLimit=300)),
)

# standard deviation: a vertical line with short caps at each end
sd_line = alt.Chart(band_table).mark_rule(color=REF_COLOR, strokeWidth=1.5).encode(
    x=alt.X("axis_label:N", sort=None), y="sd_low:Q", y2="sd_high:Q")
sd_caps = alt.Chart(band_table).transform_fold(
    ["sd_low", "sd_high"], as_=["end", "value"]
).mark_tick(color=REF_COLOR, thickness=1.5, size=14).encode(
    x=alt.X("axis_label:N", sort=None), y="value:Q")

# average printed just above the top of each standard deviation line
labels = alt.Chart(band_table).mark_text(
    dy=-8, fontSize=13, fontWeight="bold", color=REF_COLOR
).encode(x=alt.X("axis_label:N", sort=None), y="sd_high:Q",
         text=alt.Text("avg_trips:Q", format=".1f"))

chart1 = (bars + sd_line + sd_caps + labels).properties(
    width=600, height=320,
    title=alt.Title("Station use holds up to about 800 m from the T, then drops off",
                    subtitle=["Average trips started per Bluebikes station in our 2025 sample (9,600 trips), "
                              "by distance to the nearest T stop.",
                              "Black lines: one standard deviation above and below the average "
                              "(stopped at 0). Stations vary a lot within each band,",
                              "but stations more than 1,600 m away still start about a tenth as many trips "
                              "as stations right next to a stop."]),
).configure_view(strokeWidth=0)

save_chart(chart1, "distance_bands.html")


# ---------- chart 2: distance vs. trips scatter, linked to member/casual bars ----------
brush = alt.selection_interval(encodings=["x"], name="brush")

scatter = alt.Chart(stations).mark_circle(size=45, opacity=0.75).encode(
    x=alt.X("dist_to_t_m:Q", title="Distance to nearest T stop (m)",
            scale=alt.Scale(domain=[0, stations["dist_to_t_m"].quantile(0.99)], clamp=True)),
    y=alt.Y("trips:Q", title="Trips started (sample)",
            scale=alt.Scale(domainMin=0, clamp=True)),   # the trend line can't push the axis below 0
    color=alt.condition(
        brush,
        alt.Color("group:N", title=None, scale=NEAR_AWAY_SCALE,
                  legend=alt.Legend(orient="top", labelLimit=300)),
        alt.value("#E6E6E6"),
    ),
    tooltip=[alt.Tooltip("station_name:N", title="Bluebikes station"),
             alt.Tooltip("neighborhood:N", title="Neighborhood"),
             alt.Tooltip("nearest_t_station:N", title="Nearest T stop"),
             alt.Tooltip("dist_to_t_m:Q", title="Distance to T (m)", format=",.0f"),
             alt.Tooltip("trips:Q", title="Trips started")],
).add_params(brush)

trend = alt.Chart(stations).transform_loess(
    "dist_to_t_m", "trips", bandwidth=0.4
).mark_line(color=REF_COLOR, strokeWidth=2).encode(x="dist_to_t_m:Q", y="trips:Q")

cutoff = alt.Chart(pd.DataFrame({"x": [NEAR_METERS], "label": ["400 m"]}))
cutoff = cutoff.mark_rule(strokeDash=[4, 4], color=REF_COLOR).encode(x="x:Q") + \
    cutoff.mark_text(align="left", dx=4, y=6, fontSize=11, color=REF_COLOR).encode(x="x:Q", text="label:N")

left = (scatter + trend + cutoff).properties(
    width=440, height=340,
    title=alt.Title("Each dot is a station",
                    subtitle="Black line: trend. Dashed line: 400 m.", anchor="start"),
)

right = alt.Chart(long).transform_filter(brush).transform_aggregate(
    rider_trips="sum(rider_trips)", groupby=["rider_type"]
).transform_joinaggregate(
    total="sum(rider_trips)"
).transform_calculate(
    share="datum.total > 0 ? datum.rider_trips / datum.total : 0",
    rider_label="datum.rider_type == 'Member' ? 'Members' : 'Casual riders'"
).encode(
    y=alt.Y("rider_label:N", title=None, sort=["Members", "Casual riders"]),
    x=alt.X("share:Q", title="Share of trips from the selected stations",
            scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format=".0%", tickCount=5)),
)
right = (right.mark_bar(color=MIXED_COLOR, height=26, cornerRadiusEnd=3).encode(
             tooltip=[alt.Tooltip("rider_label:N", title="Rider type"),
                      alt.Tooltip("share:Q", title="Share", format=".0%"),
                      alt.Tooltip("rider_trips:Q", title="Trips", format=",")])
         + right.mark_text(align="left", dx=5, fontSize=12, fontWeight="bold", color=REF_COLOR).encode(
             text=alt.Text("share:Q", format=".0%"))
         ).properties(
    width=200, height=120,
    title=alt.Title("Who rides from them?",
                    subtitle="Members vs. casual riders, selected stations", anchor="start"),
)

chart2 = alt.hconcat(left, right, spacing=36).properties(
    title=alt.Title("The farther a station is from the T, the fewer trips it starts",
                    subtitle=["Every Bluebikes station in Boston and Cambridge, with its trips in our 2025 sample.",
                              "How to use: drag across the scatter to pick a distance range; the bars show "
                              "who rides from those stations. Double-click to reset."],
                    offset=12),
).configure_view(strokeWidth=0)

save_chart(chart2, "distance_scatter.html")
