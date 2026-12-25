from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from io import BytesIO

from openpyxl import Workbook, load_workbook
from openpyxl.cell import Cell
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.worksheet import Worksheet

from app.business.errors import Invalid
from app.business.text import fold, tidy

ADVICE = "Hãy dùng tệp mẫu của hệ thống."
AUTHOR = "Hệ thống quản lý khóa luận tốt nghiệp"
CHOICES = "Danh mục"
LAST_ROW = 1000
TEXT = "@"
HEAD = PatternFill("solid", fgColor="EAF3EE")


@dataclass(frozen=True)
class Column:
    name: str
    width: int
    choices: Sequence[str] = ()


@dataclass(frozen=True)
class Row:
    number: int
    cells: Mapping[str, str]


def text_of(value: object) -> str:
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return "" if value is None else tidy(str(value))


def read(data: bytes, columns: Sequence[str], required: Sequence[str]) -> list[Row]:
    try:
        book = load_workbook(BytesIO(data), read_only=True, data_only=True)
        head, *lines = book.worksheets[0].iter_rows(values_only=True)
    except Exception as error:
        raise Invalid(f"Không đọc được tệp. {ADVICE}") from error
    places = {fold(text_of(cell)): index for index, cell in enumerate(head)}
    missing = [name for name in required if fold(name) not in places]
    if missing:
        raise Invalid(f"Tệp thiếu cột {', '.join(missing)}. {ADVICE}")
    found = {name: places[fold(name)] for name in columns if fold(name) in places}
    rows = [
        Row(number, {name: text_of(line[place]) for name, place in found.items()})
        for number, line in enumerate(lines, 2)
    ]
    rows = [row for row in rows if any(row.cells.values())]
    if not rows:
        raise Invalid("Tệp chưa có dòng nào để thêm.")
    return rows


def build(title: str, columns: Sequence[Column]) -> bytes:
    book = Workbook()
    book.properties.creator = AUTHOR
    sheet, choices = book.active, book.create_sheet(CHOICES)
    sheet.title, sheet.freeze_panes = title, "A2"
    for index, column in enumerate(columns, 1):
        letter = get_column_letter(index)
        write_head(sheet.cell(1, index, column.name))
        sheet.column_dimensions[letter].width = column.width
        sheet.column_dimensions[letter].number_format = TEXT
        if column.choices:
            source = add_choices(choices, column)
            rule = DataValidation("list", formula1=source, allow_blank=True, showErrorMessage=True)
            rule.error = "Hãy chọn một giá trị trong danh sách."
            rule.add(f"{letter}2:{letter}{LAST_ROW}")
            sheet.add_data_validation(rule)
    buffer = BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def write_head(cell: Cell) -> None:
    cell.font, cell.fill = Font(bold=True), HEAD


def add_choices(sheet: Worksheet, column: Column) -> str:
    place = sheet.max_column + (sheet.cell(1, 1).value is not None)
    letter = get_column_letter(place)
    write_head(sheet.cell(1, place, column.name))
    sheet.column_dimensions[letter].width = column.width
    for index, value in enumerate(column.choices, 2):
        sheet.cell(index, place, value)
    return f"'{CHOICES}'!${letter}$2:${letter}${len(column.choices) + 1}"
