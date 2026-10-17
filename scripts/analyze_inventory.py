import json
from collections import defaultdict
import re
import sqlite3
from pathlib import Path

with open('docs/audits/download-filesystem-inventory/inventory_raw.json') as f:
    data = json.load(f)

records = data['records']

# 1. Exact SHA-256 Duplicates
by_hash = defaultdict(list)
for r in records:
    by_hash[r['sha256']].append(r)

exact_dups = {h: flist for h, flist in by_hash.items() if len(flist) > 1}
print(f'Exact SHA-256 duplicate groups: {len(exact_dups)}')
for h, flist in exact_dups.items():
    print(f'  Hash {h[:16]}... ({len(flist)} files, {flist[0]["size"]} bytes):')
    for f in flist:
        print(f'    - {f["path"]}')

# 2. Same-song / normalized title duplicates
def norm(title):
    t = re.sub(r'\(.*?\)|\[.*?\]', '', title)
    t = re.sub(r'^(track\s*-\s*|\d+\s*-\s*)', '', t, flags=re.IGNORECASE)
    t = re.sub(r'[^a-zA-Z0-9]', '', t).lower()
    return t

by_norm = defaultdict(list)
for r in records:
    clean = norm(r['filename'])
    if clean:
        by_norm[clean].append(r)

same_song_groups = {k: flist for k, flist in by_norm.items() if len(flist) > 1}
print(f'\nSame-song normalized groups: {len(same_song_groups)}')
for k, flist in list(same_song_groups.items()):
    hashes = set(f['sha256'] for f in flist)
    exts = set(f['ext'] for f in flist)
    bitrates = set(f['bitrate_bps'] for f in flist)
    print(f'\n  Song key [{k}] ({len(flist)} files, {len(hashes)} distinct hashes, exts: {exts}, bitrates: {bitrates}):')
    for f in flist:
        print(f'    - [{f["classification"]}] {f["filename"]} ({f["size"]:,} bytes, {f["bitrate_bps"]} bps) in {f["loc_name"]}')

# 3. Special attention: Track - Aasai Varame.mp3
print('\n=== SPECIAL ATTENTION: Track - Aasai Varame.mp3 ===')
aasai = [r for r in records if 'aasai' in r['filename'].lower()]
for a in aasai:
    print('Found record:', json.dumps(a, indent=2))

# 4. Database Cross-Check
print('\n=== DATABASE CROSS-CHECK ===')
appdata_db = r'C:\Users\Praveen\AppData\Roaming\tamil-mp3-downloader\library.db'
conn = sqlite3.connect(appdata_db)
c = conn.cursor()
c.execute("SELECT id, title, state, file_path, file_size_bytes, quality_kbps FROM songs WHERE state='OWNED' OR (file_path IS NOT NULL AND file_path != '')")
owned_rows = c.fetchall()
conn.close()

db_owned_exists = []
db_owned_missing = []

for r in owned_rows:
    sid, title, state, fpath, fsize, q = r
    if fpath and Path(fpath).exists():
        db_owned_exists.append(r)
    else:
        db_owned_missing.append(r)

print(f'DB says OWNED + file exists: {len(db_owned_exists)}')
for r in db_owned_exists:
    print(f'  ID {r[0]}: {r[1]} -> {r[3]} ({r[4]} bytes, {r[5]} kbps)')

print(f'DB says OWNED + file missing: {len(db_owned_missing)}')
for r in db_owned_missing:
    print(f'  ID {r[0]}: {r[1]} -> {r[3]}')

untracked_in_auth = [r for r in records if r['is_in_auth_dir'] and not r['db_ref']]
print(f'File exists in Songs New + DB does not reference it: {len(untracked_in_auth)}')
for r in untracked_in_auth:
    print(f'  {r["path"]}')

untracked_everywhere = [r for r in records if not r['db_ref']]
print(f'File exists anywhere + DB does not reference it: {len(untracked_everywhere)}')

