import os
import sqlite3
import csv
import ast
from pathlib import Path

db_path = Path(os.path.expandvars(r'%APPDATA%\tamil-mp3-downloader\library.db'))
conn = sqlite3.connect(str(db_path))
c = conn.cursor()

# 1. Load corpus movie names
corpus_path = "data/reference/tamil-songs-corpus/tamil_songs_corpus.csv"
corpus_movies = set()
with open(corpus_path, "r", encoding="utf-8") as f:
    reader = csv.reader(f)
    next(reader)
    for row in reader:
        if row:
            try:
                data = ast.literal_eval(row[0])
                name = data.get("movie_name_eng", "").strip().lower()
                if name:
                    corpus_movies.add(name)
            except Exception:
                pass

print(f"Corpus movies loaded: {len(corpus_movies)}")

# 2. Query all movies in DB
c.execute("SELECT id, title, title_normalized, year, track_count FROM movies ORDER BY id")
all_db_movies = c.fetchall()
print(f"Total DB movies: {len(all_db_movies)}")

in_corpus = 0
not_in_corpus = []

for m in all_db_movies:
    mid, title, norm, year, tc = m
    norm_clean = norm.replace("-", " ").replace("_", " ").strip().lower()
    if norm_clean in corpus_movies or title.lower() in corpus_movies:
        in_corpus += 1
    else:
        not_in_corpus.append(m)

print(f"Movies in corpus: {in_corpus}")
print(f"Movies not in corpus: {len(not_in_corpus)}")

print("\nSample movies not in corpus:")
for m in not_in_corpus[:50]:
    print(f"ID {m[0]:4d} | {m[1]} ({m[3]}) - Tracks: {m[4]}")

conn.close()
