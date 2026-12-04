"""
Data for chart 8 (D3 origin-destination heat map): trips between the 15 busiest
Boston/Cambridge neighborhoods, for all riders, members and casual riders.

Reads:  clean/trips_2025_sample.csv   made by build_dataset.py
Run:    python build_od_data.py
Output: od_data.js (loaded by od_heatmap.html)
"""
import json

import pandas as pd

TOP_N = 15

trips = pd.read_csv("clean/trips_2025_sample.csv")
trips = trips[trips["end_neighborhood"] != "Outside Boston/Cambridge"]

# the 15 neighborhoods where the most trips start
top = trips["start_neighborhood"].value_counts().head(TOP_N).index
# share of each neighborhood's trips that start within 400 m of a T stop
near_share = trips.groupby("start_neighborhood")["near_transit"].apply(lambda s: (s == "Near").mean())
order = sorted(top, key=lambda n: -near_share[n])          # most T-connected first

cells = []
for rider, d in [("All riders", trips), ("Members", trips[trips["rider_type"] == "member"]),
                 ("Casual riders", trips[trips["rider_type"] == "casual"])]:
    row_totals = d.groupby("start_neighborhood").size()      # all trips from a neighborhood
    od = d.groupby(["start_neighborhood", "end_neighborhood"]).size()
    for a in order:
        for b in order:
            n = int(od.get((a, b), 0))
            cells.append({"rider": rider, "from": a, "to": b, "trips": n,
                          "share": round(n / row_totals[a], 4) if row_totals.get(a, 0) else 0})

data = {"order": order,
        "near_share": {n: round(float(near_share[n]), 3) for n in order},
        "trips_from": {n: int((trips["start_neighborhood"] == n).sum()) for n in order},
        "cells": cells}
with open("od_data.js", "w") as f:
    f.write("const OD_DATA = " + json.dumps(data) + ";\n")
print(f"Saved od_data.js ({len(order)} neighborhoods)")
for n in order:
    print(f"  {n}: {near_share[n]:.0%} of trips start near the T")
