"""Испытания заданий, назначений и импорта."""

import uuid

import pytest

from tests.helpers import (
    assert_error,
    create_task,
    future_deadline,
    past_deadline,
    task_payload,
)


@pytest.mark.case('TC-TASK-001')
def test_list_tasks_empty(client):
    """Проверить пустой список заданий на чистой базе."""
    response = client.get('/api/tasks')
    assert response.status_code == 200, response.text
    assert response.json() == []


@pytest.mark.case('TC-TASK-002')
def test_create_task(teacher):
    """Проверить создание задания преподавателем."""
    created = create_task(teacher)
    uuid.UUID(created['task_id'])
    assert created['title'] == 'Сумма двух чисел'
    assert created['test_count'] == 1
    assert created['test_cases'][0]['expected_output'] == '3'
    assert created['allowed_languages'][0]['code'] == 'python'
    assert created['assignments'] == []


@pytest.mark.case('TC-TASK-003')
def test_get_task(client, teacher):
    """Проверить чтение задания по идентификатору."""
    created = create_task(teacher)
    response = client.get(f"/api/tasks/{created['task_id']}")
    assert response.status_code == 200, response.text
    assert response.json()['task_id'] == created['task_id']


@pytest.mark.case('TC-TASK-004')
def test_get_missing_task(client):
    """Проверить ответ для отсутствующего задания."""
    response = client.get(f"/api/tasks/{uuid.uuid4()}")
    assert_error(response, 404, 'Задание не найдено')


@pytest.mark.case('TC-TASK-005')
def test_student_cannot_create_task(client):
    """Проверить запрет создания задания студентом."""
    response = client.post('/api/tasks', json=task_payload())
    assert_error(response, 403, 'Откройте режим преподавателя')


@pytest.mark.case('TC-TASK-006')
def test_patch_task(teacher):
    """Проверить частичное изменение задания."""
    created = create_task(teacher)
    response = teacher.patch(
        f"/api/tasks/{created['task_id']}/edit",
        json={'title': 'Разность двух чисел', 'topic': 'Циклы'},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body['title'] == 'Разность двух чисел'
    assert body['topic'] == 'Циклы'
    assert body['description'] == created['description']


@pytest.mark.case('TC-TASK-007')
def test_patch_missing_task(teacher):
    """Проверить изменение отсутствующего задания."""
    response = teacher.patch(f"/api/tasks/{uuid.uuid4()}/edit", json={'title': 'Новое'})
    assert_error(response, 404, 'Задание не найдено')


@pytest.mark.case('TC-TASK-008')
def test_patch_null_title_rejected(teacher):
    """Проверить отказ при сбросе названия значением null."""
    created = create_task(teacher)
    response = teacher.patch(f"/api/tasks/{created['task_id']}/edit", json={'title': None})
    assert response.status_code == 422, response.text


@pytest.mark.case('TC-TASK-009')
def test_negative_time_limit_rejected(teacher):
    """Проверить отказ при отрицательном лимите времени."""
    response = teacher.post('/api/tasks', json=task_payload(time_limit=-1))
    assert response.status_code == 422, response.text
    assert teacher.get('/api/tasks').json() == []


@pytest.mark.case('TC-TASK-010')
def test_create_requires_test(teacher):
    """Проверить отказ при создании задания без тестов."""
    payload = task_payload()
    payload['test_cases'] = []
    response = teacher.post('/api/tasks', json=payload)
    assert response.status_code == 422, response.text


@pytest.mark.case('TC-TASK-011')
def test_delete_task(client, teacher):
    """Проверить удаление задания без активных назначений."""
    created = create_task(teacher)
    deleted = teacher.delete(f"/api/tasks/{created['task_id']}")
    assert deleted.status_code == 204, deleted.text
    missing = client.get(f"/api/tasks/{created['task_id']}")
    assert_error(missing, 404, 'Задание не найдено')


@pytest.mark.case('TC-TASK-012')
def test_student_cannot_delete_task(client, teacher):
    """Проверить запрет удаления задания студентом."""
    created = create_task(teacher)
    response = client.delete(f"/api/tasks/{created['task_id']}")
    assert_error(response, 403, 'Откройте режим преподавателя')


@pytest.mark.case('TC-TASK-013')
def test_student_does_not_see_archived_task(client, teacher):
    """Проверить, что студент не видит архивное задание."""
    created = create_task(teacher)
    archived = teacher.patch(f"/api/tasks/{created['task_id']}/edit", json={'archived': True})
    assert archived.status_code == 200, archived.text
    listed = client.get('/api/tasks')
    assert listed.json() == []
    hidden = client.get(f"/api/tasks/{created['task_id']}")
    assert_error(hidden, 403, 'Задание недоступно')
    visible = teacher.get(f"/api/tasks/{created['task_id']}")
    assert visible.status_code == 200, visible.text


@pytest.mark.case('TC-TASK-014')
def test_student_does_not_see_private_test(client, teacher):
    """Проверить, что студенту не отдаётся закрытый тест."""
    created = create_task(
        teacher,
        test_cases=[{'input_data': '1', 'expected_output': '1', 'is_public': False}],
    )
    response = client.get(f"/api/tasks/{created['task_id']}")
    assert response.status_code == 200, response.text
    assert response.json()['test_cases'] == []
    teacher_view = teacher.get(f"/api/tasks/{created['task_id']}")
    assert teacher_view.json()['test_cases'][0]['is_public'] is False


@pytest.mark.case('TC-TASK-015')
def test_assign_task_to_group(client, teacher):
    """Проверить назначение задания группе студента."""
    created = create_task(teacher)
    response = teacher.post(
        f"/api/tasks/{created['task_id']}/assignments",
        json={'kind': 'group', 'target': '23-ИСбо-1', 'deadline': future_deadline()},
    )
    assert response.status_code == 200, response.text
    listed = client.get('/api/tasks')
    assert [item['task_id'] for item in listed.json()] == [created['task_id']]


@pytest.mark.case('TC-TASK-016')
def test_assignment_hides_task_from_other_group(client, teacher):
    """Проверить, что чужая группа не видит назначение."""
    created = create_task(teacher)
    assigned = teacher.post(
        f"/api/tasks/{created['task_id']}/assignments",
        json={'kind': 'group', 'target': 'другая-группа', 'deadline': future_deadline()},
    )
    assert assigned.status_code == 200, assigned.text
    response = client.get(f"/api/tasks/{created['task_id']}")
    assert_error(response, 403, 'Задание недоступно')


@pytest.mark.case('TC-TASK-017')
def test_past_deadline_rejected(teacher):
    """Проверить отказ при сроке сдачи в прошлом."""
    created = create_task(teacher)
    response = teacher.post(
        f"/api/tasks/{created['task_id']}/assignments",
        json={'kind': 'student', 'target': 'u1', 'deadline': past_deadline()},
    )
    assert_error(response, 422, 'Срок сдачи должен быть в будущем')


@pytest.mark.case('TC-TASK-018')
def test_active_assignment_blocks_delete(teacher):
    """Проверить запрет удаления задания с активным назначением."""
    created = create_task(teacher)
    teacher.post(
        f"/api/tasks/{created['task_id']}/assignments",
        json={'kind': 'student', 'target': 'u1', 'deadline': future_deadline()},
    )
    response = teacher.delete(f"/api/tasks/{created['task_id']}")
    assert_error(response, 409, 'Есть активные назначения. Переместите задание в архив.')


@pytest.mark.case('TC-TASK-019')
def test_import_skips_existing_title(teacher):
    """Проверить пропуск уже существующего названия при импорте."""
    create_task(teacher, title='Уже есть')
    response = teacher.post('/api/tasks/import', json=[
        task_payload(title='Уже есть'),
        task_payload(title='Новое задание'),
    ])
    assert response.status_code == 200, response.text
    assert response.json() == {'created': 1, 'skipped': 1}


@pytest.mark.case('TC-TASK-020')
def test_import_can_copy_title(teacher):
    """Проверить импорт копии с тем же названием."""
    create_task(teacher, title='Копия')
    response = teacher.post(
        '/api/tasks/import',
        params={'copies': True},
        json=[task_payload(title='Копия')],
    )
    assert response.status_code == 200, response.text
    assert response.json()['created'] == 1
    assert len(teacher.get('/api/tasks').json()) == 2


@pytest.mark.case('TC-TASK-021')
def test_unknown_language_rejected(teacher):
    """Проверить отказ при неподдерживаемом языке."""
    response = teacher.post('/api/tasks', json=task_payload(language_codes=['brainfuck']))
    assert_error(response, 422, 'Выбран неподдерживаемый язык')
