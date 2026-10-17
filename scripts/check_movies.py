import sqlite3

conn = sqlite3.connect('C:/Users/Praveen/AppData/Roaming/tamil-mp3-downloader/library.db')
conn.row_factory = sqlite3.Row
cur = conn.cursor()

cur.execute("SELECT id, title, artist, album, file_path FROM songs WHERE title LIKE '%Chellamma%' OR title LIKE '%Nenjame%'")
for r in cur.fetchall():
    print(dict(r))

cur.execute("SELECT COUNT(*) FROM movies")
print("Total movies:", cur.fetchone()[0])

for name in ['Beast', 'Jailer', 'Leo', 'Master', 'Doctor', 'Kaadhal']:
    cur.execute("SELECT id, title, year FROM movies WHERE title = ?", (name,))
    rows = [dict(r) for r in cur.fetchall()]
    print(f"Movie '{name}': {rows}")

conn.close()
