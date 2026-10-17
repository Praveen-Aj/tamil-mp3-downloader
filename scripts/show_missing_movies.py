import sqlite3
import os

conn = sqlite3.connect(os.path.expandvars(r'%APPDATA%\tamil-mp3-downloader\library.db'))
conn.row_factory = sqlite3.Row
missing = conn.execute("SELECT id, title, year FROM movies WHERE poster_url IS NULL OR poster_url = ''").fetchall()
print(f"Remaining missing movies: {len(missing)}")
for m in missing[:30]:
    print(f"  [{m['id']}] {m['title']} ({m['year']})")
