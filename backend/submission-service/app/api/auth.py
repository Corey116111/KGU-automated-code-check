import re
from typing import Literal

import httpx
from fastapi import Cookie, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.config import settings


class Profile(BaseModel):
    user_id: str
    role: Literal["student", "teacher"]
    group: str | None
    group_id: str | None
    instructors: dict[str, list[str]]
    instructor_names: dict[str, str] = Field(default_factory=dict)
    subjects: dict[str, str] = Field(default_factory=dict)
    students: dict[str, str] = Field(default_factory=dict)
    student_names: dict[str, str] = Field(default_factory=dict)
    groups: dict[str, set[str]] = Field(default_factory=dict)


async def current_user(kgu_session: str | None = Cookie(default=None)) -> Profile:
    if not kgu_session or not re.fullmatch(r"[a-zA-Z0-9_-]{43}", kgu_session):
        raise HTTPException(401, "Войдите в систему")
    try:
        async with httpx.AsyncClient(timeout=5, cookies={"kgu_session": kgu_session}) as client:
            response = await client.get(f"{settings.user_manage_url}/api/auth/context")
            if response.status_code == 401:
                raise HTTPException(401, "Войдите в систему")
            response.raise_for_status()
            data = response.json()
            if data.get("role") == "admin":
                raise HTTPException(403, "Администратор управляет пользователями и группами")
            profile = Profile(**data, subjects={d["discipline_id"]: d["name"] for d in data["disciplines"]})
            if profile.role == "teacher":
                directory = data["directory"]
                profile.students = {s["user_id"]: s["group_id"] for s in directory["students"]}
                profile.student_names = {
                    s["user_id"]: s["full_name"] if s["full_name"] == s["username"]
                    else f'{s["full_name"]} ({s["username"]})' for s in directory["students"]
                }
                for link in directory["teaching"]:
                    profile.groups.setdefault(link["discipline_id"], set()).add(link["group_id"])
            return profile
    except (httpx.HTTPError, ValueError):
        raise HTTPException(503, "Сервис авторизации недоступен")


def require_student(user: Profile = Depends(current_user)) -> Profile:
    if user.role != "student":
        raise HTTPException(403, "Действие доступно только студентам")
    return user


def require_teacher(user: Profile = Depends(current_user)):
    if user.role != "teacher":
        raise HTTPException(403, "Требуются права преподавателя")
    return user
