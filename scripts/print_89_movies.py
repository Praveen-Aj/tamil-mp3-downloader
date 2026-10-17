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
print(f"Count of rows: {len(rows)}")
for idx, r in enumerate(rows, 1):
    print(f"{idx:2d}. ID {r[0]:4d}: '{r[1]}' (Year: {r[2]}, Tracks: {r[3]})")

conn.close()
