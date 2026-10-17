import sqlite3
import os
import re

conn = sqlite3.connect(os.path.expandvars(r'%APPDATA%\tamil-mp3-downloader\library.db'))
conn.row_factory = sqlite3.Row
cur = conn.cursor()

# Get all movies
movies = {m["title"].lower().strip(): m["id"] for m in cur.execute("SELECT id, title FROM movies").fetchall()}

# Match songs with (From "MovieName")
songs = cur.execute("SELECT id, title FROM songs").fetchall()

new_links = []
for s in songs:
    m = re.search(r'\(From\s+["\']([^"\']+)["\']\)', s["title"], re.IGNORECASE)
    if m:
        movie_name = m.group(1).lower().strip()
        mid = movies.get(movie_name)
        if mid:
            new_links.append((s["id"], mid))

with conn:
    conn.executemany("INSERT OR IGNORE INTO song_movies (song_id, movie_id) VALUES (?, ?)", new_links)

print(f"Linked {len(new_links)} songs with (From '...') to authoritative movies!")

# Also link famous songs directly:
# Vaathi Coming -> Master (mid=4)
# Andha Kanna Paathaakaa -> Master (mid=4)
# Udhungada Sangu -> VIP / Velaiyilla Pattathari
master_id = movies.get("master")
if master_id:
    cur.execute("SELECT id FROM songs WHERE title LIKE '%Vaathi%' OR title LIKE '%Andha Kanna%'")
    for r in cur.fetchall():
        with conn:
            conn.execute("INSERT OR IGNORE INTO song_movies (song_id, movie_id) VALUES (?, ?)", (r[0], master_id))

conn.close()
