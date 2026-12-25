"""Вспомогательные запросы к API заданий и отправок."""

import time
from datetime import datetime, timedelta, timezone

import httpx

TEACHER = {'X-Mode': 'teacher'}


def future_deadline(days: int = 2) -> str:
    """Вернуть срок сдачи в будущем в формате ISO."""
    moment = datetime.now(timezone.utc) + timedelta(days=days)

    return moment.isoformat()


def past_deadline() -> str:
    """Вернуть уже наступивший срок сдачи."""
    moment = datetime.now(timezone.utc) - timedelta(hours=1)

    return moment.isoformat()


def task_payload(**overrides) -> dict:
    """Собрать тело задания и перекрыть переданные поля."""
    payload = {
        'title': 'Сумма двух чисел',
        'topic': 'Арифметика',
        'difficulty': 'easy',
        'description': 'Сложите два целых числа из входных данных.',
        'time_limit': 2,
        'memory_limit': 128,
        'language_codes': ['python'],
        'test_cases': [
            {'input_data': '1 2', 'expected_output': '3', 'is_public': True},
        ],
    }
    payload.update(overrides)

    return payload


def create_task(client: httpx.Client, **overrides) -> dict:
    """Создать задание от имени преподавателя и вернуть тело ответа."""
    response = client.post('/api/tasks', json=task_payload(**overrides), headers=TEACHER)
    assert response.status_code == 200, response.text

    return response.json()


def create_case(client: httpx.Client, task_id: str, **overrides) -> dict:
    """Добавить тест задания и вернуть тело ответа."""
    payload = {'input_data': '2 3', 'expected_output': '5', 'is_public': True}
    payload.update(overrides)
    response = client.post(
        f"/api/tasks/{task_id}/test-cases",
        json=payload,
        headers=TEACHER,
    )
    assert response.status_code == 200, response.text

    return response.json()


def assert_error(response: httpx.Response, status: int, detail: str) -> None:
    """Проверить код ответа и текст ошибки."""
    assert response.status_code == status, response.text
    assert response.json()['detail'] == detail


def submission_payload(task_id: str, **overrides) -> dict:
    """Собрать тело отправки решения."""
    payload = {
        'task_id': task_id,
        'language_code': 'python',
        'source_code': 'print(sum(map(int, input().split())))\n',
        'student_id': 'u1',
        'group': '23-ИСбо-1',
    }
    payload.update(overrides)

    return payload


def wait_submission(client: httpx.Client, submission_id: str, timeout: float = 60) -> dict:
    """Дождаться конечного статуса отправки."""
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        response = client.get('/api/submissions/' + submission_id)
        assert response.status_code == 200, response.text
        last = response.json()
        if last['status'] in ('done', 'error'):
            return last
        time.sleep(1)

    raise AssertionError(f"Отправка {submission_id} не завершилась: {last}")
