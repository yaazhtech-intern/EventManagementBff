import base64
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time

from app import repository
from app.model import AuthResponse, SignInRequest, SignUpRequest, UserResponse

TOKEN_TTL_SECONDS = int(os.getenv("AUTH_TOKEN_TTL_SECONDS", "3600"))
SECRET_KEY = os.getenv("AUTH_SECRET_KEY", "change-me-in-production-event-portal")
PBKDF2_ITERATIONS = 200_000


class UserAlreadyExistsError(Exception):
    """Raised when signing up with an email that is already registered."""


class InvalidCredentialsError(Exception):
    """Raised when email/password or access token is invalid."""


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64decode(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, digest_hex = stored_hash.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
    except ValueError:
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return hmac.compare_digest(candidate, expected)


def create_token(user_id: int, email: str, role: str) -> str:
    now = int(time.time())
    header = _b64encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode("utf-8"))
    payload = _b64encode(
        json.dumps(
            {
                "sub": str(user_id),
                "email": email,
                "role": role,
                "iat": now,
                "exp": now + TOKEN_TTL_SECONDS,
            }
        ).encode("utf-8")
    )
    signature = hmac.new(
        SECRET_KEY.encode("utf-8"),
        f"{header}.{payload}".encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{header}.{payload}.{_b64encode(signature)}"


def decode_token(token: str) -> dict:
    try:
        header, payload_b64, sig_b64 = token.split(".", 2)
        expected_sig = hmac.new(
            SECRET_KEY.encode("utf-8"),
            f"{header}.{payload_b64}".encode("ascii"),
            hashlib.sha256,
        ).digest()
        if not hmac.compare_digest(_b64decode(sig_b64), expected_sig):
            raise InvalidCredentialsError("Invalid access token")
        payload = json.loads(_b64decode(payload_b64).decode("utf-8"))
    except (ValueError, json.JSONDecodeError) as exc:
        raise InvalidCredentialsError("Invalid access token") from exc

    if int(payload.get("exp", 0)) < int(time.time()):
        raise InvalidCredentialsError("Access token has expired")
    return payload


def _make_auth_response(user: dict) -> AuthResponse:
    token = create_token(user["id"], user["email"], user["role"])
    return AuthResponse(
        access_token=token,
        expires_in=TOKEN_TTL_SECONDS,
        user=UserResponse(**user),
    )


def signup(data: SignUpRequest) -> AuthResponse:
    """Register a new user and return an auth token."""
    password_hash = hash_password(data.password)
    try:
        user = repository.create_user(data.full_name, data.email, password_hash, data.role)
    except sqlite3.IntegrityError as exc:
        raise UserAlreadyExistsError("An account with this email already exists") from exc
    return _make_auth_response(user)


def signin(data: SignInRequest) -> AuthResponse:
    """Verify credentials and return an auth token."""
    user = repository.get_user_by_email(data.email)
    if not user or not verify_password(data.password, user["password_hash"]):
        raise InvalidCredentialsError("Invalid email or password")
    public_user = {k: v for k, v in user.items() if k != "password_hash"}
    return _make_auth_response(public_user)


def get_profile(token: str) -> UserResponse:
    """Validate bearer token and return the user's profile."""
    claims = decode_token(token)
    user = repository.get_user_by_id(int(claims["sub"]))
    if not user:
        raise InvalidCredentialsError("User not found")
    return UserResponse(**user)
