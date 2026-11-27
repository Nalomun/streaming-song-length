"""Download outside genre tags for every artist in our matched Hot 100 hits.

Run from the repo folder, AFTER 01_data_prep.ipynb (it reads data/processed/hits_clean.csv):

    python fetch_artist_genres.py                      # MusicBrainz: no key needed, ~30 min (1 request/sec)
    LASTFM_API_KEY=xxxx python fetch_artist_genres.py --source lastfm    # Last.fm: free key, ~7 min

Safe to stop (Ctrl+C) and rerun: finished artists are saved as they come in and skipped next time.
Artists are fetched most-hits-first, so even a partial run covers most hits.
Writes data/external/artist_tags_<source>.jsonl (raw responses, one line per artist)
and data/external/artist_tags_<source>.csv (one row per artist, top tags).
Only standard-library Python, no installs.
"""
import argparse, csv, json, os, sys, time, unicodedata, re
import urllib.parse, urllib.request, urllib.error

HITS = "data/processed/hits_clean.csv"
OUT_DIR = "data/external"
USER_AGENT = "ds4200-streaming-song-length/1.0 (Northeastern student project; github.com/Nalomun/streaming-song-length)"


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower().replace("&", " and ")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", s)).strip()


def get_json(url, params, pause):
    """GET with polite pacing and backoff on rate limits / server errors"""
    full = url + "?" + urllib.parse.urlencode(params)
    for attempt in range(5):
        time.sleep(pause)
        try:
            req = urllib.request.Request(full, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                wait = 5 * (attempt + 1)
                print(f"  server said {e.code}, waiting {wait}s", flush=True)
                time.sleep(wait)
                continue
            try:
                return json.load(e)          # Last.fm sends errors as JSON bodies
            except Exception:
                return {"http_error": e.code}
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"  network problem ({e}), retrying", flush=True)
            time.sleep(5 * (attempt + 1))
    return {"failed": True}


def musicbrainz(name):
    q = name.replace("\\", "\\\\").replace('"', '\\"')
    data = get_json("https://musicbrainz.org/ws/2/artist/", {"query": f'artist:"{q}"', "fmt": "json", "limit": 5}, pause=1.1)
    if "failed" in data or "http_error" in data:
        return {"status": "error", "raw": data}
    cands = data.get("artists", [])
    if not cands:
        return {"status": "not_found"}
    # prefer an exact name match, then the search score
    exact = [a for a in cands if norm(a.get("name", "")) == norm(name)]
    best = max(exact or cands, key=lambda a: int(a.get("score", 0)))
    tags = sorted(best.get("tags", []), key=lambda t: -int(t.get("count", 0)))
    return {"status": "ok" if exact else "fuzzy", "matched_name": best.get("name"), "mbid": best.get("id"),
            "score": best.get("score"), "tags": [(t["name"], int(t.get("count", 0))) for t in tags]}


def lastfm(name, key):
    data = get_json("https://ws.audioscrobbler.com/2.0/", {"method": "artist.gettoptags", "artist": name, "api_key": key,
                                                           "format": "json", "autocorrect": 1}, pause=0.25)
    if "error" in data:
        if data["error"] in (10, 26):
            sys.exit(f"Last.fm rejected the API key: {data.get('message')}")
        return {"status": "not_found", "raw": data}
    if "failed" in data or "http_error" in data:
        return {"status": "error", "raw": data}
    tt = data.get("toptags", {})
    tags = [(t["name"], int(t.get("count", 0))) for t in tt.get("tag", [])]
    return {"status": "ok" if tags else "no_tags", "matched_name": tt.get("@attr", {}).get("artist"), "mbid": "",
            "score": "", "tags": tags}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["musicbrainz", "lastfm"], default="musicbrainz")
    ap.add_argument("--limit", type=int, default=None, help="only the first N artists (for a quick test)")
    args = ap.parse_args()
    key = os.environ.get("LASTFM_API_KEY", "")
    if args.source == "lastfm" and not key:
        sys.exit("Set LASTFM_API_KEY first (free at https://www.last.fm/api/account/create).")

    with open(HITS, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["matched"] == "True" and r["artist_name"]]
    counts = {}
    for r in rows:
        counts[r["artist_name"]] = counts.get(r["artist_name"], 0) + 1
    artists = sorted(counts, key=lambda a: (-counts[a], a))[: args.limit]

    os.makedirs(OUT_DIR, exist_ok=True)
    raw_path = f"{OUT_DIR}/artist_tags_{args.source}.jsonl"
    done = {}
    if os.path.exists(raw_path):
        with open(raw_path, encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                if rec["status"] != "error":
                    done[rec["artist_name"]] = rec
    todo = [a for a in artists if a not in done]
    print(f"{len(artists)} artists, {len(done)} already done, {len(todo)} to fetch from {args.source}", flush=True)

    with open(raw_path, "a", encoding="utf-8") as out:
        for i, a in enumerate(todo, 1):
            rec = musicbrainz(a) if args.source == "musicbrainz" else lastfm(a, key)
            rec = {"artist_name": a, "n_hits": counts[a], **rec}
            out.write(json.dumps(rec, ensure_ascii=False) + "\n"); out.flush()
            done[a] = rec
            if i % 25 == 0 or i == len(todo):
                print(f"  {i}/{len(todo)}  last: {a} -> {', '.join(t for t, _ in rec.get('tags', [])[:3]) or rec['status']}", flush=True)

    csv_path = f"{OUT_DIR}/artist_tags_{args.source}.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["artist_name", "n_hits", "status", "matched_name", "mbid", "score", "top_tags"])
        for a in artists:
            r = done.get(a)
            if r:
                w.writerow([a, r["n_hits"], r["status"], r.get("matched_name", ""), r.get("mbid", ""), r.get("score", ""),
                            "; ".join(f"{t}:{c}" for t, c in r.get("tags", [])[:10])])
    st = {}
    for a in artists:
        s = done.get(a, {}).get("status", "missing")
        st[s] = st.get(s, 0) + 1
    print(f"wrote {csv_path}  |  status counts: {st}")


if __name__ == "__main__":
    main()
