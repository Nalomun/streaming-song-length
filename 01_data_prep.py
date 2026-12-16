# 01_data_prep.py
# Exported from 01_data_prep.ipynb (DS4200 Group 16: Naa Agowah Codjoe, Quinn Lambert, Rushil Damania).
# Run from the repository root. See README.md for run order and data setup.



# # Has Streaming Made Hit Songs Shorter? — Data preparation
# DS4200 group project. This notebook turns the two raw files into the tables the charts use.
#
# **Inputs** (in `data/raw/`)
# - `spotify_data.csv` (in `data/raw/` or the parent project folder): Spotify 1M Tracks (Kaggle, scraped June 2023), 1,159,764 tracks from 2000–2023
# - `hot-100-current.csv`: Billboard Hot 100 weekly chart history from `utdata/rwd-billboard-data` on GitHub (downloaded automatically if missing)
#
# **Outputs** (in `data/processed/`)
# - `hits_clean.csv`: one row per Hot 100 song that debuted 2000–2023, joined to Spotify where possible
# - `all_music_yearly.csv`: the "all music" baseline, yearly median and interquartile range of track length from the full Spotify file
# - `genre_family_yearly.csv`: median track length by genre family and year from the full Spotify file
#
# Steps follow the analysis plan in Document 2.


try:
    from IPython.display import display
except ImportError:  # running as a plain script without IPython
    display = print
import os, re, unicodedata, urllib.request
import numpy as np
import pandas as pd

RAW, OUT = "data/raw", "data/processed"
# Spotify CSV: data/raw/ or the project folder one level up (too big for GitHub, so it's gitignored)
SPOTIFY = next(p for p in [f"{RAW}/spotify_data.csv", "../spotify_data.csv"] if os.path.exists(p))
os.makedirs(OUT, exist_ok=True); os.makedirs(RAW, exist_ok=True)
BB_URL = "https://raw.githubusercontent.com/utdata/rwd-billboard-data/main/data-out/hot-100-current.csv"
if not os.path.exists(f"{RAW}/hot-100-current.csv"):
    urllib.request.urlretrieve(BB_URL, f"{RAW}/hot-100-current.csv")


# ## 1. Text keys for matching
# Billboard and Spotify spell things differently ("Jay-Z" vs "JAY-Z", "Song (feat. X)" vs "Song", "Song - Remastered 2011").
# Titles and artists are lowercased, stripped of accents and punctuation, and cleared of feature credits and version suffixes.
# Billboard credits every artist in one string ("Lil Baby & Gunna Featuring Drake"), so it is split into individual names. Splitting on commas, "&" and " X " breaks names that contain them ("Tyler, The Creator", "Earth, Wind & Fire", "Lil Nas X"), so the part before "Featuring" and the full performer string are also tried as artist keys.
#
# Spotify often has several versions of a hit. Remixes, live recordings, dub mixes and acoustic versions are flagged (`alt_version`) from the part of the Spotify title after the song name, so the version choice below can rank them under the original. "Radio Edit" and "Album Version" are not flagged.


def norm(s):
    """lowercase, strip accents, drop punctuation, collapse spaces"""
    if pd.isna(s):
        return ""
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    s = s.lower().replace("&", " and ")
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()

def clean_title(t):
    """title key: drops ' - Remastered', (feat. ...), [..], trailing 'feat. X'"""
    if pd.isna(t):
        return ""
    t = str(t)
    t = re.split(r"\s+-\s+", t)[0]
    t = re.sub(r"\((feat|ft|with|from)[^)]*\)", "", t, flags=re.I)
    t = re.sub(r"\[[^\]]*\]", "", t)
    t = re.sub(r"\s(feat\.?|ft\.?)\s.*$", "", t, flags=re.I)
    k = norm(t)
    return k if k else norm(re.sub(r"[()]", "", str(t)))

def loose_title(t):
    """looser key for a second pass: drops every parenthetical, e.g. (Taylor's Version)"""
    return norm(re.sub(r"\([^)]*\)", "", re.split(r"\s+-\s+", str(t))[0]))

ARTIST_SPLIT = r"\s+(?:featuring|feat\.?|ft\.?|with|x|and|&|vs\.?|duet with)\s+|,\s*|\s*/\s*"

FEAT_SPLIT = r"\s+(?:featuring|feat\.?|ft\.?)\s+"

def performer_artists(p):
    """artist keys to try for a Billboard performer string: every split-out name (lead first),
    then the part before 'Featuring' and the full string, so 'Tyler, The Creator' and 'Lil Nas X' still match"""
    if pd.isna(p):
        return []
    p = str(p)
    keys = [norm(x) for x in re.split(ARTIST_SPLIT, p, flags=re.I)]
    keys += [norm(re.split(FEAT_SPLIT, p, flags=re.I)[0]), norm(p)]
    return list(dict.fromkeys(k for k in keys if k))        # drop blanks and repeats, keep order

def lead_artists(p):
    """keys that count as the lead artist: first split-out name, the part before 'Featuring', the full string"""
    if pd.isna(p):
        return set()
    p = str(p)
    first = re.split(ARTIST_SPLIT, p, flags=re.I)[0]
    return {norm(first), norm(re.split(FEAT_SPLIT, p, flags=re.I)[0]), norm(p)} - {""}

# remix / live / dub / acoustic versions ("Be Without You - Moto Blanco Vocal Mix"); not "Radio Edit", "Album Version" or "Radio Mix"
ALT_VERSION = r"\b(?:remix|re-mix|(?<!radio )mix|live|dub|acoustic|unplugged)\b"

def version_suffix(t):
    """the part of a Spotify title after the song name: text after ' - ' plus anything in ( ) or [ ]"""
    if pd.isna(t):
        return ""
    head, _, tail = str(t).partition(" - ")
    return " ".join([tail] + re.findall(r"[\(\[]([^\)\]]*)[\)\]]", head))


# ## 2. Billboard → one row per song
# The weekly file has one row per song per week. `peak_pos` and `wks_on_chart` are running totals, so a song's
# minimum peak and maximum weeks summarize its whole run. A song is identified by (title, performer), and its year is the year it **debuted**.


bb = pd.read_csv(f"{RAW}/hot-100-current.csv", parse_dates=["chart_week"])
songs = (bb.groupby(["title", "performer"], as_index=False)
           .agg(debut_week=("chart_week", "min"),
                peak_pos=("peak_pos", "min"),
                weeks_on_chart=("wks_on_chart", "max")))
songs["debut_year"] = songs.debut_week.dt.year
songs = songs[songs.debut_year.between(2000, 2023)].reset_index(drop=True)
songs["top10"] = songs.peak_pos <= 10
songs["number_one"] = songs.peak_pos == 1
songs["title_key"] = songs.title.map(clean_title)
songs["artists"] = songs.performer.map(performer_artists)
songs["lead_keys"] = songs.performer.map(lead_artists)
songs["song_id"] = np.arange(len(songs))
print(f"{len(bb):,} weekly rows -> {len(songs):,} songs that debuted 2000-2023")


# ## 3. Join to Spotify
# **Pass 1:** exact match on the cleaned title plus any credited artist. Spotify lists one artist per track, and it is sometimes a featured artist rather than the lead.
#
# **Version choice:** about a quarter of matched songs have several Spotify versions (single, album, remaster, deluxe). The rules prefer
# a lead-artist match first, then an original over a remix / live / dub / acoustic version, then the release year closest to the chart debut, then the most popular version.
#
# **Pass 2:** for songs still unmatched, the same match on the looser title with every parenthetical removed. It is limited to Spotify releases within 2 years of the debut, so a 2023 re-recording is not paired with the 2010 original.


sp = pd.read_csv(SPOTIFY, index_col=0)
sp = sp.dropna(subset=["artist_name", "track_name"])        # 16 rows missing a name
sp["title_key"] = sp.track_name.map(clean_title)
sp["loose_key"] = sp.track_name.map(loose_title)
sp["artist_key"] = sp.artist_name.map(norm)
sp["alt_version"] = sp.track_name.map(version_suffix).str.contains(ALT_VERSION, case=False, regex=True)

cand = (songs[["song_id", "title", "title_key", "artists", "lead_keys", "debut_year"]]
        .explode("artists").rename(columns={"artists": "artist_key"}))
cand["is_lead"] = [a in leads for a, leads in zip(cand.artist_key, cand.lead_keys)]
cand = cand.drop(columns="lead_keys")
# a Billboard title that is itself a remix or live version shouldn't push its own version down
cand["title_is_alt"] = cand.title.str.contains(ALT_VERSION, case=False, regex=True)
cand["loose_key"] = cand.title.map(loose_title)

def pick_best(m):
    m = m.assign(alt=m.alt_version & ~m.title_is_alt,
                 yr_gap=(m.year - m.debut_year).abs())
    m = m.sort_values(["song_id", "is_lead", "alt", "yr_gap", "popularity"],
                      ascending=[True, False, True, True, False])
    return m.drop_duplicates("song_id")

m1 = cand.merge(sp.drop(columns="loose_key"), on=["title_key", "artist_key"])
best1 = pick_best(m1).assign(match_pass=1)
multi = m1.groupby("song_id").track_id.nunique().gt(1).mean()

rest = cand[~cand.song_id.isin(best1.song_id)]
m2 = rest.drop(columns="title_key").merge(sp.drop(columns="title_key"), on=["loose_key", "artist_key"])
m2 = m2[(m2.loose_key != "") & ((m2.year - m2.debut_year).abs() <= 2)]
best2 = pick_best(m2).assign(match_pass=2)

best = pd.concat([best1, best2])
print(f"pass 1: {len(best1):,} | pass 2: +{len(best2):,} | {multi:.0%} of pass-1 matches had several versions")
print(f"matches on a remix / live / dub / acoustic version: {best.alt.mean():.1%}")


# ## 4. Assemble the hits table and check coverage
# Unmatched songs stay in the table with `matched = False` so Billboard-only analysis can still use them.
# The Spotify file was scraped in June 2023, so songs that debuted after that **cannot** match. They are flagged with `after_spotify_scrape`.


spot_cols = ["track_id", "artist_name", "track_name", "year", "genre", "popularity", "duration_ms",
             "danceability", "energy", "valence", "tempo", "loudness", "speechiness", "acousticness"]
hits = songs.merge(best[["song_id", "match_pass", "alt"] + spot_cols].rename(columns={"alt": "alt_version"}),
                   on="song_id", how="left")
hits = hits.rename(columns={"year": "spotify_year"})
hits["matched"] = hits.track_id.notna()
hits["release_gap_yrs"] = hits.spotify_year - hits.debut_year
hits["after_spotify_scrape"] = hits.debut_week > "2023-06-30"

usable = hits[~hits.after_spotify_scrape]
print(f"overall match rate: {hits.matched.mean():.1%}  |  excluding post-scrape debuts: {usable.matched.mean():.1%}")
hits.groupby("debut_year").matched.mean().round(2).to_frame("share matched").T


# Coverage is 80–87% for 2002–2015 and falls to about 60% in 2020–2021. Several major artists are missing from the Spotify file entirely (Post Malone, Kanye West, Bad Bunny),
# so **matched hits under-represent recent hip-hop and Latin music**. Charts that use Spotify fields should say "matched hits only."
# The planned fix is to fill lengths for unmatched songs from a second source.


missing_artists = (hits[~hits.matched & ~hits.after_spotify_scrape]
                   .performer.str.split(r" Featuring | & |, ", regex=True).str[0]
                   .value_counts().head(10))
missing_artists


# ## 5. Derived attributes
# - **duration_min**, and **duration_band** (ordinal): under 2:30, 2:30–3:30, over 3:30
# - **era** (ordinal): Pre-streaming 2000–11, Early streaming 2012–15, Streaming majority 2016–19, Short-form era 2020–23
# - **genre_family**: Spotify's 82 genre labels condensed into 7 families
# - **artist_genre / artist_genre_family**: Spotify's `genre` is only the search keyword the scraper used, so one track's label is noisy
#   (a Drake song can come back under "dance"). `artist_genre` is the artist's most common genre across **all** of that artist's tracks in the full Spotify file
#   (ties go to the genre with more total popularity), and `artist_genre_family` maps it to the same 7 families. `artist_genre_share` is the share of the artist's
#   tracks carrying that genre, a rough confidence score. The original `genre` / `genre_family` columns are kept.
# - **chart_outcome** (ordinal): Top 10, 11–40, 41–100 by peak position


FAMILIES = {
    "Pop": ["pop", "indie-pop", "power-pop", "k-pop", "cantopop", "pop-film"],
    "Hip-Hop & R&B": ["hip-hop", "soul", "funk", "gospel", "groove"],
    "Rock & Metal": ["rock", "alt-rock", "hard-rock", "psych-rock", "punk", "punk-rock", "rock-n-roll",
                     "emo", "goth", "grindcore", "hardcore", "heavy-metal", "metal", "metalcore",
                     "black-metal", "death-metal", "industrial", "ska", "garage", "guitar"],
    "Electronic & Dance": ["dance", "edm", "electro", "electronic", "house", "deep-house", "chicago-house",
                           "progressive-house", "techno", "detroit-techno", "minimal-techno", "trance",
                           "dubstep", "drum-and-bass", "breakbeat", "hardstyle", "club", "party", "disco",
                           "trip-hop", "dub", "chill"],
    "Country & Folk": ["country", "folk", "acoustic", "singer-songwriter", "songwriter"],
    "Latin & Global": ["afrobeat", "dancehall", "forro", "salsa", "samba", "sertanejo", "tango",
                       "spanish", "french", "german", "swedish", "indian"],
    "Jazz, Classical & Other": ["jazz", "blues", "classical", "opera", "piano", "new-age", "ambient",
                                "sleep", "show-tunes", "comedy", "romance", "sad"],
}
GENRE_TO_FAMILY = {g: f for f, gs in FAMILIES.items() for g in gs}
assert set(GENRE_TO_FAMILY) == set(sp.genre.unique()), "every Spotify genre must map to a family"

ERAS = ["Pre-streaming (2000-11)", "Early streaming (2012-15)",
        "Streaming majority (2016-19)", "Short-form era (2020-23)"]
def era(y):
    return ERAS[0] if y <= 2011 else ERAS[1] if y <= 2015 else ERAS[2] if y <= 2019 else ERAS[3]

def add_derived(df, year_col):
    df["duration_min"] = df.duration_ms / 60000
    df["duration_band"] = pd.cut(df.duration_min, [0, 2.5, 3.5, np.inf], right=False,
                                 labels=["Under 2:30", "2:30-3:30", "Over 3:30"])
    df["era"] = df[year_col].map(era)
    df["genre_family"] = df.genre.map(GENRE_TO_FAMILY)
    return df

hits = add_derived(hits, "debut_year")
hits["chart_outcome"] = pd.cut(hits.peak_pos, [0, 10, 40, 100], labels=["Top 10", "11-40", "41-100"])
sp = add_derived(sp, "year")

# artist-level genre: most common genre across every track by that artist in the full Spotify file
ag = (sp.groupby(["artist_key", "genre"])
        .agg(n=("track_id", "size"), pop=("popularity", "sum")).reset_index())
ag["share"] = ag.n / ag.groupby("artist_key").n.transform("sum")
artist_top = (ag.sort_values(["artist_key", "n", "pop", "genre"], ascending=[True, False, False, True])
                .drop_duplicates("artist_key").set_index("artist_key"))
hits["artist_genre"] = hits.artist_name.map(norm).map(artist_top.genre).where(hits.matched)
hits["artist_genre_share"] = hits.artist_name.map(norm).map(artist_top.share).where(hits.matched).round(3)
hits["artist_genre_family"] = hits.artist_genre.map(GENRE_TO_FAMILY)
sp["artist_genre_family"] = sp.artist_key.map(artist_top.genre).map(GENRE_TO_FAMILY)

mh = hits[hits.matched]
print(f"matched hits whose family changes with the artist-level label: {(mh.genre_family != mh.artist_genre_family).mean():.0%}")
pd.DataFrame({"by track keyword": mh.genre_family.value_counts(),
              "by artist": mh.artist_genre_family.value_counts()})


# ### Outside genre labels from Last.fm
# The artist-level Spotify label above barely changes anything, because the scraper gave almost every artist a single keyword for their whole catalog (median share 100%). The `dance` keyword in particular holds mostly pop and R&B stars (Beyoncé, Ariana Grande, Chris Brown).
# So each hit's artist also gets a genre from **Last.fm's listener tags** (`artist.getTopTags`, top 10 tags per artist), downloaded by `fetch_artist_genres.py` into `data/external/artist_tags_lastfm.csv`.
#
# Tags are mapped to the same 7 families with keyword rules (first match wins, so "pop rap" counts as Hip-Hop and "pop rock" as Rock). Vague tags (places, decades, "female vocalists", "indie", "acoustic") are ignored. Each family's tag counts are summed and the biggest family wins, which also outvotes joke tags like "black metal" on Justin Bieber.
# New columns: `ext_genre` (the winning Last.fm tag), `ext_genre_family`, `ext_genre_share` (the winning family's share of the genre-tag weight), and `ext_genre_source` (`lastfm`, or `spotify` for the few artists Last.fm had no usable tags for).
# The all-music baseline keeps Spotify's keyword families: looking up 64,000+ artists isn't practical.


# Last.fm tag -> genre family. Rules are checked top to bottom and the first match wins, so compound tags
# go to the more specific family: "pop rap" -> Hip-Hop, "pop rock" -> Rock, "country pop" -> Country, "electropop" -> Pop.
TAG_RULES = [
    ("Electronic & Dance", r"trip ?hop"),
    ("Hip-Hop & R&B", r"hip ?hop|\brap\b|\btrap\b|crunk|dirty south|grime|\bdrill\b|g ?funk|bounce|jazz ?hop"),
    ("Hip-Hop & R&B", r"\brnb\b|r ?(and|n|&) ?b|rhythm and blues|soul|funk|gospel|motown|new jack swing|slow jams|\burban\b|quiet storm"),
    ("Country & Folk", r"country|folk|bluegrass|americana|honky"),
    ("Latin & Global", r"latin|reggae|dancehall|salsa|bachata|cumbia|afrobeat|bossa|samba|banda|corrido|mexican|tropical|\bsoca\b|flamenco"),
    ("Rock & Metal", r"rock|metal|punk|grunge|\bemo\b|hardcore|screamo|\bska\b|britpop|shoegaze|post ?grunge"),
    ("Pop", r"pop"),
    ("Electronic & Dance", r"electr|\bedm\b|house|techno|trance|dubstep|drum (and|n) bass|\bdnb\b|\bdance\b|disco|\bclub\b|chillout|downtempo|\bidm\b|eurodance|big room|synth"),
    ("Jazz, Classical & Other", r"jazz|blues|classical|opera|musical|soundtrack|show ?tunes|broadway|\bpiano\b|ambient|new age|comedy|christmas|children|disney"),
]
# vague tags that say nothing about genre on their own
IGNORE = {"alternative", "indie", "singer songwriter", "acoustic", "seen live", "all", "my top songs", "sexy", "love", "favorites",
          "christian", "cover", "musicals"}

def tnorm(t):
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode().lower().replace("&", " & ")
    return re.sub(r"\s+", " ", re.sub(r"[-_/.']+", " ", t)).strip()

def tag_family(tag):
    t = tnorm(tag)
    if t in IGNORE:
        return None
    for fam, pat in TAG_RULES:
        if re.search(pat, t):
            return fam
    return None

def classify(top_tags):
    """top_tags: 'tag:count; tag:count; ...' (top 10 from Last.fm). Returns (family, top genre tag, family score share)."""
    if not isinstance(top_tags, str) or not top_tags.strip():
        return None, None, None
    score, best_tag = {}, {}
    for item in top_tags.split("; "):
        tag, _, cnt = item.rpartition(":")
        fam = tag_family(tag)
        if fam is None:
            continue
        c = int(cnt or 0)
        score[fam] = score.get(fam, 0) + c
        if c > best_tag.get(fam, ("", -1))[1]:
            best_tag[fam] = (tag, c)
    if not score:
        return None, None, None
    fam = max(score, key=lambda f: (score[f], best_tag[f][1]))
    return fam, best_tag[fam][0].lower(), round(score[fam] / sum(score.values()), 2)

lf = pd.read_csv("data/external/artist_tags_lastfm.csv")
lf[["ext_genre_family", "ext_genre", "ext_genre_share"]] = lf.top_tags.apply(lambda s: pd.Series(classify(s)))
lf = lf.set_index("artist_name")
hits["ext_genre_family"] = hits.artist_name.map(lf.ext_genre_family)
hits["ext_genre"] = hits.artist_name.map(lf.ext_genre)
hits["ext_genre_share"] = hits.artist_name.map(lf.ext_genre_share)
hits["ext_genre_source"] = np.where(hits.ext_genre_family.notna(), "lastfm", None)
fallback = hits.matched & hits.ext_genre_family.isna()          # no usable Last.fm tags: keep the Spotify artist label
hits.loc[fallback, ["ext_genre_family", "ext_genre"]] = hits.loc[fallback, ["artist_genre_family", "artist_genre"]].values
hits.loc[fallback, "ext_genre_source"] = "spotify"

mh = hits[hits.matched]
print(f"Last.fm label for {(mh.ext_genre_source == 'lastfm').mean():.1%} of matched hits; "
      f"{(mh.ext_genre_family != mh.artist_genre_family).mean():.0%} land in a different family than the Spotify artist label")
pd.DataFrame({"Spotify keyword": mh.genre_family.value_counts(), "Spotify artist": mh.artist_genre_family.value_counts(),
              "Last.fm": mh.ext_genre_family.value_counts()}).fillna(0).astype(int)


# Latin & Global (24 matched hits) and Jazz, Classical & Other (about 120) are too small to chart for hits by year. Genre-by-year charts use the full Spotify file, or pool those two families.
#
# With Last.fm labels, Latin & Global has about 140 matched hits and Jazz, Classical & Other about 240 (mostly Glee Cast and other cast albums), so both are still thin for a by-year chart.


# ## 6. "All music" baselines from the full Spotify file
# These are stored as yearly summaries rather than a second sample of tracks. The Spotify file caps each genre at roughly 1,000 tracks a year, so **track counts reflect the collection process, not real release volume**. Medians and quartiles can be compared across years. Counts cannot.
#
# `artist_genre_family_yearly.csv` is the same table grouped by **artist-level** family, so a genre's hits can be compared with all music under the same genre definition.


q25 = lambda s: s.quantile(.25)
q75 = lambda s: s.quantile(.75)
all_music = (sp.groupby("year").duration_min
               .agg(median="median", q25=q25, q75=q75, n_tracks="size").reset_index())
genre_family_yearly = (sp.groupby(["genre_family", "year"]).duration_min
                         .agg(median="median", q25=q25, q75=q75, n_tracks="size").reset_index())
artist_genre_family_yearly = (sp.groupby(["artist_genre_family", "year"]).duration_min
                                .agg(median="median", q25=q25, q75=q75, n_tracks="size").reset_index())
all_music.round(3)


# ## 7. Save


hit_cols = ["song_id", "title", "performer", "debut_week", "debut_year", "era", "peak_pos", "weeks_on_chart",
            "top10", "number_one", "chart_outcome", "matched", "match_pass", "alt_version", "after_spotify_scrape",
            "track_id", "artist_name", "track_name", "spotify_year", "release_gap_yrs",
            "genre", "genre_family", "artist_genre", "artist_genre_family", "artist_genre_share",
            "ext_genre", "ext_genre_family", "ext_genre_share", "ext_genre_source", "popularity", "duration_ms", "duration_min", "duration_band",
            "danceability", "energy", "valence", "tempo", "loudness", "speechiness", "acousticness"]
hits[hit_cols].to_csv(f"{OUT}/hits_clean.csv", index=False)
all_music.to_csv(f"{OUT}/all_music_yearly.csv", index=False)
genre_family_yearly.to_csv(f"{OUT}/genre_family_yearly.csv", index=False)
artist_genre_family_yearly.to_csv(f"{OUT}/artist_genre_family_yearly.csv", index=False)
print(f"hits_clean.csv: {len(hits):,} rows x {len(hit_cols)} cols ({hits.matched.sum():,} matched to Spotify)")


# ## 8. Tableau Sankey table
# For the Sankey (chart 5): matched hits that debuted 2000–2022, counted by **period → duration band → chart outcome**.
# Pre-streaming is 2000–11 and streaming is 2012–22, the same break as the `era` column (the three streaming eras pooled).
# Every combination gets a row, even with 0 songs (no pre-2012 hit under 2:30 reached the Top 10). `share_of_period` is the share of that period's hits; `share_of_band` is the share of that period's songs in that duration band, so the two periods (3,667 vs. 4,100 hits) can be compared directly.
# `band_order` and `outcome_order` are there so Tableau can sort the nodes short → long and Top 10 → 41–100.


s = hits[hits.matched & (hits.debut_year <= 2022)].copy()
s["period"] = np.where(s.debut_year <= 2011, "Pre-streaming (2000-11)", "Streaming (2012-22)")
bands, outcomes = ["Under 2:30", "2:30-3:30", "Over 3:30"], ["Top 10", "11-40", "41-100"]
grid = pd.MultiIndex.from_product([sorted(s.period.unique()), bands, outcomes], names=["period", "duration_band", "chart_outcome"])
sankey = (s.groupby(["period", "duration_band", "chart_outcome"], observed=True).size()
            .reindex(grid, fill_value=0).rename("songs").reset_index())
sankey["share_of_period"] = (sankey.songs / sankey.groupby("period").songs.transform("sum")).round(4)
sankey["share_of_band"] = (sankey.songs / sankey.groupby(["period", "duration_band"]).songs.transform("sum")).round(4)
sankey["band_order"] = sankey.duration_band.map({b: i for i, b in enumerate(bands, 1)})
sankey["outcome_order"] = sankey.chart_outcome.map({o: i for i, o in enumerate(outcomes, 1)})
sankey.to_csv(f"{OUT}/tableau_sankey_duration_outcome.csv", index=False)
print(f"tableau_sankey_duration_outcome.csv: {len(sankey)} rows, {sankey.songs.sum():,} songs")
sankey.pivot_table(index=["period", "duration_band"], columns="chart_outcome", values="share_of_band", sort=False)[outcomes].round(2)
