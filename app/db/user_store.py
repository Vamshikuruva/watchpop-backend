import uuid
from typing import Optional
from app.db.database import get_conn


def get_user_by_email(email: str) -> Optional[dict]:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, email, provider, password_hash, name
                FROM users
                WHERE email = %s
                LIMIT 1
                """,
                (email,),
            )
            row = cur.fetchone()
    return dict(row) if row else None


def get_user_by_id(user_id: str) -> Optional[dict]:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, email, provider, password_hash, name
                FROM users
                WHERE id = %s
                LIMIT 1
                """,
                (user_id,),
            )
            row = cur.fetchone()
    return dict(row) if row else None


def create_user(email, provider, password_hash=None, name=None):
    if get_user_by_email(email):
        raise ValueError("User with this email already exists")

    user_id = str(uuid.uuid4())

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO users (id, email, provider, password_hash, name)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (user_id, email, provider, password_hash, name),
            )
        conn.commit()

    return {
        "id": user_id,
        "email": email,
        "provider": provider,
        "password_hash": password_hash,
        "name": name,
    }


def get_or_create_google_user(email, name):
    user = get_user_by_email(email)
    if user:
        return user
    return create_user(email=email, provider="google", name=name)
