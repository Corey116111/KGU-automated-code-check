"""Чтение каталога кейсов и сборка текстовой страницы."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
KIND_LABELS = {
    'regression': 'регрессионный',
    'contract': 'контрактный',
}


def catalog_path() -> Path:
    """Вернуть путь к файлу каталога."""
    return ROOT / 'docs' / 'catalog.yaml'


def load_catalog(path: Path | None = None) -> list[dict]:
    """Прочитать каталог кейсов из YAML."""
    target = path or catalog_path()
    data = yaml.safe_load(target.read_text(encoding='utf-8'))

    if not isinstance(data, list):
        raise ValueError('docs/catalog.yaml должен быть списком тест-кейсов')

    return data


def render_markdown(cases: list[dict]) -> str:
    """Собрать текстовую страницу каталога."""
    lines = [
        '# Каталог тест-кейсов task-service',
        '',
        'Страница собирается из `docs/catalog.yaml` при каждом прогоне. '
        'Текст кейса меняется в каталоге, а не в этом файле.',
        '',
        'Регрессионный кейс проверяет поведение, которое сервис уже выполняет. '
        'Контрактный кейс проверяет требование. Если текущий коммит требование не выполняет, '
        'в Excel остаётся статус «не пройден» до исправления сервиса.',
        '',
    ]
    for case in cases:
        lines.append(f"## {case['id']}. {case['title']}")
        lines.append('')
        lines.append('| | |')
        lines.append('| --- | --- |')
        lines.append(f"| Требование | {case['requirement']} |")
        lines.append(f"| Приоритет | {case['priority']} |")
        lines.append(f"| Вид | {KIND_LABELS.get(case['kind'], case['kind'])} |")
        lines.append(f"| Запрос | {case['method']} {case['path']} |")
        if case.get('defect'):
            lines.append(f"| Дефект | {case['defect']} |")
        lines.append('')
        lines.append(f"**Предусловия.** {case['preconditions']}")
        lines.append('')
        lines.append('**Шаги.**')
        lines.append('')
        for index, step in enumerate(case['steps'], start=1):
            lines.append(f"{index}. {step}")
        lines.append('')
        lines.append(f"**Ожидаемый результат.** {case['expected']}")
        lines.append('')
        if case.get('note'):
            lines.append(f"**Примечание.** {case['note']}")
            lines.append('')
    return '\n'.join(lines).rstrip() + '\n'
