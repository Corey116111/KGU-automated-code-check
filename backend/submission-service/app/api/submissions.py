from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models.submissions import SubmissionModel
from app.schemas.submissions import SubmissionBase, Submission
from app.services.judge_runner import run_judge
import uuid

router = APIRouter()

@router.post("", response_model=Submission, status_code=202)
async def create_submission(payload: SubmissionBase, background_tasks: BackgroundTasks,
                            db: Session = Depends(get_db)):
    sub_id = str(uuid.uuid4())
    submission = SubmissionModel(
        submission_id=sub_id,
        task_id=payload.task_id,
        language_code=payload.language_code,
        source_code=payload.source_code,
        status="pending",
    )
    db.add(submission)
    db.commit()
    db.refresh(submission)

    background_tasks.add_task(run_judge, sub_id)
    return submission

@router.get("/{submission_id}", response_model=Submission)
def get_submission(submission_id: str, db: Session = Depends(get_db)):
    sub = db.query(SubmissionModel).filter_by(submission_id=submission_id).first()
    if not sub:
        raise HTTPException(404, "Посылка не найдена")
    return sub
