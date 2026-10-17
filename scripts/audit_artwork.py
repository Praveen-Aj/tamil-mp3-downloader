import sqlite3
import os
from pathlib import Path

appdata_path = Path(os.path.expandvars(r'%APPDATA%\tamil-mp3-downloader\library.db'))
conn = sqlite3.connect(appdata_path)
conn.row_factory = sqlite3.Row

# Movies
movies = conn.execute('SELECT id, title, poster_url, local_poster_path FROM movies').fetchall()
m_total = len(movies)
m_remote = sum(1 for m in movies if m['poster_url'])
m_local = sum(1 for m in movies if m['local_poster_path'] and Path(m['local_poster_path']).exists())
print(f"Movies: total={m_total}, with poster_url={m_remote}, with local_poster_path={m_local}")

# Artists
artists = conn.execute('SELECT id, name, role, photo_url, local_photo_path FROM artists').fetchall()
a_total = len(artists)
a_remote = sum(1 for a in artists if a['photo_url'])
a_local = sum(1 for a in artists if a['local_photo_path'] and Path(a['local_photo_path']).exists())
print(f"Artists: total={a_total}, with photo_url={a_remote}, with local_photo_path={a_local}")

# Songs
songs = conn.execute('SELECT id, title, state, file_path FROM songs').fetchall()
s_total = len(songs)
s_owned = sum(1 for s in songs if s['state'] == 'OWNED' and s['file_path'] and Path(s['file_path']).exists())
print(f"Songs: total={s_total}, owned (with file)={s_owned}")

# Check embedded ID3 artwork in owned songs
import mutagen
from mutagen.id3 import ID3
embedded_art_count = 0
for s in songs:
    if s['state'] == 'OWNED' and s['file_path'] and Path(s['file_path']).exists():
        try:
            tags = ID3(s['file_path'])
            if any(k.startswith('APIC') for k in tags.keys()):
                embedded_art_count += 1
        except Exception:
            pass
print(f"Owned songs with embedded ID3 APIC artwork: {embedded_art_count} / {s_owned}")

# How many movies have linked songs with embedded artwork?
movies_with_embedded = 0
for m in movies:
    movie_songs = conn.execute('''
        SELECT s.file_path FROM songs s
        JOIN song_movies sm ON s.id = sm.song_id
        WHERE sm.movie_id = ? AND s.state = 'OWNED'
    ''', (m['id'],)).fetchall()
    has_art = False
    for ms in movie_songs:
        if ms['file_path'] and Path(ms['file_path']).exists():
            try:
                tags = ID3(ms['file_path'])
                if any(k.startswith('APIC') for k in tags.keys()):
                    has_art = True
                    break
            except Exception:
                pass
    if has_art:
        movies_with_embedded += 1

print(f"Movies with linked owned songs having embedded artwork: {movies_with_embedded} / {m_total}")

# Let's inspect some poster_urls if any
sample_posters = [m for m in movies if m['poster_url']]
print(f"Sample movies with poster_url: {len(sample_posters)}")
for sp in sample_posters[:5]:
    print(f"  [{sp['id']}] {sp['title']}: {sp['poster_url']}")

# Let's inspect some artist photo_urls if any
sample_photos = [a for a in artists if a['photo_url']]
print(f"Sample artists with photo_url: {len(sample_photos)}")
for sa in sample_photos[:5]:
    print(f"  [{sa['id']}] {sa['name']}: {sa['photo_url']}")

conn.close()
