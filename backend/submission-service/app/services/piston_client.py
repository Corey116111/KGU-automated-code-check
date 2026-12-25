import httpx

from app.core.config import settings


# Application code, package name, Piston language, version and source filename.
RUNTIMES = {
    "python": ("python", "python", "3.12.0", "main.py"),
    "csharp": ("mono", "csharp", "6.12.0", "Main.cs"),
}


async def execute_code(language_code, source_code, stdin, time_limit, memory_limit):
    _, language, version, filename = RUNTIMES[language_code]
    async with httpx.AsyncClient(timeout=settings.piston_timeout) as client:
        response = await client.post(
            f"{settings.piston_url.rstrip('/')}/execute",
            json={
                "language": language,
                "version": version,
                "files": [{"name": filename, "content": source_code}],
                "stdin": stdin,
                "run_cpu_time": time_limit * 1000,
                "run_timeout": (time_limit + 5) * 1000,
                "run_memory_limit": memory_limit * 1024 * 1024,
            },
        )
        response.raise_for_status()
        return response.json()
