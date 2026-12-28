from datetime import datetime, timezone
from typing import Annotated, Literal

import httpx
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.api.auth import Profile, require_student, require_teacher
from app.api.submissions import visible_submissions
from app.core.config import settings
from app.db.database import get_db
from app.models.journal import Journal, Mark
from app.models.submissions import SubmissionModel as Submission

router = APIRouter()
Db = Annotated[Session, Depends(get_db)]
Mode = Literal["credit", "points"]
Positive = Annotated[int, Field(strict=True, gt=0, le=1_000_000)]


class Change(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: int = Field(strict=True, ge=0)


class Rules(Change):
    mode: Mode
    threshold: Positive
    accept_solutions: bool
    limits: dict[str, Positive] = Field(min_length=1)


class Grade(Change):
    task_id: str
    student_id: str
    value: int | None = Field(strict=True, ge=0, le=1_000_000)
    comment: str | None = Field(default=None, max_length=2000, pattern=r"^[^\x00]*$")


class Work(BaseModel):
    task_id: str
    discipline_id: str
    teacher_id: str
    title: str
    archived: bool
    deadlines: dict[str, datetime]

    def applies(self, student_id):
        return not self.deadlines or "group" in self.deadlines or student_id in self.deadlines

    def deadline(self, student_id):
        return max((due for target, due in self.deadlines.items()
                    if target in ("group", student_id)), default=None)


class Course(BaseModel):
    teacher: Profile
    group_id: str
    discipline_id: str
    works: dict[str, Work]

    @property
    def scope(self):
        return dict(teacher_id=self.teacher.user_id, group_id=self.group_id, discipline_id=self.discipline_id)

    def has_student(self, student_id):
        return self.teacher.students.get(student_id) == self.group_id


async def load_works(kgu_session, path, **params):
    try:
        async with httpx.AsyncClient(timeout=6, cookies={"kgu_session": kgu_session}) as client:
            result = await client.get(f"{settings.task_service_url}/api/tasks/{path}", params=params)
            if result.status_code in (401, 403):
                raise HTTPException(result.status_code, "Доступ к журналу закрыт")
            result.raise_for_status()
            return [Work.model_validate(item) for item in result.json()]
    except (httpx.HTTPError, ValueError):
        raise HTTPException(503, "Не удалось получить задания для журнала")


async def course(group_id: str, discipline_id: str, response: Response,
                 teacher: Profile = Depends(require_teacher), kgu_session: str | None = Cookie(None)):
    response.headers["Cache-Control"] = "no-store"
    if group_id not in teacher.groups.get(discipline_id, set()):
        raise HTTPException(403, "Группа не закреплена за вами по этой дисциплине")
    works = await load_works(kgu_session, "journal", group_id=group_id, discipline_id=discipline_id)
    return Course(teacher=teacher, group_id=group_id, discipline_id=discipline_id,
                  works={w.task_id: w for w in works})


Selected = Annotated[Course, Depends(course)]


def lock_journal(db, selected, revision):
    # Serialize edits, including simultaneous first saves in separate tabs.
    db.execute(insert(Journal).values(**selected.scope).on_conflict_do_nothing())
    journal = db.query(Journal).filter_by(**selected.scope).with_for_update().one()
    if journal.revision != revision:
        raise HTTPException(409, "Журнал уже изменился. Обновите страницу.")
    journal.revision += 1
    return journal


@router.put("/rules", status_code=204)
def save_rules(payload: Rules, selected: Selected, db: Db):
    if not payload.limits.keys() <= selected.works.keys():
        raise HTTPException(404, "Задание недоступно для этой группы")
    if payload.mode == "credit" and any(n != 1 for n in payload.limits.values()):
        raise HTTPException(422, "Одна зачтённая работа даёт один зачёт")
    if payload.threshold > sum(payload.limits.values()):
        raise HTTPException(422, "Порог превышает максимум выбранных работ")
    journal = lock_journal(db, selected, payload.revision)
    marks = db.query(Mark).filter_by(journal_id=journal.id, mode=payload.mode)
    for mark in marks.filter(Mark.task_id.in_(payload.limits.keys())):
        if mark.value > payload.limits[mark.task_id]:
            title = selected.works[mark.task_id].title
            raise HTTPException(409, f"За «{title}» уже выставлено {mark.value}. Увеличьте максимум.")
    journal.mode = payload.mode
    journal.threshold = payload.threshold
    journal.accept_solutions = payload.accept_solutions
    journal.limits = payload.limits
    db.commit()


@router.put("/mark", status_code=204)
def set_mark(payload: Grade, selected: Selected, db: Db):
    work = selected.works.get(payload.task_id)
    if not work or not selected.has_student(payload.student_id) or not work.applies(payload.student_id):
        raise HTTPException(404, "Студент или задание недоступны")
    journal = lock_journal(db, selected, payload.revision)
    maximum = (journal.limits or {}).get(payload.task_id)
    if not maximum:
        raise HTTPException(409, "Сначала включите работу в правила журнала")
    key = dict(journal_id=journal.id, task_id=payload.task_id, student_id=payload.student_id,
               mode=journal.mode)
    if payload.value is None:
        db.query(Mark).filter_by(**key).delete()
    else:
        if payload.value > maximum:
            raise HTTPException(422, f"Максимальная оценка за работу — {maximum}")
        mark = db.merge(Mark(**key, value=payload.value))
        if "comment" in payload.model_fields_set:
            mark.comment = (payload.comment or "").strip() or None
    db.commit()


def read_journal(db: Session, user: Profile, scope: dict[str, str], tasks: dict[str, Work],
                 students: dict[str, str]):
    # Keep rules and marks from the same revision while a teacher edits the gradebook.
    journal = db.query(Journal).filter_by(**scope).with_for_update(read=True).first()
    marks = {}
    if journal:
        for mark in db.query(Mark).filter_by(journal_id=journal.id, mode=journal.mode).filter(
            Mark.student_id.in_(list(students))
        ):
            marks[mark.student_id, mark.task_id] = mark
    mode = journal.mode if journal else "credit"
    threshold = journal.threshold if journal else None
    auto = journal.accept_solutions if journal else True
    limits = journal.limits if journal else {
        task_id: 1 for task_id, work in tasks.items() if not work.archived
    }
    works = [work for key, work in tasks.items() if key in limits]
    attempts = visible_submissions(db, user).filter_by(**scope).filter(
        Submission.task_id.in_(list(limits))
    ).with_entities(
        Submission.student_id, Submission.task_id, func.count().label("count_attempts"),
        func.bool_or((Submission.status == "done") & (Submission.verdict == "Accepted")).label("accepted"),
    ).group_by(Submission.student_id, Submission.task_id)
    results = {(row.student_id, row.task_id): row for row in attempts}
    now = datetime.now(timezone.utc)
    rows = []
    for student_id, name in students.items():
        total = maximum = 0
        cells = {}
        for work in works:
            if not work.applies(student_id):
                continue
            key = student_id, work.task_id
            attempts_for_work = results.get(key)
            accepted = bool(attempts_for_work and attempts_for_work.accepted)
            limit = limits[work.task_id]
            manual = marks.get(key)
            value = manual.value if manual is not None else None
            if manual is None and auto and accepted:
                value = limit
            total += value or 0
            maximum += limit
            due = work.deadline(student_id)
            cells[work.task_id] = dict(value=value, manual=manual is not None, accepted=accepted,
                                       comment=manual.comment if manual is not None else None,
                                       attempts=attempts_for_work.count_attempts if attempts_for_work else 0,
                                       overdue=bool(due and due <= now and not accepted and value is None))
        rows.append(dict(student_id=student_id, name=name, total=total, maximum=maximum, cells=cells,
                         eligible=total >= threshold if threshold else None))
    return dict(revision=journal.revision if journal else 0, mode=mode, threshold=threshold,
                accept_solutions=auto, limits={work.task_id: limits[work.task_id] for work in works},
                works=[dict(task_id=w.task_id, title=w.title, archived=w.archived,
                            individual=bool(w.deadlines and "group" not in w.deadlines))
                       for w in tasks.values()], rows=rows)


@router.get("")
def get_journal(selected: Selected, db: Db):
    students = {sid: name for sid, name in selected.teacher.student_names.items() if selected.has_student(sid)}
    return read_journal(db, selected.teacher, selected.scope, selected.works, students)


async def student_works(response: Response, student: Profile = Depends(require_student),
                        kgu_session: str | None = Cookie(None)):
    response.headers["Cache-Control"] = "no-store"
    by_course = {}
    if student.group_id and student.instructors:
        for work in await load_works(kgu_session, "journal/me"):
            by_course.setdefault((work.discipline_id, work.teacher_id), {})[work.task_id] = work
    return by_course


@router.get("/me")
def my_journal(db: Db, student: Profile = Depends(require_student), courses=Depends(student_works)):
    if not student.group_id:
        return []
    result = []
    for discipline_id, name in student.subjects.items():
        for teacher_id in student.instructors.get(discipline_id, []):
            scope = dict(group_id=student.group_id, discipline_id=discipline_id, teacher_id=teacher_id)
            tasks = courses.get((discipline_id, teacher_id), {})
            page = read_journal(db, student, scope, tasks, {student.user_id: ""})
            row = page["rows"][0]
            grades = []
            for work in tasks.values():
                cell = row["cells"].get(work.task_id)
                if not cell and work.archived:
                    continue
                grades.append(dict(task_id=work.task_id, title=work.title, archived=work.archived,
                                   limit=page["limits"].get(work.task_id), cell=cell))
            result.append(dict(discipline_id=discipline_id, name=name, teacher_id=teacher_id,
                               teacher=student.instructor_names[teacher_id], mode=page["mode"],
                               threshold=page["threshold"], total=row["total"], maximum=row["maximum"],
                               eligible=row["eligible"], grades=grades))
    return result
