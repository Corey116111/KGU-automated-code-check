from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, selectinload

from app.models.language import LanguageModel
from app.models.tasks import AssignmentModel, TaskModel
from app.models.tests import TestCaseModel
from app.schemas.language import Language
from app.schemas.tasks import Assignment, NewTest, Task, TaskCreate, TaskUpdate
from app.schemas.tests import TestCase, TestCaseUpdate
from db.database import get_db

router = APIRouter()
LANGUAGES = {
    "python": "Python 3", "cpp": "C++", "java": "Java", "csharp": "C#",
    "c": "C", "javascript": "JavaScript", "go": "Go", "rust": "Rust",
    "pascal": "Pascal", "kotlin": "Kotlin", "typescript": "TypeScript",
}


def seed_languages(db):
    values = [dict(code=code, name=name) for code, name in LANGUAGES.items()]
    db.execute(insert(LanguageModel).values(values).on_conflict_do_nothing(index_elements=["code"]))


def require_teacher(x_mode: str = Header(default="student")):
    # Local mode selector until university sign-in is connected.
    if x_mode != "teacher":
        raise HTTPException(403, "Откройте режим преподавателя")


teacher = [Depends(require_teacher)]


def find_task(db, task_id, lock=False):
    query = db.query(TaskModel).filter_by(task_id=task_id)
    task = (query.with_for_update() if lock else query).first()
    if not task:
        raise HTTPException(404, "Задание не найдено")
    return task


def languages(db, codes):
    if not set(codes).issubset(LANGUAGES):
        raise HTTPException(422, "Выбран неподдерживаемый язык")
    return db.query(LanguageModel).filter(LanguageModel.code.in_(codes)).all()


def student_view(task, student, group):
    if task.archived:
        return None
    view = Task.model_validate(task)
    view.assignments = [a for a in view.assignments if
                        a.target == (student if a.kind == "student" else group)]
    if task.assignments and not view.assignments:
        return None
    view.test_cases = [c for c in view.test_cases if c.is_public and (c.input_data or c.expected_output)]
    return view


@router.get("/languages", response_model=list[Language])
def get_languages(db: Session = Depends(get_db)):
    return languages(db, list(LANGUAGES))


@router.get("", response_model=list[Task])
def list_tasks(student: str = "u1", group: str = "23-ИСбо-1",
               x_mode: str = Header(default="student"), db: Session = Depends(get_db)):
    tasks = db.query(TaskModel).options(
        selectinload(TaskModel.test_cases), selectinload(TaskModel.allowed_languages),
        selectinload(TaskModel.assignments)
    ).order_by(TaskModel.title).all()
    if x_mode == "teacher":
        return tasks
    return [view for t in tasks if (view := student_view(t, student, group))]


@router.get("/{task_id}", response_model=Task)
def get_task(task_id: str, student: str = "u1", group: str = "23-ИСбо-1",
             x_mode: str = Header(default="student"), db: Session = Depends(get_db)):
    task = find_task(db, task_id)
    if x_mode == "teacher":
        return task
    view = student_view(task, student, group)
    if view is None:
        raise HTTPException(403, "Задание недоступно")
    return view


def create(db, payload):
    task = TaskModel(task_id=str(uuid4()), **payload.model_dump(exclude={"test_cases", "language_codes"}))
    task.allowed_languages = languages(db, payload.language_codes)
    task.test_cases = [TestCaseModel(**item.model_dump()) for item in payload.test_cases]
    db.add(task)
    return task


@router.post("", response_model=Task, dependencies=teacher)
def create_task(payload: TaskCreate, db: Session = Depends(get_db)):
    task = create(db, payload)
    db.commit()
    return task


@router.post("/import", dependencies=teacher)
def import_tasks(items: list[TaskCreate], copies: bool = False, db: Session = Depends(get_db)):
    existing = {name.casefold() for name, in db.query(TaskModel.title)}
    count = 0
    for item in items:
        if not copies and item.title.casefold() in existing:
            continue
        create(db, item)
        existing.add(item.title.casefold())
        count += 1
    db.commit()
    return {"created": count, "skipped": len(items) - count}


@router.patch("/{task_id}/edit", response_model=Task, dependencies=teacher)
def edit_task(task_id: str, payload: TaskUpdate, db: Session = Depends(get_db)):
    task = find_task(db, task_id, lock=True)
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
                setattr(case, key, value)
            updated.append(case)
        task.test_cases = updated
    db.commit()
    return task


@router.post("/{task_id}/assignments", response_model=Task, dependencies=teacher)
def assign(task_id: str, payload: Assignment, db: Session = Depends(get_db)):
    task = find_task(db, task_id, lock=True)
    if task.archived or not task.test_count:
        raise HTTPException(409, "Для назначения нужно активное задание с тестами")
    if payload.deadline <= datetime.now(timezone.utc):
        raise HTTPException(422, "Срок сдачи должен быть в будущем")
    db.execute(insert(AssignmentModel).values(task_id=task_id, **payload.model_dump())
               .on_conflict_do_update(index_elements=["task_id", "kind", "target"],
                                      set_={"deadline": payload.deadline}))
    db.commit()
    return task


@router.delete("/{task_id}", status_code=204, dependencies=teacher)
def delete_task(task_id: str, db: Session = Depends(get_db)):
    task = find_task(db, task_id, lock=True)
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
def list_tests(task_id: str, x_mode: str = Header(default="student"), db: Session = Depends(get_db)):
    cases = find_task(db, task_id).test_cases
    return [case for case in cases if case.is_public or x_mode == "teacher"]


@router.get("/{task_id}/test-cases/{test_id}", response_model=TestCase)
def get_test(task_id: str, test_id: int, x_mode: str = Header(default="student"), db: Session = Depends(get_db)):
    case = find_case(db, task_id, test_id)
    if not case.is_public:
        require_teacher(x_mode)
    return case


@router.post("/{task_id}/test-cases", response_model=TestCase, dependencies=teacher)
def add_test(task_id: str, payload: NewTest, db: Session = Depends(get_db)):
    find_task(db, task_id, lock=True)
    case = TestCaseModel(task_id=task_id, **payload.model_dump())
    db.add(case)
    db.commit()
    return case


@router.patch("/{task_id}/test-cases/{test_id}", response_model=TestCase, dependencies=teacher)
def edit_test(task_id: str, test_id: int, payload: TestCaseUpdate, db: Session = Depends(get_db)):
    find_task(db, task_id, lock=True)
    case = find_case(db, task_id, test_id)
    for key, value in payload.model_dump(exclude_none=True).items():
        setattr(case, key, value)
    if not (case.input_data or case.expected_output):
        raise HTTPException(422, "Заполните входные данные или ожидаемый ответ")
    db.commit()
    return case


@router.delete("/{task_id}/test-cases/{test_id}", status_code=204, dependencies=teacher)
def remove_test(task_id: str, test_id: int, db: Session = Depends(get_db)):
    task = find_task(db, task_id, lock=True)
    case = find_case(db, task_id, test_id)
    if (case.input_data or case.expected_output) and task.test_count == 1:
        raise HTTPException(409, "У задания должен остаться хотя бы один тест")
    db.delete(case)
    db.commit()
