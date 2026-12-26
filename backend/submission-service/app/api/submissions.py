import logging
from secrets import compare_digest
from time import perf_counter
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Security
from fastapi.security import APIKeyHeader
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.database import get_db
from app.models.submissions import SubmissionModel
from app.schemas.submissions import Appeal, IntegritySummary, Run, Submission, SubmissionBase, Summary
from app.services.integrity import (
    attach_runs, build_integrity_summary, finish_run, lock_attempt_history, register_run,
)
from app.services.judge_runner import execute, load_task, run_judge

router = APIRouter()
integrity_key = APIKeyHeader(name="X-Integrity-Token", auto_error=False)


def require_integrity_access(token: str | None = Security(integrity_key)) -> None:
    secret = settings.integrity_token.get_secret_value() if settings.integrity_token else ""
    if not secret:
        raise HTTPException(503, "Доступ к отчётам о самостоятельности не настроен")
    if token is None or not compare_digest(token.encode(), secret.encode()):
        raise HTTPException(403, "Требуется ключ доступа к сводке")


@router.post("/run")
async def run_code(payload: Run, db: Session = Depends(get_db)):
    task = await load_task(payload)
    run_id = register_run(db, payload, task)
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
                            db: Session = Depends(get_db)):
    task = await load_task(payload)
    if not task["test_cases"]:
        raise HTTPException(409, "У задания пока нет тестов")
    lock_attempt_history(db, payload.student_id, payload.task_id)
    submission = SubmissionModel(
        submission_id=str(uuid4()), task_title=task["title"], total=len(task["test_cases"]),
        **payload.model_dump(exclude={"group"}),
    )
    db.add(submission)
    db.flush()
    attach_runs(db, submission)
    db.commit()
    background_tasks.add_task(run_judge, submission.submission_id, payload, task)
    return submission


@router.get("", response_model=list[Summary])
def history(student_id: str = "u1", task_id: str | None = None, db: Session = Depends(get_db)):
    query = db.query(SubmissionModel).filter_by(student_id=student_id)
    if task_id:
        query = query.filter_by(task_id=task_id)
    return query.order_by(SubmissionModel.created_at.desc()).all()


@router.get("/{submission_id}", response_model=Submission)
def get_submission(submission_id: str, student_id: str = "u1", db: Session = Depends(get_db)):
    sub = db.query(SubmissionModel).filter_by(submission_id=submission_id, student_id=student_id).first()
    if not sub:
        raise HTTPException(404, "Отправка не найдена")
    return sub


@router.get(
    "/{submission_id}/integrity", response_model=IntegritySummary,
    dependencies=[Depends(require_integrity_access)],
)
def get_integrity(submission_id: str, db: Session = Depends(get_db)):
    """История пробных запусков и версии кода, связанные с отправкой."""
    submission = db.get(SubmissionModel, submission_id)
    if not submission:
        raise HTTPException(404, "Отправка не найдена")
    return build_integrity_summary(db, submission)


@router.post("/{submission_id}/appeal", response_model=Submission)
def appeal(submission_id: str, payload: Appeal, student_id: str = "u1", db: Session = Depends(get_db)):
    sub = db.query(SubmissionModel).filter_by(
        submission_id=submission_id, student_id=student_id
    ).with_for_update().first()
    if not sub or sub.status != "done" or sub.appeal:
        raise HTTPException(409, "Апелляция недоступна")
    sub.appeal = payload.comment
    db.commit()
    return sub
