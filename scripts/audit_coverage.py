import sqlite3
import os

conn = sqlite3.connect(os.path.expandvars(r'%APPDATA%\tamil-mp3-downloader\library.db'))
conn.row_factory = sqlite3.Row
cur = conn.cursor()

# Movies
total_movies = cur.execute('SELECT COUNT(*) FROM movies').fetchone()[0]
movies_with_art = cur.execute("SELECT COUNT(*) FROM movies WHERE poster_url IS NOT NULL AND poster_url != ''").fetchone()[0]

# Artists
valid_artists = cur.execute("SELECT COUNT(*) FROM artists WHERE role != 'record_label'").fetchone()[0]
artists_with_art = cur.execute("SELECT COUNT(*) FROM artists WHERE role != 'record_label' AND photo_url IS NOT NULL AND photo_url != ''").fetchone()[0]

# Songs
total_songs = cur.execute('SELECT COUNT(*) FROM songs').fetchone()[0]
songs_with_art = cur.execute("""
    SELECT COUNT(DISTINCT s.id)
    FROM songs s
    LEFT JOIN song_movies sm ON s.id = sm.song_id
    LEFT JOIN movies m ON sm.movie_id = m.id
    WHERE (m.poster_url IS NOT NULL AND m.poster_url != '')
       OR (m.local_poster_path IS NOT NULL AND m.local_poster_path != '')
""").fetchone()[0]

print("=== ARTWORK COVERAGE AUDIT ===")
print(f"Movies:  {movies_with_art} / {total_movies} ({movies_with_art / total_movies * 100:.1f}%)")
print(f"Artists: {artists_with_art} / {valid_artists} ({artists_with_art / valid_artists * 100:.1f}%)")
print(f"Songs:   {songs_with_art} / {total_songs} ({songs_with_art / total_songs * 100:.1f}%) directly or through authoritative album/movie relationships")
