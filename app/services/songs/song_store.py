from datetime import datetime
from app.db.database import get_conn
import requests

ITUNES_LOOKUP_URL = "https://itunes.apple.com/lookup"


def fetch_song_details(track_id: str):
    params = {
        "id": track_id,
        "entity": "song"
    }

    res = requests.get(ITUNES_LOOKUP_URL, params=params)
    res.raise_for_status()

    results = res.json().get("results", [])

    if not results:
        return None

    track = results[0]

    return {
        "track_id": str(track["trackId"]),
        "title": track["trackName"],
        "artist": track["artistName"],
        "album": track.get("collectionName"),
        "year": track.get("releaseDate", "")[:4],
        "image_url": track.get("artworkUrl100"),
        "preview_url": track.get("previewUrl"),
        "source": "itunes"
    }


def add_song_to_list(user_id: str, request):
    track_id = request.track_id
    song_id = f"{user_id}:{track_id}"

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM songs WHERE id = %s",
                (song_id,),
            )
            if cur.fetchone():
                return {
                    "message": "Song already exists",
                    "track_id": track_id
                }

    song = fetch_song_details(track_id)
    if not song:
        raise ValueError("Song not found via iTunes lookup")

    friends_recommended_str = (
        ",".join(t.lower() for t in request.friends_recommended)
        if request.friends_recommended
        else ""
    )
    created_at = datetime.utcnow().isoformat()

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO songs (
                    id, user_id, track_id, title, artist, album, year,
                    type, source, friends_recommended, my_tags,
                    listened, rating, image_url, preview_url, created_at
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s, %s, %s
                )
                ON CONFLICT (id) DO NOTHING
                """,
                (
                    song_id,
                    user_id,
                    track_id,
                    song["title"],
                    song["artist"],
                    song["album"],
                    song["year"],
                    "song",
                    song["source"],
                    friends_recommended_str,
                    "",
                    bool(request.listened),
                    request.rating,
                    song["image_url"],
                    song["preview_url"],
                    created_at,
                ),
            )
        conn.commit()

    return {
        "message": "Song added successfully",
        "track_id": track_id,
        "title": song["title"]
    }
