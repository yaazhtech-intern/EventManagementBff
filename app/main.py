import sqlite3
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.database import create_user, get_user_by_email, get_user_by_id, init_db
from app.schemas import AuthResponse, SignInRequest, SignUpRequest, UserResponse
from app.security import (
    TOKEN_TTL_SECONDS,
    create_access_token,
    hash_password,
    verify_access_token,
    verify_password,
)

bearer_scheme = HTTPBearer(auto_error=False)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Event Management Portal Auth API",
    version="1.0.0",
    lifespan=lifespan,
)


def _build_auth_response(user: dict) -> AuthResponse:
    token = create_access_token(
        user_id=user["id"],
        email=user["email"],
        role=user["role"],
        expires_in=TOKEN_TTL_SECONDS,
    )
    return AuthResponse(
        access_token=token,
        expires_in=TOKEN_TTL_SECONDS,
        user=UserResponse(
            id=user["id"],
            full_name=user["full_name"],
            email=user["email"],
            role=user["role"],
            created_at=user["created_at"],
        ),
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> UserResponse:
    """Authenticate requests using the Bearer access token."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        claims = verify_access_token(credentials.credentials)
        user_id = int(claims["sub"])
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = get_user_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return UserResponse(**user)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/auth/signup",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
def sign_up(payload: SignUpRequest) -> AuthResponse:
    """Register a new event management portal user and issue an access token."""
    password_hash = hash_password(payload.password)
    try:
        user = create_user(
            full_name=payload.full_name,
            email=payload.email,
            password_hash=password_hash,
            role=payload.role,
        )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        ) from exc

    return _build_auth_response(user)


@app.post("/auth/signin", response_model=AuthResponse)
def sign_in(payload: SignInRequest) -> AuthResponse:
    """Authenticate an existing user and issue an access token."""
    user = get_user_by_email(payload.email)
    if user is None or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return _build_auth_response(user)


@app.get("/auth/me", response_model=UserResponse)
def read_current_user(current_user: UserResponse = Depends(get_current_user)) -> UserResponse:
    """Return the authenticated user's profile."""
    return current_user
