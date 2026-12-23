from collections.abc import Iterable
from datetime import date

from app.business.user import Lecturer, Student

BLANK = "……"


def together(values: Iterable[str | None]) -> str:
    return "; ".join(dict.fromkeys(value for value in values if value))


def spell(day: date | None) -> str:
    if day is None:
        return f"{BLANK} tháng {BLANK} năm {BLANK}"
    return f"{day.day} tháng {day.month} năm {day.year}"


def print_student(student: Student) -> dict[str, str]:
    return {
        "capitals": student.name.upper(),
        "name": student.name,
        "birthday": spell(student.birthday),
        "birthplace": student.birthplace or "",
        "major": student.major.name,
        "code": student.code,
        "address": student.address or "",
        "phone": student.phone or "",
        "email": student.email,
    }


def print_guides(guides: Iterable[Lecturer]) -> dict[str, str]:
    people = list(guides)
    fields = ("name", "workplace", "address", "phone", "email")
    return {field: together(getattr(person, field) for person in people) for field in fields}
