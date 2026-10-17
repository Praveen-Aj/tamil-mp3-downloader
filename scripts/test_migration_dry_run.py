import sys
import sqlite3
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config.settings import settings
from library.storage_manager import migrate_storage_to_canonical

def test_dry_run():
    db_path = settings.library_db_path
    base_dir = settings.output_dir
    print(f"Testing dry run on: {base_dir}")
    print(f"Database: {db_path}")

    conn = sqlite3.connect(str(db_path))
    res = migrate_storage_to_canonical(conn, base_dir, dry_run=True)
    conn.close()

    print("\n--- DRY RUN RESULTS ---")
    print(f"Total files discovered: {res['total_files_discovered']}")
    print(f"Successfully mapped: {res['successfully_mapped']}")
    print(f"Migrated count: {res['migrated_count']}")
    print(f"Already canonical: {res['already_canonical_count']}")
    print(f"Duplicates detected: {len(res['duplicates_detected'])}")
    print(f"Ambiguous unmapped: {len(res['ambiguous_unmapped'])}")
    print(f"Temporary artifacts removed: {len(res['temporary_artifacts_removed'])}")
    print(f"Files untouched: {len(res['files_untouched'])}")
    print(f"Errors: {len(res['errors'])}")

    print("\n--- SAMPLE MIGRATIONS (First 15) ---")
    for m in res['migrated'][:15]:
        print(f"FROM: {m['from']}\n  TO: {m['to']}\n")

    if res['ambiguous_unmapped']:
        print("\n--- AMBIGUOUS / UNMAPPED ---")
        for u in res['ambiguous_unmapped']:
            print(u)

if __name__ == "__main__":
    test_dry_run()
