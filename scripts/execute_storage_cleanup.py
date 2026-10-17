"""
Execution script for Step 3 (Legacy Songs deletion) and Step 4 (Test Artifacts deletion).
Strictly verifies all safety invariants before deleting anything.
"""

import os
import shutil
import sqlite3
from pathlib import Path

def run_step_3_and_4():
    print("=" * 60)
    print("STEP 3: DELETE LEGACY MUSIC LIBRARY")
    print("=" * 60)
    
    legacy_dir = Path(r"C:\Users\Praveen\Downloads\Songs")
    auth_dir = Path(r"C:\Users\Praveen\Downloads\Songs New")
    appdata_db = Path(r"C:\Users\Praveen\AppData\Roaming\tamil-mp3-downloader\library.db")

    # Invariant 1: Path verification
    assert legacy_dir.resolve() == Path(r"C:\Users\Praveen\Downloads\Songs").resolve(), f"Path mismatch: {legacy_dir}"
    assert legacy_dir.resolve() != auth_dir.resolve(), "Path must not be authoritative dir!"
    assert legacy_dir.exists(), f"Legacy dir does not exist: {legacy_dir}"

    audio_exts = {".mp3", ".webm", ".m4a", ".wav", ".flac", ".ogg", ".aac"}
    all_files = []
    audio_files = []
    total_size = 0
    
    for root, dirs, files in os.walk(legacy_dir):
        for f in files:
            p = Path(root) / f
            all_files.append(p)
            total_size += p.stat().st_size
            if p.suffix.lower() in audio_exts:
                audio_files.append(p)

    print(f"Directory: {legacy_dir}")
    print(f"Total files: {len(all_files)}")
    print(f"Audio files: {len(audio_files)}")
    print(f"Total size: {total_size:,} bytes ({total_size / (1024*1024):.2f} MB)")

    # Invariant 2: Exactly 824 audio files
    assert len(audio_files) == 824, f"Expected 824 audio files, found {len(audio_files)}"

    # Invariant 3: Zero active DB references
    conn = sqlite3.connect(appdata_db)
    c = conn.cursor()
    # Add trailing backslash so we do NOT match 'Songs New'
    legacy_prefix = str(legacy_dir).rstrip("\\/") + "\\%"
    c.execute("SELECT count(id) FROM songs WHERE file_path LIKE ?", (legacy_prefix,))
    ref_count = c.fetchone()[0]
    conn.close()
    print(f"Active DB references to legacy dir ({legacy_prefix}): {ref_count}")
    assert ref_count == 0, f"Found {ref_count} references in active DB!"

    # Deletion of legacy files
    print("\nExecuting deletion of legacy contents in", legacy_dir)
    deleted_legacy_audio = 0
    deleted_legacy_other = 0
    deleted_legacy_bytes = 0

    for item in legacy_dir.iterdir():
        if item.is_file():
            sz = item.stat().st_size
            if item.suffix.lower() in audio_exts:
                deleted_legacy_audio += 1
            else:
                deleted_legacy_other += 1
            deleted_legacy_bytes += sz
            item.unlink()
        elif item.is_dir():
            for root, dirs, files in os.walk(item):
                for f in files:
                    p = Path(root) / f
                    sz = p.stat().st_size
                    if p.suffix.lower() in audio_exts:
                        deleted_legacy_audio += 1
                    else:
                        deleted_legacy_other += 1
                    deleted_legacy_bytes += sz
            shutil.rmtree(item)

    print(f"Legacy deletion complete.")
    print(f"  Audio files deleted: {deleted_legacy_audio}")
    print(f"  Other files deleted: {deleted_legacy_other}")
    print(f"  Bytes deleted: {deleted_legacy_bytes:,} ({deleted_legacy_bytes / (1024*1024):.2f} MB)")
    assert len(list(legacy_dir.iterdir())) == 0, "Legacy dir is not empty!"

    print("\n" + "=" * 60)
    print("STEP 4: DELETE TEST ARTIFACTS")
    print("=" * 60)
    
    test_artifact_dir = Path("tmp_visual_validation") / "downloads"
    named_test_files = [
        "Arabic Kuthu - Anirudh Ravichander.mp3",
        "Matta - Yuvan Shankar Raja.mp3",
        "Vaathi Coming - Anirudh.mp3",
    ]
    
    deleted_test_files = 0
    deleted_test_bytes = 0

    for fname in named_test_files:
        fpath = test_artifact_dir / fname
        if fpath.exists():
            sz = fpath.stat().st_size
            deleted_test_files += 1
            deleted_test_bytes += sz
            fpath.unlink()
            print(f"  Deleted test artifact: {fpath} ({sz:,} bytes)")
        else:
            print(f"  Test artifact already absent: {fpath}")

    print(f"Test artifacts deletion complete.")
    print(f"  Files deleted: {deleted_test_files}")
    print(f"  Bytes deleted: {deleted_test_bytes:,} ({deleted_test_bytes / 1024:.2f} KB)")

    return {
        "legacy_audio_deleted": deleted_legacy_audio,
        "legacy_other_deleted": deleted_legacy_other,
        "legacy_bytes_deleted": deleted_legacy_bytes,
        "test_files_deleted": deleted_test_files,
        "test_bytes_deleted": deleted_test_bytes,
    }

if __name__ == "__main__":
    run_step_3_and_4()
