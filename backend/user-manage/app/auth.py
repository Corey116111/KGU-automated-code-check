import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import LoginSession, User
from app.database import get_db

router = APIRouter()
SESSION_SECONDS = 8 * 60 * 60
SessionCookie = Annotated[str | None, Cookie(alias="kgu_session")]
Role = Literal["student", "teacher", "admin"]


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: SecretStr = Field(min_length=1, max_length=256)


class Profile(BaseModel):
    user_id: str
    username: str
    role: Role
    full_name: str
    active: bool
    group_id: str | None
    group: str | None

    model_config = {"from_attributes": True}


def password_hash(password: str, salt: str) -> str:
    key = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 600_000)
    return f"{salt}:{key.hex()}"


def new_hash(password: str) -> str:
    return password_hash(password, secrets.token_hex(16))


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def current_user(token: SessionCookie = None, db: Session = Depends(get_db)) -> User:
    if token:
        user = db.scalar(select(User).join(LoginSession).where(
            User.active.is_(True),
            LoginSession.token_hash == digest(token),
            LoginSession.expires_at > datetime.now(timezone.utc),
        ))
        if user:
            return user
    raise HTTPException(401, "Войдите в систему")


def require_admin(user: User = Depends(current_user)):
    if user.role != "admin":
        raise HTTPException(403, "Требуются права администратора")
    return user


@router.post("/login", response_model=Profile)
def login(credentials: Credentials, response: Response, token: SessionCookie = None,
          db: Session = Depends(get_db)):
    # Serialize login with password resets, role changes and account suspension.
    user = db.scalar(select(User).where(User.username == credentials.username.strip()).with_for_update())
    salt = user.password_hash.split(":")[0] if user else "00" * 16
    candidate = password_hash(credentials.password.get_secret_value(), salt)
    if not user or not secrets.compare_digest(user.password_hash, candidate) or not user.active:
        raise HTTPException(401, "Неверный логин или пароль")
    now = datetime.now(timezone.utc)
    db.execute(delete(LoginSession).where(LoginSession.expires_at <= now))
    if token:
        db.execute(delete(LoginSession).where(LoginSession.token_hash == digest(token)))
    new_token = secrets.token_urlsafe(32)
    db.add(LoginSession(token_hash=digest(new_token), user_id=user.user_id,
                        expires_at=now + timedelta(seconds=SESSION_SECONDS)))
    db.commit()
    response.set_cookie("kgu_session", new_token, max_age=SESSION_SECONDS,
                        httponly=True, samesite="strict", path="/api")
    return user


@router.get("/me", response_model=Profile)
def me(user: User = Depends(current_user)):
    return user


@router.post("/logout", status_code=204)
def logout(response: Response, token: SessionCookie = None, db: Session = Depends(get_db)):
    if token:
        db.execute(delete(LoginSession).where(LoginSession.token_hash == digest(token)))
        db.commit()
    response.delete_cookie("kgu_session", path="/api", httponly=True, samesite="strict")
