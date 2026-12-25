"""Подготовка стенда сервисов заданий и отправок."""

import os
import subprocess
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
SERVICE_DIR = ROOT / 'system' / 'kgu-automated-code-check' / 'backend' / 'task-service'
SUBMODULE_DIR = ROOT / 'system' / 'kgu-automated-code-check'

API_URL = os.environ.get('TASK_SERVICE_URL', 'http://127.0.0.1:8000').rstrip('/')
SUBMISSION_URL = os.environ.get('SUBMISSION_SERVICE_URL', 'http://127.0.0.1:8001').rstrip('/')
JUDGE_URL = os.environ.get('JUDGE0_URL', 'http://127.0.0.1:2358').rstrip('/')
DB_HOST = os.environ.get('TASK_DB_HOST', '127.0.0.1')
DB_PORT = os.environ.get('TASK_DB_PORT', '5433')
DB_USER = os.environ.get('POSTGRES_USER', 'task')
DB_PASSWORD = os.environ.get('POSTGRES_PASSWORD', 'task')
DB_NAME = os.environ.get('POSTGRES_DB', 'task')
SUBMISSION_DB_URL = os.environ.get(
    'SUBMISSION_DATABASE_URL',
    'postgresql+psycopg2://sub:sub@127.0.0.1:5434/submission',
)
LANGUAGES = (
    ('python', 'Python 3'),
    ('cpp', 'C++'),
    ('java', 'Java'),
    ('csharp', 'C#'),
    ('c', 'C'),
    ('javascript', 'JavaScript'),
    ('go', 'Go'),
    ('rust', 'Rust'),
    ('pascal', 'Pascal'),
    ('kotlin', 'Kotlin'),
    ('typescript', 'TypeScript'),
)

_engine = None


def git_output(*args: str) -> str:
    """Выполнить git в каталоге submodule и вернуть stdout."""
    completed = subprocess.run(
        ['git', '-C', str(SUBMODULE_DIR), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return completed.stdout.strip()


def service_version() -> dict:
    """Прочитать коммит, ветку и адрес API сервиса."""
    sha = git_output('rev-parse', 'HEAD')
    branch = git_output('rev-parse', '--abbrev-ref', 'HEAD')

    return {
        'sha': sha,
        'short_sha': sha[:7],
        'branch': branch,
        'api_url': API_URL,
        'submission_url': SUBMISSION_URL,
    }


def _wait(url: str, timeout: float) -> dict:
    deadline = time.time() + timeout
    last_error = 'нет ответа'
    while time.time() < deadline:
        try:
            response = httpx.get(url, timeout=2)
            if response.status_code == 200:
                return response.json()
            last_error = f"HTTP {response.status_code}"
        except Exception as exc:
            last_error = str(exc)
        time.sleep(2)

    raise RuntimeError(
        f"Сервис недоступен по {url} в течение {timeout:.0f} с ({last_error}). "
        'Поднимите стенд командой .\\scripts\\run-tests.ps1'
    )


def wait_for_api(timeout: float = 90) -> dict:
    """Дождаться обоих сервисов и вернуть спецификацию задач."""
    _wait(f"{SUBMISSION_URL}/health", timeout)

    return _wait(f"{API_URL}/openapi.json", timeout)


def judge_available() -> bool:
    """Проверить, отвечает ли Judge0 на запрос списка языков."""
    try:
        response = httpx.get(f"{JUDGE_URL}/languages", timeout=3)
    except Exception:
        return False

    return response.status_code == 200


def engine():
    """Открыть подключение SQLAlchemy к базе стенда."""
    global _engine
    if _engine is None:
        if not (SERVICE_DIR / 'main.py').exists():
            raise RuntimeError(
                'Не найден backend/task-service. Проверьте submodule system/kgu-automated-code-check'
            )
        os.environ['DB_HOST'] = DB_HOST
        os.environ['DB_PORT'] = str(DB_PORT)
        os.environ['DB_USER'] = DB_USER
        os.environ['DB_PASSWORD'] = DB_PASSWORD
        os.environ['DB_NAME'] = DB_NAME

        import sys

        service_path = str(SERVICE_DIR)
        if service_path not in sys.path:
            sys.path.insert(0, service_path)
        from db.database import engine as service_engine

        _engine = service_engine

    return _engine


def reset_database() -> None:
    """Создать таблицы сервиса заданий, очистить их и вернуть справочник языков."""
    db = engine()
    import app.models.language  # noqa: F401
    import app.models.tasks  # noqa: F401
    import app.models.tests  # noqa: F401
    from db.database import Base
    from sqlalchemy import text

    Base.metadata.create_all(bind=db)
    with db.begin() as connection:
        connection.execute(
            text(
                'TRUNCATE TABLE test_cases, task_assignments, task_languages, '
                'tasks, languages RESTART IDENTITY CASCADE'
            )
        )
        connection.execute(
            text(
                'INSERT INTO languages (code, name) VALUES '
                + ', '.join(f"('{code}', '{name}')" for code, name in LANGUAGES)
            )
        )
    reset_submission_database()


def reset_submission_database() -> None:
    """Очистить таблицы сервиса отправок."""
    from sqlalchemy import create_engine, text

    submission = create_engine(SUBMISSION_DB_URL)
    with submission.begin() as connection:
        connection.execute(text(
            'TRUNCATE TABLE submission_results, submissions RESTART IDENTITY CASCADE'
        ))
    submission.dispose()


def count_cases(task_id: str) -> int:
    """Посчитать тест-кейсы задачи в базе стенда."""
    from sqlalchemy import text

    with engine().connect() as connection:
        return connection.execute(
            text('SELECT COUNT(*) FROM test_cases WHERE task_id = :task_id'),
            {'task_id': task_id},
        ).scalar_one()
