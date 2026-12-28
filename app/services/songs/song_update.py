from app.db.database import get_conn


def update_song(user_id: str, track_id: str, request):
    song_id = f"{user_id}:{track_id}"

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT user_id, listened, rating, my_tags FROM songs WHERE id = %s",
                (song_id,),
            )
            row = cur.fetchone()

            if not row:
                raise ValueError("Song not found")

            if row["user_id"] != user_id:
                raise ValueError("Unauthorized to update this song")

            listened = request.listened if request.listened is not None else row["listened"]
            rating = request.rating if request.rating is not None else row["rating"]
            my_tags = (
                ",".join(t.lower() for t in request.my_tags)
                if request.my_tags is not None
                else row["my_tags"]
            )

            cur.execute(
                """
                UPDATE songs
                SET listened = %s, rating = %s, my_tags = %s
                WHERE id = %s
                """,
                (listened, rating, my_tags, song_id),
            )
        conn.commit()

    return {
        "message": "Song updated successfully",
        "song_id": track_id
    }
