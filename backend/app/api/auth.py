"""Account registration and JWT authentication for SQLite and PostgreSQL."""

from datetime import datetime, timedelta, timezone
from typing import Annotated, Iterator

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field, StringConstraints
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.exc import ArgumentError, IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.engine import make_url

from backend.app.db.database import SessionLocal, User
from backend.config import SETTINGS

router = APIRouter(prefix="/api/auth", tags=["authentication"])
bearer_scheme = HTTPBearer(auto_error=False)
password_hasher = PasswordHash.recommended()


class RegisterRequest(BaseModel):
    full_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ProfileUpdateRequest(BaseModel):
    full_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)


def _check_auth_configuration() -> None:
    configuration = auth_configuration_status()
    if not configuration["jwt_secret_configured"]:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Set JWT_SECRET_KEY to a random secret of at least 32 characters.",
        )
    if not configuration["database_configured"]:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Set DATABASE_URL to a SQLite or PostgreSQL database.",
        )


def auth_configuration_status() -> dict[str, bool]:
    try:
        database_backend = make_url(SETTINGS.database_url).get_backend_name()
    except ArgumentError:
        database_backend = ""
    database_configured = database_backend in {"sqlite", "postgresql"}
    postgres_configured = database_backend == "postgresql"
    jwt_secret_configured = bool(
        SETTINGS.jwt_secret_key and len(SETTINGS.jwt_secret_key) >= 32
    )
    return {
        "ready": database_configured and jwt_secret_configured,
        "database_configured": database_configured,
        "postgres_configured": postgres_configured,
        "jwt_secret_configured": jwt_secret_configured,
    }


def _check_jwt_configuration() -> None:
    if not auth_configuration_status()["jwt_secret_configured"]:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Set JWT_SECRET_KEY to a random secret of at least 32 characters.",
        )


@router.get("/status")
def auth_status() -> dict[str, bool]:
    return auth_configuration_status()


def get_auth_db() -> Iterator[Session]:
    _check_auth_configuration()
    with SessionLocal() as session:
        yield session


def require_bearer_token(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer_scheme)
    ],
) -> HTTPAuthorizationCredentials:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in to continue.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return credentials


def get_token_subject(
    credentials: Annotated[
        HTTPAuthorizationCredentials, Depends(require_bearer_token)
    ],
) -> str:
    _check_jwt_configuration()
    try:
        payload = jwt.decode(
            credentials.credentials,
            SETTINGS.jwt_secret_key,
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in to continue.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
    return payload["sub"]


def _user_payload(user: User) -> dict:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "created_at": user.created_at.replace(tzinfo=timezone.utc).isoformat(),
    }


def _auth_payload(user: User) -> dict:
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=SETTINGS.jwt_access_token_minutes)
    token = jwt.encode(
        {"sub": user.id, "iat": now, "exp": expires_at},
        SETTINGS.jwt_secret_key,
        algorithm="HS256",
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": SETTINGS.jwt_access_token_minutes * 60,
        "user": _user_payload(user),
    }


def get_current_user(
    user_id: Annotated[str, Depends(get_token_subject)],
    session: Annotated[Session, Depends(get_auth_db)],
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Sign in to continue.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    user = session.get(User, user_id)
    if user is None:
        raise unauthorized
    return user


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    request: RegisterRequest,
    session: Annotated[Session, Depends(get_auth_db)],
) -> dict:
    email = str(request.email).lower()
    user = User(
        full_name=request.full_name,
        email=email,
        password_hash=password_hasher.hash(request.password),
    )
    session.add(user)
    try:
        session.commit()
        session.refresh(user)
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from None
    return _auth_payload(user)


@router.post("/login")
def login(
    request: LoginRequest,
    session: Annotated[Session, Depends(get_auth_db)],
) -> dict:
    email = str(request.email).lower()
    user = session.scalar(select(User).where(User.email == email))
    if user is None or not password_hasher.verify(request.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email or password is incorrect.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _auth_payload(user)


@router.get("/me")
def profile(
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict:
    return _user_payload(current_user)


@router.patch("/me")
def update_profile(
    request: ProfileUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_auth_db)],
) -> dict:
    current_user.full_name = request.full_name
    session.commit()
    session.refresh(current_user)
    return _user_payload(current_user)


@router.post("/change-password")
def change_password(
    request: PasswordChangeRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_auth_db)],
) -> dict:
    if not password_hasher.verify(
        request.current_password, current_user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )
    current_user.password_hash = password_hasher.hash(request.new_password)
    session.commit()
    return {"updated": True}
