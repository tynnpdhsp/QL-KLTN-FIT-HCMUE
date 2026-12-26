from __future__ import annotations

from collections.abc import Iterable
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from app.business.status import BallotDuty, Degree, Duty, Title
from app.business.user import Lecturer, Student

if TYPE_CHECKING:
    from app.business.council import Council, GradingCouncil
    from app.business.form import Form

BLANK = "……"
STUDENT_FACTS = (
    "name",
    "code",
    "birthplace",
    "address",
    "phone",
    "email",
    "course",
    "class_name",
    "program",
)
GUIDE_FACTS = ("name", "degree", "workplace", "address", "phone", "email")
RANKS = {
    Title.PROFESSOR: "GS.",
    Title.ASSOCIATE: "PGS.",
    Degree.DOCTOR: "TS.",
    Degree.MASTER: "ThS.",
}
DIGITS = ("không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín", "mười")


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
        "course": student.course,
        "class_name": student.class_name,
        "program": student.program,
    }


def print_guides(guides: Iterable[Lecturer]) -> dict[str, str]:
    people = list(guides)
    fields = ("name", "workplace", "address", "phone", "email")
    return {field: together(getattr(person, field) for person in people) for field in fields}


def print_rank(lecturer: Lecturer) -> str:
    ranks = "".join(RANKS.get(rank, "") for rank in (lecturer.title, lecturer.degree))
    return f"{ranks} {lecturer.name}".strip()


def describe_meeting(council: Council | None) -> dict[str, object]:
    members = council.seated() if council else []
    return {
        "at": council.meets_at.isoformat() if council and council.meets_at else None,
        "place": council.place if council else None,
        "members": [
            {"id": item.lecturer_id, "name": item.lecturer.name, "duty": item.duty}
            for item in members
        ],
    }


def describe(form: Form) -> dict[str, object]:
    student, topic = form.enrollment.student, form.chosen_topic
    return {
        "student": {
            **{name: getattr(student, name) for name in STUDENT_FACTS},
            "birthday": student.birthday.isoformat() if student.birthday else None,
            "major": student.major.name,
        },
        "topic": {
            "id": topic.id,
            "title": topic.title,
            "description": topic.description,
            "department": topic.department.name,
        },
        "supervisors": [
            {"role": role, **{name: getattr(guide, name) for name in GUIDE_FACTS}}
            for role, guide in form.guides().items()
        ],
        "people": {str(person.id): person.name for person in form.people()},
        **form.own_facts(),
    }


def print_time(at: datetime | None) -> str:
    return f"{at:%H:%M}, ngày {at:%d/%m/%Y}" if at else ""


def print_meeting(council: Council) -> dict[str, str]:
    def names(duty: Duty) -> str:
        return together(item.lecturer.name for item in council.members if item.duty == duty)

    return {
        "at": print_time(council.meets_at),
        "place": council.place or "",
        "chair": names(Duty.CHAIR),
        "secretary": names(Duty.SECRETARY),
        "members": names(Duty.MEMBER),
    }


def print_committee(council: GradingCouncil) -> dict[str, str]:
    def names(duty: BallotDuty) -> str:
        return together(person.name for person in council.committee(duty))

    return {
        "at": print_time(council.meets_at),
        "place": council.place or "",
        "head": names(BallotDuty.HEAD),
        "secretary": names(BallotDuty.SECRETARY),
    }


def show_score(score: Decimal) -> str:
    return f"{score:.1f}".replace(".", ",")


def spell_score(score: Decimal) -> str:
    whole, tenth = divmod(int(score * 10), 10)
    return f"{DIGITS[whole]} phẩy {DIGITS[tenth]}" if tenth else DIGITS[whole]


def print_score(score: Decimal | None) -> dict[str, str]:
    if score is None:
        return {"score": "–", "words": "Không hợp lệ"}
    return {"score": show_score(score), "words": spell_score(score)}
