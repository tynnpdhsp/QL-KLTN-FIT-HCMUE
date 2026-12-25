from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import TYPE_CHECKING

from app.business.errors import BusinessError, Invalid, Refused
from app.business.status import Degree, RoleName, Title
from app.business.text import fold
from app.business.user import Account, Category, Study, User, Work
from app.infrastructure import sheets
from app.infrastructure.sheets import Column, Row

if TYPE_CHECKING:
    from app.business.period import Period
    from app.data.log import EmailDB
    from app.data.period import EnrollmentDB
    from app.data.user import CategoryDB, DepartmentDB, MajorDB, UserDB

NAME = "Họ và tên"
CODE = "Mã số SV"
EMAIL = "Email"
MAJOR = "Ngành"
COURSE = "Khóa"
CLASS = "Lớp"
PROGRAM = "Hệ đào tạo"
DEPARTMENT = "Bộ môn"
TITLE = "Học hàm"
DEGREE = "Học vị"
WORKPLACE = "Đơn vị công tác"
STUDENT_COLUMNS = (NAME, CODE, EMAIL, MAJOR, COURSE, CLASS, PROGRAM)
LECTURER_COLUMNS = (NAME, EMAIL, DEPARTMENT, TITLE, DEGREE, WORKPLACE)

type Cells = Mapping[str, str]


class RosterKind(StrEnum):
    STUDENT = "student"
    LECTURER = "lecturer"


@dataclass(frozen=True)
class Failure:
    row: int
    person: str
    reason: str


@dataclass
class Report:
    added: int = 0
    failed: list[Failure] = field(default_factory=list)


def add_each(rows: Sequence[Row], add: Callable[[Cells], object]) -> Report:
    report = Report()
    for row in rows:
        try:
            add(row.cells)
        except BusinessError as error:
            person = next(filter(None, map(row.cells.get, (NAME, CODE, EMAIL))), "")
            report.failed.append(Failure(row.number, person, error.message))
        else:
            report.added += 1
    return report


def find_category[T: Category](categories: CategoryDB[T], name: str) -> T | None:
    if not name:
        return None
    found = next((item for item in categories.read_list() if fold(item.name) == fold(name)), None)
    if found is None:
        raise Invalid(f"Không có {categories.kind.LABEL} “{name}” trong danh mục.")
    return found


def build_student_file(majors: MajorDB) -> bytes:
    names = [item.name for item in majors.read_list()]
    columns = [
        Column(NAME, 28),
        Column(CODE, 18),
        Column(EMAIL, 34),
        Column(MAJOR, 26, names),
        Column(COURSE, 8),
        Column(CLASS, 18),
        Column(PROGRAM, 16),
    ]
    return sheets.build("Danh sách SV", columns)


def build_lecturer_file(departments: DepartmentDB) -> bytes:
    names = [item.name for item in departments.read_list()]
    columns = [
        Column(NAME, 28),
        Column(EMAIL, 34),
        Column(DEPARTMENT, 42, names),
        Column(TITLE, 16, tuple(Title)),
        Column(DEGREE, 16, tuple(Degree)),
        Column(WORKPLACE, 48),
    ]
    return sheets.build("Danh sách GV", columns)


def add_students(users: UserDB, emails: EmailDB, majors: MajorDB, data: bytes) -> Report:
    roles = users.read_roles([RoleName.STUDENT])

    def add(cells: Cells) -> None:
        study = Study(
            code=cells[CODE],
            major=find_category(majors, cells[MAJOR]),
            course=cells[COURSE],
            class_name=cells[CLASS],
            program=cells[PROGRAM],
        )
        User.add(users, emails, Account(cells[NAME], cells[EMAIL], roles, study=study))

    return add_each(sheets.read(data, STUDENT_COLUMNS, STUDENT_COLUMNS), add)


def add_lecturers(users: UserDB, emails: EmailDB, departments: DepartmentDB, data: bytes) -> Report:
    roles = users.read_roles([RoleName.LECTURER])

    def add(cells: Cells) -> None:
        department = find_category(departments, cells[DEPARTMENT])
        if department is None:
            raise Invalid("Hãy nhập bộ môn. GV ngoài trường thì tạo từng tài khoản.")
        work = Work(cells[TITLE], cells[DEGREE], cells[WORKPLACE], department)
        User.add(users, emails, Account(cells[NAME], cells[EMAIL], roles, work=work))

    return add_each(sheets.read(data, LECTURER_COLUMNS, LECTURER_COLUMNS), add)


def enroll(period: Period, enrollments: EnrollmentDB, users: UserDB, data: bytes) -> Report:
    period.check_open()

    def add(cells: Cells) -> None:
        student = users.find_student(cells[CODE])
        if student is None:
            raise Refused("SV chưa có tài khoản." if cells[CODE] else "Hãy nhập mã số SV.")
        period.add_student(enrollments, student)

    return add_each(sheets.read(data, STUDENT_COLUMNS, [CODE]), add)
