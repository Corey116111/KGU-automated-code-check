from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import tuple_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, selectinload

from app.api.auth import Profile, current_user, require_judge, require_teacher
from app.models.language import LanguageModel
from app.models.tasks import AssignmentModel, TaskModel
from app.models.tests import TestCaseModel
from app.schemas.language import Language
from app.schemas.tasks import Assignment, NewTest, Task, TaskCreate, TaskUpdate
from app.schemas.tests import TestCase, TestCaseUpdate
from db.database import get_db

router = APIRouter()
LANGUAGES = {
    "python": "Python 3",
    "csharp": "C#",
}


def seed_languages(db):
    values = [dict(code=code, name=name) for code, name in LANGUAGES.items()]
    db.execute(insert(LanguageModel).values(values).on_conflict_do_nothing(index_elements=["code"]))


def find_task(db, task_id, lock=False):
    query = db.query(TaskModel).filter_by(task_id=task_id)
    task = (query.with_for_update() if lock else query).first()
    if not task:
        raise HTTPException(404, "Задание не найдено")
    return task


def own_task(task_id: str, user: Profile = Depends(require_teacher), db: Session = Depends(get_db)):
    task = find_task(db, task_id, lock=True)
    if task.teacher_id != user.user_id or task.discipline_id not in user.subjects:
        raise HTTPException(404, "Задание не найдено")
    return task


def check_subject(user, discipline_id):
    if discipline_id not in user.subjects:
        raise HTTPException(403, "У вас нет закрепления по выбранной дисциплине")


def languages(db, codes):
    if not set(codes).issubset(LANGUAGES):
        raise HTTPException(422, "Выбран неподдерживаемый язык")
    return db.query(LanguageModel).filter(LanguageModel.code.in_(codes)).all()


def task_view(task, user):
    if task.discipline_id not in user.subjects:
        return None
    view = Task.model_validate(task)
    view.discipline_name = user.subjects[task.discipline_id]
    if user.role == "teacher":
        if task.teacher_id != user.user_id:
            return None
        view.assignments = [a for a in view.assignments if user.allows(task.discipline_id, a)]
        return view
    if task.archived or task.teacher_id not in user.instructors.get(task.discipline_id, []):
        return None
    view.assignments = [a for a in view.assignments if
                        a.target == (user.user_id if a.kind == "student" else user.group_id)]
    if task.assignments and not view.assignments:
        return None
    view.test_cases = [c for c in view.test_cases if c.is_public and (c.input_data or c.expected_output)]
    return view


@router.get("/languages", response_model=list[Language], dependencies=[Depends(current_user)])
def get_languages(db: Session = Depends(get_db)):
    return languages(db, list(LANGUAGES))


def journal_works(query, group_id, students):
    tasks = query.options(selectinload(TaskModel.assignments)).order_by(TaskModel.title, TaskModel.task_id)
    result = []
    for task in tasks:
        deadlines = {}
        for assignment in task.assignments:
            if assignment.kind == "group" and assignment.target == group_id:
                deadlines["group"] = assignment.deadline
            elif assignment.kind == "student" and students.get(assignment.target) == group_id:
                deadlines[assignment.target] = assignment.deadline
        if task.assignments and not deadlines:
            continue
        result.append(dict(task_id=task.task_id, title=task.title, archived=task.archived,
                           teacher_id=task.teacher_id, discipline_id=task.discipline_id,
                           deadlines=deadlines))
    return result


@router.get("/journal")
def journal_tasks(group_id: str, discipline_id: str, user: Profile = Depends(require_teacher),
                  db: Session = Depends(get_db)):
    if group_id not in user.groups.get(discipline_id, set()):
        raise HTTPException(403, "Группа не закреплена за вами по этой дисциплине")
    query = db.query(TaskModel).filter_by(teacher_id=user.user_id, discipline_id=discipline_id)
    return journal_works(query, group_id, user.students)


@router.get("/journal/me")
def my_journal_tasks(user: Profile = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "student":
        raise HTTPException(403, "Действие доступно только студентам")
    if not user.group_id:
        return []
    pairs = [(subject, teacher) for subject, teachers in user.instructors.items() for teacher in teachers]
    query = db.query(TaskModel).filter(tuple_(TaskModel.discipline_id, TaskModel.teacher_id).in_(pairs))
    return journal_works(query, user.group_id, {user.user_id: user.group_id})


@router.get("", response_model=list[Task])
def list_tasks(user: Profile = Depends(current_user), db: Session = Depends(get_db)):
    query = db.query(TaskModel).filter(TaskModel.discipline_id.in_(user.subjects.keys()))
    if user.role == "teacher":
        query = query.filter_by(teacher_id=user.user_id)
    tasks = query.options(
        selectinload(TaskModel.test_cases), selectinload(TaskModel.allowed_languages),
        selectinload(TaskModel.assignments)
    ).order_by(TaskModel.title).all()
    return [view for t in tasks if (view := task_view(t, user))]


@router.get("/{task_id}", response_model=Task)
def get_task(task_id: str, user: Profile = Depends(current_user), db: Session = Depends(get_db)):
    task = find_task(db, task_id)
    view = task_view(task, user)
    if view is None:
        raise HTTPException(403, "Задание недоступно")
    return view


@router.get("/{task_id}/judge", response_model=Task, dependencies=[Depends(require_judge)],
            include_in_schema=False)
def judge_task(task_id: str, db: Session = Depends(get_db)):
    return find_task(db, task_id)


def create(db, payload, user):
    check_subject(user, payload.discipline_id)
    task = TaskModel(task_id=str(uuid4()), teacher_id=user.user_id,
                     **payload.model_dump(exclude={"test_cases", "language_codes"}))
    task.allowed_languages = languages(db, payload.language_codes)
    task.test_cases = [TestCaseModel(**item.model_dump()) for item in payload.test_cases]
    db.add(task)
    return task


@router.post("", response_model=Task)
def create_task(payload: TaskCreate, user: Profile = Depends(require_teacher), db: Session = Depends(get_db)):
    task = create(db, payload, user)
    db.commit()
    return task_view(task, user)


@router.post("/import")
def import_tasks(items: list[TaskCreate], copies: bool = False, user: Profile = Depends(require_teacher),
                 db: Session = Depends(get_db)):
    existing = {(subject, name.casefold()) for subject, name in
                db.query(TaskModel.discipline_id, TaskModel.title).filter_by(teacher_id=user.user_id)}
    count = 0
    for item in items:
        check_subject(user, item.discipline_id)
        key = (item.discipline_id, item.title.casefold())
        if not copies and key in existing:
            continue
        create(db, item, user)
        existing.add(key)
        count += 1
    db.commit()
    return {"created": count, "skipped": len(items) - count}


@router.patch("/{task_id}/edit", response_model=Task)
def edit_task(payload: TaskUpdate, task=Depends(own_task), user: Profile = Depends(require_teacher),
              db: Session = Depends(get_db)):
    if payload.discipline_id and payload.discipline_id != task.discipline_id:
        check_subject(user, payload.discipline_id)
        if task.assignments:
            raise HTTPException(409, "Нельзя менять дисциплину у назначенного задания")
    for key, value in payload.model_dump(exclude_unset=True, exclude={"test_cases", "language_codes"}).items():
        setattr(task, key, value)
    if payload.language_codes is not None:
        task.allowed_languages = languages(db, payload.language_codes)
    if payload.test_cases is not None:
        existing = {case.test_id: case for case in task.test_cases}
        updated = []
        for draft in payload.test_cases:
            case = TestCaseModel() if draft.test_id is None else existing.pop(draft.test_id, None)
            if case is None:
                raise HTTPException(409, "Список тестов изменился. Обновите страницу.")
            for key, value in draft.model_dump(exclude={"test_id"}).items():
                if key == "comment" and key not in draft.model_fields_set:
                    continue
                setattr(case, key, value)
            updated.append(case)
        task.test_cases = updated
    db.commit()
    return task_view(task, user)


@router.post("/{task_id}/assignments", response_model=Task)
def assign(task_id: str, payload: Assignment, task=Depends(own_task),
           user: Profile = Depends(require_teacher), db: Session = Depends(get_db)):
    if not user.allows(task.discipline_id, payload):
        raise HTTPException(404, "Получатель недоступен по этой дисциплине")
    if task.archived or not task.test_count:
        raise HTTPException(409, "Для назначения нужно активное задание с тестами")
    if payload.deadline <= datetime.now(timezone.utc):
        raise HTTPException(422, "Срок сдачи должен быть в будущем")
    db.execute(insert(AssignmentModel).values(task_id=task_id, **payload.model_dump())
               .on_conflict_do_update(index_elements=["task_id", "kind", "target"],
                                      set_={"deadline": payload.deadline}))
    db.commit()
    return task_view(task, user)


@router.delete("/{task_id}", status_code=204)
def delete_task(task=Depends(own_task), db: Session = Depends(get_db)):
    if any(a.deadline > datetime.now(timezone.utc) for a in task.assignments):
        raise HTTPException(409, "Есть активные назначения. Переместите задание в архив.")
    db.delete(task)
    db.commit()


def find_case(db, task_id, test_id):
    case = db.query(TestCaseModel).filter_by(task_id=task_id, test_id=test_id).first()
    if not case:
        raise HTTPException(404, "Тест не найден")
    return case


@router.get("/{task_id}/test-cases", response_model=list[TestCase])
def list_tests(task=Depends(get_task)):
    return task.test_cases


@router.get("/{task_id}/test-cases/{test_id}", response_model=TestCase)
def get_test(test_id: int, task=Depends(get_task)):
    for case in task.test_cases:
        if case.test_id == test_id:
            return case
    raise HTTPException(404, "Тест не найден")


@router.post("/{task_id}/test-cases", response_model=TestCase, dependencies=[Depends(own_task)])
def add_test(task_id: str, payload: NewTest, db: Session = Depends(get_db)):
    case = TestCaseModel(task_id=task_id, **payload.model_dump())
    db.add(case)
    db.commit()
    return case


@router.patch("/{task_id}/test-cases/{test_id}", response_model=TestCase, dependencies=[Depends(own_task)])
def edit_test(task_id: str, test_id: int, payload: TestCaseUpdate, db: Session = Depends(get_db)):
    case = find_case(db, task_id, test_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        if value is not None or key == "comment":
            setattr(case, key, value)
    if not (case.input_data or case.expected_output):
        raise HTTPException(422, "Заполните входные данные или ожидаемый ответ")
    db.commit()
    return case


@router.delete("/{task_id}/test-cases/{test_id}", status_code=204)
def remove_test(task_id: str, test_id: int, task=Depends(own_task), db: Session = Depends(get_db)):
    case = find_case(db, task_id, test_id)
    if (case.input_data or case.expected_output) and task.test_count == 1:
        raise HTTPException(409, "У задания должен остаться хотя бы один тест")
    db.delete(case)
    db.commit()
