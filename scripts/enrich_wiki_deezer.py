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
    "User-Agent": "TamilMusicDownloader/6.0 (praveen.music@gmail.com) python-requests"
})

def search_wikipedia_image(query: str):
    try:
        # Opensearch
        url = f"https://en.wikipedia.org/w/api.php?action=opensearch&search={urllib.parse.quote(query)}&limit=3&format=json"
        r = session.get(url, timeout=3.5)
        if r.status_code == 200:
            titles = r.json()[1]
            for title in titles:
                # Summary for thumbnail
                sum_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(title)}"
                r2 = session.get(sum_url, timeout=3.5)
                if r2.status_code == 200:
                    thumb = r2.json().get("thumbnail", {}).get("source")
                    if thumb:
                        return thumb
    except Exception:
        pass
    return None

def search_deezer_image(query: str):
    try:
        url = f"https://api.deezer.com/search/album?q={urllib.parse.quote(query)}&limit=3"
        r = session.get(url, timeout=3.5)
        if r.status_code == 200:
            data = r.json().get("data", [])
            for item in data:
                cover = item.get("cover_xl") or item.get("cover_big")
                if cover:
                    return cover
    except Exception:
        pass
    return None

missing_movies = conn.execute("SELECT id, title, year FROM movies WHERE poster_url IS NULL OR poster_url = ''").fetchall()
print(f"Remaining missing movies to search via Wikipedia & Deezer: {len(missing_movies)}")

def resolve_movie(m):
    mid = m["id"]
    raw = m["title"]
    year = m["year"]

    # Extract movie name if (From "Movie")
    match_from = re.search(r'\(From\s+["\']([^"\']+)["\']\)', raw, re.IGNORECASE)
    from_cand = match_from.group(1).strip() if match_from else None

    # Clean raw title
    t = re.sub(r'\[.*?\]', '', raw)
    t = re.sub(r'\(.*?(Original|Motion Picture|Soundtrack|Indie|Think|feat|Single|EP|Tamil|Telugu|Album|BGM|Music|From).*?\)', '', t, flags=re.IGNORECASE)
    t = re.sub(r'-\s*(Single|EP|Album)', '', t, flags=re.IGNORECASE)
    t = re.sub(r'Music:.*$', '', t, flags=re.IGNORECASE)
    t = re.sub(r'\s*\(\d{4}\)', '', t)
    t = t.strip(' -–—:')

    queries = []
    if from_cand:
        queries.extend([f"{from_cand} (film)", f"{from_cand} (soundtrack)", f"{from_cand} Tamil", from_cand])
    if t:
        if year:
            queries.extend([f"{t} ({year} film)", f"{t} ({year} soundtrack)", f"{t} ({year})"])
        queries.extend([f"{t} (film)", f"{t} (soundtrack)", f"{t} Tamil", t])

    # First Deezer
    for q in [t, from_cand] if (t or from_cand) else []:
        if q and len(q) >= 2:
            art = search_deezer_image(q)
            if art:
                return (mid, art, raw, f"Deezer: {q}")

    # Next Wikipedia
    for q in queries:
        art = search_wikipedia_image(q)
        if art:
            return (mid, art, raw, f"Wiki: {q}")

    return (mid, None, raw, None)

results = []
with ThreadPoolExecutor(max_workers=6) as executor:
    futures = [executor.submit(resolve_movie, m) for m in missing_movies]
    for f in as_completed(futures):
        mid, art, raw, provider = f.result()
        if art:
            results.append((art, mid))
            print(f"  [Movie {mid}] '{raw}' -> {provider}")

with conn:
    conn.executemany("UPDATE movies SET poster_url = ? WHERE id = ?", results)

print(f"Enriched {len(results)} additional movie posters!")

# Also Link any remaining songs to movies by relaxed title matching
with conn:
    conn.execute('''
        INSERT OR IGNORE INTO song_movies (song_id, movie_id)
        SELECT s.id, m.id
        FROM songs s
        JOIN movies m ON instr(lower(s.album), lower(m.title)) > 0 OR instr(lower(m.title), lower(s.album)) > 0
        WHERE s.id NOT IN (SELECT song_id FROM song_movies)
          AND length(m.title) >= 4
    ''')

conn.close()
