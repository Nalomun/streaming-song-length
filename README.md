# Has Streaming Made Hit Songs Shorter?
DS4200 final project, Group 16 (Naa Agowah Codjoe, Quinn Lambert, Rushil Damania).
Billboard Hot 100 hits that debuted 2000–2023, joined to the Spotify 1M Tracks dataset.

**Website:** https://nalomun.github.io/streaming-song-length/

## Files
| file | what it does |
|---|---|
| `index.html` | the website (charts 1–4 embedded from `figures/`, chart 5 embedded from Tableau Public) |
| `01_data_prep.ipynb` / `.py` | cleans and joins both datasets, writes `data/processed/` |
| `fetch_artist_genres.py` | downloads Last.fm top tags for every matched hit artist into `data/external/` |
| `02_checkpoint_charts.ipynb` / `.py` | builds the four Altair charts into `figures/` (`.html` for the site, `.png` for the heatmap) |
| `data/processed/tableau_sankey_duration_outcome.csv` | input table for the Tableau Sankey and grouped bar chart (chart 5) |

Chart 5 (Sankey viz extension and grouped bar chart) lives on Tableau Public:
https://public.tableau.com/views/SongDurationandChartPerformance_/HowDoesSongDurationRelatetoChartPerformance

## Run order
1. `pip install -r requirements.txt`
2. Put the Spotify CSV (`spotify_data.csv`, 176 MB, [Kaggle](https://www.kaggle.com/datasets/amitanshjoshi/spotify-1million-tracks)) in `data/raw/` or the parent folder. The Billboard file downloads automatically.
3. Run `01_data_prep`, then `fetch_artist_genres.py --source lastfm` (needs a free `LASTFM_API_KEY`), then `01_data_prep` again so the Last.fm genres are joined.
4. Run `02_checkpoint_charts` to rebuild the figures. It only reads `data/processed/`, so it runs without the raw files.

## Processed data
| file | rows | what it is |
|---|---|---|
| `hits_clean.csv` | 10,432 | one row per Hot 100 song that debuted 2000–2023 (40 columns); Spotify fields filled for the 7,890 matched songs |
| `all_music_yearly.csv` | 24 | yearly median, 25th and 75th percentile track length across all 1.16M Spotify tracks |
| `genre_family_yearly.csv` | 168 | the same summaries by genre family × year (Spotify keyword genre) |
| `artist_genre_family_yearly.csv` | 168 | the same summaries by artist-level genre family × year |
| `tableau_sankey_duration_outcome.csv` | 18 | period × duration band × chart outcome, with song counts and shares |

## Data caveats
- 78% of songs that debuted before the Spotify scrape ended (June 2023) matched; coverage drops to about 63% in 2020–21 because several big artists (Post Malone, Kanye West, Bad Bunny) are missing from the Spotify file.
- Spotify's `genre` field is the scraper's search keyword, so hits use Last.fm artist tags (`ext_genre_family`) instead. The all-music baseline still uses Spotify's labels.
- Genre labels are per artist, not per song.
- 2023 is partial in both sources, so the charts stop at 2022.
- Spotify caps tracks at about 1,000 per genre per year, so compare medians, not counts.
