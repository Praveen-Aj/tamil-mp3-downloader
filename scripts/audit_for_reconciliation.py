import os
import sys
import sqlite3
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(repo_root))

def main():
    sys.stdout.reconfigure(encoding='utf-8')
    db_path = Path(os.path.expandvars(r'%APPDATA%\tamil-mp3-downloader\library.db'))
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    tables = [
        'songs', 'movies', 'artists', 'charts', 'chart_entries',
        'song_artists', 'song_movies', 'movie_composers', 'movie_actors',
        'downloads', 'sources', 'playlists', 'playlist_items'
    ]
    print("=== DATABASE TABLE COUNTS ===")
    for t in tables:
        try:
            cursor.execute(f"SELECT COUNT(*) FROM {t}")
            print(f"{t}: {cursor.fetchone()[0]}")
        except Exception as e:
            print(f"{t}: ERROR {e}")

    print("\n=== SONGS BY STATE ===")
    cursor.execute("SELECT state, COUNT(*) FROM songs GROUP BY state")
    for r in cursor.fetchall():
        print(f"  {r[0]}: {r[1]}")

    print("\n=== OWNED SONGS IN DB ===")
    cursor.execute("SELECT id, title, artist, album, quality_kbps, file_path FROM songs WHERE state = 'OWNED'")
    for r in cursor.fetchall():
        exists = os.path.isfile(r[5]) if r[5] else False
        print(f"  ID: {r[0]} | Title: {r[1]} | Artist: {r[2]} | Album: {r[3]} | Quality: {r[4]} | Exists: {exists} | Path: {r[5]}")

    print("\n=== CHARTS & ENTRY COUNTS ===")
    cursor.execute("""
        SELECT c.id, c.title, COUNT(ce.id) 
        FROM charts c 
        LEFT JOIN chart_entries ce ON c.id = ce.chart_id 
        GROUP BY c.id
    """)
    for r in cursor.fetchall():
        print(f"  Chart: {r[0]} | Title: {r[1]} | Count: {r[2]}")

    print("\n=== PHYSICAL FILES IN C:\\Users\\Praveen\\Downloads\\Songs New ===")
    target_dir = Path(r"C:\Users\Praveen\Downloads\Songs New")
    if target_dir.exists():
        for p in target_dir.rglob("*"):
            if p.is_file():
                print(f"  File: {p.name} | Size: {p.stat().st_size} bytes | Path: {p}")
    else:
        print("  Directory does not exist!")

    print("\n=== MOVIES AUDIT (Non-Tamil / Suspicious / Compilation check) ===")
    cursor.execute("SELECT id, title, year, track_count, poster_url FROM movies ORDER BY title ASC LIMIT 30")
    for r in cursor.fetchall():
        print(f"  Movie: {r[0]} | Title: {r[1]} | Year: {r[2]} | Tracks: {r[3]} | Poster: {r[4]}")

    print("\n=== MOVIES WITH SUSPICIOUS PATTERNS ===")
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
    """)
    rows = cursor.fetchall()
    print(f"Total movies matching suspicious/compilation/null-year criteria: {len(rows)}")
    for r in rows[:20]:
        print(f"  ID {r[0]}: {r[1]} (Year: {r[2]}, Tracks: {r[3]})")

    print("\n=== DATABASE INDEXES ===")
    cursor.execute("SELECT name, tbl_name FROM sqlite_master WHERE type='index'")
    for r in cursor.fetchall():
        print(f"  Index: {r[0]} on {r[1]}")

    print("\n=== PERFORMANCE & QUERY PLANS ===")
    import time
    t0 = time.time()
    cursor.execute("SELECT id, title, artist, album FROM songs LIMIT 100")
    _ = cursor.fetchall()
    t_songs = time.time() - t0
    print(f"Fetch 100 songs DB query time: {t_songs*1000:.2f} ms")

    t0 = time.time()
    cursor.execute("SELECT id, title, year, track_count FROM movies LIMIT 100")
    _ = cursor.fetchall()
    t_movies = time.time() - t0
    print(f"Fetch 100 movies DB query time: {t_movies*1000:.2f} ms")

    # Check artists query time
    from library.database import SQLiteDatabase
    db = SQLiteDatabase(db_path)
    db.connect()
    t0 = time.time()
    res, total = db.search_and_filter_artists(page=1, page_size=24)
    t_artists = time.time() - t0
    print(f"search_and_filter_artists(page=1, page_size=24) time: {t_artists*1000:.2f} ms (Total artists: {total})")

if __name__ == "__main__":
    main()
