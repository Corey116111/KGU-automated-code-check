"""Испытания тестов учебного задания."""

import uuid

import pytest

from tests.helpers import assert_error, create_case, create_task
from tests.stand import count_cases


@pytest.mark.case('TC-CASE-001')
def test_create_case(teacher):
    """Проверить добавление теста к заданию."""
    task = create_task(teacher)
    created = create_case(teacher, task['task_id'])
    assert isinstance(created['test_id'], int)
    assert created['task_id'] == task['task_id']
    assert created['expected_output'] == '5'


@pytest.mark.case('TC-CASE-002')
def test_student_list_hides_private_case(client, teacher):
    """Проверить, что студент видит только открытый тест."""
    task = create_task(teacher)
    private = create_case(teacher, task['task_id'], is_public=False, input_data='9', expected_output='9')
    response = client.get(f"/api/tasks/{task['task_id']}/test-cases")
    assert response.status_code == 200, response.text
    ids = [item['test_id'] for item in response.json()]
    assert task['test_cases'][0]['test_id'] in ids
    assert private['test_id'] not in ids


@pytest.mark.case('TC-CASE-003')
def test_teacher_lists_private_case(teacher):
    """Проверить, что преподаватель видит закрытый тест."""
    task = create_task(teacher)
    private = create_case(teacher, task['task_id'], is_public=False)
    response = teacher.get(f"/api/tasks/{task['task_id']}/test-cases")
    assert response.status_code == 200, response.text
    assert private['test_id'] in [item['test_id'] for item in response.json()]


@pytest.mark.case('TC-CASE-004')
def test_student_cannot_read_private_case(client, teacher):
    """Проверить запрет чтения закрытого теста студентом."""
    task = create_task(teacher)
    private = create_case(teacher, task['task_id'], is_public=False)
    response = client.get(f"/api/tasks/{task['task_id']}/test-cases/{private['test_id']}")
    assert_error(response, 403, 'Откройте режим преподавателя')


@pytest.mark.case('TC-CASE-005')
def test_patch_case(teacher):
    """Проверить изменение теста."""
    task = create_task(teacher)
    created = create_case(teacher, task['task_id'])
    response = teacher.patch(
        f"/api/tasks/{task['task_id']}/test-cases/{created['test_id']}",
        json={'expected_output': '8', 'is_public': False},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body['expected_output'] == '8'
    assert body['is_public'] is False
    assert body['input_data'] == '2 3'


@pytest.mark.case('TC-CASE-006')
def test_delete_extra_case(teacher):
    """Проверить удаление одного из двух тестов."""
    task = create_task(teacher)
    extra = create_case(teacher, task['task_id'])
    deleted = teacher.delete(f"/api/tasks/{task['task_id']}/test-cases/{extra['test_id']}")
    assert deleted.status_code == 204, deleted.text
    missing = teacher.get(f"/api/tasks/{task['task_id']}/test-cases/{extra['test_id']}")
    assert_error(missing, 404, 'Тест не найден')


@pytest.mark.case('TC-CASE-007')
def test_last_case_cannot_be_deleted(teacher):
    """Проверить запрет удаления последнего теста."""
    task = create_task(teacher)
    test_id = task['test_cases'][0]['test_id']
    response = teacher.delete(f"/api/tasks/{task['task_id']}/test-cases/{test_id}")
    assert_error(response, 409, 'У задания должен остаться хотя бы один тест')


@pytest.mark.case('TC-CASE-008')
def test_create_case_missing_task(teacher):
    """Проверить добавление теста к отсутствующему заданию."""
    response = teacher.post(
        f"/api/tasks/{uuid.uuid4()}/test-cases",
        json={'input_data': '1', 'expected_output': '1', 'is_public': True},
    )
    assert_error(response, 404, 'Задание не найдено')


@pytest.mark.case('TC-CASE-009')
def test_get_missing_case(teacher):
    """Проверить чтение отсутствующего теста."""
    task = create_task(teacher)
    response = teacher.get(f"/api/tasks/{task['task_id']}/test-cases/999999")
    assert_error(response, 404, 'Тест не найден')


@pytest.mark.case('TC-CASE-010')
def test_empty_case_rejected(teacher):
    """Проверить отказ для теста без входа и ответа."""
    task = create_task(teacher)
    response = teacher.post(
        f"/api/tasks/{task['task_id']}/test-cases",
        json={'input_data': '', 'expected_output': '', 'is_public': True},
    )
    assert response.status_code == 422, response.text


@pytest.mark.case('TC-CASE-011')
def test_delete_task_deletes_cases(teacher):
    """Проверить, что удаление задания удаляет его тесты."""
    task = create_task(teacher)
    deleted = teacher.delete(f"/api/tasks/{task['task_id']}")
    assert deleted.status_code == 204, deleted.text
    assert count_cases(task['task_id']) == 0


@pytest.mark.case('TC-CASE-012')
def test_list_cases_of_unknown_task(client):
    """Проверить список тестов отсутствующего задания."""
    response = client.get(f"/api/tasks/{uuid.uuid4()}/test-cases")
    assert_error(response, 404, 'Задание не найдено')
