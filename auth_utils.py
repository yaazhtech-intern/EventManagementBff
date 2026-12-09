import hashlib
import hmac
import os
import secrets
import smtplib
import sqlite3
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "users.db"
JWT_SECRET = os.environ.get("JWT_SECRET", "dev-only-secret-change-in-production-key")
JWT_ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 60
OTP_EXPIRE_MINUTES = 5
OTP_MAX_ATTEMPTS = 5
OTP_DEV_MODE = os.environ.get("OTP_DEV_MODE", "true").lower() == "true"

security = HTTPBearer()


def get_db() -> sqlite3.Connection:
    """Open a SQLite connection configured with dict-like row access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create the users and otp_codes tables if they do not already exist."""
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS otp_codes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                purpose TEXT NOT NULL,
                code_hash TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0,
                used INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against its stored bcrypt hash."""
    if not password_hash or not password_hash.startswith("$2"):
        return False
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def _hash_otp(email: str, purpose: str, code: str) -> str:
    msg = f"{email}:{purpose}:{code}".encode("utf-8")
    return hmac.new(JWT_SECRET.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def _deliver_otp(email: str, purpose: str, code: str) -> None:
    """Send OTP via SMTP when configured; otherwise log to console for local testing."""
    smtp_host = os.environ.get("SMTP_HOST")
    if smtp_host:
        smtp_port = int(os.environ.get("SMTP_PORT", "587"))
        smtp_user = os.environ.get("SMTP_USER", "")
        smtp_pass = os.environ.get("SMTP_PASS", "")
        sender = os.environ.get("SMTP_FROM", smtp_user or "no-reply@example.com")

        msg = EmailMessage()
        msg["Subject"] = f"Your {purpose} verification code: {code}"
        msg["From"] = sender
        msg["To"] = email
        msg.set_content(
            f"Your 6-digit {purpose} OTP is: {code}\nIt expires in {OTP_EXPIRE_MINUTES} minutes."
        )
        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
            server.starttls()
            if smtp_user:
                server.login(smtp_user, smtp_pass)
            server.send_message(msg)
        return

    print(f"[DEV OTP] purpose={purpose} email={email} code={code}")


def issue_otp(email: str, purpose: str) -> dict:
    """Generate, store, and deliver a 6-digit one-time passcode."""
    code = f"{secrets.randbelow(1_000_000):06d}"
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=OTP_EXPIRE_MINUTES)
    code_hash = _hash_otp(email, purpose, code)

    with get_db() as conn:
        conn.execute(
            "UPDATE otp_codes SET used = 1 WHERE email = ? AND purpose = ? AND used = 0",
            (email, purpose),
        )
        conn.execute(
            """
            INSERT INTO otp_codes (email, purpose, code_hash, expires_at, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (email, purpose, code_hash, expires_at.isoformat(), now.isoformat()),
        )

    _deliver_otp(email, purpose, code)

    response = {
        "message": f"OTP sent to {email} for {purpose}",
        "expires_in_seconds": OTP_EXPIRE_MINUTES * 60,
    }
    if OTP_DEV_MODE:
        response["dev_otp"] = code
    return response


def verify_otp(email: str, purpose: str, code: str) -> bool:
    """Validate a 6-digit OTP against the latest unused record for email and purpose."""
    now = datetime.now(timezone.utc)
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT id, code_hash, expires_at, attempts
            FROM otp_codes
            WHERE email = ? AND purpose = ? AND used = 0
            ORDER BY id DESC
            LIMIT 1
            """,
            (email, purpose),
        ).fetchone()

        if not row:
            return False

        if row["attempts"] >= OTP_MAX_ATTEMPTS:
            conn.execute("UPDATE otp_codes SET used = 1 WHERE id = ?", (row["id"],))
            return False

        if datetime.fromisoformat(row["expires_at"]) < now:
            conn.execute("UPDATE otp_codes SET used = 1 WHERE id = ?", (row["id"],))
            return False

        expected = _hash_otp(email, purpose, code.strip())
        if not hmac.compare_digest(row["code_hash"], expected):
            conn.execute(
                "UPDATE otp_codes SET attempts = attempts + 1 WHERE id = ?",
                (row["id"],),
            )
            return False

        conn.execute("UPDATE otp_codes SET used = 1 WHERE id = ?", (row["id"],))
        return True


def create_access_token(user_id: int, email: str) -> str:
    """Generate a signed JWT access token for the given user."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "email": email,
        "iat": now,
        "exp": now + timedelta(minutes=TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """Decode and validate a Bearer JWT token from the Authorization header."""
    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
        )
        return {"id": int(payload["sub"]), "email": payload["email"]}
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
