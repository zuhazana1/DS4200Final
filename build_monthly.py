"""
Monthly Bluebikes trips for every 2025 trip (not the sample), split by
near vs. away from the T and by rider type. Used by the seasonal chart.

The trip sample has the same number of trips in every month, so it can't show
seasons. This script counts all trips instead, using the same cleaning rules
as build_dataset.py.

Reads (from the Project folder):
  2025*-bluebikes-tripdata.csv   the 12 monthly Bluebikes files
  clean/stations.csv             made by build_dataset.py (near/away per station)

Run:  python build_monthly.py   (after build_dataset.py)
Output: clean/monthly_near_away.csv
"""

import glob

import pandas as pd

YEAR = 2025
MIN_MINUTES, MAX_MINUTES = 1, 180

stations = pd.read_csv("clean/stations.csv", dtype={"station_id": str})
# only stations in Boston or Cambridge, same as the trip sample
stations = stations[stations["neighborhood"].notna()].set_index("station_id")

cols = ["started_at", "ended_at", "start_station_id", "end_station_id",
        "start_lat", "start_lng", "end_lat", "end_lng", "member_casual"]
parts = []
for f in sorted(glob.glob(f"{YEAR}*-bluebikes-tripdata.csv")):
    df = pd.read_csv(f, usecols=cols, dtype={"start_station_id": str, "end_station_id": str})
    df["started_at"] = pd.to_datetime(df["started_at"], format="mixed")
    df["ended_at"] = pd.to_datetime(df["ended_at"], format="mixed")
    df["minutes"] = (df["ended_at"] - df["started_at"]).dt.total_seconds() / 60
    df = df.dropna(subset=cols[2:8])
    df = df[df["minutes"].between(MIN_MINUTES, MAX_MINUTES) & (df["started_at"].dt.year == YEAR)]
    df = df[df["start_station_id"].isin(stations.index)]

    df["near_transit"] = df["start_station_id"].map(stations["near_transit"])
    df["month_num"] = df["started_at"].dt.month
    df["rider_type"] = df["member_casual"].str.capitalize()
    parts.append(df.groupby(["month_num", "near_transit", "rider_type"]).size().rename("trips"))
    print(f"{f}: {len(df):,} trips")

monthly = pd.concat(parts).groupby(level=[0, 1, 2]).sum().reset_index()
monthly["month"] = pd.to_datetime(monthly["month_num"], format="%m").dt.month_name()
n_stations = stations["near_transit"].value_counts()
monthly["stations"] = monthly["near_transit"].map(n_stations)
monthly = monthly[["month_num", "month", "near_transit", "rider_type", "trips", "stations"]]
monthly.to_csv("clean/monthly_near_away.csv", index=False)
print(f"Saved clean/monthly_near_away.csv ({len(monthly)} rows, {monthly['trips'].sum():,} trips)")
