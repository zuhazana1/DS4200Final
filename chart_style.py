"""
Shared colors and fonts for every chart in the project.

Import this in a chart script before building the chart:
  from chart_style import NEAR_COLOR, AWAY_COLOR, save_chart

Importing it also turns on the project theme (fonts, title, axes, legend),
so every chart looks the same without setting those things one by one.
"""

import altair as alt

BIKE_COLOR = "#0B63B5"   # Bluebikes blue (also the website's main color)
T_COLOR = "#3A3A3A"      # MBTA subway / light rail (dark gray, like the black T sign)

FONT = "Helvetica Neue, Helvetica, Arial, sans-serif"
TEXT_COLOR = "#333333"
MUTED_TEXT = "#666666"
GRID_COLOR = "#E6E6E6"

# ---- one color rule for every chart: green = near the T, red = away from the T ----
# This green and red were picked so they still look different to color-blind readers.
NEAR_COLOR = "#009E73"     # green: stations / trips within 400 m of a T stop
AWAY_COLOR = "#CC3311"     # red: stations / trips more than 400 m from a T stop
MIXED_COLOR = "#9B9B9B"    # in between (one end near the T)
REF_COLOR = "#333333"      # reference marks: 400 m line, "by chance" ticks, T stops on the map
NEAR = "Near the T (within 400 m)"
AWAY = "Away from the T (over 400 m)"
NEAR_AWAY = {"Near": NEAR, "Away": AWAY}            # df["group"] = df["near_transit"].map(NEAR_AWAY)
NEAR_AWAY_SCALE = alt.Scale(domain=[NEAR, AWAY], range=[NEAR_COLOR, AWAY_COLOR])


@alt.theme.register("ds4200", enable=True)
def ds4200_theme():
    return {
        "config": {
            "font": FONT,
            "view": {"continuousWidth": 300, "continuousHeight": 300, "strokeWidth": 0},
            "title": {"fontSize": 16, "anchor": "start", "color": TEXT_COLOR,
                      "subtitleFontSize": 12, "subtitleColor": MUTED_TEXT},
            "axis": {"labelFontSize": 11, "titleFontSize": 12, "labelColor": MUTED_TEXT,
                     "titleColor": TEXT_COLOR, "titleFontWeight": "normal",
                     "gridColor": GRID_COLOR, "domainColor": "#BBBBBB", "tickColor": "#BBBBBB"},
            "legend": {"labelFontSize": 12, "titleFontSize": 12, "labelColor": TEXT_COLOR,
                       "titleColor": TEXT_COLOR, "titleFontWeight": "normal"},
            "header": {"labelFontSize": 13, "labelColor": TEXT_COLOR, "titleFontSize": 13},
        }
    }


# CSS for the radio buttons / dropdowns under a chart, so they use the same font as the chart
_WIDGET_CSS = """<style>
  body { margin: 0; padding: 8px 4px; font-family: Helvetica Neue, Helvetica, Arial, sans-serif; color: #333333; }
  #vis.vega-embed { flex-direction: column; align-items: flex-start; }
  .vega-bindings { margin-top: 10px; font-size: 13px; }
  .vega-bind-name { font-weight: bold; margin-right: 6px; }
  .vega-bind label { margin-right: 10px; }
  .vega-bind input, .vega-bind select { accent-color: #0B63B5; font: inherit; }
</style>
</head>"""


def save_chart(chart, path):
    """Save a chart as HTML with no "..." menu and the project font on its widgets."""
    chart.save(path, embed_options={"actions": False})
    with open(path, encoding="utf-8") as f:
        html = f.read()
    with open(path, "w", encoding="utf-8") as f:
        f.write(html.replace("</head>", _WIDGET_CSS, 1))
    print(f"Saved {path}")
