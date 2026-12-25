from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, UploadFile
from pydantic import BaseModel, NaiveDatetime
from sqlalchemy.orm import Session

from app.api.deps import AdminDep, SessionDep, require
from app.api.schemas import Out, ReportOut
from app.business import roster
from app.business.errors import Missing
from app.business.period import Deadline, Enrollment, Period
from app.business.roster import Report
from app.business.status import RoleName
from app.business.user import Student, User
from app.data.form import FormDB
from app.data.log import ActivityLogDB, EmailDB
from app.data.period import DeadlineDB, EnrollmentDB, PeriodDB
from app.data.user import UserDB
from app.infrastructure import storage

router = APIRouter(prefix="/periods", tags=["Đợt khóa luận"])
StaffDep = Annotated[User, Depends(require(RoleName.ADMIN, RoleName.DEAN, RoleName.SECRETARY))]


class PeriodIn(BaseModel):
    start_year: int | None = None


class ParametersIn(BaseModel):
    remind_days: int | None = None
    max_file_mb: int | None = None


class ExtensionIn(BaseModel):
    months: int | None = None
    until: date | None = None


class DueIn(BaseModel):
    due_at: NaiveDatetime | None = None


class PeriodOut(Out):
    id: int
    year: str
    remind_days: int | None
    max_file_mb: int | None
    extension_months: int | None
    extension_until: date | None
    ended_on: date | None
    current: bool = False


class DeadlineOut(BaseModel):
    id: int
    name: str
    round: int | None
    required: bool
    due_at: datetime | None
    locked: bool


class StudentIn(BaseModel):
    student_id: int


class EnrolledOut(BaseModel):
    id: int
    name: str
    code: str
    email: str
    major: str
    class_name: str
    registration: str | None
    registered: bool


class RoundOut(BaseModel):
    id: int
    number: int
    year: str
    ended: bool


def show(period: Period, current: Period | None) -> PeriodOut:
    return PeriodOut.model_validate(period).model_copy(update={"current": period is current})


def show_deadline(deadline: Deadline) -> DeadlineOut:
    return DeadlineOut(
        id=deadline.id,
        name=deadline.name,
        round=deadline.round.number if deadline.round else None,
        required=deadline.required,
        due_at=deadline.due_at,
        locked=deadline.is_locked(),
    )


def show_enrolled(enrollment: Enrollment) -> EnrolledOut:
    student, form = enrollment.student, enrollment.registration
    return EnrolledOut(
        id=student.id,
        name=student.name,
        code=student.code,
        email=student.email,
        major=student.major.name,
        class_name=student.class_name,
        registration=form.status if form else None,
        registered=enrollment.has_registered(),
    )


def read_student(student_id: int, session: Session) -> Student:
    student = UserDB(session).find(student_id)
    if not isinstance(student, Student):
        raise Missing("Không tìm thấy SV.")
    return student


@router.get("")
def read_periods(user: AdminDep, session: SessionDep) -> list[PeriodOut]:
    periods = PeriodDB(session)
    current = periods.find_current()
    return [show(period, current) for period in Period.search(periods)]


@router.get("/rounds")
def read_rounds(user: StaffDep, session: SessionDep) -> list[RoundOut]:
    periods = PeriodDB(session)
    current = periods.find_current()
    return [
        RoundOut(id=item.id, number=item.number, year=period.year, ended=bool(period.ended_on))
        for period in sorted(Period.search(periods), key=lambda period: period is not current)
        for item in period.rounds
    ]


@router.post("", status_code=201)
def add_period(body: PeriodIn, user: AdminDep, session: SessionDep) -> PeriodOut:
    periods = PeriodDB(session)
    period = Period.create(body.start_year)
    Period.add(periods, period)
    return show(period, periods.find_current())


@router.put("/{period_id}/parameters")
def set_parameters(
    period_id: int, body: ParametersIn, user: AdminDep, session: SessionDep
) -> PeriodOut:
    periods = PeriodDB(session)
    period = periods.read(period_id)
    period.set_parameters(periods, body.remind_days, body.max_file_mb)
    return show(period, periods.find_current())


@router.put("/{period_id}/extension")
def set_extension(
    period_id: int, body: ExtensionIn, user: AdminDep, session: SessionDep
) -> PeriodOut:
    periods = PeriodDB(session)
    period = periods.read(period_id)
    period.set_extension(periods, body.months, body.until)
    return show(period, periods.find_current())


@router.get("/{period_id}/deadlines")
def read_deadlines(period_id: int, user: AdminDep, session: SessionDep) -> list[DeadlineOut]:
    period = PeriodDB(session).read(period_id)
    return [show_deadline(item) for item in Deadline.search(DeadlineDB(session), period)]


@router.put("/{period_id}/deadlines/{deadline_id}")
def set_due(
    period_id: int, deadline_id: int, body: DueIn, user: AdminDep, session: SessionDep
) -> DeadlineOut:
    periods = PeriodDB(session)
    deadline = DeadlineDB(session).read(periods.read(period_id), deadline_id)
    deadline.set_due(periods, EmailDB(session), ActivityLogDB(session), user, body.due_at)
    return show_deadline(deadline)


@router.get("/{period_id}/students")
def read_students(period_id: int, user: AdminDep, session: SessionDep) -> list[EnrolledOut]:
    period = PeriodDB(session).read(period_id)
    return [show_enrolled(item) for item in Enrollment.search(EnrollmentDB(session), period)]


@router.post("/{period_id}/students", status_code=201)
def add_student(
    period_id: int, body: StudentIn, user: AdminDep, session: SessionDep
) -> EnrolledOut:
    period = PeriodDB(session).read(period_id)
    student = read_student(body.student_id, session)
    return show_enrolled(period.add_student(EnrollmentDB(session), student))


@router.post("/{period_id}/students/import", response_model=ReportOut)
def import_students(
    period_id: int, file: UploadFile, user: AdminDep, session: SessionDep
) -> Report:
    period = PeriodDB(session).read(period_id)
    data, _ = storage.read(file, ["xlsx"], period.max_file_mb or 20)
    return roster.enroll(period, EnrollmentDB(session), UserDB(session), data)


@router.delete("/{period_id}/students/{student_id}", status_code=204)
def remove_student(period_id: int, student_id: int, user: AdminDep, session: SessionDep) -> None:
    period, enrollments = PeriodDB(session).read(period_id), EnrollmentDB(session)
    enrollment = enrollments.read(period, read_student(student_id, session))
    period.remove_student(enrollments, FormDB(session), enrollment)
