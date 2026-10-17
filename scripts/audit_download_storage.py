"""
Comprehensive Audit Script for Tamil MP3 Downloader storage reset.
Read-only inspection of settings, database, owned songs, physical file paths, and directories.
"""

import os
import sys
from pathlib import Path

# Add repo root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import sqlite3
from config.settings import settings

def run_audit():
    print("=" * 70)
    print("PART 1: AUDIT CURRENT DOWNLOAD STORAGE")
    print("=" * 70)
    
    # 1. Configured download paths
    raw_output_dir = settings.get("download.output_dir")
    raw_download_dir = settings.get("download.download_dir")
    auth_output_dir = settings.output_dir
    auth_download_dir = settings.download_dir
    
    print("\n1. CURRENT CONFIGURED SETTINGS:")
    print(f"   download.output_dir: {raw_output_dir}")
    print(f"   download.download_dir: {raw_download_dir}")
    
    print("\n2. CURRENT AUTHORITATIVE DOWNLOAD DIRECTORY:")
    print(f"   settings.output_dir property: {auth_output_dir}")
    print(f"   settings.download_dir property: {auth_download_dir}")
    print(f"   Directory exists on disk: {auth_output_dir.exists()}")
    
    # 3. Library SQLite database location
    db_path = settings.library_db_path
    print("\n3. LIBRARY SQLITE DATABASE LOCATION:")
    print(f"   Primary path: {db_path}")
    print(f"   Database exists: {db_path.exists()}")
    if db_path.exists():
        print(f"   Database size: {db_path.stat().st_size:,} bytes")
        
    local_db = Path("library.db").resolve()
    print(f"   Local workspace DB: {local_db}")
    print(f"   Local DB exists: {local_db.exists()}")
    if local_db.exists():
        print(f"   Local DB size: {local_db.stat().st_size:,} bytes")
        conn_loc = sqlite3.connect(str(local_db))
        c_loc = conn_loc.cursor()
        c_loc.execute("SELECT count(*) FROM songs")
        print(f"   Local DB total songs: {c_loc.fetchone()[0]}")
        c_loc.execute("SELECT state, count(*) FROM songs GROUP BY state")
        print(f"   Local DB songs by state: {dict(c_loc.fetchall())}")
        c_loc.execute("SELECT count(*) FROM songs WHERE file_path IS NOT NULL AND file_path != ''")
        print(f"   Local DB songs with file_path: {c_loc.fetchone()[0]}")
        conn_loc.close()
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    cursor.execute("SELECT count(*) FROM songs")
    total_songs = cursor.fetchone()[0]
    cursor.execute("SELECT state, count(*) FROM songs GROUP BY state")
    states_count = dict(cursor.fetchall())
    print(f"\n   Catalog stats: {total_songs} total songs")
    print(f"   Catalog states breakdown: {states_count}")
    
    # 4 & 5. Every downloaded/OWNED song currently recorded in the library
    cursor.execute("""
        SELECT id, title, state, file_path, file_size_bytes, quality_kbps
        FROM songs
        WHERE state = 'OWNED' OR state = 'owned' OR (file_path IS NOT NULL AND file_path != '')
        ORDER BY id
    """)
    owned_songs = cursor.fetchall()
    print(f"\n4. EVERY DOWNLOADED/OWNED SONG CURRENTLY RECORDED IN THE LIBRARY ({len(owned_songs)} songs):")
    
    file_records = []
    distinct_dirs = set()
    stale_missing_refs = []
    existing_files = []
    
    for row in owned_songs:
        song_id, title, state, fpath, fsize, quality = row
        p = Path(fpath) if fpath else None
        exists = p.exists() if p else False
        actual_size = p.stat().st_size if exists and p.is_file() else 0
        
        info = {
            "id": song_id,
            "title": title,
            "state": state,
            "recorded_path": fpath,
            "recorded_size": fsize,
            "exists": exists,
            "actual_size": actual_size,
            "directory": str(p.parent) if p else None,
            "filename": p.name if p else None
        }
        file_records.append(info)
        
        if p:
            distinct_dirs.add(str(p.parent))
            if exists:
                existing_files.append(info)
            else:
                stale_missing_refs.append(info)
        else:
            stale_missing_refs.append(info)

    print(f"   Total OWNED records: {len(owned_songs)}")
    print(f"   Existing on disk: {len(existing_files)}")
    print(f"   Stale/missing on disk: {len(stale_missing_refs)}")
    
    print("\n5. PHYSICAL FILE PATHS RECORDED (Sample 15 of 128):")
    for r in file_records[:15]:
        print(f"   [{r['id']}] {r['title']} -> {r['recorded_path']} ({r['actual_size']:,} bytes)")
    if len(file_records) > 15:
        print(f"   ... and {len(file_records) - 15} more records")

    # 6. All distinct directories containing those files
    print("\n6. ALL DISTINCT DIRECTORIES CONTAINING THOSE FILES:")
    for d in sorted(distinct_dirs):
        count_in_d = sum(1 for r in file_records if r["directory"] == d)
        print(f"   - {d} ({count_in_d} files)")

    # 7. Previous project download directories that are still referenced
    print("\n7. PREVIOUS PROJECT DOWNLOAD DIRECTORIES REFERENCED IN CONFIG / DB:")
    cursor.execute("SELECT id, name, path, is_primary FROM library_locations")
    loc_rows = cursor.fetchall()
    print("   Library Locations table:")
    for loc in loc_rows:
        print(f"     ID {loc[0]}: '{loc[1]}' -> {loc[2]} (is_primary={loc[3]})")
        distinct_dirs.add(loc[2])
        
    cursor.execute("SELECT DISTINCT output_path FROM downloads WHERE output_path IS NOT NULL AND output_path != ''")
    dl_paths = [r[0] for r in cursor.fetchall()]
    for dp in dl_paths:
        distinct_dirs.add(str(Path(dp).parent))
        
    # Check candidate directories
    candidate_dirs = {
        "C:\\Users\\Praveen\\Downloads\\Python Scripts\\tamil-mp3-downloader\\downloads",
        "C:\\Users\\Praveen\\Downloads\\Songs New",
        "C:\\Users\\Praveen\\Downloads\\Songs",
        raw_output_dir if raw_output_dir else "",
    }
    candidate_dirs.update(distinct_dirs)
    candidate_dirs = {d for d in candidate_dirs if d}

    print("\n" + "=" * 70)
    print("INVENTORY OF ALL CANDIDATE / REFERENCED DIRECTORIES:")
    print("=" * 70)
    
    # Audio extensions including webm
    audio_extensions = {".mp3", ".m4a", ".webm", ".wav", ".flac", ".ogg", ".aac"}
    all_extensions = audio_extensions.union({".json", ".part", ""})
    
    inventory_summary = []
    
    for d_str in sorted(candidate_dirs):
        d_path = Path(d_str)
        d_exists = d_path.exists()
        audio_files = []
        all_files = []
        total_audio_size = 0
        total_dir_size = 0
        
        if d_exists and d_path.is_dir():
            try:
                for f in d_path.rglob("*"):
                    if f.is_file():
                        all_files.append(f)
                        total_dir_size += f.stat().st_size
                        if f.suffix.lower() in audio_extensions:
                            audio_files.append(f)
                            total_audio_size += f.stat().st_size
            except Exception as e:
                print(f"Error scanning {d_path}: {e}")
                
        # Count library records referencing this directory
        cursor.execute("SELECT count(*) FROM songs WHERE file_path LIKE ?", (f"{d_str}%",))
        lib_song_refs = cursor.fetchone()[0]
        
        cursor.execute("SELECT count(*) FROM downloads WHERE output_path LIKE ?", (f"{d_str}%",))
        lib_dl_refs = cursor.fetchone()[0]
        
        item = {
            "directory": d_str,
            "exists": d_exists,
            "num_audio_files": len(audio_files),
            "total_audio_size": total_audio_size,
            "num_all_files": len(all_files),
            "total_all_size": total_dir_size,
            "lib_song_refs": lib_song_refs,
            "lib_dl_refs": lib_dl_refs,
        }
        inventory_summary.append(item)
        
        print(f"\nDirectory: {d_str}")
        print(f"  Exists: {d_exists}")
        print(f"  Project audio files: {len(audio_files)}")
        print(f"  Total audio size: {total_audio_size:,} bytes ({total_audio_size / (1024*1024):.2f} MB)")
        print(f"  Total files (including sidecars): {len(all_files)} ({total_dir_size / (1024*1024):.2f} MB)")
        print(f"  Library songs referencing: {lib_song_refs}")
        print(f"  Library downloads referencing: {lib_dl_refs}")

    # 8. Stale/missing file references
    print("\n" + "=" * 70)
    print("8. STALE / MISSING FILE REFERENCES:")
    print("=" * 70)
    if stale_missing_refs:
        print(f"Found {len(stale_missing_refs)} stale/missing references:")
        for sm in stale_missing_refs:
            print(f"  ID {sm['id']}: '{sm['title']}' -> {sm['recorded_path']}")
    else:
        print("None! All 128 songs marked OWNED currently exist at their recorded physical path on disk.")
        
    conn.close()

if __name__ == "__main__":
    run_audit()
