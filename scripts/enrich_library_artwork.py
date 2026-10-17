import sqlite3
import requests
import os
import re
import time
from pathlib import Path

appdata_path = os.path.expandvars(r'%APPDATA%\tamil-mp3-downloader\library.db')
conn = sqlite3.connect(appdata_path)
conn.row_factory = sqlite3.Row

print("Starting Authoritative Artwork Enrichment...")

# 1. Enrich Movies
movies = conn.execute("SELECT id, title, year, poster_url FROM movies WHERE poster_url IS NULL OR poster_url = ''").fetchall()
print(f"Found {len(movies)} movies without poster_url.")

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
})

m_success = 0
for m in movies:
    mid = m["id"]
    title = m["title"]
    # Clean title for search
    clean_title = re.sub(r"\s*\([^)]*\)", "", title).strip()
    clean_title = re.sub(r"[-–—].*$", "", clean_title).strip()
    
    # Try search terms
    queries = [
        f"{clean_title} Tamil",
        clean_title,
    ]
    if m["year"]:
        queries.insert(1, f"{clean_title} {m['year']} Tamil")
    
    art_url = None
    for q in queries:
        url = f"https://itunes.apple.com/search?term={requests.utils.quote(q)}&entity=album&limit=5"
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
                if not art_url and results and results[0].get("artworkUrl100"):
                    # First result if collection name is reasonably related
                    first_col = (results[0].get("collectionName") or "").lower()
                    words = [w for w in clean_title.lower().split() if len(w) > 3]
                    if any(w in first_col for w in words):
                        art_url = results[0]["artworkUrl100"].replace("100x100bb.jpg", "600x600bb.jpg")
            if art_url:
                break
        except Exception:
            pass
        time.sleep(0.05)
    
    if art_url:
        with conn:
            conn.execute("UPDATE movies SET poster_url = ? WHERE id = ?", (art_url, mid))
        m_success += 1
        print(f"  [Movie {mid}] '{title}' -> {art_url}")
    else:
        print(f"  [Movie {mid}] '{title}' -> No match found")

print(f"Movies enriched: {m_success} / {len(movies)}")

# 2. Enrich Artists
artists = conn.execute("SELECT id, name, role, photo_url FROM artists WHERE photo_url IS NULL OR photo_url = ''").fetchall()
print(f"\nFound {len(artists)} artists without photo_url.")

a_success = 0
for a in artists:
    aid = a["id"]
    name = a["name"]
    # Only enrich musical roles (singers, music directors, composers, lyricists)
    if a["role"] not in ("singer", "music_director", "composer", "lyricist", "artist"):
        continue

    url = f"https://itunes.apple.com/search?term={requests.utils.quote(name)}&entity=song&limit=3"
    art_url = None
    try:
        r = session.get(url, timeout=4)
        if r.status_code == 200:
            results = r.json().get("results", [])
            for item in results:
                art_name = (item.get("artistName") or "").lower()
                if name.lower() in art_name or art_name in name.lower():
                    raw_art = item.get("artworkUrl100")
                    if raw_art:
                        art_url = raw_art.replace("100x100bb.jpg", "600x600bb.jpg")
                        break
    except Exception:
        pass
    time.sleep(0.05)

    if art_url:
        with conn:
            conn.execute("UPDATE artists SET photo_url = ? WHERE id = ?", (art_url, aid))
        a_success += 1
        print(f"  [Artist {aid}] '{name}' ({a['role']}) -> {art_url}")

print(f"Artists enriched: {a_success} / {len(artists)}")

conn.close()
print("\nEnrichment complete!")
