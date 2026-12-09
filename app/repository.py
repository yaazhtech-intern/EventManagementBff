import os
import sqlite3
from datetime import datetime, timezone


def _get_connection() -> sqlite3.Connection:
    db_path = os.getenv("AUTH_DB_PATH", "users.db")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create the portal_users table if it does not already exist."""
    with _get_connection() as conn:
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


def create_user(full_name: str, email: str, password_hash: str, role: str) -> dict:
    """Insert a new user and return the saved user record."""
    created_at = datetime.now(timezone.utc).isoformat()
    with _get_connection() as conn:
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
    """Find a user by email (includes password_hash for login check)."""
    with _get_connection() as conn:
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
    """Find public user details by user ID."""
    with _get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, full_name, email, role, created_at
            FROM portal_users
            WHERE id = ?
            """,
            (user_id,),
        ).fetchone()
    return dict(row) if row else None
