"""
Execution script to safely reset Tamil MP3 Downloader storage.

1. Deletes old project-owned downloaded audio files and album sidecars in 'downloads/'.
2. Preserves 'downloads/.gitkeep'.
3. Does NOT touch 'C:\\Users\\Praveen\\Downloads\\Songs' or any personal music.
4. Validates 'C:\\Users\\Praveen\\Downloads\\Songs New'.
5. Reconciles SQLite library so database accurately reflects non-owned state (NEW / NOT_DOWNLOADED).
6. Configures authoritative download path to 'C:\\Users\\Praveen\\Downloads\\Songs New'.
7. Validates settings persistence and backend API.
"""

import os
import sys
import shutil
import sqlite3
from pathlib import Path

# Add repo root to sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from config.settings import Settings, settings
from library.database import SQLiteDatabase
from library.models import SongState

AUTHORITATIVE_DOWNLOAD_DIR = r"C:\Users\Praveen\Downloads\Songs New"
USER_EXISTING_SONGS_DIR = r"C:\Users\Praveen\Downloads\Songs"
OLD_PROJECT_DOWNLOADS_DIR = REPO_ROOT / "downloads"

def execute_reset():
    print("=" * 70)
    print("EXECUTING STORAGE RESET & RECONCILIATION")
    print("=" * 70)

    # -------------------------------------------------------------
    # STEP 1: Pre-check Safety Boundaries
    # -------------------------------------------------------------
    print("\n--- STEP 1: Pre-check Safety Boundaries ---")
    songs_dir = Path(USER_EXISTING_SONGS_DIR)
    songs_initial_count = 0
    if songs_dir.exists():
        songs_initial_count = len(list(songs_dir.rglob("*.mp3")))
        print(f"Safety Check: {USER_EXISTING_SONGS_DIR} contains {songs_initial_count} MP3 files. Must NOT be touched.")

    auth_dir = Path(AUTHORITATIVE_DOWNLOAD_DIR)
    auth_dir.mkdir(parents=True, exist_ok=True)
    probe_file = auth_dir / ".probe_write"
    try:
        probe_file.write_text("ok", encoding="utf-8")
        probe_file.unlink()
        print(f"Authoritative directory verified exists and writable: {auth_dir}")
    except Exception as e:
        print(f"FAILED to write to {auth_dir}: {e}")
        return False

    # -------------------------------------------------------------
    # STEP 2: Delete Old Project Downloads
    # -------------------------------------------------------------
    print("\n--- STEP 2: Deleting Old Project Downloads ---")
    if not OLD_PROJECT_DOWNLOADS_DIR.exists():
        print(f"Directory {OLD_PROJECT_DOWNLOADS_DIR} does not exist.")
    else:
        all_files = list(OLD_PROJECT_DOWNLOADS_DIR.rglob("*"))
        files_to_delete = [f for f in all_files if f.is_file() and f.name != ".gitkeep"]
        
        deleted_count = 0
        deleted_bytes = 0
        for f in files_to_delete:
            sz = f.stat().st_size
            try:
                f.unlink()
                deleted_count += 1
                deleted_bytes += sz
            except Exception as e:
                print(f"Error deleting file {f}: {e}")

        print(f"Deleted {deleted_count} project download files ({deleted_bytes:,} bytes / {deleted_bytes / (1024*1024):.2f} MB)")
        
        # Remove empty subdirectories inside downloads
        subdirs = sorted([d for d in OLD_PROJECT_DOWNLOADS_DIR.rglob("*") if d.is_dir()], key=lambda p: len(str(p)), reverse=True)
        deleted_dirs_count = 0
        for d in subdirs:
            try:
                # Only remove if directory is empty
                if not any(d.iterdir()):
                    d.rmdir()
                    deleted_dirs_count += 1
            except Exception as e:
                print(f"Could not remove dir {d}: {e}")
                
        print(f"Removed {deleted_dirs_count} empty project subdirectories.")
        
        # Verify downloads directory contents
        remaining_files = list(OLD_PROJECT_DOWNLOADS_DIR.iterdir())
        print(f"Remaining items in {OLD_PROJECT_DOWNLOADS_DIR}: {[f.name for f in remaining_files]}")

    # -------------------------------------------------------------
    # STEP 3: Reconcile SQLite Database
    # -------------------------------------------------------------
    print("\n--- STEP 3: Reconcile SQLite Database ---")
    db_path = settings.library_db_path
    print(f"Reconciling database at {db_path}...")
    
    db = SQLiteDatabase(db_path)
    db.connect()
    
    # Check owned before
    cursor = db._conn.cursor()
    cursor.execute("SELECT count(*) FROM songs WHERE state = ?", (SongState.OWNED.value,))
    owned_before = cursor.fetchone()[0]
    cursor.execute("SELECT count(*) FROM songs")
    total_before = cursor.fetchone()[0]
    print(f"Before reconciliation: {owned_before} OWNED songs out of {total_before} total songs.")

    # Reconcile filesystem integrity
    reconciled_count = db.reconcile_filesystem_integrity(clean_stale_jobs=True)
    print(f"reconcile_filesystem_integrity returned: {reconciled_count} reconciled records.")

    # Check owned after
    cursor.execute("SELECT count(*) FROM songs WHERE state = ?", (SongState.OWNED.value,))
    owned_after = cursor.fetchone()[0]
    cursor.execute("SELECT count(*) FROM songs WHERE file_path IS NOT NULL AND file_path != ''")
    paths_after = cursor.fetchone()[0]
    cursor.execute("SELECT count(*) FROM songs")
    total_after = cursor.fetchone()[0]
    cursor.execute("SELECT count(*) FROM movies")
    movies_count = cursor.fetchone()[0]
    cursor.execute("SELECT count(*) FROM artists")
    artists_count = cursor.fetchone()[0]
    
    print(f"After reconciliation: {owned_after} OWNED songs, {paths_after} songs with file_path.")
    print(f"Catalog preserved: {total_after} songs, {movies_count} movies, {artists_count} artists.")

    # Update library_locations primary location to Songs New
    cursor.execute("SELECT id, path FROM library_locations WHERE is_primary = 1")
    primary_loc = cursor.fetchone()
    if primary_loc:
        print(f"Updating primary library_location (ID {primary_loc[0]}) from '{primary_loc[1]}' to '{AUTHORITATIVE_DOWNLOAD_DIR}'")
        cursor.execute("UPDATE library_locations SET path = ? WHERE id = ?", (AUTHORITATIVE_DOWNLOAD_DIR, primary_loc[0]))
        db._conn.commit()
    else:
        print(f"Inserting primary library_location with path '{AUTHORITATIVE_DOWNLOAD_DIR}'")
        cursor.execute("INSERT INTO library_locations (path, name, is_primary) VALUES (?, 'Default Library', 1)", (AUTHORITATIVE_DOWNLOAD_DIR,))
        db._conn.commit()

    db._conn.close()

    # Also reconcile local repo library.db if present
    local_db_path = REPO_ROOT / "library.db"
    if local_db_path.exists():
        print(f"Reconciling local repo database: {local_db_path}")
        local_db = SQLiteDatabase(local_db_path)
        local_db.connect()
        local_db.reconcile_filesystem_integrity(clean_stale_jobs=True)
        local_db._conn.close()

    # -------------------------------------------------------------
    # STEP 4: Set New Authoritative Download Directory in Settings
    # -------------------------------------------------------------
    print("\n--- STEP 4: Setting New Authoritative Download Directory ---")
    settings.set("download.output_dir", AUTHORITATIVE_DOWNLOAD_DIR)
    settings.set("download.download_dir", AUTHORITATIVE_DOWNLOAD_DIR)
    settings.save()
    print("Saved download.output_dir and download.download_dir to settings.")

    # -------------------------------------------------------------
    # STEP 5: Verify Settings Persistence After Reload
    # -------------------------------------------------------------
    print("\n--- STEP 5: Verify Settings Persistence After Reload ---")
    fresh_settings = Settings(config_file=settings.config_file)
    fresh_settings.load()
    
    read_output_dir = fresh_settings.get("download.output_dir")
    read_download_dir = fresh_settings.get("download.download_dir")
    read_output_dir_prop = fresh_settings.output_dir
    read_download_dir_prop = fresh_settings.download_dir
    
    print(f"Reloaded download.output_dir: {read_output_dir}")
    print(f"Reloaded download.download_dir: {read_download_dir}")
    print(f"Reloaded output_dir property: {read_output_dir_prop}")
    print(f"Reloaded download_dir property: {read_download_dir_prop}")

    assert read_output_dir == AUTHORITATIVE_DOWNLOAD_DIR, f"Mismatch: {read_output_dir} != {AUTHORITATIVE_DOWNLOAD_DIR}"
    assert read_download_dir == AUTHORITATIVE_DOWNLOAD_DIR, f"Mismatch: {read_download_dir} != {AUTHORITATIVE_DOWNLOAD_DIR}"
    assert str(read_output_dir_prop) == AUTHORITATIVE_DOWNLOAD_DIR, f"Mismatch: {read_output_dir_prop}"
    assert str(read_download_dir_prop) == AUTHORITATIVE_DOWNLOAD_DIR, f"Mismatch: {read_download_dir_prop}"

    # Verify other settings remain untouched
    max_workers = fresh_settings.get("download.max_workers")
    pref_quality = fresh_settings.get("download.preferred_quality")
    concurrent = fresh_settings.get("download.concurrent_enabled")
    retries = fresh_settings.get("download.retries")
    sources = fresh_settings.get("sources")
    library_cfg = fresh_settings.get("library")

    print("\nVerifying unchanged settings:")
    print(f"  max_workers: {max_workers} (expected: 4)")
    print(f"  preferred_quality: {pref_quality} (expected: 320)")
    print(f"  concurrent_enabled: {concurrent} (expected: True)")
    print(f"  retries: {retries} (expected: 3)")
    print(f"  sources configured: {list(sources.keys())}")
    print(f"  library enabled: {library_cfg.get('enabled')}")

    assert max_workers == 4
    assert pref_quality == 320
    assert concurrent is True
    assert retries == 3
    assert len(sources) >= 4

    # -------------------------------------------------------------
    # STEP 6: Verify FastAPI Settings Endpoint & Validation
    # -------------------------------------------------------------
    print("\n--- STEP 6: Verify Backend API via TestClient ---")
    from fastapi.testclient import TestClient
    from api.app import create_app
    from api.deps import get_settings

    app = create_app()
    client = TestClient(app)

    # Test GET /api/settings
    resp = client.get("/api/settings")
    assert resp.status_code == 200, f"GET /api/settings failed: {resp.text}"
    settings_data = resp.json()["data"]
    print("Backend GET /api/settings response:")
    print(f"  output_dir: {settings_data['download']['output_dir']}")
    print(f"  download_dir: {settings_data['download']['download_dir']}")
    print(f"  max_workers: {settings_data['download']['max_workers']}")
    print(f"  preferred_quality: {settings_data['download']['preferred_quality']}")
    assert settings_data["download"]["output_dir"] == AUTHORITATIVE_DOWNLOAD_DIR
    assert settings_data["download"]["download_dir"] == AUTHORITATIVE_DOWNLOAD_DIR

    # Test POST /api/settings/validate-path
    val_resp = client.post("/api/settings/validate-path", json={"path": AUTHORITATIVE_DOWNLOAD_DIR})
    assert val_resp.status_code == 200, f"Validate path failed: {val_resp.text}"
    val_data = val_resp.json()["data"]
    print("Backend POST /api/settings/validate-path response:")
    print(f"  is_valid: {val_data['is_valid']}")
    print(f"  message: {val_data['message']}")
    print(f"  resolved_path: {val_data['resolved_path']}")
    assert val_data["is_valid"] is True

    # -------------------------------------------------------------
    # STEP 7: Filesystem Integrity Verification
    # -------------------------------------------------------------
    print("\n--- STEP 7: Filesystem Integrity Verification ---")
    if songs_dir.exists():
        songs_final_count = len(list(songs_dir.rglob("*.mp3")))
        print(f"Safety verification: {USER_EXISTING_SONGS_DIR} count before={songs_initial_count}, after={songs_final_count}")
        assert songs_final_count == songs_initial_count, "ERROR: Files in Songs dir were altered!"

    # Verify old downloads has no audio files
    old_audio_left = list(OLD_PROJECT_DOWNLOADS_DIR.rglob("*.mp3")) + list(OLD_PROJECT_DOWNLOADS_DIR.rglob("*.webm")) + list(OLD_PROJECT_DOWNLOADS_DIR.rglob("*.m4a"))
    print(f"Audio files remaining in old downloads: {len(old_audio_left)}")
    assert len(old_audio_left) == 0, f"Expected 0 audio files, found {len(old_audio_left)}"

    print("\n" + "=" * 70)
    print("STORAGE RESET AND VERIFICATION COMPLETED SUCCESSFULLY!")
    print("=" * 70)
    return True

if __name__ == "__main__":
    success = execute_reset()
    sys.exit(0 if success else 1)
