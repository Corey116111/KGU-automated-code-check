from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import Profile, Role, current_user, new_hash, require_admin
from app.database import get_db
from app.models import Discipline, Group, LoginSession, Teaching, User

router = APIRouter()
Db = Annotated[Session, Depends(get_db)]
Admin = Annotated[User, Depends(require_admin)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200,
                                        pattern=r"^[^\x00-\x1f]+$")]
Username = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100,
                                            pattern=r"^[\w.@-]+$")]
Password = Annotated[SecretStr, Field(min_length=8, max_length=256)]


class GroupWrite(BaseModel):
    name: Name


class GroupView(GroupWrite):
    group_id: str
    model_config = ConfigDict(from_attributes=True)


class UserWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: Username
    full_name: Name
    role: Role
    group_id: Name | None = None
    password: Password


class UserPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: Username | None = None
    full_name: Name | None = None
    role: Role | None = None
    group_id: Name | None = None
    password: Password | None = None
    active: bool | None = None


class StudentView(BaseModel):
    user_id: str
    full_name: str
    username: str
    group_id: str | None
    model_config = ConfigDict(from_attributes=True)


class DisciplineView(GroupWrite):
    discipline_id: str
    model_config = ConfigDict(from_attributes=True)


class TeachingWrite(BaseModel):
    teacher_id: Name
    group_id: Name
    discipline_id: Name


class TeachingView(TeachingWrite):
    id: str
    model_config = ConfigDict(from_attributes=True)


class Directory(BaseModel):
    groups: list[GroupView]
    students: list[StudentView]
    disciplines: list[DisciplineView]
    teaching: list[TeachingView]


class Context(Profile):
    disciplines: list[DisciplineView]
    directory: Directory | None = None
    instructors: dict[str, list[str]] = {}
    instructor_names: dict[str, str] = {}


def save(db, entity, conflict="Логин или название группы уже заняты либо группа недоступна"):
    try:
        db.commit()
        db.refresh(entity)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, conflict)
    return entity


def validate_group(db, role, group_id):
    if group_id is not None:
        if role != "student":
            raise HTTPException(422, "В учебную группу можно добавить только студента")
        if db.get(Group, group_id) is None:
            raise HTTPException(404, "Группа не найдена")


@router.get("/users", response_model=list[Profile])
def users(db: Db, admin: Admin, group_id: str | None = None, role: Role | None = None):
    query = select(User).order_by(User.full_name, User.username)
    if role:
        query = query.where(User.role == role)
    if group_id:
        query = query.where(User.group_id == group_id)
    return db.scalars(query).all()


@router.post("/users", response_model=Profile, status_code=201)
def create_user(payload: UserWrite, db: Db, admin: Admin):
    validate_group(db, payload.role, payload.group_id)
    user = User(**payload.model_dump(exclude={"password"}),
                password_hash=new_hash(payload.password.get_secret_value()))
    db.add(user)
    return save(db, user)


@router.patch("/users/{user_id}", response_model=Profile)
def edit_user(user_id: str, payload: UserPatch, db: Db, admin: Admin):
    user = db.get(User, user_id, with_for_update=True)
    if not user:
        raise HTTPException(404, "Пользователь не найден")
    changes = payload.model_dump(exclude_unset=True)
    if any(v is None and k != "group_id" for k, v in changes.items()):
        raise HTTPException(422, "Заполните обязательные поля пользователя")
    role = changes.get("role", user.role)
    if user_id == admin.user_id and (role != "admin" or not changes.get("active", True)):
        raise HTTPException(409, "Нельзя заблокировать себя или снять с себя права администратора")
    if role != "student":
        changes.setdefault("group_id", None)
    validate_group(db, role, changes.get("group_id", user.group_id))
    revoke = "password" in changes or role != user.role or not changes.get("active", user.active)
    if "password" in changes:
        user.password_hash = new_hash(changes.pop("password").get_secret_value())
    if revoke:
        db.execute(delete(LoginSession).where(LoginSession.user_id == user_id))
    if user.role == "teacher" and role != "teacher":
        db.execute(delete(Teaching).where(Teaching.teacher_id == user_id))
    for key, value in changes.items():
        setattr(user, key, value)
    return save(db, user)


@router.get("/groups", response_model=list[GroupView])
def groups(db: Db, admin: Admin):
    return db.scalars(select(Group).order_by(Group.name)).all()


@router.post("/groups", response_model=GroupView, status_code=201)
def create_group(payload: GroupWrite, db: Db, admin: Admin):
    group = Group(name=payload.name)
    db.add(group)
    return save(db, group)


@router.patch("/groups/{group_id}", response_model=GroupView)
def rename_group(group_id: str, payload: GroupWrite, db: Db, admin: Admin):
    group = db.get(Group, group_id)
    if not group:
        raise HTTPException(404, "Группа не найдена")
    group.name = payload.name
    return save(db, group)


@router.delete("/groups/{group_id}", status_code=204)
def delete_group(group_id: str, db: Db, admin: Admin):
    group = db.get(Group, group_id, with_for_update=True)
    if not group:
        raise HTTPException(404, "Группа не найдена")
    if db.scalar(select(User.user_id).where(User.group_id == group_id).limit(1)):
        raise HTTPException(409, "Сначала переведите всех студентов в другие группы или исключите из этой")
    if db.scalar(select(Teaching.id).where(Teaching.group_id == group_id).limit(1)):
        raise HTTPException(409, "Сначала снимите закрепления преподавателей")
    db.delete(group)
    db.commit()


def require_teacher(user: User = Depends(current_user)):
    if user.role != "teacher":
        raise HTTPException(403, "Требуются права преподавателя")
    return user


@router.get("/disciplines", response_model=list[DisciplineView])
def disciplines(db: Db, user: User = Depends(current_user)):
    query = select(Discipline).order_by(Discipline.name)
    if user.role != "admin":
        scope = Teaching.teacher_id == user.user_id if user.role == "teacher" else Teaching.group_id == user.group_id
        query = query.where(Discipline.discipline_id.in_(select(Teaching.discipline_id).where(scope)))
    return db.scalars(query).all()


@router.post("/disciplines", response_model=DisciplineView, status_code=201)
def create_discipline(payload: GroupWrite, db: Db, admin: Admin):
    item = Discipline(name=payload.name)
    db.add(item)
    return save(db, item, "Дисциплина с таким названием уже есть")


@router.patch("/disciplines/{discipline_id}", response_model=DisciplineView)
def rename_discipline(discipline_id: str, payload: GroupWrite, db: Db, admin: Admin):
    item = db.get(Discipline, discipline_id)
    if not item:
        raise HTTPException(404, "Дисциплина не найдена")
    item.name = payload.name
    return save(db, item, "Дисциплина с таким названием уже есть")


@router.get("/teacher-groups", response_model=list[TeachingView])
def list_teaching(db: Db, admin: Admin):
    return db.scalars(select(Teaching).order_by(Teaching.assigned_at)).all()


@router.post("/teacher-groups", response_model=TeachingView, status_code=201)
def add_teaching(payload: TeachingWrite, db: Db, admin: Admin):
    teacher = db.get(User, payload.teacher_id, with_for_update=True)
    if not teacher or teacher.role != "teacher" or not teacher.active:
        raise HTTPException(422, "Выберите действующего преподавателя")
    if not db.get(Group, payload.group_id) or not db.get(Discipline, payload.discipline_id):
        raise HTTPException(404, "Группа или дисциплина не найдена")
    item = Teaching(**payload.model_dump())
    db.add(item)
    return save(db, item, "Преподаватель уже закреплён за этой группой по выбранной дисциплине")


@router.delete("/teacher-groups/{link_id}", status_code=204)
def remove_teaching(link_id: str, db: Db, admin: Admin):
    if not db.execute(delete(Teaching).where(Teaching.id == link_id)).rowcount:
        raise HTTPException(404, "Закрепление не найдено")
    db.commit()


@router.get("/directory", response_model=Directory)
def recipients(db: Db, teacher: User = Depends(require_teacher), discipline_id: str | None = None):
    query = select(Teaching).where(Teaching.teacher_id == teacher.user_id)
    if discipline_id:
        query = query.where(Teaching.discipline_id == discipline_id)
    links = db.scalars(query).all()
    group_ids = {link.group_id for link in links}
    subject_ids = {link.discipline_id for link in links}
    return Directory(
        teaching=links,
        disciplines=db.scalars(select(Discipline).where(Discipline.discipline_id.in_(subject_ids))
                               .order_by(Discipline.name)).all(),
        groups=db.scalars(select(Group).where(Group.group_id.in_(group_ids)).order_by(Group.name)).all(),
        students=db.scalars(select(User).where(User.role == "student", User.active.is_(True),
                                               User.group_id.in_(group_ids))
                            .order_by(User.full_name, User.username)).all(),
    )


@router.get("/auth/context", response_model=Context)
def access_context(db: Db, user: User = Depends(current_user)):
    directory = recipients(db, user) if user.role == "teacher" else None
    instructors = {}
    names = {}
    if user.role == "student":
        links = (select(Teaching.discipline_id, Teaching.teacher_id, User.full_name)
                 .join(User, Teaching.teacher_id == User.user_id)
                 .where(Teaching.group_id == user.group_id).order_by(User.full_name, Teaching.teacher_id))
        for discipline, teacher, name in db.execute(links):
            instructors.setdefault(discipline, []).append(teacher)
            names[teacher] = name
    return Context(**Profile.model_validate(user).model_dump(), directory=directory,
                   instructors=instructors, instructor_names=names,
                   disciplines=directory.disciplines if directory else disciplines(db, user))
