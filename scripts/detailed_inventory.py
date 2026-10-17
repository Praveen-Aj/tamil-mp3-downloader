"""
Detailed Inventory and Audio File Audit Script for Tamil MP3 Downloader.
Strictly Read-Only: Calculates SHA-256 hashes, inspects audio headers/metadata via mutagen,
cross-checks databases, and outputs structured classification data.
"""

import os
import sys
import hashlib
import json
import zipfile
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from collections import defaultdict

# Optional Mutagen
try:
    import mutagen
    from mutagen.mp3 import MP3
    from mutagen.id3 import ID3
    HAVE_MUTAGEN = True
except ImportError:
    HAVE_MUTAGEN = False

AUDIO_EXTENSIONS = {".mp3", ".webm", ".m4a", ".wav", ".flac", ".ogg", ".aac", ".opus"}

def get_sha256(filepath: Path) -> str:
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def get_audio_metadata(filepath: Path):
    res = {
        "container": filepath.suffix.lower().lstrip("."),
        "codec": "Unknown",
        "bitrate_bps": None,
        "sample_rate_hz": None,
        "duration_sec": None,
        "channels": None
    }
    if not HAVE_MUTAGEN:
        return res
    try:
        mf = mutagen.File(str(filepath))
        if mf is not None and mf.info is not None:
            res["duration_sec"] = round(getattr(mf.info, "length", 0.0), 3)
            res["channels"] = getattr(mf.info, "channels", None)
            res["sample_rate_hz"] = getattr(mf.info, "sample_rate", None)
            bitrate = getattr(mf.info, "bitrate", None)
            if bitrate:
                res["bitrate_bps"] = bitrate
            
            # Codec detection
            ext = filepath.suffix.lower()
            if ext == ".mp3":
                res["codec"] = "MPEG-1 Layer 3 (MP3)"
                res["container"] = "MP3 / ID3"
            elif ext == ".webm":
                res["codec"] = getattr(mf.info, "codec", "Opus")
                res["container"] = "WebM"
            elif ext == ".m4a" or ext == ".aac":
                res["codec"] = "AAC"
                res["container"] = "MP4 / AAC"
            elif ext == ".flac":
                res["codec"] = "FLAC"
                res["container"] = "FLAC"
            elif ext == ".ogg" or ext == ".opus":
                res["codec"] = "Ogg Opus/Vorbis"
                res["container"] = "Ogg"
    except Exception as e:
        res["codec_error"] = str(e)
    return res

def run():
    print("Starting Detailed Filesystem & Audio Inventory...")
    appdata_db_path = Path(r"C:\Users\Praveen\AppData\Roaming\tamil-mp3-downloader\library.db")
    workspace_db_path = Path(os.getcwd()) / "library.db"
    
    # 1. Read DB references
    db_songs = {}
    if appdata_db_path.exists():
        conn = sqlite3.connect(appdata_db_path)
        c = conn.cursor()
        c.execute("SELECT id, title, artist, album, state, quality_kbps, file_path, file_size_bytes FROM songs")
        for r in c.fetchall():
            db_songs[r[0]] = {
                "id": r[0], "title": r[1], "artist": r[2], "album": r[3],
                "state": r[4], "quality_kbps": r[5], "file_path": r[6], "file_size_bytes": r[7],
                "db_source": "AppData"
            }
        conn.close()

    # Invert mapping: normalized path -> song info
    path_to_db_song = {}
    for sid, s in db_songs.items():
        if s["file_path"]:
            norm_p = os.path.normcase(os.path.abspath(s["file_path"]))
            path_to_db_song[norm_p] = s

    # 2. Check Authoritative Dir
    auth_dir = Path(r"C:\Users\Praveen\Downloads\Songs New")
    auth_files = []
    auth_audio_files = []
    auth_audio_size = 0
    auth_total_size = 0
    auth_exts = defaultdict(int)

    if auth_dir.exists():
        for root, dirs, files in os.walk(auth_dir):
            for f in files:
                p = Path(root) / f
                sz = p.stat().st_size
                auth_files.append(p)
                auth_total_size += sz
                ext = p.suffix.lower()
                auth_exts[ext] += 1
                if ext in AUDIO_EXTENSIONS:
                    auth_audio_files.append(p)
                    auth_audio_size += sz

    # 3. Discover Audio Files Across All Relevant Locations
    locations_to_scan = [
        ("Authoritative Songs New", auth_dir),
        ("Legacy Songs Directory", Path(r"C:\Users\Praveen\Downloads\Songs")),
        ("Project Repo Root", Path(os.getcwd())),
    ]

    all_discovered_files = []
    seen_paths = set()

    for loc_name, root_dir in locations_to_scan:
        if not root_dir.exists():
            continue
        for root, dirs, files in os.walk(root_dir):
            # Skip VCS, node_modules, and python venv
            dirs[:] = [d for d in dirs if d not in [".git", "node_modules", ".venv", ".pytest_cache"]]
            for f in files:
                p = Path(root) / f
                if p.suffix.lower() in AUDIO_EXTENSIONS:
                    abs_p = p.resolve()
                    if abs_p not in seen_paths:
                        seen_paths.add(abs_p)
                        all_discovered_files.append((loc_name, abs_p))

    # Also inspect V5 zip archive to see what's inside
    v5_zip_path = Path(os.getcwd()) / "backup" / "v5_final_full_project_backup.zip"
    v5_zip_audio_entries = []
    if v5_zip_path.exists():
        try:
            with zipfile.ZipFile(v5_zip_path, 'r') as zf:
                for zinfo in zf.infolist():
                    ext = os.path.splitext(zinfo.filename)[1].lower()
                    if ext in AUDIO_EXTENSIONS:
                        v5_zip_audio_entries.append((zinfo.filename, zinfo.file_size))
        except Exception as e:
            print(f"Error reading V5 zip: {e}")

    # Process discovered files
    results = []
    hash_to_files = defaultdict(list)
    title_to_files = defaultdict(list)

    for loc_name, path in all_discovered_files:
        st = path.stat()
        sz = st.st_size
        mtime = datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat()
        sha256 = get_sha256(path)
        meta = get_audio_metadata(path)
        norm_p = os.path.normcase(str(path))

        db_ref = path_to_db_song.get(norm_p)
        is_in_auth_dir = auth_dir in path.parents or path.parent == auth_dir

        # Classification
        # A. CURRENT_LIBRARY_FILE: File belongs to current canonical library and is referenced by DB
        # B. CURRENT_DOWNLOAD_DIR_UNTRACKED: File inside Songs New but not referenced by DB
        # C. LEGACY_APPLICATION_FILE: Older version of application (e.g. C:\Users\Praveen\Downloads\Songs)
        # D. TEST_ARTIFACT: Created by automated tests or dev tooling (e.g. tmp_visual_validation, downloads/Track - Aasai Varame.mp3 from test_api_settings_crud)
        # E. V5_BACKUP_OR_ARCHIVE: Part of V5 backup/archive (e.g. archive/v5-final, backup/, audit_v5_*)
        # F. UNKNOWN: Cannot establish ownership

        classification = "UNKNOWN"
        if is_in_auth_dir:
            if db_ref and db_ref.get("state") == "OWNED":
                classification = "CURRENT_LIBRARY_FILE"
            else:
                classification = "CURRENT_DOWNLOAD_DIR_UNTRACKED"
        elif "archive" in str(path).lower() or "backup" in str(path).lower() or "audit_v5" in str(path).lower():
            classification = "V5_BACKUP_OR_ARCHIVE"
        elif "tmp_visual_validation" in str(path).lower() or "test" in str(path).lower():
            classification = "TEST_ARTIFACT"
        elif path.parent.resolve() == (Path(os.getcwd()) / "downloads").resolve():
            # Special attention: Track - Aasai Varame.mp3 created during test_api_settings_crud / download test
            if db_ref:
                classification = "CURRENT_LIBRARY_FILE"  # Referenced by DB currently
            else:
                classification = "TEST_ARTIFACT"
        elif Path(r"C:\Users\Praveen\Downloads\Songs") in path.parents or path.parent == Path(r"C:\Users\Praveen\Downloads\Songs"):
            classification = "LEGACY_APPLICATION_FILE"
        else:
            if db_ref:
                classification = "CURRENT_LIBRARY_FILE"
            else:
                classification = "UNKNOWN"

        record = {
            "path": str(path),
            "filename": path.name,
            "ext": path.suffix.lower(),
            "size": sz,
            "mtime": mtime,
            "sha256": sha256,
            "container": meta.get("container"),
            "codec": meta.get("codec"),
            "bitrate_bps": meta.get("bitrate_bps"),
            "sample_rate_hz": meta.get("sample_rate_hz"),
            "duration_sec": meta.get("duration_sec"),
            "channels": meta.get("channels"),
            "is_in_auth_dir": is_in_auth_dir,
            "db_ref": db_ref,
            "classification": classification,
            "loc_name": loc_name
        }
        results.append(record)
        hash_to_files[sha256].append(record)

    # Save full inventory JSON
    out_dir = Path("docs/audits/download-filesystem-inventory")
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "inventory_raw.json", "w", encoding="utf-8") as f:
        json.dump({
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "auth_dir_stats": {
                "total_files": len(auth_files),
                "total_size": auth_total_size,
                "total_audio_files": len(auth_audio_files),
                "total_audio_size": auth_audio_size,
                "extensions": dict(auth_exts),
            },
            "v5_zip_audio_entries_count": len(v5_zip_audio_entries),
            "total_discovered_audio_files": len(results),
            "records": results
        }, f, indent=2)

    print(f"Inventory completed: {len(results)} files cataloged.")
    return results, auth_files, auth_audio_files, auth_exts, auth_total_size, auth_audio_size, v5_zip_audio_entries, db_songs

if __name__ == "__main__":
    run()
