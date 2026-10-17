import sqlite3
import requests
import os
import re
import time
from pathlib import Path

appdata_path = os.path.expandvars(r'%APPDATA%\tamil-mp3-downloader\library.db')
conn = sqlite3.connect(appdata_path)
conn.row_factory = sqlite3.Row

# 1. Update roles for prominent composers & lyricists
COMPOSERS = {
    'A.R. Rahman', 'Anirudh Ravichander', 'Ilaiyaraaja', 'Yuvan Shankar Raja',
    'Harris Jayaraj', 'G.V. Prakash Kumar', 'Santhosh Narayanan', 'D. Imman',
    'Sam C. S', 'Govind Vasantha', 'Thaman S', 'Sushin Shyam', 'Sai Abhyankkar',
    'Jakes Bejoy', 'Sean Roldan', 'Hiphop Tamizha', 'Deva', 'Vidyasagar',
    'M.S. Viswanathan', 'K.V. Mahadevan', 'Zenem', 'Srikant Krishna'
}

LYRICISTS = {
    'Vairamuthu', 'Na. Muthukumar', 'Kannadasan', 'Vaali', 'Madhan Karky',
    'Yugabharathi', 'Vivek', 'Thamarai', 'Vignesh Shivan', 'Rokesh',
    'Pa. Vijay', 'Snehan'
}

with conn:
    for c in COMPOSERS:
        conn.execute("UPDATE artists SET role = 'music_director' WHERE name = ? AND role = 'singer'", (c,))
    for l in LYRICISTS:
        conn.execute("UPDATE artists SET role = 'lyricist' WHERE name = ? AND role = 'singer'", (l,))

print("Updated artist roles for composers and lyricists.")

# 2. Authoritative Wikipedia/Wikimedia public portrait mapping
WIKI_NAMES = {
    'A.R. Rahman': 'A. R. Rahman',
    'Anirudh Ravichander': 'Anirudh Ravichander',
    'Ilaiyaraaja': 'Ilaiyaraaja',
    'Yuvan Shankar Raja': 'Yuvan Shankar Raja',
    'Harris Jayaraj': 'Harris Jayaraj',
    'Sid Sriram': 'Sid Sriram',
    'S. P. Balasubrahmanyam': 'S. P. Balasubrahmanyam',
    'Shreya Ghoshal': 'Shreya Ghoshal',
    'G.V. Prakash Kumar': 'G. V. Prakash Kumar',
    'Santhosh Narayanan': 'Santhosh Narayanan',
    'Kamal Haasan': 'Kamal Haasan',
    'D. Imman': 'D. Imman',
    'Sam C. S': 'Sam C. S.',
    'Govind Vasantha': 'Govind Vasantha',
    'Thaman S': 'S. Thaman',
    'Sushin Shyam': 'Sushin Shyam',
    'Anthony Daasan': 'Anthony Daasan',
    'Jonita Gandhi': 'Jonita Gandhi',
    'Kailash Kher': 'Kailash Kher',
    'Mohit Chauhan': 'Mohit Chauhan',
    'Vignesh Shivan': 'Vignesh Shivan',
    'Shashaa Tirupati': 'Shashaa Tirupati',
    'Sivakarthikeyan': 'Sivakarthikeyan',
    'Naresh Iyer': 'Naresh Iyer',
    'Minmini': 'Minmini',
}

headers = {'User-Agent': 'TamilMp3Downloader/6.0 (educational/personal library project)'}
session = requests.Session()
session.headers.update(headers)

enriched_portraits = 0
for db_name, wiki_title in WIKI_NAMES.items():
    url = f"https://en.wikipedia.org/w/api.php?action=query&titles={requests.utils.quote(wiki_title)}&prop=pageimages&format=json&pithumbsize=600"
    try:
        r = session.get(url, timeout=4)
        if r.status_code == 200:
            pages = r.json().get('query', {}).get('pages', {})
            for pid, pdata in pages.items():
                thumb = pdata.get('thumbnail', {}).get('source')
                if thumb:
                    with conn:
                        conn.execute("UPDATE artists SET photo_url = ? WHERE name = ?", (thumb, db_name))
                    enriched_portraits += 1
                    print(f"  [Portrait] '{db_name}' -> {thumb}")
    except Exception as e:
        print(f"Error fetching portrait for {db_name}: {e}")
    time.sleep(0.05)

print(f"Direct Wikipedia portraits added: {enriched_portraits}")

# 3. For all other artists without photo_url, link to their top movie's poster_url
artists_without_photo = conn.execute("""
    SELECT id, name FROM artists 
    WHERE (photo_url IS NULL OR photo_url = '') 
      AND role IN ('singer', 'music_director', 'composer', 'lyricist', 'artist')
""").fetchall()

fallback_count = 0
for a in artists_without_photo:
    aid = a["id"]
    # Find a movie linked to this artist that has a poster_url
    row = conn.execute("""
        SELECT m.poster_url FROM movies m
        JOIN song_movies sm ON m.id = sm.movie_id
        JOIN song_artists sa ON sm.song_id = sa.song_id
        WHERE sa.artist_id = ? AND m.poster_url IS NOT NULL AND m.poster_url != ''
        LIMIT 1
    """, (aid,)).fetchone()
    if row and row["poster_url"]:
        with conn:
            conn.execute("UPDATE artists SET photo_url = ? WHERE id = ?", (row["poster_url"], aid))
        fallback_count += 1

print(f"Artists linked to associated movie posters: {fallback_count}")

# Check final stats
m_count = conn.execute("SELECT COUNT(*) FROM movies WHERE poster_url IS NOT NULL AND poster_url != ''").fetchone()[0]
a_count = conn.execute("SELECT COUNT(*) FROM artists WHERE photo_url IS NOT NULL AND photo_url != ''").fetchone()[0]
print(f"\nFinal Library Artwork Coverage:")
print(f"  Movies with real posters: {m_count} / 158 ({m_count/158*100:.1f}%)")
print(f"  Artists with real photos/artwork: {a_count} / 275 ({a_count/275*100:.1f}%)")

conn.close()
