from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app import repository, service
from app.model import AuthResponse, SignInRequest, SignUpRequest, UserResponse
from app.service import InvalidCredentialsError, UserAlreadyExistsError

bearer_scheme = HTTPBearer(auto_error=False)


@asynccontextmanager
async def lifespan(_: FastAPI):
    repository.init_db()
    yield


app = FastAPI(
    title="Event Management Portal Auth API",
    version="1.0.0",
    lifespan=lifespan,
)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> UserResponse:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        return service.get_profile(credentials.credentials)
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


@app.get("/")
def root() -> dict[str, object]:
    return {
        "status": "ok",
        "service": "Event Management Portal Auth API",
        "endpoints": {
            "health": "GET /health",
            "signup": "POST /auth/signup",
            "signin": "POST /auth/signin",
            "me": "GET /auth/me",
            "docs": "GET /docs",
        },
    }


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/auth/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def sign_up(payload: SignUpRequest) -> AuthResponse:
    try:
        return service.signup(payload)
    except UserAlreadyExistsError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@app.post("/auth/signin", response_model=AuthResponse)
def sign_in(payload: SignInRequest) -> AuthResponse:
    try:
        return service.signin(payload)
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


@app.get("/auth/me", response_model=UserResponse)
def me(current_user: UserResponse = Depends(get_current_user)) -> UserResponse:
    return current_user
