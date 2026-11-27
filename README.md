# Has Streaming Made Hit Songs Shorter?
DS4200 final project: Billboard Hot 100 (2000–2023) joined to the Spotify 1M Tracks dataset.

## Team notes: what changed (Quinn, Nov 27)
**Rushil (chart 4):**
- Use `ext_genre_family` in `hits_clean.csv` as the genre column. It comes from each artist's Last.fm tags. Spotify's `genre` turned out to be the scraper's search keyword, so Beyoncé, Ariana Grande and Chris Brown were all "dance".
  About 42% of hits moved family, and Electronic & Dance went from ~2,300 hits to ~300. The old `genre` / `genre_family` columns are unchanged, so nothing breaks; it's a column swap.
- Catch: the all-music side (`genre_family_yearly.csv`) still uses Spotify's labels, since we couldn't look up 64k artists, so the hits and all-music lines define genre a bit differently. This is in the limitations.
- Latin & Global (137 matched hits) and Jazz, Classical & Other (238) are thin for by-year lines.
- Chart colors so far: hits `#2a78d6` (blue), all music `#eb6834` (orange). Are you using the same pair?

**Naa (site + chart 5):**
- Charts 1 and 2 are in `figures/` as standalone `.html` (embed with an iframe) and `.png`: `chart1_length_trend`, `chart2_genre_heatmap`.
- Sankey data: `data/processed/tableau_sankey_duration_outcome.csv`, one row per period × duration band × chart outcome, with `songs`, `share_of_period`, `share_of_band`, and sort columns (details in 01, section 8).
- Draft text for the data section and charts 1–2 is in `writeups/quinn.md`.

**Everyone:** the match rate is now 78% (was 77%). Medians barely moved (2000: 4:05, 2022: 3:12).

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
| `tableau_sankey_duration_outcome.csv` | 18 | Sankey table for chart 5: period × duration band × chart outcome |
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
