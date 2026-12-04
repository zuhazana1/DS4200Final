"""
Preview of chart 3 in Altair with the shared project colors: which neighborhoods'
bike trips start near the T, linked to the busiest docks in a neighborhood.
(Yoni's real chart 3 is the Tableau dashboard; this preview shows the same design
in the project style, and can replace it if the team prefers Altair.)

Click a neighborhood on the map to see its 5 busiest docks; double-click to reset.

Reads:  clean/trips_2025_sample.csv, clean/neighborhoods.geojson
Run:    python neighborhood_chart_preview.py
Output: neighborhood_map.html
"""
import altair as alt
import geopandas as gpd
import pandas as pd
import shapely

from chart_style import NEAR_AWAY, NEAR_AWAY_SCALE, save_chart

MIN_TRIPS = 30   # same rule as the Tableau chart: hide shares based on very few trips

trips = pd.read_csv("clean/trips_2025_sample.csv")

nbhd = gpd.read_file("clean/neighborhoods.geojson").to_crs(4326)[["name", "geometry"]]
nbhd["geometry"] = nbhd.geometry.simplify(0.0001)
nbhd["geometry"] = shapely.orient_polygons(nbhd.geometry.values, exterior_cw=True)

per_nbhd = trips.groupby("start_neighborhood").agg(
    trips=("near_transit", "size"),
    near_share=("near_transit", lambda s: (s == "Near").mean())).reset_index()
nbhd = nbhd.merge(per_nbhd, left_on="name", right_on="start_neighborhood", how="left")
nbhd["trips"] = nbhd["trips"].fillna(0).astype(int)
nbhd.loc[nbhd["trips"] < MIN_TRIPS, "near_share"] = None
nbhd["start_neighborhood"] = nbhd["name"]   # same field name as the docks table, for the link

docks = (trips.groupby(["start_neighborhood", "start_station", "near_transit"]).size()
              .reset_index(name="trips"))
docks["group"] = docks["near_transit"].map(NEAR_AWAY)

pick = alt.selection_point(name="pick", fields=["start_neighborhood"], on="click", clear="dblclick",
                           empty=True)

few_trips = alt.Chart(nbhd).transform_filter("!isValid(datum.near_share)").mark_geoshape(
    fill="#E6E6E6", stroke="white", strokeWidth=1
).encode(tooltip=[alt.Tooltip("name:N", title="Neighborhood"),
                  alt.Tooltip("trips:Q", title="Trips started (sample, too few to show)")])

shaded = alt.Chart(nbhd).transform_filter("isValid(datum.near_share)").mark_geoshape(
    stroke="white", strokeWidth=1).encode(
    color=alt.Color("near_share:Q", title="Share of trips starting near the T",
                    scale=alt.Scale(scheme="greens", domain=[0, 1]),
                    legend=alt.Legend(orient="top", format=".0%", gradientLength=200, titleLimit=300)),
    opacity=alt.condition(pick, alt.value(1), alt.value(0.35)),
    tooltip=[alt.Tooltip("name:N", title="Neighborhood"),
             alt.Tooltip("trips:Q", title="Trips started (sample)", format=","),
             alt.Tooltip("near_share:Q", title="Share starting near the T", format=".0%")],
).add_params(pick)

base_map = alt.layer(few_trips, shaded).project(type="mercator").properties(width=420, height=440)

bars = alt.Chart(docks).transform_filter(pick).transform_window(
    rank="row_number()", sort=[alt.SortField("trips", order="descending")]
).transform_filter("datum.rank <= 5").mark_bar(height=22, cornerRadiusEnd=3).encode(
    y=alt.Y("start_station:N", title=None, sort="-x", axis=alt.Axis(labelLimit=220)),
    x=alt.X("trips:Q", title="Trips started (sample)"),
    color=alt.Color("group:N", title=None, scale=NEAR_AWAY_SCALE,
                    legend=alt.Legend(orient="bottom", direction="vertical", labelLimit=300)),
    tooltip=[alt.Tooltip("start_station:N", title="Dock"),
             alt.Tooltip("start_neighborhood:N", title="Neighborhood"),
             alt.Tooltip("trips:Q", title="Trips started (sample)"),
             alt.Tooltip("group:N", title="Near or away")],
).properties(width=220, height=200,
             title=alt.Title("Busiest 5 docks", subtitle="in the neighborhood you click (all if none)",
                             anchor="start"))

chart = alt.hconcat(base_map, bars, spacing=30).properties(
    title=alt.Title("Downtown and Back Bay ride from the T; the South End and Cambridgeport don't",
                    subtitle=["Share of each neighborhood's Bluebikes trips that start within 400 m of a T stop "
                              "(2025 sample). Gray: fewer than 30 trips.",
                              "How to use: click a neighborhood to see its busiest docks on the right. "
                              "Double-click to reset. Hover for values."]),
).configure_view(strokeWidth=0)

save_chart(chart, "neighborhood_map.html")
