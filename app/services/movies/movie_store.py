import os
import requests
from datetime import datetime
from ...db.database import get_conn

OMDB_API_KEY = os.getenv("OMDB_API_KEY") or "7b6d1d87"
OMDB_URL = "https://www.omdbapi.com/"


def fetch_movie_details(imdb_id: str):
    params = {
        "apikey": OMDB_API_KEY,
        "i": imdb_id,
        "plot": "full"
    }

    res = requests.get(OMDB_URL, params=params)
    res.raise_for_status()

    data = res.json()
    if data.get("Response") == "False":
        raise ValueError(data.get("Error"))

    return data


def add_movie_to_watchlist(user_id: str, request):
    imdb_id = request.imdb_id
    movie_id = f"{user_id}:{imdb_id}"

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM movies WHERE id = %s",
                (movie_id,),
            )
            if cur.fetchone():
                return {
                    "message": "Movie already exists in watchlist",
                    "imdb_id": imdb_id
                }

    movie = fetch_movie_details(imdb_id)

    friends_recommended_str = ",".join(
        t.lower() for t in request.friends_recommended
    ) or ""
    image_url = movie.get("Poster") if movie.get("Poster") != "N/A" else None
    created_at = datetime.utcnow().isoformat()

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO movies (
                    id, user_id, imdb_id, title, year, genre, director,
                    type, friends_recommended, my_tags, watched, rating,
                    image_url, created_at
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s
                )
                ON CONFLICT (id) DO NOTHING
                """,
                (
                    movie_id,
                    user_id,
                    imdb_id,
                    movie["Title"],
                    movie.get("Year"),
                    movie.get("Genre"),
                    movie.get("Director"),
                    "movie",
                    friends_recommended_str,
                    "",
                    bool(request.watched),
                    request.rating,
                    image_url,
                    created_at,
                ),
            )
        conn.commit()

    return {
        "message": "Movie added successfully",
        "imdb_id": imdb_id,
        "title": movie["Title"]
    }
