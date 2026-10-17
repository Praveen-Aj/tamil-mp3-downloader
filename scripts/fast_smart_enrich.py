import sqlite3
import requests
import os
import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed

appdata_path = os.path.expandvars(r'%APPDATA%\tamil-mp3-downloader\library.db')
conn = sqlite3.connect(appdata_path, check_same_thread=False)
conn.row_factory = sqlite3.Row

session = requests.Session()
adapter = requests.adapters.HTTPAdapter(pool_connections=20, pool_maxsize=20)
session.mount('https://', adapter)
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
})

def clean_movie_title(raw: str) -> list[str]:
    candidates = []
    # If it contains (From "MovieName")
    m = re.search(r'\(From\s+["\']([^"\']+)["\']\)', raw, re.IGNORECASE)
    if m:
        candidates.append(m.group(1).strip())
        candidates.append(f"{m.group(1).strip()} Tamil")

    # Clean raw title
    t = re.sub(r'\[.*?\]', '', raw)
    t = re.sub(r'\(.*?(Original|Motion Picture|Soundtrack|Indie|Think|feat|Single|EP|Tamil|Telugu|Album|BGM|Music|From).*?\)', '', t, flags=re.IGNORECASE)
    t = re.sub(r'-\s*(Single|EP|Album)', '', t, flags=re.IGNORECASE)
    t = re.sub(r'Music:.*$', '', t, flags=re.IGNORECASE)
    t = re.sub(r'\s*\(\d{4}\)', '', t)
    t = t.strip(' -–—:')
    if t and t not in candidates:
        candidates.append(t)
        candidates.append(f"{t} Tamil")

    # Pure title before any dash or paren
    raw_clean = re.sub(r'[\(\[\-–—].*', '', raw).strip()
    if raw_clean and raw_clean not in candidates:
        candidates.append(raw_clean)
        candidates.append(f"{raw_clean} Tamil")

    return candidates

def fetch_poster_for_movie(movie_row):
    mid = movie_row["id"]
    raw_title = movie_row["title"]
    candidates = clean_movie_title(raw_title)

    for q in candidates:
        if not q or len(q) < 2:
            continue
        url = f"https://itunes.apple.com/search?term={urllib.parse.quote(q)}&entity=album&limit=4"
        try:
            r = session.get(url, timeout=3.5)
            if r.status_code == 200:
                results = r.json().get("results", [])
                if results:
                    # Look for closest match
                    for res in results:
                        art = res.get("artworkUrl100")
                        if art:
                            return (mid, art.replace("100x100bb.jpg", "600x600bb.jpg"), raw_title, q)
        except Exception:
            pass

    return (mid, None, raw_title, None)

print("Starting Fast Multi-Threaded Movie Poster Enrichment...")
movies = conn.execute("SELECT id, title, year, poster_url FROM movies WHERE poster_url IS NULL OR poster_url = ''").fetchall()
print(f"Movies needing posters: {len(movies)}")

movie_updates = []
with ThreadPoolExecutor(max_workers=8) as executor:
    futures = [executor.submit(fetch_poster_for_movie, m) for m in movies]
    for f in as_completed(futures):
        mid, art_url, raw, matched_q = f.result()
        if art_url:
            movie_updates.append((art_url, mid))
            print(f"  [Movie {mid}] '{raw}' matched via '{matched_q}'")

with conn:
    conn.executemany("UPDATE movies SET poster_url = ? WHERE id = ?", movie_updates)

print(f"Successfully enriched {len(movie_updates)} movie posters!")

# Now Enrich Artists
def fetch_photo_for_artist(artist_row):
    aid = artist_row["id"]
    name = artist_row["name"].strip()
    role = artist_row["role"]

    # 1. Wikipedia summary
    wiki_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(name)}"
    try:
        r = session.get(wiki_url, timeout=3.0)
        if r.status_code == 200:
            thumb = r.json().get("thumbnail", {}).get("source")
            if thumb:
                return (aid, thumb, name, "Wikipedia")
    except Exception:
        pass

    # 2. iTunes artist query
    for q in [f"{name} Tamil", name]:
        url = f"https://itunes.apple.com/search?term={urllib.parse.quote(q)}&entity=song&limit=3"
        try:
            r = session.get(url, timeout=3.0)
            if r.status_code == 200:
                results = r.json().get("results", [])
                for res in results:
                    art = res.get("artworkUrl100")
                    if art:
                        return (aid, art.replace("100x100bb.jpg", "600x600bb.jpg"), name, "iTunes")
        except Exception:
            pass

    return (aid, None, name, None)

print("\nStarting Fast Multi-Threaded Artist Portrait Enrichment...")
artists = conn.execute("""
    SELECT id, name, role FROM artists
    WHERE (photo_url IS NULL OR photo_url = '')
      AND role IN ('singer', 'music_director', 'composer', 'lyricist', 'artist')
""").fetchall()
print(f"Artists needing portraits: {len(artists)}")

artist_updates = []
with ThreadPoolExecutor(max_workers=8) as executor:
    futures = [executor.submit(fetch_photo_for_artist, a) for a in artists]
    for f in as_completed(futures):
        aid, photo_url, name, source = f.result()
        if photo_url:
            artist_updates.append((photo_url, aid))
            print(f"  [Artist {aid}] '{name}' matched via {source}")

with conn:
    conn.executemany("UPDATE artists SET photo_url = ? WHERE id = ?", artist_updates)

print(f"Successfully enriched {len(artist_updates)} artist portraits!")

conn.close()
