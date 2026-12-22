import logging
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.submissions import SubmissionModel
from app.schemas.submissions import Appeal, Run, Submission, SubmissionBase, Summary
from app.services.judge_runner import execute, load_task, run_judge

router = APIRouter()


@router.post("/run")
async def run_code(payload: Run):
    task = await load_task(payload)
    try:
        return await execute(payload, task, payload.stdin)
    except Exception:
        logging.exception("Judge0 run failed")
        raise HTTPException(503, "Среда выполнения недоступна. Повторите запуск позже.")


@router.post("", response_model=Submission, status_code=202)
async def create_submission(payload: SubmissionBase, background_tasks: BackgroundTasks,
                            db: Session = Depends(get_db)):
    task = await load_task(payload)
    if not task["test_cases"]:
        raise HTTPException(409, "У задания пока нет тестов")
    submission = SubmissionModel(
        submission_id=str(uuid4()), task_title=task["title"], total=len(task["test_cases"]),
        **payload.model_dump(exclude={"group"}),
    )
    db.add(submission)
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
