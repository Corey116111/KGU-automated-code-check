import logging
from time import perf_counter
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import tuple_
from sqlalchemy.orm import Session

from app.api.auth import Profile, current_user, require_student, require_teacher
from app.db.database import get_db
from app.models.submissions import SubmissionModel
from app.schemas.submissions import Appeal, IntegritySummary, Run, Submission, SubmissionBase, Summary
from app.services.integrity import (
    attach_runs, build_integrity_summary, finish_run, lock_attempt_history, register_run,
)
from app.services.judge_runner import execute, load_task, run_judge

router = APIRouter()


@router.post("/run")
async def run_code(payload: Run, user: Profile = Depends(require_student), db: Session = Depends(get_db)):
    task = await load_task(payload, user)
    run_id = register_run(db, payload, task, user.user_id, user.group_id)
    start = perf_counter()
    try:
        output = await execute(payload, task, payload.stdin)
    except Exception as exc:
        finish_run(db, run_id, start, None)
        logging.exception("Piston run failed")
        raise HTTPException(503, "Среда выполнения недоступна. Повторите запуск позже.") from exc
    finish_run(db, run_id, start, output)
    return output


@router.post("", response_model=Submission, status_code=202)
async def create_submission(payload: SubmissionBase, background_tasks: BackgroundTasks,
                            user: Profile = Depends(require_student), db: Session = Depends(get_db)):
    task = await load_task(payload, user)
    if not task["test_cases"]:
        raise HTTPException(409, "У задания пока нет тестов")
    lock_attempt_history(db, user.user_id, payload.task_id)
    submission = SubmissionModel(
        group_id=user.group_id, discipline_id=task["discipline_id"], teacher_id=task["teacher_id"],
        submission_id=str(uuid4()), task_title=task["title"], total=len(task["test_cases"]),
        student_id=user.user_id, **payload.model_dump(),
    )
    db.add(submission)
    db.flush()
    attach_runs(db, submission)
    db.commit()
    background_tasks.add_task(run_judge, submission.submission_id, payload, task)
    return submission


def visible_submissions(db: Session, user: Profile):
    query = db.query(SubmissionModel)
    if user.role == "student":
        return query.filter_by(student_id=user.user_id)
    # Match both pairs. A transfer must not expose work from the previous group.
    pairs = [(subject, group) for subject, groups in user.groups.items() for group in groups]
    return query.filter(
        SubmissionModel.teacher_id == user.user_id,
        tuple_(SubmissionModel.discipline_id, SubmissionModel.group_id).in_(pairs),
        tuple_(SubmissionModel.student_id, SubmissionModel.group_id).in_(list(user.students.items())),
    )


@router.get("", response_model=list[Summary])
def history(student_id: str | None = None, task_id: str | None = None,
            discipline_id: str | None = None, group_id: str | None = None,
            user: Profile = Depends(current_user), db: Session = Depends(get_db)):
    query = visible_submissions(db, user)
    if discipline_id:
        query = query.filter_by(discipline_id=discipline_id)
    if group_id:
        query = query.filter_by(group_id=group_id)
    if student_id:
        query = query.filter_by(student_id=student_id)
    if task_id:
        query = query.filter_by(task_id=task_id)
    return query.order_by(SubmissionModel.created_at.desc()).all()


@router.get("/{submission_id}", response_model=Submission)
def get_submission(submission_id: str, user: Profile = Depends(current_user), db: Session = Depends(get_db)):
    sub = visible_submissions(db, user).filter_by(submission_id=submission_id).first()
    if not sub:
        raise HTTPException(404, "Отправка не найдена")
    return sub


@router.get("/{submission_id}/integrity", response_model=IntegritySummary)
def get_integrity(submission_id: str, user: Profile = Depends(require_teacher), db: Session = Depends(get_db)):
    """История пробных запусков и версии кода, связанные с отправкой."""
    submission = visible_submissions(db, user).filter_by(submission_id=submission_id).first()
    if not submission:
        raise HTTPException(404, "Отправка не найдена")
    return build_integrity_summary(db, submission)


@router.post("/{submission_id}/appeal", response_model=Submission)
def appeal(submission_id: str, payload: Appeal, user: Profile = Depends(require_student),
           db: Session = Depends(get_db)):
    sub = db.query(SubmissionModel).filter_by(
        submission_id=submission_id, student_id=user.user_id
    ).with_for_update().first()
    if not sub or sub.status != "done" or sub.appeal:
        raise HTTPException(409, "Апелляция недоступна")
    sub.appeal = payload.comment
    db.commit()
    return sub
