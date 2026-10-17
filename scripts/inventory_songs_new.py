import os
import sys
import re
import sqlite3
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.settings import settings
from library.storage_manager import sanitize_filename, get_canonical_download_path

def run_inventory():
    base_dir = settings.output_dir
    db_path = settings.library_db_path

    print(f"Base Directory: {base_dir}")
    print(f"Database Path: {db_path}")

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Get all songs
    cursor.execute("""
        SELECT s.id, s.title, s.artist, s.album, s.year, s.state, s.file_path, s.file_size_bytes,
               m.id as movie_id, m.title as movie_title, m.year as movie_year, sm.track_number
        FROM songs s
        LEFT JOIN song_movies sm ON s.id = sm.song_id
        LEFT JOIN movies m ON sm.movie_id = m.id
    """)
    all_songs = [dict(row) for row in cursor.fetchall()]
    print(f"Total songs in database: {len(all_songs)}")

    # Get all movies
    cursor.execute("SELECT id, title, year FROM movies")
    all_movies = [dict(row) for row in cursor.fetchall()]
    movie_by_title = {m["title"].lower().strip(): m for m in all_movies}

    # Gather all physical files
    all_files = []
    for root, dirs, files in os.walk(base_dir):
        for f in files:
            fp = Path(root) / f
            all_files.append(fp)

    print(f"Total physical files found: {len(all_files)}")

    inventory = []
    for fp in all_files:
        rel = fp.relative_to(base_dir)
        size = fp.stat().st_size
        ext = fp.suffix.lower()

        item = {
            "current_path": str(fp),
            "relative_path": str(rel),
            "size": size,
            "ext": ext,
            "is_audio": ext in [".mp3", ".m4a", ".flac", ".wav", ".webm", ".opus"],
            "is_temp": ext in [".part", ".crdownload"] or (ext == ".webm" and "temp" in fp.name.lower()),
            "is_zero_byte": size == 0,
            "mapped_song_id": None,
            "song_title": None,
            "artist": None,
            "movie": None,
            "year": None,
            "track_number": None,
            "intended_canonical_path": None,
            "confidence": "UNKNOWN",
            "already_canonical": False,
        }

        # Check if already canonical
        rel_str = str(rel).replace("\\", "/")
        if rel_str.startswith("Movies/") or rel_str.startswith("Singles/"):
            # Check if matching exact canonical pattern
            item["already_canonical"] = True
            item["confidence"] = "ALREADY_CANONICAL"

        # Try to map to DB
        # 1. Match by exact file_path in DB
        matched_song = None
        for s in all_songs:
            if s["file_path"] and Path(s["file_path"]).resolve() == fp.resolve():
                matched_song = s
                item["confidence"] = "EXACT_DB_FILE_PATH"
                break

        # 2. Match by filename / song title
        if not matched_song and item["is_audio"] and not item["is_zero_byte"]:
            stem = fp.stem
            # clean stem
            # e.g., "A.R. Rahman, Anirudh... - Mersalaayitten"
            # or "01 - Badass"
            clean_title = re.sub(r"^\d+\s*-\s*", "", stem).strip()
            if " - " in clean_title:
                parts = clean_title.split(" - ")
                clean_title = parts[-1].strip()

            # Strip (From ...) suffix if present
            clean_title_no_from = re.sub(r"\(From [^)]+\)", "", clean_title).strip()
            # Strip " - The ..."
            clean_title_no_the = re.sub(r" - The .*", "", clean_title_no_from).strip()

            norm_clean = re.sub(r"[^a-zA-Z0-9]", "", clean_title_no_the.lower())

            # Find matching song in DB
            candidates = []
            for s in all_songs:
                s_norm = re.sub(r"[^a-zA-Z0-9]", "", s["title"].lower())
                if s_norm == norm_clean:
                    candidates.append(s)

            if len(candidates) == 1:
                matched_song = candidates[0]
                item["confidence"] = "HIGH_TITLE_MATCH"
            elif len(candidates) > 1:
                # filter by artist or movie
                for c in candidates:
                    a_norm = re.sub(r"[^a-zA-Z0-9]", "", (c["artist"] or "").lower())
                    if any(part.lower() in (c["artist"] or "").lower() for part in stem.split(" - ")):
                        matched_song = c
                        item["confidence"] = "HIGH_TITLE_ARTIST_MATCH"
                        break
                if not matched_song:
                    matched_song = candidates[0]
                    item["confidence"] = "AMBIGUOUS_MULTI_MATCH"

        if matched_song:
            item["mapped_song_id"] = matched_song["id"]
            item["song_title"] = matched_song["title"]
            item["artist"] = matched_song["artist"]
            item["movie"] = matched_song["movie_title"] or matched_song["album"]
            item["year"] = matched_song["movie_year"] or matched_song["year"]
            item["track_number"] = matched_song["track_number"]

            # check movie in movies table if not linked
            if item["movie"] and item["movie"].lower() in movie_by_title:
                m_info = movie_by_title[item["movie"].lower()]
                item["movie"] = m_info["title"]
                item["year"] = m_info["year"] or item["year"]

            # Compute intended canonical path
            canon_p = get_canonical_download_path(
                base_dir=base_dir,
                song_title=item["song_title"],
                artist=item["artist"],
                movie_title=item["movie"] if (item["movie"] and item["movie"].lower() != "singles") else None,
                movie_year=item["year"],
                track_number=item["track_number"]
            )
            item["intended_canonical_path"] = str(canon_p)
            if str(canon_p.resolve()) == str(fp.resolve()):
                item["already_canonical"] = True

        inventory.append(item)

    print("\n--- INVENTORY SUMMARY ---")
    for it in inventory:
        print(f"File: {it['relative_path']} | Size: {it['size']} | Conf: {it['confidence']} | Song: {it['song_title']} | Canon: {Path(it['intended_canonical_path']).relative_to(base_dir) if it['intended_canonical_path'] else 'N/A'}")

    conn.close()

if __name__ == "__main__":
    run_inventory()
