import logging
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

import httpx
from fastapi import HTTPException

from app.core.config import settings
from app.db.database import SessionLocal
from app.models.submissions import SubmissionModel
from app.models.submission_results import SubmissionResultModel
from app.services.piston_client import RUNTIMES, execute_code


async def load_task(payload, user):
    try:
        key = (Path(settings.judge_key_file).read_text(encoding="ascii").strip()
               if settings.judge_key_file else settings.judge_key.get_secret_value())
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                f"{settings.task_service_url}/api/tasks/{quote(payload.task_id, safe='')}/judge",
                headers={"X-Judge-Key": key},
            )
            if response.status_code == 404:
                raise HTTPException(404, "Задание не найдено")
            response.raise_for_status()
            task = response.json()
    except (httpx.HTTPError, OSError):
        raise HTTPException(503, "Не удалось загрузить задание. Повторите отправку позже.")

    if task["teacher_id"] not in user.instructors.get(task["discipline_id"], []):
        raise HTTPException(403, "Задание недоступно вашей группе")
    if task["archived"]:
        raise HTTPException(403, "Задание в архиве")
    if task["assignments"]:
        deadlines = [
            datetime.fromisoformat(a["deadline"]) for a in task["assignments"]
            if a["target"] == (user.user_id if a["kind"] == "student" else user.group_id)
        ]
        if not deadlines:
            raise HTTPException(403, "Задание вам не назначено")
        if max(deadlines) <= datetime.now(timezone.utc):
            raise HTTPException(403, "Срок сдачи истёк")
    allowed = {lang["code"] for lang in task["allowed_languages"]} or RUNTIMES.keys()
    if payload.language_code not in allowed or payload.language_code not in RUNTIMES:
        raise HTTPException(422, "Язык недоступен для этого задания")
    task["test_cases"] = [c for c in task["test_cases"] if c["input_data"] or c["expected_output"]]
    return task


def normalize_output(output):
    return "\n".join(line.rstrip() for line in output.split("\n")).rstrip()


def clean_output(output):
    return (output or "").replace("\x00", "�")


async def execute(payload, task, stdin, expected=None):
    result = await execute_code(
        payload.language_code, payload.source_code, stdin,
        task["time_limit"], task["memory_limit"],
    )
    compile_result = result.get("compile")
    if compile_result and (compile_result["code"] != 0 or compile_result.get("status")):
        if compile_result.get("status") == "XX":
            raise RuntimeError("Piston sandbox failed during compilation")
        return dict(
            verdict="Compilation Error", stdout="",
            stderr=clean_output(compile_result.get("output") or compile_result.get("message")),
            time_ms=None, memory_kb=None,
        )

    run = result["run"]
    status = run.get("status")
    stdout = run.get("stdout") or ""
    if status == "XX":
        raise RuntimeError("Piston sandbox failed during execution")
    if status == "TO":
        verdict = "Time Limit Exceeded"
    elif status in {"OL", "EL"}:
        verdict = "Output Limit Exceeded"
    elif status or run["code"] != 0:
        verdict = "Runtime Error"
    elif expected is not None and normalize_output(stdout) != normalize_output(expected):
        verdict = "Wrong Answer"
    else:
        verdict = "Accepted"

    time = run.get("cpu_time")
    memory = run.get("memory")
    return dict(
        verdict=verdict,
        stdout=clean_output(stdout),
        stderr=clean_output(run.get("stderr") or run.get("message")),
        time_ms=round(time) if time is not None else None,
        memory_kb=round(memory / 1024) if memory is not None else None,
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
                    comment=case.get("comment"),
                    **data,
                ))
                db.commit()
            submission.status = "done"
            submission.verdict = verdict
        except Exception:
            db.rollback()
            logging.exception("Piston failed for %s", submission_id)
            submission.status = "error"
            submission.verdict = "Проверка прервалась. Отправьте решение ещё раз."
        db.commit()
