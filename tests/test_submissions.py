"""Испытания сервиса отправок решений."""

import uuid

import pytest

from tests.helpers import (
    assert_error,
    create_task,
    future_deadline,
    submission_payload,
    wait_submission,
)


@pytest.mark.case('TC-SUB-001')
def test_submission_health(submission):
    """Проверить готовность сервиса отправок."""
    response = submission.get('/health')
    assert response.status_code == 200, response.text
    assert response.json()['status'] == 'ok'


@pytest.mark.case('TC-SUB-002')
def test_history_empty(submission):
    """Проверить пустую историю отправок."""
    response = submission.get('/api/submissions')
    assert response.status_code == 200, response.text
    assert response.json() == []


@pytest.mark.case('TC-SUB-003')
def test_missing_submission(submission):
    """Проверить ответ для отсутствующей отправки."""
    response = submission.get(f"/api/submissions/{uuid.uuid4()}")
    assert_error(response, 404, 'Отправка не найдена')


@pytest.mark.case('TC-SUB-004')
def test_empty_source_rejected(submission, teacher):
    """Проверить отказ для пустого исходного кода."""
    task = create_task(teacher)
    response = submission.post('/api/submissions', json=submission_payload(task['task_id'], source_code='   '))
    assert response.status_code == 422, response.text


@pytest.mark.case('TC-SUB-005')
def test_missing_task_rejected(submission):
    """Проверить отказ, если задания нет."""
    response = submission.post('/api/submissions', json=submission_payload(str(uuid.uuid4())))
    assert_error(response, 404, 'Задание не найдено')


@pytest.mark.case('TC-SUB-006')
def test_disallowed_language_rejected(submission, teacher):
    """Проверить отказ для языка, не разрешённого заданием."""
    task = create_task(teacher, language_codes=['python'])
    response = submission.post(
        '/api/submissions',
        json=submission_payload(task['task_id'], language_code='cpp'),
    )
    assert_error(response, 422, 'Язык недоступен для этого задания')


@pytest.mark.case('TC-SUB-007')
def test_archived_task_rejected(submission, teacher):
    """Проверить отказ для архивного задания."""
    task = create_task(teacher)
    archived = teacher.patch(f"/api/tasks/{task['task_id']}/edit", json={'archived': True})
    assert archived.status_code == 200, archived.text
    response = submission.post('/api/submissions', json=submission_payload(task['task_id']))
    assert_error(response, 403, 'Задание в архиве')


@pytest.mark.case('TC-SUB-008')
def test_unassigned_student_rejected(submission, teacher):
    """Проверить отказ студента, которому задание не назначено."""
    task = create_task(teacher)
    teacher.post(
        f"/api/tasks/{task['task_id']}/assignments",
        json={'kind': 'student', 'target': 'other', 'deadline': future_deadline()},
    )
    response = submission.post('/api/submissions', json=submission_payload(task['task_id']))
    assert_error(response, 403, 'Задание вам не назначено')


@pytest.mark.case('TC-SUB-009')
def test_appeal_before_check_rejected(submission):
    """Проверить отказ апелляции до завершённой проверки."""
    response = submission.post(
        f"/api/submissions/{uuid.uuid4()}/appeal",
        json={'comment': 'Прошу пересмотреть вердикт'},
    )
    assert_error(response, 409, 'Апелляция недоступна')


@pytest.mark.case('TC-SUB-010')
def test_accepted_solution(submission, teacher, judge_ready):
    """Проверить вердикт принятого решения."""
    if not judge_ready:
        pytest.skip('Judge0 недоступен')
    task = create_task(teacher)
    created = submission.post('/api/submissions', json=submission_payload(task['task_id']))
    assert created.status_code == 202, created.text
    finished = wait_submission(submission, created.json()['submission_id'])
    assert finished['status'] == 'done', finished
    assert finished['verdict'] == 'Accepted'
    assert finished['total'] == 1
    assert finished['results'][0]['verdict'] == 'Accepted'


@pytest.mark.case('TC-SUB-011')
def test_wrong_answer(submission, teacher, judge_ready):
    """Проверить вердикт неверного ответа."""
    if not judge_ready:
        pytest.skip('Judge0 недоступен')
    task = create_task(teacher)
    payload = submission_payload(task['task_id'], source_code='print(0)\n')
    created = submission.post('/api/submissions', json=payload)
    assert created.status_code == 202, created.text
    finished = wait_submission(submission, created.json()['submission_id'])
    assert finished['status'] == 'done', finished
    assert finished['verdict'] == 'Wrong Answer'


@pytest.mark.case('TC-SUB-012')
def test_run_public_sample(submission, teacher, judge_ready):
    """Проверить пробный запуск на открытом входе."""
    if not judge_ready:
        pytest.skip('Judge0 недоступен')
    task = create_task(teacher)
    payload = submission_payload(task['task_id'])
    payload['stdin'] = '4 5'
    response = submission.post('/api/submissions/run', json=payload)
    assert response.status_code == 200, response.text
    assert response.json()['stdout'].strip() == '9'


@pytest.mark.case('TC-SUB-013')
def test_appeal_once(submission, teacher, judge_ready):
    """Проверить одну апелляцию и отказ повторной."""
    if not judge_ready:
        pytest.skip('Judge0 недоступен')
    task = create_task(teacher)
    created = submission.post('/api/submissions', json=submission_payload(task['task_id']))
    finished = wait_submission(submission, created.json()['submission_id'])
    appeal = submission.post(
        f"/api/submissions/{finished['submission_id']}/appeal",
        json={'comment': 'Тест составлен неоднозначно'},
    )
    assert appeal.status_code == 200, appeal.text
    assert appeal.json()['appeal'] == 'Тест составлен неоднозначно'
    repeated = submission.post(
        f"/api/submissions/{finished['submission_id']}/appeal",
        json={'comment': 'Повтор'},
    )
    assert_error(repeated, 409, 'Апелляция недоступна')


@pytest.mark.case('TC-SUB-014')
def test_history_is_private(submission, teacher, judge_ready):
    """Проверить, что история другого студента не содержит чужую отправку."""
    if not judge_ready:
        pytest.skip('Judge0 недоступен')
    task = create_task(teacher)
    created = submission.post('/api/submissions', json=submission_payload(task['task_id']))
    wait_submission(submission, created.json()['submission_id'])
    own = submission.get('/api/submissions', params={'student_id': 'u1'})
    foreign = submission.get('/api/submissions', params={'student_id': 'u2'})
    assert len(own.json()) == 1
    assert foreign.json() == []
    hidden = submission.get(
        f"/api/submissions/{created.json()['submission_id']}",
        params={'student_id': 'u2'},
    )
    assert_error(hidden, 404, 'Отправка не найдена')
