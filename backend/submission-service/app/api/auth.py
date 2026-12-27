import re
from typing import Literal

import httpx
from fastapi import Cookie, Depends, HTTPException
from pydantic import BaseModel

from app.core.config import settings


class Profile(BaseModel):
    user_id: str
    role: Literal["student", "teacher"]
    group: str | None


async def current_user(kgu_session: str | None = Cookie(default=None)) -> Profile:
    if not kgu_session or not re.fullmatch(r"[a-zA-Z0-9_-]{43}", kgu_session):
        raise HTTPException(401, "Войдите в систему")
    try:
        async with httpx.AsyncClient(timeout=5, cookies={"kgu_session": kgu_session}) as client:
            response = await client.get(f"{settings.task_service_url}/api/auth/me")
            if response.status_code == 401:
                raise HTTPException(401, "Войдите в систему")
            response.raise_for_status()
            return Profile.model_validate(response.json())
    except (httpx.HTTPError, ValueError):
        raise HTTPException(503, "Сервис авторизации недоступен")


def require_student(user: Profile = Depends(current_user)) -> Profile:
    if user.role != "student":
        raise HTTPException(403, "Действие доступно только студентам")
    return user


def require_teacher(user: Profile = Depends(current_user)):
    if user.role != "teacher":
        raise HTTPException(403, "Требуются права преподавателя")
