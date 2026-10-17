import os
import sys
import re
import sqlite3
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.settings import settings
from library.storage_manager import get_canonical_download_path, sanitize_filename

def main():
    db_path = settings.library_db_path
    base_dir = settings.output_dir

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.execute("SELECT id, title, year FROM movies")
    movies = [dict(m) for m in cur.fetchall()]

    cur.execute("""
        SELECT s.id, s.title, s.artist, s.album, s.file_path
        FROM songs s
        WHERE s.file_path LIKE '%Songs New\\%' 
          AND s.file_path NOT LIKE '%Songs New\\Movies\\%' 
          AND s.file_path NOT LIKE '%Songs New\\Singles\\%'
    """)
    songs = cur.fetchall()
    print(f"Total loose songs found: {len(songs)}")

    for s in songs:
        t = s["title"]
        matched_movie = None
        track_num = None

        # 1. Check if (From "...")
        m_match = re.search(r'\(From\s+["\']?([^"\']+)["\']?\)', t, re.IGNORECASE)
        if m_match:
            cand_movie_name = m_match.group(1).strip()
            cand_movie_name = cand_movie_name.strip("\"'").strip()
            
            # 1a. Exact title match (case-insensitive)
            for m in movies:
                if m["title"].lower().strip() == cand_movie_name.lower().strip():
                    matched_movie = m
                    break
            
            # 1b. Normalized match (alphanumeric only)
            if not matched_movie:
                cand_norm = re.sub(r'[^a-zA-Z0-9]', '', cand_movie_name.lower())
                for m in movies:
                    m_norm = re.sub(r'[^a-zA-Z0-9]', '', m["title"].lower())
                    if m_norm == cand_norm:
                        matched_movie = m
                        break
            
            # 1c. Word boundary match if movie title is at least 3 chars
            if not matched_movie:
                for m in movies:
                    m_t = m["title"].strip()
                    if len(m_t) >= 4 and re.search(r'\b' + re.escape(m_t.lower()) + r'\b', cand_movie_name.lower()):
                        matched_movie = m
                        break
                    if len(cand_movie_name) >= 4 and re.search(r'\b' + re.escape(cand_movie_name.lower()) + r'\b', m_t.lower()):
                        matched_movie = m
                        break

        # 2. Check canonical songs in DB by normalized title
        if not matched_movie:
            clean_t = re.sub(r'\(from [^\)]+\)', '', t, flags=re.IGNORECASE)
            clean_t = re.sub(r'\s*-\s*the\s+.*', '', clean_t, flags=re.IGNORECASE)
            clean_t = re.sub(r'\(the [^\)]+\)', '', clean_t, flags=re.IGNORECASE).strip()
            norm_t = re.sub(r'[^a-zA-Z0-9]', '', clean_t.lower())

            cur.execute("""
                SELECT m.id, m.title, m.year, sm.track_number
                FROM songs os
                JOIN song_movies sm ON os.id = sm.song_id
                JOIN movies m ON sm.movie_id = m.id
                WHERE os.id != ? AND os.title_normalized = ?
            """, (s["id"], norm_t))
            m_row = cur.fetchone()
            if m_row:
                matched_movie = dict(m_row)
                track_num = m_row["track_number"]

        if matched_movie:
            dest = get_canonical_download_path(
                base_dir=base_dir,
                song_title=t,
                artist=s["artist"],
                movie_title=matched_movie["title"],
                movie_year=matched_movie["year"],
                track_number=track_num
            )
            print(f"ID {s['id']}: '{t}' -> MOVIE '{matched_movie['title']} ({matched_movie['year']})' -> {dest.relative_to(base_dir)}")
        else:
            dest = get_canonical_download_path(
                base_dir=base_dir,
                song_title=t,
                artist=s["artist"],
                movie_title=None,
                movie_year=None
            )
            print(f"ID {s['id']}: '{t}' -> SINGLE -> {dest.relative_to(base_dir)}")

    conn.close()

if __name__ == "__main__":
    main()
