"""
Interactive map: Bluebikes stations sized by trip volume, with T stations on top.
Hover for details. Three separate filters under the map:
  Region      All / Boston / Cambridge (the map zooms to the region)
  Days        All days / Weekdays / Weekends
  Rider type  All / Member / Casual
A line above the map gives the share of trips that start near the T for the current filters.

Why only Boston and Cambridge: they hold 79 of the 127 subway and light rail stations
(73 in Boston, 6 in Cambridge) and most of the Bluebikes network (442 stations), and both cities
publish neighborhood boundaries, which we need to name the neighborhood of every station.

Reads (from the Project folder):
  clean/trips_2025_sample.csv     made by build_dataset.py
  clean/t_stations.csv            made by build_dataset.py (all T stations)
  Boston and Cambridge neighborhood files, for the background map

Run:  python station_map.py
Output: station_map.html (open it in a browser)
"""

import glob

import altair as alt
import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

from chart_style import NEAR_AWAY, NEAR_AWAY_SCALE, NEAR_COLOR, REF_COLOR, _WIDGET_CSS


def find_file(*patterns):
    for p in patterns:
        hits = sorted(glob.glob(p))
        if hits:
            return hits[0]
    raise FileNotFoundError(f"Could not find {patterns}")


# ---------- background: Boston + Cambridge neighborhoods ----------
parts = []
for pattern in ["*oston*eighborhood*.json", "*ambridge*eighborhood*.geojson"]:
    g = gpd.read_file(find_file(pattern)).to_crs(4326)[["name", "geometry"]]
    parts.append(g)
parts[0]["city"], parts[1]["city"] = "Boston", "Cambridge"
nbhd = pd.concat(parts, ignore_index=True).rename(columns={"name": "neighborhood"})
nbhd = gpd.GeoDataFrame(nbhd, geometry="geometry", crs=4326)
nbhd["geometry"] = nbhd.geometry.simplify(0.0001)   # smaller file, same look
# Vega-Lite needs polygon outlines drawn clockwise, or the shapes fill the whole map
nbhd["geometry"] = shapely.orient_polygons(nbhd.geometry.values, exterior_cw=True)

# ---------- Bluebikes: trips per start station and rider type ----------
trips = pd.read_csv("clean/trips_2025_sample.csv")
trips["rider_type"] = trips["rider_type"].str.capitalize()   # member -> Member
station_cols = ["start_station", "start_lat", "start_lng", "start_neighborhood",
                "near_transit", "nearest_t_station", "dist_to_t_m"]
# city of each start station, looked up from its neighborhood (no name is used in both cities)
stations = pd.read_csv("clean/stations.csv")
city_of = stations.drop_duplicates("neighborhood").set_index("neighborhood")["city"]
trips["city"] = trips["start_neighborhood"].map(city_of)
trips["day_type"] = trips["is_weekend"].map({True: "Weekends", False: "Weekdays"})
station_cols = station_cols + ["city"]
counts = (trips.groupby(station_cols + ["rider_type", "day_type"]).size()
               .reset_index(name="trips"))
counts["group"] = counts["near_transit"].map(NEAR_AWAY)   # long labels for the legend
station_cols = station_cols + ["group"]

# ---------- T stations ----------
# every subway and light rail station, including street-level Green Line stops
t = pd.read_csv("clean/t_stations.csv").rename(columns={"t_station": "station_name"})
t["fare_gates"] = t["gated"].map({True: "Yes", False: "No (street-level stop)"})
# Show T stations that are inside Boston/Cambridge, plus any station outside that is
# the nearest stop for a bike station on the map (e.g. a Brookline stop next to the border).
# A simple bounding box doesn't work: Boston includes the Harbor Islands, so the box
# reaches down to Quincy.
area = nbhd.to_crs(26986).union_all()
t_points = gpd.GeoSeries(gpd.points_from_xy(t["stop_lon"], t["stop_lat"]), crs=4326).to_crs(26986)
inside = t_points.within(area).values
is_nearest = t["station_name"].isin(set(trips["nearest_t_station"])).values
t = t[inside | is_nearest].copy()
# city of each T station: the city it sits in, or the closest one for stops just over the border
nbhd_m = nbhd.to_crs(26986)
t["city"] = [nbhd_m.loc[nbhd_m.distance(pt).idxmin(), "city"] for pt in t_points[inside | is_nearest]]

# ---------- chart ----------
# Three separate filters, each on its own labeled row under the map
region = alt.param(name="region", value="All",
                   bind=alt.binding_radio(options=["All", "Boston", "Cambridge"],
                                          name="Region: "))
days = alt.param(name="days", value="All days",
                 bind=alt.binding_radio(options=["All days", "Weekdays", "Weekends"],
                                        name="Days: "))
rider = alt.param(name="rider", value="All",
                  bind=alt.binding_radio(options=["All", "Member", "Casual"],
                                         name="Rider type: "))
# Zoom slider: zooms in toward the busiest part of the current region (drag to move around)
zoom = alt.param(name="zoom", value=1,
                 bind=alt.binding_range(min=1, max=5, step=0.5, name="Zoom: "))

# Map center and starting scale for each region, so zoom 1 shows the whole region
MAP_W, MAP_H = 650, 620

def view(df):
    lon_min, lon_max = df["start_lng"].min(), df["start_lng"].max()
    lat_min, lat_max = df["start_lat"].min(), df["start_lat"].max()
    lon_c, lat_c = (lon_min + lon_max) / 2, (lat_min + lat_max) / 2
    x = np.radians(lon_max - lon_min)
    y = np.log(np.tan(np.pi / 4 + np.radians(lat_max) / 2)) - np.log(np.tan(np.pi / 4 + np.radians(lat_min) / 2))
    return [round(lon_c, 4), round(lat_c, 4)], round(0.9 * min(MAP_W / x, MAP_H / y))

views = {"All": view(counts),
         "Boston": view(counts[counts["city"] == "Boston"]),
         "Cambridge": view(counts[counts["city"] == "Cambridge"])}
# As you zoom in, the center moves toward the busiest area (trip-weighted center)
def core(df):
    w = df["trips"]
    return [round((df["start_lng"] * w).sum() / w.sum(), 4), round((df["start_lat"] * w).sum() / w.sum(), 4)]

cores = {"All": core(counts), "Boston": core(counts[counts["city"] == "Boston"]),
         "Cambridge": core(counts[counts["city"] == "Cambridge"])}

def pick(d, i):
    return f"(region == 'Boston' ? {d['Boston'][i]} : region == 'Cambridge' ? {d['Cambridge'][i]} : {d['All'][i]})"

full = {k: v[0] for k, v in views.items()}
pan = ["pan_lon", "pan_lat"]   # how far the map has been dragged (set in the drag code below)
center_expr = "[" + ", ".join(
    f"{pick(full, i)} + ({pick(cores, i)} - {pick(full, i)}) * (1 - 1 / zoom) + {pan[i]}" for i in (0, 1)) + "]"
scale_expr = (f"zoom * (region == 'Boston' ? {views['Boston'][1]} : "
              f"region == 'Cambridge' ? {views['Cambridge'][1]} : {views['All'][1]})")

in_region = "region == 'All' || datum.city == region"
in_filters = ("(" + in_region + ") && (days == 'All days' || datum.day_type == days)"
              " && (rider == 'All' || datum.rider_type == rider)")

# Filtering every layer by region makes the map zoom to that region
background = alt.Chart(nbhd).transform_filter(in_region).mark_geoshape(
    fill="#EEEEEE", stroke="white", strokeWidth=1
).encode(tooltip=[alt.Tooltip("neighborhood:N", title="Neighborhood"),
                  alt.Tooltip("city:N", title="City")])

bikes = alt.Chart(counts).transform_filter(in_filters).transform_aggregate(
    trips="sum(trips)", groupby=station_cols
).mark_circle(
    opacity=0.75, stroke="white", strokeWidth=0.5
).encode(
    color=alt.Color("group:N", title="Bluebikes station", scale=NEAR_AWAY_SCALE,
                    legend=alt.Legend(orient="top", direction="vertical", labelLimit=300)),
    longitude="start_lng:Q",
    latitude="start_lat:Q",
    size=alt.Size("trips:Q", title="Trips started",
                  scale=alt.Scale(range=[10, 500])),
    tooltip=[
        alt.Tooltip("start_station:N", title="Bluebikes station"),
        alt.Tooltip("start_neighborhood:N", title="Neighborhood"),
        alt.Tooltip("city:N", title="City"),
        alt.Tooltip("trips:Q", title="Trips started (sample, current filters)"),
        alt.Tooltip("group:N", title="Near or away from the T"),
        alt.Tooltip("nearest_t_station:N", title="Nearest T station"),
        alt.Tooltip("dist_to_t_m:Q", title="Distance to T (m)", format=",.0f"),
    ],
)

# T stations drawn like the MBTA "T" logo: a white circle with a dark ring and a bold T
t_tooltip = [alt.Tooltip("station_name:N", title="T station"),
             alt.Tooltip("lines:N", title="Line(s)"),
             alt.Tooltip("fare_gates:N", title="Fare gates")]
t_base = alt.Chart(t).transform_filter(in_region).encode(
    longitude="stop_lon:Q", latitude="stop_lat:Q", tooltip=t_tooltip)
t_ring = t_base.mark_circle(size=120, color="white", stroke=REF_COLOR, strokeWidth=1.5, opacity=1)
t_letter = t_base.mark_text(text="T", fontSize=10, fontWeight="bold", color=REF_COLOR,
                            baseline="middle", align="center", dy=0.5)
t_stops = t_ring + t_letter

# One line above the map: the near-T share for the current filters, so a change of
# region or days shows up as a number, not only as a change in the circles
summary = alt.Chart(counts).transform_filter(in_filters).transform_calculate(
    near_trips=f"datum.group == '{NEAR_AWAY['Near']}' ? datum.trips : 0"
).transform_aggregate(
    total="sum(trips)", near="sum(near_trips)"
).transform_calculate(
    label=("(region == 'All' ? 'Boston and Cambridge' : region) + ', ' + lower(days) + ', ' + "
           "(rider == 'All' ? 'all riders' : lower(rider) + ' riders') + ':  ' + "
           "format(datum.near / datum.total, '.0%') + ' of ' + format(datum.total, ',') + "
           "' sampled trips start near the T'")
).mark_text(
    align="left", baseline="middle", fontSize=15, fontWeight="bold", color=NEAR_COLOR
).encode(
    x=alt.value(0), y=alt.value(12), text="label:N"
).properties(width=650, height=24)

map_layers = alt.layer(background, bikes, t_stops).project(
    type="mercator", center=alt.expr(center_expr), scale=alt.expr(scale_expr),
    translate=[MAP_W / 2, MAP_H / 2], clipExtent=[[0, 0], [MAP_W, MAP_H]]
).properties(width=MAP_W, height=MAP_H)

chart = alt.vconcat(summary, map_layers, spacing=6).add_params(
    region, days, rider, zoom
).properties(
    title=alt.Title("57% of Bluebikes trips start within 400 m of a T stop (2025)",
                    subtitle=["Circles: Bluebikes stations, sized by trips started in our sample. "
                              "T logos: T stations.",
                              "We map Boston and Cambridge: together they hold 79 of the 127 subway and "
                              "light rail stations and 442 Bluebikes stations.",
                              "How to use: pick a region, days and rider type below. Zoom with the slider and drag the map "
                              "to move around. Hover a circle or T logo for details."],
                    anchor="start", fontSize=16),
).configure_view(strokeWidth=0)

# Drag to move the map when zoomed in. Vega-Lite can't listen to mouse drags on a map,
# so these signals are added to the finished chart through vega-embed's "patch" option.
deg = "180 / PI"
drag = [
    {"name": "drag_start", "value": [0, 0, 0, 0],
     "on": [{"events": "pointerdown", "update": "[x(), y(), pan_lon, pan_lat]"}]},
    {"name": "map_scale", "update": scale_expr},
    {"name": "pan_lon", "value": 0,
     "on": [{"events": "[pointerdown, window:pointerup] > window:pointermove",
             "update": f"zoom > 1 ? drag_start[2] - (x() - drag_start[0]) / map_scale * {deg} : 0"},
            {"events": {"signal": "region"}, "update": "0"},
            {"events": {"signal": "zoom"}, "update": "zoom > 1 ? pan_lon : 0"}]},
    {"name": "pan_lat", "value": 0,
     "on": [{"events": "[pointerdown, window:pointerup] > window:pointermove",
             "update": f"zoom > 1 ? drag_start[3] + (y() - drag_start[1]) / map_scale * {deg} "
                       f"* cos(({pick(full, 1)}) * PI / 180) : 0"},
            {"events": {"signal": "region"}, "update": "0"},
            {"events": {"signal": "zoom"}, "update": "zoom > 1 ? pan_lat : 0"}]},
]
patch = [{"op": "add", "path": "/signals/-", "value": sig} for sig in drag]

chart.save("station_map.html", embed_options={"actions": False, "patch": patch})
with open("station_map.html", encoding="utf-8") as f:
    html = f.read()
with open("station_map.html", "w", encoding="utf-8") as f:
    f.write(html.replace("</head>", "<style>#vis canvas, #vis svg { cursor: grab; }</style>\n" + _WIDGET_CSS, 1))
print("Saved station_map.html")
print(f"Saved station_map.html ({counts['start_station'].nunique()} Bluebikes stations, {len(t)} T stations)")
