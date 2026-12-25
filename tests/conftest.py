"""Фикстуры стенда и запись результатов прогона в Excel."""

from datetime import datetime

import httpx
import pytest

from tests.reporting.catalog import load_catalog
from tests.reporting.excel_report import write_report
from tests.stand import (
    ROOT,
    judge_available,
    reset_database,
    service_version,
    wait_for_api,
)

RESULTS: list[dict] = []
STAND: dict = {}


def _case_id(item) -> str | None:
    """Достать идентификатор кейса из маркера теста."""
    marker = item.get_closest_marker('case')
    if marker is None or not marker.args:
        return None

    return str(marker.args[0])


def pytest_sessionstart(session):
    """Запомнить время начала прогона."""
    STAND['started_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def pytest_collection_finish(session):
    """Проверить, что каталог и тесты ссылаются на одни и те же кейсы."""
    catalog_ids = [case['id'] for case in load_catalog()]
    found = []
    missing_marker = []
    for item in session.items:
        case_id = _case_id(item)
        if case_id is None:
            missing_marker.append(item.nodeid)
        else:
            found.append(case_id)

    if missing_marker:
        raise pytest.UsageError('Нет маркера case у тестов: ' + ', '.join(missing_marker))

    duplicates = sorted({case_id for case_id in found if found.count(case_id) > 1})

    if duplicates:
        raise pytest.UsageError('Повторяются идентификаторы: ' + ', '.join(duplicates))

    unknown = sorted(set(found) - set(catalog_ids))
    not_executed = sorted(set(catalog_ids) - set(found))

    if unknown or not_executed:
        raise pytest.UsageError(
            'Каталог и тесты разошлись. '
            f"Нет в каталоге: {unknown or '—'}. "
            f"Нет автотеста: {not_executed or '—'}."
        )


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Сохранить исход теста для журнала Excel."""
    outcome = yield
    report = outcome.get_result()
    decisive = report.when == 'call' or (report.when == 'setup' and report.failed)

    if not decisive:
        return

    message = ''

    if report.failed or report.skipped:
        message = str(report.longrepr)
        if len(message) > 1500:
            message = message[-1500:]

    if report.skipped:
        status = 'пропущен'
    elif report.failed and report.when != 'call':
        status = 'ошибка'
    elif report.failed:
        status = 'не пройден'
    elif report.passed:
        status = 'пройден'
    else:
        status = 'ошибка'

    RESULTS.append(
        {
            'id': _case_id(item) or item.nodeid,
            'status': status,
            'duration_ms': int(report.duration * 1000),
            'message': message,
        }
    )


@pytest.fixture(scope='session', autouse=True)
def stand():
    """Дождаться сервиса и запомнить его версию."""
    spec = wait_for_api()
    info = service_version()
    info['api_version'] = str(spec.get('info', {}).get('version') or 'unknown')
    STAND.update(info)
    yield STAND


@pytest.fixture(autouse=True)
def clean_database(stand):
    """Очистить таблицы стенда перед тестом."""
    reset_database()
    yield


@pytest.fixture
def client(stand):
    """Открыть HTTP-клиент к сервису заданий."""
    with httpx.Client(base_url=stand['api_url'], timeout=20.0) as http:
        yield http


@pytest.fixture
def teacher(stand):
    """Открыть клиент преподавателя."""
    with httpx.Client(
        base_url=stand['api_url'],
        timeout=20.0,
        headers={'X-Mode': 'teacher'},
    ) as http:
        yield http


@pytest.fixture
def submission(stand):
    """Открыть HTTP-клиент к сервису отправок."""
    with httpx.Client(base_url=stand['submission_url'], timeout=30.0) as http:
        yield http


@pytest.fixture(scope='session')
def judge_ready(stand):
    """Сообщить, доступна ли среда выполнения кода."""
    return judge_available()


def pytest_sessionfinish(session, exitstatus):
    """Записать книгу Excel и текст каталога."""
    if not RESULTS or getattr(session.config.option, 'collectonly', False):
        return
    stand = dict(STAND)
    if not stand.get('sha'):
        try:
            stand.update(service_version())
        except Exception:
            stand.setdefault('sha', 'unknown')
            stand.setdefault('short_sha', 'unknown')
            stand.setdefault('branch', 'unknown')
    stand.setdefault('api_version', 'unknown')
    stand.setdefault('started_at', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    path = write_report(
        results=RESULTS,
        stand=stand,
        catalog=load_catalog(),
        workbook_path=ROOT / 'reports' / 'test-results.xlsx',
        markdown_path=ROOT / 'docs' / 'test-cases.md',
    )
    reporter = session.config.pluginmanager.get_plugin('terminalreporter')
    if reporter:
        reporter.write_sep('=', f"Excel-отчёт: {path}")
