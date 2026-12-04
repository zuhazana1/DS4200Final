"""
Trip type breakdown: does each Bluebikes trip start and end near the T?
  T to T             both ends within 400 m of a T stop
  T to/from away     one end near the T, the other end away from it
  Away to away       neither end near the T
Bars show the share of trips of each type, for each rider type.
Hover for the values. Use the radio buttons to pick weekdays or weekends.

Reads (from the Project folder):
  clean/trips_2025_sample.csv   made by build_dataset.py
  clean/stations.csv            made by build_dataset.py (near/away for every station)
  chart_style.py                shared colors and fonts

Run:  python trip_type_chart.py
Output: trip_types.html (open it in a browser)
"""

import altair as alt
import numpy as np
import pandas as pd

from chart_style import AWAY_COLOR, MIXED_COLOR, NEAR_COLOR, save_chart

trips = pd.read_csv("clean/trips_2025_sample.csv")
stations = pd.read_csv("clean/stations.csv")

# near/away for the END station: match on the station's location
end_near = stations.drop_duplicates(["lat", "lng"]).set_index(["lat", "lng"])["near_transit"]
trips["end_near_transit"] = pd.Series(list(zip(trips["end_lat"], trips["end_lng"]))).map(end_near)

start_near = trips["near_transit"] == "Near"
end_is_near = trips["end_near_transit"] == "Near"
trips["trip_type"] = np.select([start_near & end_is_near, ~start_near & ~end_is_near],
                               ["T to T", "Away to away"], "T to/from away")
trips["rider_type"] = trips["rider_type"].map({"member": "Members", "casual": "Casual riders"})
trips["day_type"] = np.where(trips["is_weekend"], "Weekend", "Weekday")

counts = trips.groupby(["rider_type", "day_type", "trip_type"]).size().reset_index(name="trips")
everyone = counts.groupby(["day_type", "trip_type"], as_index=False)["trips"].sum()
counts = pd.concat([everyone.assign(rider_type="All riders"), counts], ignore_index=True)

# "by chance" share of T to T trips: if the end station had nothing to do with the
# start station, T to T = (share starting near the T) x (share ending near the T)
trips["start_near"] = start_near
trips["end_near"] = end_is_near
chance = []
for rider, g in [("All riders", trips)] + list(trips.groupby("rider_type")):
    for day, d in [("All days", g)] + list(g.groupby("day_type")):
        chance.append({"rider_type": rider, "day_type": day,
                       "expected": d["start_near"].mean() * d["end_near"].mean()})
chance = pd.DataFrame(chance)

TYPES = ["T to T", "T to/from away", "Away to away"]
RIDERS = ["All riders", "Members", "Casual riders"]

days = alt.param(name="days", value="All days",
                 bind=alt.binding_radio(options=["All days", "Weekday", "Weekend"],
                                        name="Days: "))

# click a trip type in the legend to highlight it
pick = alt.selection_point(fields=["trip_type"], bind="legend")

base = alt.Chart(counts).transform_filter(
    "days == 'All days' || datum.day_type == days"
).transform_aggregate(
    trips="sum(trips)", groupby=["rider_type", "trip_type"]
).transform_joinaggregate(
    total="sum(trips)", groupby=["rider_type"]
).transform_calculate(
    share="datum.trips / datum.total",
    order=f"indexof({TYPES}, datum.trip_type)",
).encode(
    y=alt.Y("rider_type:N", title=None, sort=RIDERS, axis=alt.Axis(ticks=False, domain=False)),
    x=alt.X("share:Q", title="Share of trips", stack="zero",
            axis=alt.Axis(format=".0%", grid=False), scale=alt.Scale(domain=[0, 1])),
    order=alt.Order("order:Q"),
)

bars = base.mark_bar(stroke="white", strokeWidth=2, height=38).encode(
    color=alt.Color("trip_type:N", title="Trip type", sort=TYPES,
                    scale=alt.Scale(domain=TYPES, range=[NEAR_COLOR, MIXED_COLOR, AWAY_COLOR]),
                    legend=alt.Legend(orient="top")),
    opacity=alt.condition(pick, alt.value(1), alt.value(0.25)),
    tooltip=[alt.Tooltip("rider_type:N", title="Riders"),
             alt.Tooltip("trip_type:N", title="Trip type"),
             alt.Tooltip("share:Q", title="Share of trips", format=".1%"),
             alt.Tooltip("trips:Q", title="Trips (sample)", format=",")],
).add_params(pick, days)

# percent label in the middle of each segment
labels = base.mark_text(color="white", fontSize=12, fontWeight="bold").encode(
    x=alt.X("mid:Q"), text=alt.Text("share:Q", format=".0%"),
    opacity=alt.condition(pick, alt.value(1), alt.value(0)),
).transform_stack(
    stack="share", groupby=["rider_type"], sort=[alt.SortField("order")], as_=["x0", "x1"]
).transform_calculate(mid="(datum.x0 + datum.x1) / 2")

# black tick: the T to T share we would expect by chance
chance_tick = alt.Chart(chance).transform_filter(
    "datum.day_type == days"
).mark_tick(color="black", thickness=2, size=50).encode(
    y=alt.Y("rider_type:N", sort=RIDERS),
    x=alt.X("expected:Q"),
    tooltip=[alt.Tooltip("rider_type:N", title="Riders"),
             alt.Tooltip("expected:Q", title="T to T expected by chance", format=".1%")],
)

# name the tick once, above the top bar
chance_label = alt.Chart(chance).transform_filter(
    "datum.day_type == days && datum.rider_type == 'All riders'"
).mark_text(dy=-30, fontSize=11, fontStyle="italic", color="#333333", text="by chance").encode(
    y=alt.Y("rider_type:N", sort=RIDERS), x=alt.X("expected:Q"))

chart = alt.layer(bars, labels, chance_tick, chance_label).properties(
    width=600, height=200,
    title=alt.Title("Almost half of trips connect the T to somewhere it doesn't reach (2025)",
                    subtitle=["Share of Bluebikes trips by whether the start and end stations are within "
                              "400 m of a T stop.",
                              "Black tick: the T to T share expected by chance, given how many trips start "
                              "and end near the T.",
                              "How to use: hover a bar for exact values. Click a trip type in the legend "
                              "to highlight it (double-click to reset). Use the buttons below to pick days."]),
)

save_chart(chart, "trip_types.html")
print(f"Saved trip_types.html ({len(trips):,} trips)")
print(trips["trip_type"].value_counts(normalize=True).round(3).to_string())
