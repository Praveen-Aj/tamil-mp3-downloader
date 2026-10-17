import sqlite3
import os

db_path = os.path.expanduser(r"~\AppData\Roaming\tamil-mp3-downloader\library.db")
conn = sqlite3.connect(db_path)
c = conn.cursor()

c.execute("SELECT count(*) FROM movies")
total_movies = c.fetchone()[0]
print(f"Total rows in movies table: {total_movies}")

# Find non-movie candidates:
# Patterns: 'Single', 'Hits', 'EP', 'Top', 'Soundtrack', 'Album', 'Compilation', non-Tamil artists
c.execute("""
    SELECT id, title, year, track_count
    FROM movies
    WHERE title LIKE '%Single%'
       OR title LIKE '%Hits%'
       OR title LIKE '%EP%'
       OR title LIKE '%Top%'
       OR title LIKE '%Best%'
       OR title LIKE '%Collection%'
       OR title LIKE '%Rewind%'
       OR title LIKE '%Grooves%'
       OR title LIKE '%Volume%'
       OR title LIKE '%Vol.%'
       OR title LIKE '%BGM%'
       OR title LIKE '%Original Sound%'
       OR title LIKE '%Score%'
       OR title LIKE '%Acoustic%'
       OR title LIKE '%Live%'
       OR title LIKE '%Edition%'
       OR title LIKE '%Remix%'
       OR title LIKE '%Session%'
       OR title LIKE '%Anthology%'
       OR title LIKE '%Radio%'
       OR title LIKE '%Party%'
       OR title LIKE '%Dance%'
    ORDER BY title
""")
pattern_candidates = c.fetchall()
print(f"Pattern candidates: {len(pattern_candidates)}")

# Also look at non-Tamil foreign albums like Coldplay, Arctic Monkeys, Animal, etc.
c.execute("SELECT id, title, year, track_count FROM movies ORDER BY id")
all_movies = c.fetchall()

print("\n--- Pattern matches sample ---")
for row in pattern_candidates[:30]:
    print(f"ID {row[0]}: {row[1]} (Year: {row[2]}, Tracks: {row[3]})")

conn.close()
