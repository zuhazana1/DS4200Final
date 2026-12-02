"""
Two charts for the question: should Bluebikes put new stations closer to the T or further away?

  1. distance_bands.html   Average trips per station, by distance to the nearest T stop.
                           Dropdown: all riders / members / casual riders.
  2. distance_scatter.html One dot per station: distance to the T vs. trips started.
                           Drag across the scatter to select a distance range; the bar
                           chart on the right shows members vs. casual riders for those
                           stations. Double-click to reset.


"""

import altair as alt
import pandas as pd

from chart_style import BIKE_COLOR, T_COLOR   # also turns on the shared project theme

MEMBER_COLOR = BIKE_COLOR
CASUAL_COLOR = "#8FBCE6"
NEAR_COLOR = BIKE_COLOR
AWAY_COLOR = "#B8B8B8"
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
stations["band"] = pd.cut(stations["dist_to_t_m"], bins=BANDS, labels=BAND_LABELS).astype(str)

matched = stations["trips"].sum()
print(f"{len(stations)} stations, {matched:,} of {len(trips):,} sampled trips matched to a station")

# Long format (one row per station x rider type) for the dropdown and the linked bars
long = stations.melt(
    id_vars=["station_id", "station_name", "neighborhood", "dist_to_t_m", "band",
             "near_transit", "nearest_t_station"],
    value_vars=["Member", "Casual"], var_name="rider_type", value_name="rider_trips")


# ---------- chart 1: average trips per station by distance band ----------
rider = alt.param(name="rider", value="All",
                  bind=alt.binding_select(options=["All", "Member", "Casual"],
                                          name="Rider type: "))

base = alt.Chart(long).transform_filter(
    "rider == 'All' || datum.rider_type == rider"
).transform_aggregate(                      # back to one row per station
    trips="sum(rider_trips)", groupby=["station_id", "band"]
).transform_aggregate(                      # then average across stations in each band
    avg_trips="mean(trips)", stations="count()", groupby=["band"]
)

bars = base.mark_bar().encode(
    x=alt.X("band:N", title="Distance from station to nearest T stop", sort=BAND_LABELS,
            axis=alt.Axis(labelAngle=0)),
    y=alt.Y("avg_trips:Q", title="Average trips started per station (sample)"),
    color=alt.Color("band:N", sort=BAND_LABELS, legend=None,
                    scale=alt.Scale(domain=BAND_LABELS,
                                    range=["#08306B", "#1F6FB2", "#4A98C9", "#94C4DF", "#D0E1F2"])),
    tooltip=[alt.Tooltip("band:N", title="Distance to T"),
             alt.Tooltip("avg_trips:Q", title="Avg trips per station", format=".1f"),
             alt.Tooltip("stations:Q", title="Number of stations")],
).add_params(rider)

labels = base.mark_text(dy=-8, fontSize=12).encode(
    x=alt.X("band:N", sort=BAND_LABELS),
    y="avg_trips:Q",
    text=alt.Text("avg_trips:Q", format=".1f"),
)

chart1 = (bars + labels).properties(
    width=520, height=360,
    title=alt.Title("Stations near the T get far more trips",
                    subtitle=["Average trips started per Bluebikes station in our 2025 sample, "
                              "by distance to the nearest T stop.",
                              "Use the dropdown below to compare members and casual riders."],
                    anchor="start", fontSize=16),
).configure_view(strokeWidth=0)

chart1.save("distance_bands.html")


# ---------- chart 2: distance vs. trips scatter, linked to member/casual bars ----------
brush = alt.selection_interval(encodings=["x"], name="brush")

scatter = alt.Chart(stations).mark_circle(size=45, opacity=0.7).encode(
    x=alt.X("dist_to_t_m:Q", title="Distance to nearest T stop (m)",
            scale=alt.Scale(domain=[0, stations["dist_to_t_m"].quantile(0.99)], clamp=True)),
    y=alt.Y("trips:Q", title="Trips started (sample)",
            scale=alt.Scale(domainMin=0, clamp=True)),   # the trend line can't push the axis below 0
    color=alt.condition(
        brush,
        alt.Color("near_transit:N", title="Station",
                  scale=alt.Scale(domain=["Near", "Away"], range=[NEAR_COLOR, AWAY_COLOR]),
                  legend=alt.Legend(orient="top", labelExpr=
                      "datum.label == 'Near' ? 'Within 400 m of T' : 'Over 400 m from T'")),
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
).mark_line(color="#333333", strokeWidth=2).encode(x="dist_to_t_m:Q", y="trips:Q")

cutoff = alt.Chart(pd.DataFrame({"x": [NEAR_METERS]})).mark_rule(
    strokeDash=[4, 4], color=T_COLOR).encode(x="x:Q")

left = (scatter + trend + cutoff).properties(
    width=480, height=380,
    title=alt.Title("Each dot is a station",
                    subtitle="Black line: trend. Orange dashed line: 400 m. "
                             "Drag across the chart to select stations.",
                    anchor="start"),
)

right = alt.Chart(long).transform_filter(brush).mark_bar().encode(
    x=alt.X("rider_type:N", title=None, sort=["Member", "Casual"], axis=alt.Axis(labelAngle=0)),
    y=alt.Y("sum(rider_trips):Q", title="Trips started by selected stations"),
    color=alt.Color("rider_type:N", legend=None,
                    scale=alt.Scale(domain=["Member", "Casual"],
                                    range=[MEMBER_COLOR, CASUAL_COLOR])),
    tooltip=[alt.Tooltip("rider_type:N", title="Rider type"),
             alt.Tooltip("sum(rider_trips):Q", title="Trips")],
).properties(
    width=180, height=380,
    title=alt.Title("Who rides from them?", subtitle="Members vs. casual riders",
                    anchor="start"),
)

chart2 = alt.hconcat(left, right, spacing=40).resolve_scale(
    color="independent"      # keep Near/Away colors separate from Member/Casual colors
).properties(
    title=alt.Title("Is the pattern just downtown, or does distance to the T matter everywhere?",
                    anchor="start", fontSize=16, offset=12),
).configure_view(strokeWidth=0)

chart2.save("distance_scatter.html")
print("Saved distance_bands.html and distance_scatter.html")
