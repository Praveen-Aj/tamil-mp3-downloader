import csv
import ast
import sqlite3

corpus_path = "data/reference/tamil-songs-corpus/tamil_songs_corpus.csv"
movies = []
with open(corpus_path, "r", encoding="utf-8") as f:
    reader = csv.reader(f)
    next(reader)
    for row in reader:
        if row:
            try:
                data = ast.literal_eval(row[0])
                movies.append(data)
            except Exception as e:
                pass

print(f"Total movies in corpus: {len(movies)}")

# Let's inspect classic movies and songs in corpus
classic_keys = [
    "nayagan", "baasha", "baashha", "annamalai", "padayappa", "muthu", "indian",
    "kadhal desam", "iruvar", "jeans", "mudhalvan", "thevar magan", "sindhu bhairavi",
    "kizhakku cheemayile", "karuthamma", "duet", "mahanadhi", "michael madana kama rajan",
    "gentleman", "chinna thambi", "ejamaan", "rickshaw mama", "walter vetrivel", "anbe sivam",
    "saamy", "dhool", "ghilli", "kaakha kaakha", "autograph", "run"
]

classic_corpus_songs = []
for m in movies:
    name = m.get("movie_name_eng", "").strip()
    year = m.get("year", "").strip()
    music = m.get("music", "").strip()
    for k in classic_keys:
        if k in name.lower():
            for s in m.get("movie_song", []):
                stitle = s.get("song_title", "").split("(")[0].strip()
                singers = s.get("song_singers", "").strip()
                if not singers:
                    singers = music
                classic_corpus_songs.append({
                    "movie": name,
                    "year": year,
                    "composer": music,
                    "title": stitle,
                    "singers": singers
                })

print(f"Found {len(classic_corpus_songs)} classic songs from corpus matching classic movies.")
for s in classic_corpus_songs[:25]:
    print(f"{s['movie']} ({s['year']}) - {s['title']} | {s['singers']} | {s['composer']}")
