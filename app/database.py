import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Iterator

DB_PATH = os.getenv("AUTH_DB_PATH", "users.db")


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with row dictionary access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create the portal_users table if it does not exist."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS portal_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'attendee',
                created_at TEXT NOT NULL
            )
            """
        )


def create_user(
    full_name: str,
    email: str,
    password_hash: str,
    role: str,
) -> dict:
    """Insert a new user record and return the created user dictionary."""
    created_at = datetime.now(timezone.utc).isoformat()
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO portal_users (full_name, email, password_hash, role, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (full_name, email, password_hash, role, created_at),
        )
        user_id = cursor.lastrowid
    return {
        "id": user_id,
        "full_name": full_name,
        "email": email,
        "role": role,
        "created_at": created_at,
    }


def get_user_by_email(email: str) -> dict | None:
    """Fetch a user record including password hash by email."""
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, full_name, email, password_hash, role, created_at
            FROM portal_users
            WHERE email = ?
            """,
            (email,),
        ).fetchone()
    return dict(row) if row else None


def get_user_by_id(user_id: int) -> dict | None:
    """Fetch public user fields by primary key ID."""
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, full_name, email, role, created_at
            FROM portal_users
            WHERE id = ?
            """,
            (user_id,),
        ).fetchone()
    return dict(row) if row else None
