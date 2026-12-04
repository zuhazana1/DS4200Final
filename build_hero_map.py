"""
Data for the small station map at the top of the website (index.html).

Reads:  clean/stations.csv, clean/trips_2025_sample.csv, clean/t_stations.csv
Run:    python build_hero_map.py   (from the repo root)
Output: hero_points.js, which script.js draws as an SVG map
"""
import json
import math

import pandas as pd

stations = pd.read_csv("clean/stations.csv")
stations = stations[stations["neighborhood"].notna()]          # Boston and Cambridge only
trips = pd.read_csv("clean/trips_2025_sample.csv")
stations["trips"] = stations["station_name"].map(trips.groupby("start_station").size()).fillna(0).astype(int)

t = pd.read_csv("clean/t_stations.csv")
lat0, lat1 = stations["lat"].min(), stations["lat"].max()
lng0, lng1 = stations["lng"].min(), stations["lng"].max()
t = t[t["stop_lat"].between(lat0 - .005, lat1 + .005) & t["stop_lon"].between(lng0 - .005, lng1 + .005)]

k = math.cos(math.radians(42.35))   # so east-west distances are not stretched


def xy(lat, lng):
    return round((lng - lng0) * k * 1000, 1), round((lat1 - lat) * 1000, 1)


points = [[*xy(r.lat, r.lng), 1 if r.near_transit == "Near" else 0, int(r.trips)] for r in stations.itertuples()]
t_points = [list(xy(r.stop_lat, r.stop_lon)) for r in t.itertuples()]
data = {"w": round((lng1 - lng0) * k * 1000, 1), "h": round((lat1 - lat0) * 1000, 1), "st": points, "t": t_points}

with open("hero_points.js", "w") as f:
    f.write("// Bluebikes stations (x, y, near=1, sample trips) and T stops, from clean/stations.csv\n"
            "const HERO = " + json.dumps(data, separators=(",", ":")) + ";\n")
print(f"Saved hero_points.js ({len(points)} stations, {len(t_points)} T stops)")
