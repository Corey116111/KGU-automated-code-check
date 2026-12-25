"""Испытания справочника языков и доступности сервиса заданий."""

import pytest


@pytest.mark.case('TC-SMOKE-001')
def test_openapi_available(client):
    """Проверить, что сервис заданий публикует OpenAPI."""
    response = client.get('/openapi.json')
    assert response.status_code == 200, response.text
    spec = response.json()
    assert spec['info']['version']
    assert '/api/tasks' in spec['paths']
    assert '/api/tasks/languages' in spec['paths']
    assert '/api/tasks/import' in spec['paths']


@pytest.mark.case('TC-SMOKE-002')
def test_task_health(client):
    """Проверить готовность сервиса заданий."""
    response = client.get('/health')
    assert response.status_code == 200, response.text
    assert response.json()['status'] == 'ok'


@pytest.mark.case('TC-LANG-001')
def test_list_languages(client):
    """Проверить справочник поддерживаемых языков."""
    response = client.get('/api/tasks/languages')
    assert response.status_code == 200, response.text
    codes = {item['code'] for item in response.json()}
    assert 'python' in codes
    assert 'cpp' in codes
    assert len(codes) == 11
