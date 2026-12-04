"""
Seasonal trends: average Bluebikes trips per station each month of 2025,
for stations near the T (within 400 m) vs. away from it.

Top: one line per group. Hover for the values of a month.
Bottom: share of trips that start near the T, for each rider type.
Drag across months in the top chart to update the bottom chart for just those months.

Reads (from the Project folder):
  clean/monthly_near_away.csv   made by build_monthly.py (all 2025 trips)
  chart_style.py                shared colors and fonts

Run:  python seasonal_chart.py
Output: seasonal_trends.html (open it in a browser)
"""

import altair as alt
import pandas as pd

from chart_style import AWAY_COLOR, NEAR_COLOR, save_chart

monthly = pd.read_csv("clean/monthly_near_away.csv")
monthly["rider_type"] = monthly["rider_type"].map({"Member": "Members", "Casual": "Casual riders"})
# add an "All riders" copy so both charts can show everyone together
everyone = monthly.groupby(["month_num", "month", "near_transit", "stations"], as_index=False)["trips"].sum()
monthly = pd.concat([everyone.assign(rider_type="All riders"), monthly], ignore_index=True)

monthly["group"] = monthly["near_transit"].map({"Near": "Near the T (within 400 m)",
                                                "Away": "Away from the T (over 400 m)"})
# a date for each month, only used to show the full month name in the tooltip
monthly["month_date"] = pd.to_datetime("2025-" + monthly["month_num"].astype(str) + "-01")

GROUPS = ["Near the T (within 400 m)", "Away from the T (over 400 m)"]
RIDERS = ["All riders", "Members", "Casual riders"]
MONTH_LABEL = ("['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', "
               "'Nov', 'Dec'][datum.value]")

# hover anywhere to pick the nearest month
hover = alt.selection_point(fields=["month_num"], nearest=True, on="pointerover",
                            clear="pointerout", empty=False)
# drag across months to pick a season
brush = alt.selection_interval(encodings=["x"], mark=alt.BrushConfig(fill="#333333", fillOpacity=0.08,
                                                                       stroke="#999999"))

# ---------- top: trips per station by month ----------
x = alt.X("month_num:Q", title=None, scale=alt.Scale(domain=[0.5, 12.5], nice=False),
          axis=alt.Axis(values=list(range(1, 13)), labelExpr=MONTH_LABEL, grid=False))
y = alt.Y("per_station:Q", title="Average trips per station")
color = alt.Color("group:N", title="Start station",
                  scale=alt.Scale(domain=GROUPS, range=[NEAR_COLOR, AWAY_COLOR]),
                  legend=alt.Legend(orient="top", symbolType="stroke", symbolStrokeWidth=2,
                                    labelLimit=300))

top_base = alt.Chart(monthly).transform_filter(
    "datum.rider_type == 'All riders'"
).transform_calculate(
    per_station="datum.trips / datum.stations"
).encode(x=x)

lines = top_base.mark_line(strokeWidth=2, strokeCap="round", strokeJoin="round").encode(
    y=y, color=color)

# light background for the winter months, where the near/away gap would show if
# near-T stations held up better in the cold
winter = pd.DataFrame({"start": [0.5, 11.5], "end": [2.5, 12.5], "label": ["Winter", "Winter"]})
winter_band = alt.Chart(winter).mark_rect(color="#EEF3F8").encode(
    x="start:Q", x2="end:Q")
winter_text = alt.Chart(winter).mark_text(
    baseline="top", dy=4, fontSize=11, color="#7A8B9C", fontStyle="italic"
).encode(x=alt.X("mid:Q"), y=alt.value(0), text="label:N").transform_calculate(mid="(datum.start + datum.end) / 2")

# a small dot for each month, so readers see there is one value per month
dots = top_base.mark_circle(size=28, opacity=1).encode(y=y, color=color)

points = top_base.mark_circle(size=70, opacity=1, stroke="white", strokeWidth=2).encode(
    y=y, color=color
).transform_filter(hover)

# one invisible rule per month carries the hover, the brush and a tooltip with both groups
rule = top_base.transform_pivot(
    "group", value="per_station", groupby=["month_num", "month_date"]
).mark_rule(color="#999999", strokeWidth=1).encode(
    opacity=alt.condition(hover, alt.value(0.7), alt.value(0)),
    tooltip=[alt.Tooltip("month_date:T", title="Month", format="%B"),
             alt.Tooltip(f"{GROUPS[0]}:Q", title="Near the T (trips per station)", format=",.0f"),
             alt.Tooltip(f"{GROUPS[1]}:Q", title="Away from the T (trips per station)", format=",.0f")],
).add_params(hover, brush)

# name each line once: "Near" above its September peak, "Away" below its August point
label_base = top_base.transform_filter("datum.month_num == 9")
near_label = label_base.transform_filter("datum.near_transit == 'Near'").mark_text(
    dy=-14, fontSize=12, fontWeight="bold", color="#333333", text="Near the T"
).encode(y=y)
away_label = top_base.transform_filter("datum.month_num == 8 && datum.near_transit == 'Away'").mark_text(
    dy=24, fontSize=12, fontWeight="bold", color="#333333", text="Away from the T"
).encode(y=y)

top = alt.layer(winter_band, winter_text, rule, lines, dots, points, near_label, away_label).properties(
    width=600, height=300,
    title=alt.Title("Trips per station by month",
                    subtitle="How to use: hover for a month's values. Drag across months to "
                             "pick a season for the chart below. Double-click to clear.",
                    fontSize=13),
)

# ---------- bottom: share of trips starting near the T, in the picked months ----------
def near_share(chart):
    return chart.transform_aggregate(
        trips="sum(trips)", groupby=["rider_type", "near_transit"]
    ).transform_joinaggregate(
        total="sum(trips)", groupby=["rider_type"]
    ).transform_filter(
        "datum.near_transit == 'Near'"
    ).transform_calculate(share="datum.trips / datum.total")

y_rider = alt.Y("rider_type:N", title=None, sort=RIDERS, axis=alt.Axis(ticks=False, domain=False))
x_share = alt.X("share:Q", title="Share of trips that start near the T",
                scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format=".0%", grid=False))

picked = near_share(alt.Chart(monthly).transform_filter(brush))

# light gray track to 100%, so each bar reads as a share of the whole
track = alt.Chart(pd.DataFrame({"rider_type": RIDERS, "share": 1})).mark_bar(
    color="#F0F0F0", height=22, cornerRadiusEnd=4).encode(y=y_rider, x=x_share)

bars = picked.mark_bar(color=NEAR_COLOR, height=22, cornerRadiusEnd=4).encode(
    y=y_rider, x=x_share,
    tooltip=[alt.Tooltip("rider_type:N", title="Riders"),
             alt.Tooltip("share:Q", title="Start near the T (picked months)", format=".1%"),
             alt.Tooltip("trips:Q", title="Trips near the T (picked months)", format=",")],
)
bar_labels = picked.mark_text(align="right", dx=-6, fontSize=12, fontWeight="bold",
                              color="white").encode(
    y=y_rider, x=x_share, text=alt.Text("share:Q", format=".0%"))

# black tick: the whole-year share, so a season can be compared with the year
year_tick = near_share(alt.Chart(monthly)).mark_tick(
    color="black", thickness=2, size=30
).encode(
    y=y_rider, x=x_share,
    tooltip=[alt.Tooltip("rider_type:N", title="Riders"),
             alt.Tooltip("share:Q", title="Start near the T (whole year)", format=".1%")],
)

bottom = alt.layer(track, bars, bar_labels, year_tick).properties(
    width=600, height=130,
    title=alt.Title("Share of trips that start near the T, in the months you pick",
                    subtitle="Green bar: picked months (all months if nothing is picked). "
                             "Black tick: the whole year.",
                    fontSize=13),
)

chart = alt.vconcat(top, bottom, spacing=30).properties(
    title=alt.Title("Stations near the T are busier all year, but they follow the same seasons (2025)",
                    subtitle=["If near-T stations were mostly a commuting link to the T, they would "
                              "drop less in winter. They drop just as much.",
                              "Near = the start station is within 400 m of a T stop. "
                              "All 4.06 million 2025 trips starting in Boston or Cambridge."]),
)

save_chart(chart, "seasonal_trends.html")
print(f"Saved seasonal_trends.html ({monthly.loc[monthly['rider_type'] == 'All riders', 'trips'].sum():,} trips)")
