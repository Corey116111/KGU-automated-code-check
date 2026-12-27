from datetime import datetime, timezone
from time import perf_counter

from sqlalchemy import text, update
from sqlalchemy.orm import Session

from app.models.submission_runs import SubmissionRunModel
from app.models.submissions import SubmissionModel
from app.schemas.submissions import IntegritySummary, Run


def lock_attempt_history(db: Session, student_id: str, task_id: str) -> None:
    # Serialize run registration and submission creation for this student and task.
    # PostgreSQL releases this lock at commit or rollback.
    db.execute(
        text("SELECT pg_advisory_xact_lock(hashtext(:student_id), hashtext(:task_id))"),
        {"student_id": student_id, "task_id": task_id},
    )


def register_run(db: Session, payload: Run, task: dict, student_id: str, group_id: str) -> str:
    def normalize_input(value: str) -> str:
        return value.replace("\r\n", "\n").rstrip("\n")

    stdin = normalize_input(payload.stdin)
    matches_public_input = any(
        case["is_public"] and normalize_input(case["input_data"]) == stdin
        for case in task["test_cases"]
    )
    lock_attempt_history(db, student_id, payload.task_id)
    run = SubmissionRunModel(
        group_id=group_id,
        discipline_id=task["discipline_id"],
        student_id=student_id,
        task_id=payload.task_id,
        language_code=payload.language_code,
        source_code=payload.source_code,
        started_at=datetime.now(timezone.utc),
        matches_public_input=matches_public_input,
    )
    db.add(run)
    db.flush()
    run_id = run.run_id
    db.commit()
    return run_id


def finish_run(db: Session, run_id: str, start: float, output: dict | None) -> None:
    db.execute(
        update(SubmissionRunModel).where(SubmissionRunModel.run_id == run_id).values(
            status="done" if output is not None else "error",
            finished_at=datetime.now(timezone.utc),
            duration_ms=round((perf_counter() - start) * 1000),
            verdict=output["verdict"] if output is not None else None,
            time_ms=output["time_ms"] if output is not None else None,
        )
    )
    db.commit()


def attach_runs(db: Session, submission: SubmissionModel) -> None:
    db.execute(
        update(SubmissionRunModel).where(
            SubmissionRunModel.student_id == submission.student_id,
            SubmissionRunModel.group_id == submission.group_id,
            SubmissionRunModel.discipline_id == submission.discipline_id,
            SubmissionRunModel.task_id == submission.task_id,
            SubmissionRunModel.submission_id.is_(None),
        ).values(submission_id=submission.submission_id)
    )


def build_integrity_summary(db: Session, submission: SubmissionModel) -> IntegritySummary:
    runs = db.query(SubmissionRunModel).filter_by(submission_id=submission.submission_id).order_by(
        SubmissionRunModel.started_at, SubmissionRunModel.run_id,
    ).all()
    # The existing submissions table stores naive UTC timestamps.
    submitted_at = submission.created_at.replace(tzinfo=timezone.utc)
    first_run_at = runs[0].started_at if runs else None
    versions = {(run.language_code, run.source_code) for run in runs}
    versions.add((submission.language_code, submission.source_code))
    return IntegritySummary(
        submission_id=submission.submission_id,
        student_id=submission.student_id,
        task_id=submission.task_id,
        submitted_at=submitted_at,
        language_code=submission.language_code,
        submitted_source_code=submission.source_code,
        first_run_at=first_run_at,
        elapsed_seconds=(submitted_at - first_run_at).total_seconds() if first_run_at else None,
        run_count=len(runs),
        custom_input_run_count=sum(not run.matches_public_input for run in runs),
        code_version_count=len(versions),
        runs=runs,
    )
