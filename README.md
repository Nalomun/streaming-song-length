# Has Streaming Made Hit Songs Shorter?
DS4200 final project: Billboard Hot 100 (2000–2023) joined to the Spotify 1M Tracks dataset.

## Run order
1. `01_data_prep.ipynb` cleans both datasets and writes `data/processed/`
2. `02_checkpoint_charts.ipynb` builds charts 1 and 2 into `figures/` (`.html` for embedding + `.png`)

`pip install -r requirements.txt` first. The Billboard file downloads automatically. The Spotify CSV
(`spotify_data.csv`, 176 MB, [Kaggle](https://www.kaggle.com/datasets/amitanshjoshi/spotify-1million-tracks)) goes in `data/raw/` or the
parent folder. It's too big for GitHub, so `data/raw/` is gitignored.

## Outside genre tags (`data/external/`)
`fetch_artist_genres.py` downloads Last.fm's top tags for every artist in the matched hits (run it after 01, then rerun 01):
`LASTFM_API_KEY=... python fetch_artist_genres.py --source lastfm` (free key at last.fm/api; keep the key out of the repo).
Output: `artist_tags_lastfm.csv` (one row per artist, top 10 tags) and the raw `.jsonl`. 01 maps the tags to the 7 genre families.

## Processed data (`data/processed/`)
| file | rows | what it is |
|---|---|---|
| `hits_clean.csv` | 10,432 | one row per Hot 100 song that debuted 2000–2023; Spotify fields filled for the 7,890 matched songs (`matched == True`) |
| `all_music_yearly.csv` | 24 | "all music" baseline: yearly median / 25th / 75th percentile track length from all 1.16M Spotify tracks |
| `genre_family_yearly.csv` | 168 | same summaries by genre family × year (track-level `genre` keyword) |
| `artist_genre_family_yearly.csv` | 168 | same summaries by **artist-level** genre family × year, to compare with `artist_genre_family` on hits |

Key columns in `hits_clean.csv`: `debut_year`, `era`, `peak_pos`, `weeks_on_chart`, `top10`, `number_one`,
`chart_outcome` (Top 10 / 11-40 / 41-100), `duration_min`, `duration_band` (<2:30 / 2:30-3:30 / >3:30),
`genre_family` (7 families, from the track's search keyword), `artist_genre` / `artist_genre_family` / `artist_genre_share` (the artist's most common genre across all their Spotify tracks),
`ext_genre` / `ext_genre_family` / `ext_genre_share` / `ext_genre_source` (genre from the artist's Last.fm tags; **the most reliable genre label for hits**),
Spotify audio features, plus match-quality flags (`match_pass`, `alt_version`, `release_gap_yrs`, `after_spotify_scrape`).

## Data caveats
- Match rate is 78% for songs that debuted before July 2023, but coverage drops to about 60% in 2020–21. Several big artists are absent from the Spotify file (Post Malone, Kanye West, Bad Bunny), so recent hip-hop and Latin hits are under-represented among matched songs.
- Spotify's `genre` is the scraper's search keyword, and it is close to one keyword per artist, so `artist_genre` only relabels about 6% of hits. The `dance` keyword is mostly pop and R&B stars (Beyoncé, Ariana Grande, Chris Brown).
  `ext_genre_family` (Last.fm) fixes this for hits and moves 42% of them to a different family. The all-music baseline still uses Spotify's keyword families, so hits-vs-all-music genre comparisons mix two definitions.
- Genre labels are per artist, not per song: Taylor Swift is Country & Folk for every hit, including her pop albums.
- The Spotify scrape ended in June 2023, so 2023 is partial in both sources and the charts stop at 2022.
- Spotify caps tracks at about 1,000 per genre per year, so track counts reflect collection, not real release volume. Compare medians, not counts.
