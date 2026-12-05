# Our website

The website is `index.html`, styled by `styles.css`, with a little JavaScript in `script.js`.
It shows the chart files our Python scripts make (`station_map.html`, `hourly_usage.html`, ...),
so it lives in the repo root next to them.

## See it on your computer

From the repo root, run `python -m http.server`, then open http://localhost:8000 in your browser.
(Opening `index.html` by double-clicking works too, but the charts' frames may not resize.)

## Change the paragraph under your chart

1. Open `index.html` and search for `Chart` plus your chart's number, for example `Chart 4`.
2. Right below that line:
   - `<h3>...</h3>` is the question above the chart.
   - `<p class="takeaway">...</p>` is the paragraph under the chart.
3. Keep the first sentence inside `<b>...</b>`. It is the finding, shown in bold.
4. Save the file and refresh the browser.

| Chart | Who | Chart file | Made by |
|---|---|---|---|
| 1 Station map | Samuel Yao | station_map.html | Station map.py |
| 2 Neighborhood map | Yoni Becker | neighborhood_map.html | neighborhood_chart_preview.py |
| 3 Distance bands | SungBin Lee | distance_bands.html | distance_charts.py |
| 4 Distance scatter | SungBin Lee | distance_scatter.html | distance_charts.py |
| 5 Weekday vs weekend | Yoni Becker | hourly_usage.html | hourly_chart.py |
| 6 Seasons | Esteban Gomez Perdomo | seasonal_trends.html | seasonal_chart.py |
| 7 Trip types | Esteban Gomez Perdomo | trip_types.html | trip_type_chart.py |
| 8 Neighborhood links (D3) | Samuel Yao | od_heatmap.html | build_od_data.py makes od_data.js |

## Change a chart

Edit its Python script and run it from the repo root. It overwrites its `.html` file, and the website
shows the new version on the next refresh. No other step is needed.

## Colors (same on the site and in every chart)

Set in `chart_style.py` (charts) and at the top of `styles.css` (site):

- Green `#009E73`: near the T (within 400 m)
- Red `#CC3311`: away from the T (over 400 m)
- Gray `#9B9B9B`: in between (one end near the T)
- Bluebikes blue `#0B63B5`: the site itself (menu, numbers, links) and Bluebikes in chart 5
- Dark gray: the T in chart 5, T stations and reference marks

This green and red still look different to color-blind readers, so please keep them.

## Publish

GitHub repo, then Settings, then Pages. Under "Build and deployment", set Source to "Deploy from a branch",
then pick `main` and `/ (root)`. The site appears at https://zuhazana1.github.io/DS4200Final/
