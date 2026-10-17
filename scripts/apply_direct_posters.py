import sqlite3
import os

appdata_path = os.path.expandvars(r'%APPDATA%\tamil-mp3-downloader\library.db')
conn = sqlite3.connect(appdata_path)

DIRECT_MOVIE_POSTERS = {
    44: "https://upload.wikimedia.org/wikipedia/en/e/e8/Let%27s_Get_Married_%282023_film%29.jpg",
    193: "https://upload.wikimedia.org/wikipedia/en/f/fd/Pathu_Thala.jpg",
    194: "https://upload.wikimedia.org/wikipedia/en/2/22/Collage%2C_album_cover.jpg",
    195: "https://upload.wikimedia.org/wikipedia/en/5/57/Girls_like_You_cover.png",
    196: "https://upload.wikimedia.org/wikipedia/en/3/3e/Calvin_Harris_and_Dua_Lipa_One_Kiss.png",
    197: "https://upload.wikimedia.org/wikipedia/en/f/f6/Charlie_Puth_-_Nine_Track_Mind.png",
    199: "https://upload.wikimedia.org/wikipedia/en/e/e8/One_Direction_-_Four.png",
    202: "https://upload.wikimedia.org/wikipedia/en/9/9a/Bhediya_poster.jpg",
    207: "https://upload.wikimedia.org/wikipedia/en/4/4d/MyDearMelancholy_-_album_by_The_Weeknd.jpg",
    208: "https://upload.wikimedia.org/wikipedia/en/0/04/Arctic_Monkeys_-_AM.png",
    211: "https://upload.wikimedia.org/wikipedia/en/1/15/Yeh_jawani_hai_deewani.jpg",
    213: "https://upload.wikimedia.org/wikipedia/en/d/d2/Illuminate_%28Official_Album_Cover%29_by_Shawn_Mendes.png",
    216: "https://upload.wikimedia.org/wikipedia/en/f/f0/Devara_Part_1.jpg",
    212: "https://upload.wikimedia.org/wikipedia/en/5/50/It_Ain%27t_Me_cover.png",
    201: "https://upload.wikimedia.org/wikipedia/en/a/a2/Ap_Dhillon_Insane.jpg",
    206: "https://upload.wikimedia.org/wikipedia/en/a/a6/Excuses_AP_Dhillon.jpg",
    150: "https://upload.wikimedia.org/wikipedia/en/f/f8/Anuv_Jain_-_Jo_Tum_Mere_Ho.png",
    135: "https://upload.wikimedia.org/wikipedia/en/2/29/Karan_Aujla_-_Winning_Speech.png",
    16: "https://upload.wikimedia.org/wikipedia/en/thumb/d/d4/Anirudh_Ravichander_at_Audi_Ritz_Style_Awards_2017_%28cropped%29.jpg/600px-Anirudh.jpg",
    34: "https://upload.wikimedia.org/wikipedia/en/f/fd/Pathu_Thala.jpg",
    217: "https://upload.wikimedia.org/wikipedia/en/a/ab/Ilaiyaraaja_at_Merku_Thodarchi_Malai_Press_Meet_%28cropped%29.jpg"
}

with conn:
    for mid, url in DIRECT_MOVIE_POSTERS.items():
        conn.execute("UPDATE movies SET poster_url = ? WHERE id = ?", (url, mid))

print("Applied direct authoritative artwork matches to movies!")
conn.close()
