import httpx
import base64
import asyncio
from typing import Optional
from app.core.config import settings

def _encode(text: str) -> str:
    return base64.b64encode(text.encode()).decode()

def _decode(text: Optional[str]) -> str:
    if not text:
        return ""
    return base64.b64decode(text).decode(errors="replace").replace("\x00", "�")

class Judge0Client:
    def __init__(self, base_url: str = None):
        self.base_url = base_url or settings.judge0_url

    async def submit(self, source_code: str, language_id: int, stdin: str,
                     expected_output: str | None, time_limit: int, memory_limit: int) -> str:
        """Отправляет код в Judge0, возвращает token."""
        async with httpx.AsyncClient(timeout=settings.judge0_timeout) as client:
            resp = await client.post(
                f"{self.base_url}/submissions?base64_encoded=true",
                json={
                    "source_code": _encode(source_code),
                    "language_id": language_id,
                    "stdin": _encode(stdin),
                    "expected_output": _encode(expected_output) if expected_output is not None else None,
                    "cpu_time_limit": time_limit,
                    "memory_limit": memory_limit * 1024,  # Judge0 в KB
                },
            )
            resp.raise_for_status()
            return resp.json()["token"]

    async def wait_for_result(self, token: str) -> dict:
        """Опрашивает Judge0, пока не получит финальный статус."""
        for _ in range(settings.max_poll_attempts):
            async with httpx.AsyncClient(timeout=settings.judge0_timeout) as client:
                resp = await client.get(
                    f"{self.base_url}/submissions/{token}",
                    params={
                        "base64_encoded": "true",
                        "fields": "stdout,stderr,status,time,memory,compile_output",
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                status_id = data.get("status", {}).get("id")

                if status_id not in (1, 2):
                    return data
            await asyncio.sleep(settings.poll_interval)
        raise TimeoutError(f"Judge0 token {token} не завершился за отведённое время")
