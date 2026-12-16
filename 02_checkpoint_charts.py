# 02_checkpoint_charts.py
# Exported from 02_checkpoint_charts.ipynb (DS4200 Group 16: Naa Agowah Codjoe, Quinn Lambert, Rushil Damania).
# Run from the repository root. See README.md for run order and data setup.



# # Charts 1–4
# Built from the tables `01_data_prep.ipynb` writes (run that first). Each chart is saved to `figures/` as a standalone `.html` (for embedding on the site) and a `.png`.
#
# 1. **Median song length by year, hits vs. all music** (interactive: tooltips + legend toggle)
# 2. **Change in median length by genre family × year** (static heatmap)
# 3. **Change in audio features vs. 2000–11, for any selected years** (interactive: brushing + tooltips)
# 4. **Median hit length by artist, 2000–11 vs. 2016–22** (interactive: genre filter + tooltips)
#
# All charts stop at **2022** because 2023 is a partial year in both sources. The Spotify scrape ended in June 2023, and only about 20% of 2023 Hot 100 debuts matched.


# installs the two chart libraries if they're missing (quick no-op if already installed)
# %pip install -q altair vl-convert-python  # notebook magic, not valid in .py


import os
import pandas as pd
import altair as alt
try:
    from IPython.display import Image, display
except ImportError:  # running as a plain script without IPython
    display = print
    Image = lambda path, **kw: path

PROC, FIG = "data/processed", "figures"
os.makedirs(FIG, exist_ok=True)
LAST_YEAR = 2022

# shared style: used by every chart in the project so the site looks consistent
INK, INK2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
HITS_COLOR, ALL_COLOR = "#2a78d6", "#eb6834"          # blue = Hot 100 hits, orange = all Spotify tracks
SHORTER, LONGER, NEUTRAL = "#d03b3b", "#256abf", "#f0efec"

def theme():
    font = "system-ui, -apple-system, Segoe UI, sans-serif"
    return {"config": {
        "background": SURFACE, "font": font,
        "view": {"stroke": None},
        "title": {"color": INK, "fontSize": 16, "fontWeight": 600, "anchor": "start",
                  "subtitleColor": INK2, "subtitleFontSize": 12, "offset": 12},
        "axis": {"labelColor": INK2, "titleColor": INK2, "gridColor": GRID, "domainColor": AXIS,
                 "tickColor": AXIS, "labelFontSize": 11, "titleFontSize": 12, "titleFontWeight": 500},
        "legend": {"labelColor": INK2, "titleColor": INK2, "labelFontSize": 11, "titleFontSize": 11},
    }}
if hasattr(alt, "theme"):                 # Altair >= 5.5
    alt.theme.register("ds4200", enable=True)(theme)
else:                                      # older Altair
    alt.themes.register("ds4200", theme); alt.themes.enable("ds4200")

def save_and_show(chart, name):
    """save interactive HTML + static PNG; show the PNG inline (always renders) and the live chart"""
    chart.save(f"{FIG}/{name}.html")
    try:
        chart.save(f"{FIG}/{name}.png", scale_factor=2)
        display(Image(f"{FIG}/{name}.png", width=760))
    except Exception as e:
        print("PNG export skipped (pip install vl-convert-python):", e)
    return chart

def mmss(minutes):
    s = int(round(minutes * 60))
    return f"{s // 60}:{s % 60:02d}"

hits = pd.read_csv(f"{PROC}/hits_clean.csv")
all_music = pd.read_csv(f"{PROC}/all_music_yearly.csv")
genre_yearly = pd.read_csv(f"{PROC}/genre_family_yearly.csv")


# ## Chart 1: Are songs getting shorter, and do hits differ from music overall?
# Each line is the yearly median length. The shaded band is the middle 50% of hits (25th to 75th percentile) and the dotted lines are the same range for all Spotify tracks, so the chart shows whether the whole distribution moved and not just the middle.
# Hits are Hot 100 songs matched to Spotify, grouped by debut year. "All music" is every track in the Spotify file.
#
# **Interaction:** hover a point for exact values (for hits: how many songs matched, coverage, and the share under 3 minutes). Click a legend entry to highlight that series.
#
# ### What's behind the bumps in 2016 and 2021?
# The hits line ticks up in 2016 and 2021 instead of falling smoothly. Two possible causes: a dip in match coverage, or specific songs.
# Coverage isn't it: 2020 and 2021 both match about 63% of debuts, and only 2021 bumps up.
# Both bumps come from a few superstars' releases. The first check is **album drops**, where an artist charts most of a new album in one week (counted here as 5+ Hot 100 debuts by the same lead artist in the same week). Album tracks run longer than singles.


h_all = hits[hits.debut_year <= LAST_YEAR].copy()
# lead artist = performer string before "Featuring"; an album drop = 5+ debuts by one lead artist in one chart week
h_all["lead"] = h_all.performer.str.split(r"\s+(?:Featuring|Feat\.?|Ft\.?)\s+", regex=True).str[0]
h_all["album_drop"] = h_all.groupby(["lead", "debut_week"]).song_id.transform("size") >= 5
h = h_all[h_all.matched]

def yearly(d):
    return d.groupby("debut_year").duration_min.median()
bumps = pd.DataFrame({
    "Hot 100 debuts": h_all.groupby("debut_year").size(),
    "share matched": h_all.groupby("debut_year").matched.mean().round(2),
    "share from album drops": h_all.groupby("debut_year").album_drop.mean().round(2),
    "median, all hits": yearly(h).map(mmss),
    "median, without album drops": yearly(h[~h.album_drop]).map(mmss),
    "median, album-drop tracks": yearly(h[h.album_drop]).map(mmss),
})
bumps.loc[2012:2022]


# the album drops in each bump year that ran longer than that year's other hits
def long_drops(year):
    d = h[h.debut_year == year]
    typical = d[~d.album_drop].duration_min.median()
    drops = (d[d.album_drop].groupby(["lead", "debut_week"])
               .agg(tracks=("song_id", "size"), median=("duration_min", "median")).reset_index())
    drops = drops[drops["median"] > typical].sort_values("tracks", ascending=False)
    return drops.assign(median=drops["median"].map(mmss))
for y in [2016, 2021]:
    print(y); display(long_drops(y).head(5))


# 2021 check: the median with and without Taylor Swift, Drake and Adele, every year
STARS = ["Taylor Swift", "Drake", "Adele"]
stars = pd.DataFrame({
    "median, all hits": yearly(h).map(mmss),
    "median, without the three": yearly(h[~h.lead.isin(STARS)]).map(mmss),
    "debuts by the three": h[h.lead.isin(STARS)].groupby("debut_year").size(),
    "Taylor Swift debuts": h[h.lead == "Taylor Swift"].groupby("debut_year").size(),
    "Taylor Swift median": h[h.lead == "Taylor Swift"].groupby("debut_year").duration_min.median().map(mmss),
}).fillna("")
stars.loc[2014:2022]


# **2016:** without album-drop tracks the bump is gone (3:35 in both 2015 and 2016). The long drops were Drake (*Views*), The Weeknd (*Starboy*) and Beyoncé (*Lemonade*).
#
# **2021:** album drops don't explain it. Without them the line still goes 3:11 → 3:19 → 3:07. The bump is concentrated in three artists: Taylor Swift, Drake and Adele had 67 debuts in 2021, about 10% of the year. Taylor Swift alone had 35, with a median of 3:59, mostly from re-recording *Fearless* and *Red* (including the 10-minute "All Too Well"), and her vault tracks debuted over several weeks, so the album-drop rule misses many of them. Leaving out those three artists, 2021 comes in at 3:13, between 2020 (3:14) and 2022 (3:09). The table below runs the same check for every year.
#
# So the bumps are real songs, but they come from a handful of superstar releases, not from a change in what singles sound like. Album drops have become common since 2017 (21–43% of debuts), so they push the hits median up a little in every recent year.


# share of matched hits under 3 minutes, for the takeaway text
under3 = h.groupby("debut_year").duration_min.apply(lambda s: (s < 3).mean())
under3.map("{:.0%}".format).to_frame("share under 3:00").T


hit_yearly = (h.groupby("debut_year").duration_min
                .agg(median="median", q25=lambda s: s.quantile(.25), q75=lambda s: s.quantile(.75), n="size")
                .reset_index().rename(columns={"debut_year": "year"}))
hit_yearly["series"] = "Billboard Hot 100 hits"
hit_yearly["coverage"] = hit_yearly.year.map(h_all.groupby("debut_year").matched.mean())
hit_yearly["under3"] = hit_yearly.year.map(under3)
am = all_music[all_music.year <= LAST_YEAR].rename(columns={"n_tracks": "n"})
am["series"] = "All Spotify tracks"
trend = pd.concat([hit_yearly, am], ignore_index=True)
for c in ["median", "q25", "q75"]:
    trend[c + "_label"] = trend[c].map(mmss)

order = ["Billboard Hot 100 hits", "All Spotify tracks"]
series_scale = alt.Scale(domain=order, range=[HITS_COLOR, ALL_COLOR])
color = alt.Color("series:N", title=None, sort=order, scale=series_scale,
                  legend=alt.Legend(orient="top", direction="horizontal", symbolType="stroke",
                                    symbolStrokeWidth=3, symbolOpacity=1, labelFontSize=12))
pick = alt.selection_point(fields=["series"], bind="legend")
x = alt.X("year:Q", title="Year (Hot 100 debut year for hits, release year for all tracks)",
          scale=alt.Scale(domain=[2000, LAST_YEAR], nice=False),
          axis=alt.Axis(format="d", values=list(range(2000, LAST_YEAR + 1, 2)), grid=False))
y_scale = alt.Scale(domain=[2.5, 5.25], zero=False)
y = alt.Y("median:Q", title="Song length (minutes)", scale=y_scale)
fade = lambda on, off: alt.condition(pick, alt.value(on), alt.value(off))

hits_tr, all_tr = trend[trend.series == order[0]], trend[trend.series == order[1]]
# hits: filled band; all music: dotted edges, so the two bands don't blend into one muddy area
band = (alt.Chart(hits_tr).mark_area()
        .encode(x=x, y=alt.Y("q25:Q", title="Song length (minutes)", scale=y_scale), y2="q75:Q",
                color=color, opacity=fade(0.18, 0.03)))
edges = (alt.Chart(all_tr).transform_fold(["q25", "q75"], as_=["bound", "value"])
         .mark_line(strokeDash=[2, 3], strokeWidth=1.5)
         .encode(x=x, y=alt.Y("value:Q", scale=y_scale), detail="bound:N", color=color, opacity=fade(0.8, 0.1)))
line = alt.Chart(trend).mark_line(strokeWidth=2.5).encode(x=x, y=y, color=color, opacity=fade(1, 0.15))

hit_tip = [alt.Tooltip("series:N", title="Series"), alt.Tooltip("year:Q", title="Debut year", format="d"),
           alt.Tooltip("median_label:N", title="Median length"),
           alt.Tooltip("q25_label:N", title="25th percentile"), alt.Tooltip("q75_label:N", title="75th percentile"),
           alt.Tooltip("under3:Q", title="Share under 3:00", format=".0%"),
           alt.Tooltip("n:Q", title="Hits matched", format=","), alt.Tooltip("coverage:Q", title="Share of debuts matched", format=".0%")]
all_tip = [alt.Tooltip("series:N", title="Series"), alt.Tooltip("year:Q", title="Release year", format="d"),
           alt.Tooltip("median_label:N", title="Median length"),
           alt.Tooltip("q25_label:N", title="25th percentile"), alt.Tooltip("q75_label:N", title="75th percentile"),
           alt.Tooltip("n:Q", title="Tracks", format=",")]
dot = dict(size=60, stroke=SURFACE, strokeWidth=1.5)
hit_pts = alt.Chart(hits_tr).mark_circle(**dot).encode(x=x, y=y, color=color, tooltip=hit_tip, opacity=fade(1, 0.15))
all_pts = alt.Chart(all_tr).mark_circle(**dot).encode(x=x, y=y, color=color, tooltip=all_tip, opacity=fade(1, 0.15))

# context: when streaming started to count, and the short-form era
markers = pd.DataFrame({"year": [2013, 2020], "label": ["Hot 100 adds YouTube streams", "TikTok era"], "ypx": [4, 20]})
rules = alt.Chart(markers).mark_rule(color=MUTED, strokeDash=[4, 4]).encode(x="year:Q")
rule_text = alt.Chart(markers).mark_text(align="left", dx=5, baseline="top", color=INK2, fontSize=11
                                         ).encode(x="year:Q", y=alt.Y("ypx:Q", scale=None), text="label:N")

# annotations for the two bumps: a ring on the point, a short leader line and the explanation underneath
# labels sit in the empty space above the lines; the medians "without album drops" come from the bumps table above
no_drop = yearly(h[~h.album_drop])
no_stars = yearly(h[~h.lead.isin(STARS)])
n_stars = int((h.lead.isin(STARS) & (h.debut_year == 2021)).sum())
ann = hits_tr[hits_tr.year.isin([2016, 2021])][["year", "median"]].copy()
ann["text"] = [["2016 bump: album drops", "(Drake, The Weeknd, Beyoncé)", f"Without them: {mmss(no_drop[2016])}, same as 2015"],
               ["2021 bump: Taylor Swift, Drake, Adele", f"({n_stars} debuts, incl. two re-recorded albums)", f"Without their songs: {mmss(no_stars[2021])}"]]
ann["x_text"] = [2016, 2022]
ann["align"] = ["center", "right"]
ann["y_text"] = [4.42, 4.98]                       # top of each label, in minutes
ann["y_line"] = ann.y_text - 0.34                  # leader stops just under the label
ring = alt.Chart(ann).mark_point(size=260, shape="circle", filled=False, color=INK, strokeWidth=1.2).encode(x="year:Q", y=alt.Y("median:Q", scale=y_scale))
leader = (alt.Chart(ann).transform_calculate(y0="datum.median + 0.07")
          .mark_rule(color=INK2, strokeWidth=1).encode(x="year:Q", y=alt.Y("y0:Q", scale=y_scale), y2="y_line:Q"))
ann_text = alt.layer(*[
    alt.Chart(ann[ann["align"] == a]).mark_text(align=a, baseline="top", lineHeight=14, fontSize=11, color=INK)
       .encode(x="x_text:Q", y=alt.Y("y_text:Q", scale=y_scale), text="text") for a in ["center", "right"]])

# direct labels at the right end of each line, carrying the overall change
first, last = trend[trend.year == 2000].set_index("series"), trend[trend.year == LAST_YEAR].set_index("series")
ends = last.reset_index()
ends["end_label"] = [f"{mmss(last.loc[s,'median'])} ({(last.loc[s,'median']-first.loc[s,'median'])*60:+.0f}s since 2000)".replace("-", "−") for s in ends.series]
ends["dy"] = [9, -9]   # hits label below, all-music label above, so they don't overlap where the lines meet
end_text = alt.Chart(ends).mark_text(align="left", dx=8, fontSize=11, fontWeight=600, color=INK).encode(
    x="year:Q", y="median:Q", text="end_label:N", yOffset="dy:Q")

hd, ad = (first.loc[s, "median"] - last.loc[s, "median"] for s in order)
u0, u1 = under3.loc[2000], under3.loc[LAST_YEAR]
chart1 = (alt.layer(band, edges, rules, line, hit_pts, all_pts, ring, leader, ann_text, rule_text, end_text)
          .add_params(pick)
          .properties(width=640, height=380,
                      title=alt.Title("Hit songs have been getting shorter since 2000",
                                      subtitle=[f"The median Hot 100 hit lost {hd*60:.0f} seconds from 2000 to {LAST_YEAR}, and the share of hits under 3 minutes went from {u0:.0%} to {u1:.0%}.",
                                                f"Across all Spotify tracks the median fell {ad*60:.0f}s, almost all of it after 2015.",
                                                "Lines: yearly median. Shading / dotted lines: middle 50% of songs. Hits = Hot 100 debuts matched to Spotify (78% of songs)."]))
          .configure_view(stroke=None))
save_and_show(chart1, "chart1_length_trend")


# **Takeaway:** hits have been shrinking steadily since 2000, by about 53 seconds through 2022, and the share of hits under 3 minutes went from 3% to 39%. Music overall held near 3:55 until about 2015 and then fell. The middle-50% bands move down together, so the whole distribution shifted and the change isn't just a few long outliers disappearing.
# The 2016 and 2021 bumps come from a few superstars' releases (album drops in 2016; Taylor Swift, Drake and Adele in 2021), not from a reversal.


# ## Chart 2: Which genres changed the most?
# Each cell is a genre family's median track length in one year, compared with that family's own 2000–02 median. Red means shorter, blue means longer. The column on the right gives each family's total change by 2020–22, and the rows are sorted by it, most-shortened on top.
# Measuring each family against its own baseline keeps naturally long genres (electronic) from swamping naturally short ones (punk inside rock).
# The data is the full Spotify file, about 2,000–20,000 tracks per cell. Hits are too sparse for some families (55 matched Latin hits in total). The chart is static on purpose: it is the overview that the interactive genre explorer (chart 4) drills into.


g = genre_yearly[genre_yearly.year <= LAST_YEAR].copy()
base_len = g[g.year <= 2002].groupby("genre_family")["median"].mean()
g["baseline"] = g.genre_family.map(base_len)
g["change_sec"] = (g["median"] - g["baseline"]) * 60

recent = (g[g.year >= LAST_YEAR - 2].groupby("genre_family")
            .agg(change_sec=("change_sec", "mean"), recent=("median", "mean"), baseline=("baseline", "first"))
            .sort_values("change_sec").reset_index())
row_order = recent.genre_family.tolist()                       # most-shortened family on top
recent["label"] = [f"{c:+.0f}s   ({mmss(b)} → {mmss(r)})".replace("-", "−") for c, b, r in zip(recent.change_sec, recent.baseline, recent.recent)]
recent["weight"] = ["bold" if i < 3 else "normal" for i in range(len(recent))]

lim = 60
yax = alt.Y("genre_family:N", title=None, sort=row_order, axis=alt.Axis(labelFontSize=12, labelLimit=200))
heat = alt.Chart(g).mark_rect(stroke=SURFACE, strokeWidth=1.5).encode(
    x=alt.X("year:O", title="Release year", axis=alt.Axis(labelAngle=0, values=list(range(2000, LAST_YEAR + 1, 2)))),
    y=yax,
    color=alt.Color("change_sec:Q", title=["Change vs. 2000–02", "(seconds)"],
                    scale=alt.Scale(domain=[-lim, 0, lim], range=[SHORTER, NEUTRAL, LONGER], clamp=True, interpolate="lab"),
                    legend=alt.Legend(orient="bottom", direction="horizontal", gradientLength=220, values=[-60, -30, 0, 30, 60],
                                      labelExpr="datum.value == -60 ? '≤ −60' : datum.value == 60 ? '≥ +60' : datum.value"))
).properties(width=560, height=280)
tot_y = alt.Y("genre_family:N", sort=row_order, axis=None)
totals = alt.layer(
    alt.Chart(recent[recent.weight == "bold"]).mark_text(align="left", fontSize=12, fontWeight=700, color=INK).encode(y=tot_y, x=alt.value(0), text="label:N"),
    alt.Chart(recent[recent.weight != "bold"]).mark_text(align="left", fontSize=12, color=INK2).encode(y=tot_y, x=alt.value(0), text="label:N"),
).properties(width=170, height=280, title=alt.Title("2020–22 vs. 2000–02", fontSize=12, fontWeight=500, color=INK2, anchor="start"))

top3 = ", ".join(row_order[:3])
assert row_order[:3] == ["Electronic & Dance", "Hip-Hop & R&B", "Jazz, Classical & Other"], "update the chart 2 title: " + top3
chart2 = (alt.hconcat(heat, totals, spacing=12)
          .properties(title=alt.Title("Every genre family got shorter; electronic, hip-hop and jazz/classical changed most",
                                      subtitle=["Median track length vs. the family's own 2000–02 median, all Spotify tracks. Red = shorter, blue = longer (colors capped at ±60s).",
                                                "Rows sorted by total change in 2020–22, biggest drops on top."]))
          .configure_view(stroke=None))
print("most changed:", top3)
save_and_show(chart2, "chart2_genre_heatmap")


recent.assign(baseline=recent.baseline.map(mmss), recent=recent.recent.map(mmss)).round(0).drop(columns=["label", "weight"])


# **Takeaway:** every family is shorter in 2020–22 than in 2000–02, but by very different amounts and at different times.
# Electronic & Dance actually got *longer* in the mid-2000s, then fell more than a minute. Hip-Hop & R&B falls mostly after 2016, and Pop starts sliding around 2010 and speeds up after 2015. Rock & Metal barely moved.
# The streaming story predicts the biggest drops in stream-heavy genres after 2012, and this is broadly consistent with it. The Jazz/Classical drop is a caution: it suggests part of the decline could come from how the Spotify sample was collected.


# ## Chart 3: Did hits change in sound as they got shorter?
# The top chart shows median hit length by year. Drag across a range of years, and the bottom chart shows how hits from those years differ from the 2000–11 average on five Spotify audio features, each scored from 0 to 1. Bars to the right (blue) mean the feature went up, and bars to the left (red) mean it went down. Comparing against the pre-streaming era shows which qualities changed alongside length. The data is Hot 100 hits matched to Spotify.
#
# **Interaction:** drag on the top chart to choose years. Hover a bar to see the actual averages.


alt.data_transformers.disable_max_rows()  # hits has more than 5,000 rows

labels = {
    "danceability": "Danceability",
    "acousticness": "Acousticness",
    "speechiness": "Speechiness (spoken words)",
    "valence": "Valence (positivity)",
    "energy": "Energy",
}
features = list(labels.values())
sound = hits.loc[hits.matched & (hits.debut_year <= LAST_YEAR),
                 ["debut_year", "duration_min"] + list(labels)].rename(columns=labels)

baseline = sound[sound.debut_year <= 2011][features].mean().reset_index()
baseline.columns = ["feature", "baseline"]

brush = alt.selection_interval(encodings=["x"], value={"x": [2016, LAST_YEAR]},
                               mark=alt.BrushConfig(fill=HITS_COLOR, fillOpacity=0.12, stroke=HITS_COLOR))
year_scale = alt.Scale(domain=[1999.6, LAST_YEAR + 0.4], nice=False, zero=False)

shade = alt.Chart(pd.DataFrame({"start": [1999.6], "end": [2011.5], "label": ["2000–11 baseline"]}))
band = shade.mark_rect(color=GRID, opacity=0.45).encode(
    x=alt.X("start:Q", title=None, scale=year_scale), x2="end:Q")
band_text = shade.mark_text(align="left", baseline="bottom", dx=6, dy=-6, color=INK2, fontSize=11).encode(
    x=alt.X("start:Q", title=None, scale=year_scale), y=alt.value(120), text="label:N")

line = alt.Chart(sound).mark_line(color=HITS_COLOR, strokeWidth=2.5, point=alt.OverlayMarkDef(color=HITS_COLOR, size=40)).encode(
    x=alt.X("debut_year:Q", title=None, scale=year_scale,
            axis=alt.Axis(format="d", values=list(range(2000, LAST_YEAR + 1, 2)), grid=False)),
    y=alt.Y("median(duration_min):Q", title="Median length (min)", scale=alt.Scale(zero=False),
            axis=alt.Axis(tickCount=3))
).add_params(brush)

timeline = alt.layer(band, band_text, line).properties(width=640, height=120)

changes = alt.Chart(sound).transform_filter(brush).transform_fold(
    features, as_=["feature", "value"]
).transform_aggregate(
    selected="mean(value)", groupby=["feature"]
).transform_lookup(
    lookup="feature", from_=alt.LookupData(baseline, "feature", ["baseline"])
).transform_calculate(
    change="datum.selected - datum.baseline",
    pct_change="(datum.selected - datum.baseline) / datum.baseline",
    label="format(datum.change, '+.2f')"
)

x_change = alt.X("change:Q", title="Change in average score vs. 2000–11 hits",
                 scale=alt.Scale(domain=[-0.12, 0.12], clamp=True),
                 axis=alt.Axis(values=[-0.10, -0.05, 0, 0.05, 0.10],
                               labelExpr="datum.value == 0 ? '0' : format(datum.value, '+.2f')"))
y_feature = alt.Y("feature:N", title=None, sort=features, axis=alt.Axis(labelFontSize=12, ticks=False, domain=False))

# same red/blue as the chart 2 heatmap
bars = changes.mark_bar(size=22, cornerRadiusEnd=2).encode(
    x=x_change, y=y_feature,
    color=alt.condition("datum.change > 0", alt.value(LONGER), alt.value(SHORTER)),
    tooltip=[alt.Tooltip("feature:N", title="Feature"),
             alt.Tooltip("selected:Q", title="Selected years avg", format=".2f"),
             alt.Tooltip("baseline:Q", title="2000–11 avg", format=".2f"),
             alt.Tooltip("change:Q", title="Change", format="+.2f"),
             alt.Tooltip("pct_change:Q", title="Percent change", format="+.0%")]
)
up_text = changes.transform_filter("datum.change >= 0").mark_text(
    align="left", dx=5, fontSize=11, fontWeight=600, color=INK2).encode(x=x_change, y=y_feature, text="label:N")
down_text = changes.transform_filter("datum.change < 0").mark_text(
    align="right", dx=-5, fontSize=11, fontWeight=600, color=INK2).encode(x=x_change, y=y_feature, text="label:N")
zero_line = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=INK2).encode(x=alt.X("x:Q", title="Change in average score vs. 2000–11 hits"))

features_chart = alt.layer(bars, up_text, down_text, zero_line).properties(width=640, height=190)

chart3 = (alt.vconcat(timeline, features_chart, spacing=24)
          .resolve_scale(x="independent")
          .properties(title=alt.Title(
              "As hits got shorter, they also got more danceable and wordier, and less energetic",
              subtitle=["Drag across years on the top chart. Bars show how hits from those years differ from the "
                        "2000–11 average on Spotify's audio features (0–1 scale).",
                        "Blue = higher than 2000–11, red = lower. Hits = Hot 100 debuts matched to Spotify."]))
          .configure_view(stroke=None))
save_and_show(chart3, "chart3_audio_features")


# **Takeaway:** hits didn't just get shorter. Compared with 2000–11, hits from 2016–22 sound noticeably different.
# Energy (−0.09) and valence, or positivity (−0.08), both drop sharply around 2015. Danceability (+0.06) climbs steadily from about 2013, speechiness rises from 2016 and peaks in 2018 (+0.05, about 47% above its 2000–11 level), and acousticness (+0.05) picks up from about 2017.
# Most of these shifts line up with the years when song length falls fastest, which suggests shorter songs came with a broader change in what hits sound like. The rise in speechiness likely reflects hip-hop taking a larger share of the charts, so part of the change may come from which genres are charting rather than songs in every genre changing. These are patterns that happened at the same time, not proof that one caused the other.


# ## Chart 4: Did the same artists start making shorter songs?
# Hits could be getting shorter because the same artists started writing shorter songs, or because artists who make shorter songs took over the charts. This chart separates the two by following artists who had hits in both periods.
# Each row is one lead artist with at least 3 matched hits in 2000–11 and in 2016–22. The gray dot is their median hit length before streaming; the colored dot is 2016–22 (red = shorter, blue = longer). Dashed lines show all hits in each period for comparison.
#
# **Interaction:** filter by genre with the menu below the chart. Hover a dot for song counts and the artist's biggest recent hit.


MIN_SONGS = 3  # matched hits needed in each period for an artist to be included

a = h[(h.debut_year <= 2011) | (h.debut_year >= 2016)].copy()
a["period"] = a.debut_year.le(2011).map({True: "pre", False: "recent"})

per = a.groupby(["lead", "period"]).duration_min.agg(median="median", n="size").unstack()
per.columns = [f"{stat}_{period}" for stat, period in per.columns]
artists = per[(per.n_pre >= MIN_SONGS) & (per.n_recent >= MIN_SONGS)].reset_index()

artists["change_sec"] = (artists.median_recent - artists.median_pre) * 60
# anything that rounds to 0s counts as no change, so it isn't drawn as "longer"
artists["direction"] = artists.change_sec.round().map(lambda c: "Shorter" if c < 0 else "Longer" if c > 0 else "No change")
artists["genre"] = artists.lead.map(
    a.groupby("lead").ext_genre_family.agg(lambda s: s.dropna().mode().iat[0] if s.notna().any() else "Unknown"))
artists["top_song"] = artists.lead.map(
    a[a.period == "recent"].sort_values("weeks_on_chart").groupby("lead").title.last())
artists["pre_label"] = artists.median_pre.map(mmss)
artists["recent_label"] = artists.median_recent.map(mmss)
artists["change_label"] = artists.change_sec.map(lambda c: "0s" if round(c) == 0 else f"{c:+.0f}s".replace("-", "−"))
artists["x_right"] = artists[["median_pre", "median_recent"]].max(axis=1)
artists = artists.sort_values("change_sec")

pre_all = a[a.period == "pre"].duration_min.median()
recent_all = a[a.period == "recent"].duration_min.median()
all_change = (recent_all - pre_all) * 60
artist_change = artists.change_sec.median()
n_shorter = (artists.direction == "Shorter").sum()

genres = sorted(artists.genre.unique())
pick_genre = alt.selection_point(fields=["genre"],
                                 bind=alt.binding_select(options=[None] + genres, labels=["All genres"] + genres,
                                                         name="Genre  "))

mmss_label = "floor(datum.value) + ':' + (round((datum.value % 1) * 60) < 10 ? '0' : '') + round((datum.value % 1) * 60)"
x_scale = alt.Scale(domain=[2.5, 5.0], clamp=True)
x_axis = alt.Axis(values=[2.5, 3, 3.5, 4, 4.5, 5], labelExpr=mmss_label, orient="top")
y = alt.Y("lead:N", title=None, sort=artists.lead.tolist(),
          axis=alt.Axis(labelFontSize=11, ticks=False, domain=False, labelLimit=160))
tooltip = [alt.Tooltip("lead:N", title="Artist"),
           alt.Tooltip("genre:N", title="Genre"),
           alt.Tooltip("pre_label:N", title="Median 2000–11"),
           alt.Tooltip("n_pre:Q", title="Hits 2000–11"),
           alt.Tooltip("recent_label:N", title="Median 2016–22"),
           alt.Tooltip("n_recent:Q", title="Hits 2016–22"),
           alt.Tooltip("change_label:N", title="Change"),
           alt.Tooltip("top_song:N", title="Biggest recent hit")]

base = alt.Chart(artists).transform_filter(pick_genre)

connector = base.mark_rule(color=AXIS, strokeWidth=2).encode(
    x=alt.X("median_pre:Q", title=None, scale=x_scale, axis=x_axis), x2="median_recent:Q", y=y)
pre_dot = base.mark_circle(size=70, color=MUTED, opacity=1).encode(
    x=alt.X("median_pre:Q", scale=x_scale), y=y, tooltip=tooltip)
recent_dot = base.mark_circle(size=90, opacity=1, stroke=SURFACE, strokeWidth=1).encode(
    x=alt.X("median_recent:Q", scale=x_scale), y=y, tooltip=tooltip,
    color=alt.Color("direction:N", scale=alt.Scale(domain=["Shorter", "Longer", "No change"], range=[SHORTER, LONGER, INK2]), legend=None))
change_text = base.mark_text(align="left", dx=9, fontSize=11, fontWeight=600, color=INK2).encode(
    x=alt.X("x_right:Q", scale=x_scale), y=y, text="change_label:N")

# all-hits medians for the same two periods, for reference
ref = pd.DataFrame({"x": [pre_all, recent_all],
                    "label": [f"All hits 2000–11: {mmss(pre_all)}", f"All hits 2016–22: {mmss(recent_all)}"]})
ref_rules = alt.Chart(ref).mark_rule(color=MUTED, strokeDash=[4, 4]).encode(x=alt.X("x:Q", scale=x_scale))
ref_text_left = alt.Chart(ref.iloc[[0]]).mark_text(align="left", dx=4, baseline="bottom", color=INK2, fontSize=11).encode(
    x=alt.X("x:Q", scale=x_scale), y=alt.value(-26), text="label:N")
ref_text_right = alt.Chart(ref.iloc[[1]]).mark_text(align="right", dx=-4, baseline="bottom", color=INK2, fontSize=11).encode(
    x=alt.X("x:Q", scale=x_scale), y=alt.value(-26), text="label:N")

if artist_change > all_change:
    gap_note = (f"The typical artist here shortened by {abs(artist_change):.0f}s vs. {abs(all_change):.0f}s for all hits; "
                f"the gap comes from which artists are charting.")
else:
    gap_note = f"The typical artist here shortened by {abs(artist_change):.0f}s vs. {abs(all_change):.0f}s for all hits."

chart4 = (alt.layer(ref_rules, connector, pre_dot, recent_dot, change_text, ref_text_left, ref_text_right)
          .add_params(pick_genre)
          .properties(width=560, height=alt.Step(17),
                      title=alt.Title(f"{n_shorter} of {len(artists)} long-running artists shortened their own songs",
                                      subtitle=[f"Median hit length for lead artists with {MIN_SONGS}+ matched hits in both 2000–11 (gray dot) "
                                                "and 2016–22 (red = shorter, blue = longer).",
                                                gap_note,
                                                "Dashed lines: all hits in each period. Filter by genre with the menu above the chart."]))
          .configure_view(stroke=None))
save_and_show(chart4, "chart4_artists")

# vega-embed puts the dropdown under the chart, about 1,000 px down; move it to the top so people find it
BINDINGS_ON_TOP = f"""
    #vis .chart-wrapper {{ display: flex; flex-direction: column; }}
    #vis .vega-bindings {{ order: -1; margin: 0 0 10px 2px; }}
    .vega-bind-name {{ font: 600 12px system-ui, -apple-system, Segoe UI, sans-serif; color: {INK2}; }}
    .vega-bind select {{ font: 13px system-ui, -apple-system, Segoe UI, sans-serif; padding: 3px 6px; margin-left: 4px; }}
"""
c4_path = f"{FIG}/chart4_artists.html"
c4_html = open(c4_path, encoding="utf-8").read()
open(c4_path, "w", encoding="utf-8").write(c4_html.replace("  </style>", BINDINGS_ON_TOP + "  </style>", 1))


# **Takeaway:** most artists who charted in both eras shortened their own songs. 35 of 49 had shorter median hits in 2016–22 than in 2000–11, and the typical artist dropped about 20 seconds.
# The biggest drops cross genres: Eminem (−65s), Little Big Town (−64s), OneRepublic (−62s) and Lady Gaga (−60s) each lost about a minute, and country stars like Keith Urban and Kenny Chesney fell by 35–45 seconds. A few went the other way, led by Adele (+50s) and P!nk (+45s).
# All hits dropped 29 seconds over the same periods (3:52 → 3:23), so roughly two-thirds of the shortening happened within artists' own catalogs. The rest came from changes in who was charting, with newer artists who make shorter songs replacing older ones. Though, grouping songs by debut year has limits. Mac Miller's +70s comes mostly from his posthumous album Circles (7 of his 10 recent hits) and includes a 2011 song that first reached streaming in 2022. These are also long-running stars with at least 3 hits in each period, so they may not represent every artist.
