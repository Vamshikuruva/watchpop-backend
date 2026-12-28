from app.db.database import get_conn


def update_movie(user_id: str, imdb_id: str, request):
    movie_id = f"{user_id}:{imdb_id}"

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT user_id, watched, rating, my_tags FROM movies WHERE id = %s",
                (movie_id,),
            )
            row = cur.fetchone()

            if not row:
                raise ValueError("Movie not found")

            if row["user_id"] != user_id:
                raise ValueError("Unauthorized")

            watched = request.watched if request.watched is not None else row["watched"]
            rating = request.rating if request.rating is not None else row["rating"]
            my_tags = request.my_tags if request.my_tags is not None else row["my_tags"]

            cur.execute(
                """
                UPDATE movies
                SET watched = %s, rating = %s, my_tags = %s
                WHERE id = %s
                """,
                (watched, rating, my_tags, movie_id),
            )
        conn.commit()

    return {
        "message": "Movie updated successfully",
        "imdb_id": imdb_id
    }
