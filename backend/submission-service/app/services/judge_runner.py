import httpx
from sqlalchemy.orm import Session
from app.models.submissions import SubmissionModel
from app.models.submission_results import SubmissionResultModel
from app.services.judge0_client import Judge0Client, _decode
from app.core.config import settings
from app.db.database import SessionLocal

LANGUAGE_MAP = {"python": 71, "csharp": 51, "cpp": 54, "java": 62}

async def run_judge(submission_id: str):
    db = SessionLocal()
    try:
        await _run_judge(submission_id, db)
    finally:
        db.close()


async def _run_judge(submission_id: str, db: Session):
    submission = db.query(SubmissionModel).filter_by(submission_id=submission_id).first()
    if not submission:
        return

    submission.status = "running"
    db.commit()

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            task_response = await client.get(f"{settings.task_service_url}/api/tasks/{submission.task_id}")
            task_response.raise_for_status()
            task = task_response.json()
            tests_response = await client.get(f"{settings.task_service_url}/api/tasks/{submission.task_id}/test-cases")
            tests_response.raise_for_status()
            test_cases = tests_response.json()
    except Exception as e:
        submission.status = "error"
        submission.verdict = f"Не удалось получить тесты: {e}"
        db.commit()
        return

    if not test_cases:
        submission.status = "done"
        submission.verdict = "Нет тест-кейсов"
        db.commit()
        return

    language_id = LANGUAGE_MAP.get(submission.language_code)
    if not language_id:
        submission.status = "error"
        submission.verdict = f"Язык не поддерживается: {submission.language_code}"
        db.commit()
        return

    client = Judge0Client()
    all_accepted = True
    technical_error = None

    for tc in test_cases:
        try:
            token = await client.submit(
                source_code=submission.source_code,
                language_id=language_id,
                stdin=tc["input_data"],
                expected_output=tc["expected_output"],
                time_limit=task.get("time_limit", 20),
                memory_limit=task.get("memory_limit", 256),
            )
            result = await client.wait_for_result(token)
        except Exception as e:
            db.add(SubmissionResultModel(
                submission_id=submission_id,
                test_id=tc["test_id"],
                verdict="Judge Error",
                stderr=str(e),
            ))
            db.commit()
            all_accepted = False
            technical_error = str(e)
            continue

        status_desc = result.get("status", {}).get("description", "Unknown")
        db.add(SubmissionResultModel(
            submission_id=submission_id,
            test_id=tc["test_id"],
            verdict=status_desc,
            time_ms=int(float(result["time"]) * 1000) if result.get("time") else None,
            memory_kb=result.get("memory"),
            stdout=_decode(result.get("stdout")),
            stderr=_decode(result.get("stderr") or result.get("compile_output")),
        ))
        db.commit()

        if status_desc not in ("Accepted",):
            all_accepted = False
            # Проверяем остальные тесты, чтобы показать полный результат запуска.

    submission.status = "error" if technical_error else "done"
    submission.verdict = technical_error or ("Accepted" if all_accepted else "Not Accepted")
    db.commit()
