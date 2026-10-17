import sqlite3
import os
import re

conn = sqlite3.connect(os.path.expandvars(r'%APPDATA%\tamil-mp3-downloader\library.db'))
conn.row_factory = sqlite3.Row
cur = conn.cursor()

movies = {m['id']: m for m in cur.execute('SELECT id, title, poster_url FROM movies').fetchall()}
movies_by_title = {m['title'].lower(): m for m in movies.values() if m['poster_url']}
artists = {a['id']: a for a in cur.execute('SELECT id, name, photo_url FROM artists').fetchall()}
artists_by_name = {a['name'].lower(): a for a in artists.values() if a['photo_url']}

song_movies_map = {}
for sm in cur.execute('SELECT song_id, movie_id FROM song_movies').fetchall():
    song_movies_map.setdefault(sm['song_id'], []).append(sm['movie_id'])

song_artists_map = {}
for sa in cur.execute('SELECT song_id, artist_id FROM song_artists').fetchall():
    song_artists_map.setdefault(sa['song_id'], []).append(sa['artist_id'])

all_songs = cur.execute('SELECT id, title, artist, album, file_path, state FROM songs').fetchall()

has_artwork_count = 0
for s in all_songs:
    art = None
    sid = s['id']
    # 1. Embedded
    # 2. Linked movie
    for mid in song_movies_map.get(sid, []):
        m = movies.get(mid)
        if m and m['poster_url']:
            art = m['poster_url']
            break
    # 3. Match album to movie
    if not art and s['album']:
        m = movies_by_title.get(s['album'].lower())
        if m:
            art = m['poster_url']
    # 4. From movie in title
    if not art:
        match = re.search(r'\(From\s+["\']([^"\']+)["\']\)', s['title'], re.IGNORECASE)
        if match:
            cand = match.group(1).lower()
            m = movies_by_title.get(cand)
            if m:
                art = m['poster_url']
    # 5. Artist photo
    if not art:
        for aid in song_artists_map.get(sid, []):
            a = artists.get(aid)
            if a and a['photo_url']:
                art = a['photo_url']
                break
    if not art and s['artist']:
        for aname in [x.strip().lower() for x in s['artist'].split(',')]:
            a = artists_by_name.get(aname)
            if a:
                art = a['photo_url']
                break
    if art:
        has_artwork_count += 1

print(f"Total songs with resolved authoritative artwork: {has_artwork_count} / {len(all_songs)} ({has_artwork_count / len(all_songs) * 100:.1f}%)")
