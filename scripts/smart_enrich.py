import sqlite3
import requests
import os
import re
import time
import urllib.parse

appdata_path = os.path.expandvars(r'%APPDATA%\tamil-mp3-downloader\library.db')
conn = sqlite3.connect(appdata_path)
conn.row_factory = sqlite3.Row

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
})

def clean_movie_title(raw: str) -> str:
    t = raw
    # Strip brackets like [Original Motion Picture Soundtrack]
    t = re.sub(r'\[.*?\]', '', t)
    # Strip parentheses containing keywords
    t = re.sub(r'\(.*?(Original|Motion Picture|Soundtrack|Indie|Think|feat|Single|EP|Tamil|Telugu|Album|BGM|Music).*?\)', '', t, flags=re.IGNORECASE)
    # Strip trailing single/ep/album
    t = re.sub(r'-\s*(Single|EP|Album)', '', t, flags=re.IGNORECASE)
    # Strip Music:
    t = re.sub(r'Music:.*$', '', t, flags=re.IGNORECASE)
    # Strip year in parens like (2023)
    t = re.sub(r'\s*\(\d{4}\)', '', t)
    # Strip dashes and extra whitespace
    t = t.strip(' -–—:')
    return t.strip()

print("--- Step 1: Enriching Movie Posters ---")
movies = conn.execute("SELECT id, title, year, poster_url FROM movies WHERE poster_url IS NULL OR poster_url = ''").fetchall()
print(f"Movies needing posters: {len(movies)}")

m_success = 0
for m in movies:
    mid = m["id"]
    raw_title = m["title"]
    clean_title = clean_movie_title(raw_title)
    if not clean_title or len(clean_title) < 2:
        continue

    queries = [
        f"{clean_title} Tamil",
        clean_title,
    ]
    if m["year"]:
        queries.insert(1, f"{clean_title} {m['year']}")

    art_url = None
    for q in queries:
        url = f"https://itunes.apple.com/search?term={urllib.parse.quote(q)}&entity=album&limit=6"
        try:
            r = session.get(url, timeout=4)
            if r.status_code == 200:
                results = r.json().get("results", [])
                for item in results:
                    col_name = (item.get("collectionName") or "").lower()
                    if clean_title.lower() in col_name or col_name in clean_title.lower():
                        raw_art = item.get("artworkUrl100")
                        if raw_art:
                            art_url = raw_art.replace("100x100bb.jpg", "600x600bb.jpg")
                            break
                if not art_url and results:
                    # check first result if reasonably matching
                    first_col = (results[0].get("collectionName") or "").lower()
                    words = [w for w in clean_title.lower().split() if len(w) > 3]
                    if any(w in first_col for w in words):
                        raw_art = results[0].get("artworkUrl100")
                        if raw_art:
                            art_url = raw_art.replace("100x100bb.jpg", "600x600bb.jpg")
            if art_url:
                break
        except Exception:
            pass
        time.sleep(0.04)

    if art_url:
        with conn:
            conn.execute("UPDATE movies SET poster_url = ? WHERE id = ?", (art_url, mid))
        m_success += 1
        print(f"  [Movie {mid}] '{raw_title}' -> '{clean_title}' -> SUCCESS")
    else:
        print(f"  [Movie {mid}] '{raw_title}' -> '{clean_title}' -> None")

print(f"Movie enrichment complete: {m_success} newly found posters.")

print("\n--- Step 2: Enriching Artist Portraits ---")
# Get musical artists missing photos
artists = conn.execute("""
    SELECT id, name, role FROM artists
    WHERE (photo_url IS NULL OR photo_url = '')
      AND role IN ('singer', 'music_director', 'composer', 'lyricist', 'artist')
""").fetchall()
print(f"Artists needing portraits: {len(artists)}")

a_success = 0
for a in artists:
    aid = a["id"]
    name = a["name"].strip()
    if not name or len(name) < 2:
        continue

    # 1. Try Wikipedia page summary API
    art_url = None
    wiki_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(name)}"
    try:
        r = session.get(wiki_url, timeout=3)
        if r.status_code == 200:
            thumb = r.json().get("thumbnail", {}).get("source")
            if thumb:
                art_url = thumb
    except Exception:
        pass

    # 2. If not Wikipedia, try iTunes artist search
    if not art_url:
        url = f"https://itunes.apple.com/search?term={urllib.parse.quote(name + ' Tamil')}&entity=song&limit=3"
        try:
            r = session.get(url, timeout=3)
            if r.status_code == 200:
                results = r.json().get("results", [])
                for item in results:
                    raw_art = item.get("artworkUrl100")
                    if raw_art:
                        art_url = raw_art.replace("100x100bb.jpg", "600x600bb.jpg")
                        break
        except Exception:
            pass

    if art_url:
        with conn:
            conn.execute("UPDATE artists SET photo_url = ? WHERE id = ?", (art_url, aid))
        a_success += 1
        print(f"  [Artist {aid}] '{name}' ({a['role']}) -> SUCCESS")

print(f"Artist enrichment complete: {a_success} newly found portraits.")

conn.close()
