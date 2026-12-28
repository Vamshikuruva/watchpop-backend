from app.db.database import get_conn


def recommended_by(friend: str, metadata: dict) -> bool:
    if not metadata or not metadata.get("friends_recommended"):
        return False

    friends = [
        f.strip().lower()
        for f in metadata["friends_recommended"].split(",")
    ]

    return friend.lower() in friends


def metadata_contains(value: str, metadata_value: str) -> bool:
    if not metadata_value:
        return False

    items = [
        v.strip().lower()
        for v in metadata_value.split(",")
    ]

    return value.lower() in items


def list_songs(
    user_id: str,
    listened: bool | None = None,
    friends_recommended: str | None = None,
    my_tags: str | None = None,
    sort_by: str | None = None,
    order: str = "asc",
    limit: int = 20
):
    query = """
        SELECT track_id, title, artist, album, year, image_url,
               preview_url, listened, friends_recommended, my_tags,
               rating, created_at
        FROM songs
        WHERE user_id = %s
    """
    params: list = [user_id]

    if listened is not None:
        query += " AND listened = %s"
        params.append(listened)

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            rows = cur.fetchall()

    # Friend filter
    if friends_recommended:
        query_friends = [
            f.strip().lower()
            for f in friends_recommended.split(",")
        ]
        rows = [
            row for row in rows
            if any(recommended_by(friend, row) for friend in query_friends)
        ]

    # Tag filter
    if my_tags:
        query_tags = [
            t.strip().lower()
            for t in my_tags.split(",")
        ]
        rows = [
            row for row in rows
            if any(
                metadata_contains(tag, row.get("my_tags", ""))
                for tag in query_tags
            )
        ]

    songs = [
        {
            "track_id": row.get("track_id"),
            "title": row.get("title"),
            "artist": row.get("artist"),
            "album": row.get("album"),
            "year": int(row["year"]) if row.get("year") else None,
            "image_url": row.get("image_url"),
            "preview_url": row.get("preview_url"),
            "listened": row.get("listened"),
            "friends_recommended": row.get("friends_recommended"),
            "my_tags": row.get("my_tags"),
            "rating": row.get("rating"),
            "created_at": row.get("created_at"),
        }
        for row in rows
    ]

    # Sorting (Python-side to match previous behavior)
    if sort_by:
        reverse = order == "desc"
        songs.sort(
            key=lambda s: (s.get(sort_by) is None, s.get(sort_by)),
            reverse=reverse
        )

    return songs[:limit]
