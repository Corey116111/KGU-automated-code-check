"""Запись результатов прогона в книгу Excel по коммитам сервиса."""

from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from tests.reporting.catalog import KIND_LABELS, render_markdown

HEADER_FILL = PatternFill('solid', fgColor='1F4E79')
HEADER_FONT = Font(color='FFFFFF', bold=True)
TITLE_FONT = Font(bold=True, size=14, color='1F4E79')
THIN = Border(
    left=Side(style='thin', color='D9D9D9'),
    right=Side(style='thin', color='D9D9D9'),
    top=Side(style='thin', color='D9D9D9'),
    bottom=Side(style='thin', color='D9D9D9'),
)
WRAP = Alignment(wrap_text=True, vertical='top')
STATUS_FILLS = {
    'пройден': PatternFill('solid', fgColor='C6EFCE'),
    'не пройден': PatternFill('solid', fgColor='FFC7CE'),
    'ошибка': PatternFill('solid', fgColor='F8CBAD'),
    'пропущен': PatternFill('solid', fgColor='FFE699'),
    '—': PatternFill('solid', fgColor='F2F2F2'),
}
HISTORY_HEADERS = [
    'Прогон',
    'Дата',
    'Версия API',
    'Ветка',
    'Коммит',
    'ID теста',
    'Статус',
    'Длительность, мс',
    'Сообщение',
]
REGISTRY_HEADERS = [
    'ID',
    'Название',
    'Требование',
    'Приоритет',
    'Вид',
    'Метод',
    'Путь',
    'Предусловия',
    'Шаги',
    'Ожидаемый результат',
    'Дефект',
    'Примечание',
]


def write_report(results, stand, catalog, workbook_path: Path, markdown_path: Path) -> Path:
    """Обновить книгу результатов и текстовый каталог."""
    versions, cells, comments, titles, history = _load_previous(workbook_path)
    catalog_by_id = {case['id']: case for case in catalog}
    sha = stand.get('sha') or 'unknown'
    header = (
        f"v{stand.get('api_version', '?')}\n"
        f"{stand.get('branch', '?')}@{stand.get('short_sha', sha[:7])}"
    )
    current = next((version for version in versions if version['sha'] == sha), None)

    if current is None:
        versions.append({'sha': sha, 'header': header, 'date': stand.get('started_at', '')})
    else:
        current['header'] = header
        current['date'] = stand.get('started_at', '')

    by_id = {result['id']: result for result in results}
    ordered_ids = list(catalog_by_id)
    for test_id in list(titles) + list(by_id):
        if test_id not in ordered_ids:
            ordered_ids.append(test_id)

    for test_id in ordered_ids:
        for version in versions:
            cells.setdefault((test_id, version['sha']), '—')
        result = by_id.get(test_id)
        if result is None:
            continue
        cells[(test_id, sha)] = result['status']
        if result.get('message'):
            comments[(test_id, sha)] = result['message']
        else:
            comments.pop((test_id, sha), None)

    run_id = f"{stand.get('started_at', '')} {stand.get('short_sha', '')}".strip()
    for result in results:
        history.append(
            [
                run_id,
                stand.get('started_at', ''),
                stand.get('api_version', ''),
                stand.get('branch', ''),
                sha,
                result['id'],
                result['status'],
                result['duration_ms'],
                result.get('message') or '',
            ]
        )

    workbook = Workbook()
    _write_summary(workbook.active, versions, cells, ordered_ids)
    _write_matrix(
        workbook.create_sheet('Матрица версий'),
        versions,
        cells,
        comments,
        titles,
        catalog_by_id,
        ordered_ids,
    )
    _write_history(workbook.create_sheet('История прогонов'), history)
    _write_registry(workbook.create_sheet('Реестр тестов'), catalog)
    workbook.properties.title = 'Результаты тестирования task-service'
    workbook.properties.creator = 'mispis-tests'

    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(render_markdown(catalog), encoding='utf-8')
    return _save(workbook, workbook_path)


def _load_previous(path: Path):
    """Прочитать уже записанные версии, ячейки и историю."""
    versions, cells, comments, titles, history = [], {}, {}, {}, []
    if not path.exists():
        return versions, cells, comments, titles, history
    workbook = load_workbook(path)
    if 'Матрица версий' in workbook.sheetnames:
        sheet = workbook['Матрица версий']
        column = 5
        while sheet.cell(2, column).value:
            versions.append(
                {
                    'sha': str(sheet.cell(2, column).value),
                    'header': sheet.cell(3, column).value or '',
                    'date': sheet.cell(4, column).value or '',
                }
            )
            column += 1
        row = 6
        while sheet.cell(row, 1).value:
            test_id = str(sheet.cell(row, 1).value)
            titles[test_id] = sheet.cell(row, 2).value or test_id
            for index, version in enumerate(versions):
                value = sheet.cell(row, 5 + index).value or '—'
                cells[(test_id, version['sha'])] = str(value)
                comment = sheet.cell(row, 5 + index).comment
                if comment is not None and comment.text:
                    comments[(test_id, version['sha'])] = str(comment.text)
            row += 1

    if 'История прогонов' in workbook.sheetnames:
        sheet = workbook['История прогонов']
        for row in sheet.iter_rows(min_row=2, values_only=True):
            if not row or row[0] is None:
                continue
            values = list(row[: len(HISTORY_HEADERS)])
            values.extend([''] * (len(HISTORY_HEADERS) - len(values)))
            history.append(values)

    workbook.close()

    return versions, cells, comments, titles, history


def _write_summary(sheet, versions, cells, ordered_ids):
    """Записать лист сводки по коммитам."""
    sheet.title = 'Сводка'
    sheet['A1'] = 'Сводка по версиям task-service'
    sheet['A1'].font = TITLE_FONT
    sheet.merge_cells('A1:J1')
    sheet['A2'] = (
        'Колонка матрицы — последний прогон коммита. Каждый запуск дополнительно '
        'дописывается в лист «История прогонов». Знак «—» означает, что на этой версии тест не выполнялся.'
    )
    sheet.merge_cells('A2:J2')
    sheet['A2'].alignment = WRAP
    sheet.row_dimensions[2].height = 32
    headers = [
        'Коммит',
        'Версия',
        'Дата прогона',
        'Пройден',
        'Не пройден',
        'Ошибка',
        'Пропущен',
        'Не запускался',
        'Всего в реестре',
        'Доля пройденных',
    ]
    for column, header in enumerate(headers, start=1):
        _header(sheet.cell(4, column), header)
    for row, version in enumerate(versions, start=5):
        counts = {'пройден': 0, 'не пройден': 0, 'ошибка': 0, 'пропущен': 0, '—': 0}
        for test_id in ordered_ids:
            status = cells.get((test_id, version['sha']), '—')
            counts[status] = counts.get(status, 0) + 1
        judged = sum(counts[name] for name in ('пройден', 'не пройден', 'ошибка', 'пропущен'))
        share = '—' if judged == 0 else f"{counts['пройден'] / judged:.1%}"
        values = [
            version['sha'],
            version['header'].replace('\n', ' '),
            str(version['date']),
            counts['пройден'],
            counts['не пройден'],
            counts['ошибка'],
            counts['пропущен'],
            counts['—'],
            len(ordered_ids),
            share,
        ]
        for column, value in enumerate(values, start=1):
            cell = sheet.cell(row, column, value)
            cell.border = THIN
            cell.alignment = WRAP
        sheet.cell(row, 1).number_format = '@'
    sheet.auto_filter.ref = f"A4:J{max(4, 4 + len(versions))}"
    sheet.row_dimensions[1].height = 22
    widths = [44, 42, 22, 14, 16, 12, 14, 18, 20, 20]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    legend_row = 6 + len(versions)
    sheet.cell(legend_row, 1, 'Как читать следующий прогон').font = Font(bold=True)
    sheet.cell(
        legend_row + 1,
        1,
        'Тот же коммит submodule обновляет свою колонку в матрице и добавляет строки в историю. '
        'Новый коммит добавляет колонку справа. Новый тест добавляет строку; в старых колонках у неё стоит «—».',
    )
    sheet.merge_cells(start_row=legend_row + 1, start_column=1, end_row=legend_row + 1, end_column=10)
    sheet.cell(legend_row + 1, 1).alignment = WRAP
    sheet.row_dimensions[legend_row + 1].height = 32


def _write_matrix(sheet, versions, cells, comments, titles, catalog_by_id, ordered_ids):
    """Записать матрицу статусов по коммитам."""
    sheet['A1'] = 'Матрица результатов по коммитам task-service'
    sheet['A1'].font = TITLE_FONT
    sheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max(4, 4 + len(versions)))
    labels = {2: 'Коммит', 3: 'Версия', 4: 'Последний прогон'}
    for row, label in labels.items():
        cell = sheet.cell(row, 1, label)
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = HEADER_FILL
    for index, version in enumerate(versions):
        column = 5 + index
        sha_cell = sheet.cell(2, column, version['sha'])
        sha_cell.number_format = '@'
        sha_cell.alignment = WRAP
        header_cell = sheet.cell(3, column, version['header'])
        header_cell.alignment = WRAP
        header_cell.font = Font(bold=True)
        sheet.cell(4, column, str(version['date'])).alignment = WRAP
        sheet.column_dimensions[get_column_letter(column)].width = 24
    for column, header in enumerate(['ID', 'Название', 'Требование', 'Приоритет'], start=1):
        _header(sheet.cell(5, column), header)
    for index in range(len(versions)):
        _header(sheet.cell(5, 5 + index), 'Статус')
    for row, test_id in enumerate(ordered_ids, start=6):
        case = catalog_by_id.get(test_id, {})
        values = [
            test_id,
            case.get('title') or titles.get(test_id) or test_id,
            case.get('requirement', '—'),
            case.get('priority', '—'),
        ]
        for column, value in enumerate(values, start=1):
            cell = sheet.cell(row, column, value)
            cell.alignment = WRAP
            cell.border = THIN
        for index, version in enumerate(versions):
            status = cells.get((test_id, version['sha']), '—')
            cell = sheet.cell(row, 5 + index, status)
            cell.fill = STATUS_FILLS.get(status, STATUS_FILLS['—'])
            cell.border = THIN
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            message = comments.get((test_id, version['sha']))
            if message:
                cell.comment = Comment(str(message)[:1500], 'стенд')
    sheet.freeze_panes = 'E6'
    sheet.auto_filter.ref = f"A5:{get_column_letter(4 + max(len(versions), 1))}{5 + len(ordered_ids)}"
    sheet.column_dimensions['A'].width = 16
    sheet.column_dimensions['B'].width = 48
    sheet.column_dimensions['C'].width = 16
    sheet.column_dimensions['D'].width = 14
    sheet.row_dimensions[3].height = 36
    sheet.auto_filter.ref = f"A5:{get_column_letter(max(4, 4 + len(versions)))}{max(5, 5 + len(ordered_ids))}"


def _write_history(sheet, history):
    """Записать журнал всех прогонов."""
    for column, header in enumerate(HISTORY_HEADERS, start=1):
        _header(sheet.cell(1, column), header)
    for row, values in enumerate(history, start=2):
        for column, value in enumerate(values, start=1):
            cell = sheet.cell(row, column, value)
            cell.alignment = WRAP
            cell.border = THIN
            if column == 7 and value in STATUS_FILLS:
                cell.fill = STATUS_FILLS[value]
        sheet.cell(row, 5).number_format = '@'
    last_row = max(1, 1 + len(history))
    sheet.auto_filter.ref = f"A1:I{last_row}"
    sheet.freeze_panes = 'A2'
    widths = [28, 22, 14, 22, 44, 16, 14, 18, 80]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width


def _write_registry(sheet, catalog):
    """Записать паспорта кейсов."""
    for column, header in enumerate(REGISTRY_HEADERS, start=1):
        _header(sheet.cell(1, column), header)
    for row, case in enumerate(catalog, start=2):
        values = [
            case['id'],
            case['title'],
            case['requirement'],
            case['priority'],
            KIND_LABELS.get(case['kind'], case['kind']),
            case['method'],
            case['path'],
            case['preconditions'],
            '\n'.join(f"{index}. {step}" for index, step in enumerate(case['steps'], start=1)),
            case['expected'],
            case.get('defect') or '—',
            case.get('note') or '—',
        ]
        for column, value in enumerate(values, start=1):
            cell = sheet.cell(row, column, value)
            cell.alignment = WRAP
            cell.border = THIN
        sheet.row_dimensions[row].height = 48
    last_row = max(1, 1 + len(catalog))
    sheet.auto_filter.ref = f"A1:L{last_row}"
    sheet.freeze_panes = 'B2'
    widths = [16, 42, 14, 14, 18, 12, 36, 36, 46, 46, 14, 40]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = width


def _header(cell, value):
    """Оформить ячейку шапки таблицы."""
    cell.value = value
    cell.fill = HEADER_FILL
    cell.font = HEADER_FONT
    cell.alignment = Alignment(wrap_text=True, vertical='center', horizontal='center')
    cell.border = THIN


def _save(workbook: Workbook, path: Path) -> Path:
    """Сохранить книгу, а при занятом файле записать копию."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        workbook.save(path)
        return path
    except PermissionError:
        fallback = path.with_name(path.stem + '-locked' + path.suffix)
        workbook.save(fallback)
        return fallback
