import os
import sqlite3
from pathlib import Path

db_path = Path(os.path.expandvars(r'%APPDATA%\tamil-mp3-downloader\library.db'))
conn = sqlite3.connect(str(db_path))
cursor = conn.cursor()

cursor.execute("""
    SELECT id, title, year, track_count FROM movies 
    WHERE title LIKE '%Hits%' 
       OR title LIKE '%Best%' 
       OR title LIKE '%Collection%' 
       OR title LIKE '%Single%' 
       OR title LIKE '%Mix%'
       OR year < 1930
       OR year > 2026
       OR year IS NULL
    ORDER BY id ASC
""")
rows = cursor.fetchall()

for mid, mtitle, myear, tc in rows:
    cursor.execute("""
        SELECT s.id, s.title, s.artist, s.album
        FROM songs s
        JOIN song_movies sm ON s.id = sm.song_id
        WHERE sm.movie_id = ?
    """, (mid,))
    songs = cursor.fetchall()
    print(f"\n--- Entity ID {mid}: '{mtitle}' ({myear}) | Tracks: {len(songs)} ---")
    for s in songs[:5]:
        print(f"    Song ID {s[0]}: '{s[1]}' by '{s[2]}' (Album: '{s[3]}')")

conn.close()
