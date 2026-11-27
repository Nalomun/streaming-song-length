# Quinn's write-ups (draft)

Website text: the data paragraph and the chart 1 and 2 intros and takeaways. The design rationale paragraphs at the bottom go in the Word doc.
Numbers match `01_data_prep.ipynb` and `02_checkpoint_charts.ipynb` as of the Nov 27 rerun.

## Data

We used two datasets. The first is the Billboard Hot 100 chart history from the utdata/rwd-billboard-data repository on GitHub. It has one row per song per week (356,100 rows), which we collapsed to one row per song: 10,432 songs that debuted on the chart between 2000 and 2023, each with its debut week, peak position, and total weeks on the chart. The second is the Spotify 1 Million Tracks dataset from Kaggle, scraped from the Spotify API in mid-2023, with 1,159,764 tracks released from 2000 to 2023. For each track it lists the artist, title, release year, a genre label, popularity, length, and Spotify's audio features (danceability, energy, valence, tempo, loudness, speechiness, acousticness, and a few others).

To get a length for each hit, we matched the two datasets by song title and artist. Both get cleaned first (lowercase, no accents or punctuation, no "feat." credits or "- Remastered" tags), and Billboard's performer string is split into individual artists, since Spotify lists only one per track. When Spotify has several versions of a song, we prefer the lead artist's version, then the original over a remix or live version, then the release closest to the chart debut. 7,890 hits matched, which is 78% of the songs that debuted before the Spotify scrape ended. The full Spotify file also works as our "all music" baseline, so we can compare hits with everything released in the same year.

There are a few limitations. Some big artists (Post Malone, Kanye West, Bad Bunny, Juice WRLD) aren't in the Spotify file at all, so coverage falls to about 63% in 2020-21, and recent hip-hop and Latin hits are under-represented among the matched songs. We left out 2023 because both sources stop partway through the year. Spotify's genre label is just the search keyword the scraper used, so it's a rough label per artist rather than a real genre tag. The scraper also capped how many tracks it pulled per genre per year, so the track counts don't show how much music was actually released. That's why we compare medians and not counts.

## Chart 1: Median song length, hits vs. all music

**Intro**

This chart shows the median length of Billboard Hot 100 hits each year (blue) next to the median length of every Spotify track released that year (orange). The shaded band and the dotted lines show the middle 50% of songs, so you can see whether the whole range moved and not just the median. Hover over any point for the exact numbers. For hits, that includes how many songs matched and what share were under 3 minutes. Click a name in the legend to highlight that line and fade the other one.

**Takeaway**

Hits have been getting shorter since 2000. The median hit went from 4:05 to 3:12, and the share of hits under 3 minutes went from 3% to 39%, with the biggest jump in 2017 (9% to 18%). Music overall barely moved until about 2015 and then started falling too, ending at 3:20. Hits were already shrinking before streaming took off, so streaming isn't the whole story, but both lines fall faster in the streaming years. The bumps in 2016 and 2021 aren't a reversal, they come from a few superstars. In 2016, Drake, The Weeknd and Beyoncé each put most of a new album on the chart in one week, and album tracks tend to run longer than singles. Without those weeks, 2016 is flat with 2015. In 2021, Taylor Swift, Drake and Adele had 67 debuts between them, 35 of them Taylor's re-recorded albums (median 3:59). Leave their songs out and 2021 sits right between 2020 and 2022.

## Chart 2: Change in song length by genre

**Intro**

Each row is a genre family and each column is a year. The color shows how much that family's median track length changed compared with its own 2000-02 median: red is shorter, blue is longer, and the darkest red is a minute or more shorter. Comparing each genre with itself keeps long genres like electronic from drowning out shorter ones. The numbers on the right are each family's total change by 2020-22, and the rows are sorted by that, so the genres that changed most are at the top. This chart uses every track in the Spotify file, not just hits.

**Takeaway**

Every genre family got shorter, but not by the same amount or at the same time. Electronic & Dance changed the most. It actually got longer in the mid-2000s, then dropped from 4:38 to 3:35. (A lot of what Spotify files under "dance" is dance-pop, so this row is partly a pop story.) Hip-Hop & R&B fell 52 seconds, mostly after 2016, and Pop fell 36, starting around 2010 and speeding up after 2015. Rock & Metal barely changed, at 12 seconds. That mostly fits the streaming idea, since the most-streamed genres dropped the most. The odd one out is Jazz, Classical & Other, which fell 42 seconds even though it has little to do with chart streaming, so part of the drop might come from how the Spotify sample was collected rather than from a real change in the music.

## Design rationale (Word doc)

**Chart 1.** The question is about change over time, so we went with a line chart, with year on the x-axis and length on the y-axis. We plotted medians instead of means because a handful of very long tracks (8-minute remixes, 10-minute album cuts) pull the mean up. A median alone would hide whether the whole distribution moved, so we added the middle 50% of songs as a shaded band for hits and as dotted lines for all music. Using two different styles keeps the two ranges from blending into one blob where they overlap. Blue and orange are easy to tell apart, including for colorblind viewers, and they're the hits and all-music colors used across the site [check that chart 4 uses the same pair]. The y-axis doesn't start at zero, since that would squash a one-minute change into an almost flat line. Instead, the axis label and the labels at the end of each line (like "3:12 (−53s since 2000)") keep the real sizes clear. The dashed vertical lines mark two pieces of context, Billboard counting YouTube streams from 2013 and the TikTok era from about 2020. The 2016 and 2021 bumps are labeled with what caused them, since that was the first question we got about this chart. The tooltips and legend toggle let people check exact values and look at one line at a time without cluttering the default view.

**Chart 2.** We wanted to show seven genre families across 23 years at once, which would be a mess as seven overlapping lines, so we used a heatmap with years as columns and genres as rows. Each cell shows the change from that genre's own 2000-02 baseline instead of its raw length, because the families start at very different lengths (Electronic & Dance at 4:38, Country & Folk at 3:40), and we cared about how much each one changed, not which one is longest. The values go in both directions, so we used a diverging color scale with a neutral gray at zero, red for shorter and blue for longer, and capped it at ±60 seconds so a few extreme cells don't wash out the rest. The rows are sorted by total change with the biggest drop on top, and the column of numbers on the right gives the exact change plus the before and after lengths, so you don't have to judge a shade to find the genres that changed most. We kept this chart static on purpose. It's the overview, and the interactive genre explorer (chart 4) is where you dig into one genre.
