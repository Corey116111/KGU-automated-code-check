import json
import re
import secrets
from pathlib import Path
from typing import Literal
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import Cookie, Depends, Header, HTTPException
from pydantic import BaseModel

from config import settings


class Profile(BaseModel):
    user_id: str
    group_id: str | None
    role: Literal["student", "teacher"]
    subjects: dict[str, str]
    groups: dict[str, set[str]]
    students: dict[str, str]
    instructors: dict[str, list[str]]

    def allows(self, discipline_id, assignment):
        group_id = assignment.target if assignment.kind == "group" else self.students.get(assignment.target)
        return group_id in self.groups.get(discipline_id, set())


def user_api(path: str, token: str | None):
    if not token or not re.fullmatch(r"[a-zA-Z0-9_-]{43}", token):
        raise HTTPException(401, "Войдите в систему")
    request = Request(f"{settings.user_manage_url}/api/{path}", headers={"Cookie": f"kgu_session={token}"})
    try:
        with urlopen(request, timeout=5) as response:
            return json.load(response)
    except HTTPError as exc:
        if exc.code in (401, 403, 404):
            raise HTTPException(exc.code, "Нет доступа или получатель не найден")
    except (URLError, OSError, ValueError):
        pass
    raise HTTPException(503, "Сервис пользователей недоступен")


def current_user(kgu_session: str | None = Cookie(default=None)) -> Profile:
    data = user_api("auth/context", kgu_session)
    if data.get("role") not in ("teacher", "student"):
        raise HTTPException(403, "Требуются права студента или преподавателя")
    directory = data.get("directory") or {}
    groups = {}
    for link in directory.get("teaching", []):
        groups.setdefault(link["discipline_id"], set()).add(link["group_id"])
    return Profile(**data, subjects={d["discipline_id"]: d["name"] for d in data["disciplines"]},
                   groups=groups, students={s["user_id"]: s["group_id"] for s in directory.get("students", [])})


def require_teacher(user: Profile = Depends(current_user)):
    if user.role != "teacher":
        raise HTTPException(403, "Требуются права преподавателя")
    return user


def init_judge_key():
    if settings.judge_key_file:
        path = Path(settings.judge_key_file)
        if not path.exists():
            path.write_text(secrets.token_urlsafe(32), encoding="ascii")


def require_judge(x_judge_key: str = Header(default="")):
    secret = (Path(settings.judge_key_file).read_text(encoding="ascii").strip()
              if settings.judge_key_file else settings.judge_key.get_secret_value())
    if not secret or not secrets.compare_digest(secret.encode(), x_judge_key.encode()):
        raise HTTPException(403, "Требуется доступ сервиса проверки")
