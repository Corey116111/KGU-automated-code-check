import logging
from datetime import datetime, timezone
from urllib.parse import quote

import httpx
from fastapi import HTTPException

from app.core.config import settings
from app.db.database import SessionLocal
from app.models.submissions import SubmissionModel
from app.models.submission_results import SubmissionResultModel
from app.services.judge0_client import Judge0Client, _decode

LANGUAGE_MAP = {
    "python": 71, "csharp": 51, "cpp": 54, "java": 62, "c": 50,
    "javascript": 63, "go": 60, "rust": 73, "pascal": 67, "kotlin": 78, "typescript": 74,
}


async def load_task(payload):
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                f"{settings.task_service_url}/api/tasks/{quote(payload.task_id, safe='')}",
                headers={"X-Mode": "teacher"},
            )
            if response.status_code == 404:
                raise HTTPException(404, "Задание не найдено")
            response.raise_for_status()
            task = response.json()
    except httpx.HTTPError:
        raise HTTPException(503, "Не удалось загрузить задание. Повторите отправку позже.")

    if task["archived"]:
        raise HTTPException(403, "Задание в архиве")
    if task["assignments"]:
        deadlines = [
            datetime.fromisoformat(a["deadline"]) for a in task["assignments"]
            if a["target"] == (payload.student_id if a["kind"] == "student" else payload.group)
        ]
        if not deadlines:
            raise HTTPException(403, "Задание вам не назначено")
        if max(deadlines) <= datetime.now(timezone.utc):
            raise HTTPException(403, "Срок сдачи истёк")
    allowed = {lang["code"] for lang in task["allowed_languages"]} or LANGUAGE_MAP.keys()
    if payload.language_code not in allowed or payload.language_code not in LANGUAGE_MAP:
        raise HTTPException(422, "Язык недоступен для этого задания")
    task["test_cases"] = [c for c in task["test_cases"] if c["input_data"] or c["expected_output"]]
    return task


async def execute(payload, task, stdin, expected=None):
    client = Judge0Client()
    token = await client.submit(
        source_code=payload.source_code, language_id=LANGUAGE_MAP[payload.language_code],
        stdin=stdin, expected_output=expected, time_limit=task["time_limit"],
        memory_limit=task["memory_limit"],
    )
    result = await client.wait_for_result(token)
    status = result["status"]
    if status["id"] == 13:
        raise RuntimeError("Judge0 Internal Error")
    output = _decode(result.get("stdout"))
    verdict = status["description"]
    if expected == "" and output.strip() and status["id"] == 3:
        verdict = "Wrong Answer"
    return dict(
        verdict=verdict,
        stdout=output,
        stderr=_decode(result.get("compile_output") or result.get("stderr")),
        time_ms=round(float(result["time"]) * 1000) if result.get("time") is not None else None,
        memory_kb=result.get("memory"),
    )


async def run_judge(submission_id, payload, task):
    with SessionLocal() as db:
        submission = db.get(SubmissionModel, submission_id)
        if not submission:
            return
        try:
            submission.status = "running"
            db.commit()
            verdict = "Accepted"
            for case in task["test_cases"]:
                data = await execute(payload, task, case["input_data"], case["expected_output"])
                if verdict == "Accepted":
                    verdict = data["verdict"]
                if not case["is_public"]:
                    data["stdout"] = data["stderr"] = None
                db.add(SubmissionResultModel(
                    submission_id=submission_id, test_id=case["test_id"], is_public=case["is_public"],
                    input_data=case["input_data"] if case["is_public"] else None,
                    expected_output=case["expected_output"] if case["is_public"] else None,
                    **data,
                ))
                db.commit()
            submission.status = "done"
            submission.verdict = verdict
        except Exception:
            db.rollback()
            logging.exception("Judge0 failed for %s", submission_id)
            submission.status = "error"
            submission.verdict = "Проверка прервалась. Отправьте решение ещё раз."
        db.commit()
