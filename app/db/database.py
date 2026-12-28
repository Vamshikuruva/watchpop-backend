import os
from contextlib import contextmanager
import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


def _get_database_url() -> str:
    url = DATABASE_URL or os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "DATABASE_URL environment variable is not set. "
            "Add your Neon Postgres connection string to Render environment variables or a local .env file."
        )
    # Render/Neon sometimes provide postgres:// which psycopg v3 prefers as postgresql://
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    return url


@contextmanager
def get_conn():
    with psycopg.connect(_get_database_url(), row_factory=dict_row) as conn:
        yield conn


def init_db() -> None:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT UNIQUE NOT NULL,
                    provider TEXT NOT NULL,
                    password_hash TEXT,
                    name TEXT,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                );

                CREATE TABLE IF NOT EXISTS movies (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    imdb_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    year TEXT,
                    genre TEXT,
                    director TEXT,
                    type TEXT NOT NULL DEFAULT 'movie',
                    friends_recommended TEXT NOT NULL DEFAULT '',
                    my_tags TEXT NOT NULL DEFAULT '',
                    watched BOOLEAN NOT NULL DEFAULT FALSE,
                    rating INTEGER,
                    image_url TEXT,
                    created_at TEXT NOT NULL,
                    UNIQUE (user_id, imdb_id)
                );

                CREATE INDEX IF NOT EXISTS idx_movies_user_id ON movies(user_id);

                CREATE TABLE IF NOT EXISTS songs (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    track_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    artist TEXT,
                    album TEXT,
                    year TEXT,
                    type TEXT NOT NULL DEFAULT 'song',
                    source TEXT,
                    friends_recommended TEXT NOT NULL DEFAULT '',
                    my_tags TEXT NOT NULL DEFAULT '',
                    listened BOOLEAN NOT NULL DEFAULT FALSE,
                    rating INTEGER,
                    image_url TEXT,
                    preview_url TEXT,
                    created_at TEXT NOT NULL,
                    UNIQUE (user_id, track_id)
                );

                CREATE INDEX IF NOT EXISTS idx_songs_user_id ON songs(user_id);
                """
            )
        conn.commit()
