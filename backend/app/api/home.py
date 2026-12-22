from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import SessionDep, UserDep
from app.api.schemas import DepartmentOut
from app.business.period import Enrollment, Period
from app.business.status import NOT_SCANNED, FormStatus, RoleName
from app.business.user import Department, Lecturer, User
from app.data.form import FormDB
from app.data.home import HomeDB
from app.data.period import EnrollmentDB, PeriodDB
from app.data.user import DepartmentDB

router = APIRouter(tags=["Trang chủ"])


class Card(BaseModel):
    label: str
    value: int
    path: str | None = None


class DeadlineBrief(BaseModel):
    name: str
    round: int | None
    due_at: datetime | None
    locked: bool


class Step(BaseModel):
    name: str
    status: str
    path: str


class Home(BaseModel):
    cards: list[Card] = []
    deadlines: list[DeadlineBrief] = []
    steps: list[Step] = []


def cards_of(user: User, period: Period, session: Session) -> list[Card]:
    counts = HomeDB(session)
    cards = []
    if user.has_role(RoleName.LECTURER, RoleName.DEPARTMENT, RoleName.DEAN):
        waiting = FormDB(session).read_waiting(period, user)
        cards.append(Card(label="Mẫu chờ xác nhận", value=len(waiting), path="/approvals"))
    if user.has_role(RoleName.DEPARTMENT) and isinstance(user, Lecturer) and user.department:
        value = counts.count_waiting_topics(period, user.department)
        cards.append(Card(label="Đề tài chờ duyệt", value=value, path="/topic-reviews"))
    if user.has_role(RoleName.LECTURER):
        value = counts.count_topics(period, user)
        cards.append(Card(label="Đề tài của tôi", value=value, path="/my-topics"))
    if user.has_role(RoleName.ADMIN):
        value = counts.count_unscanned(period)
        cards.append(Card(label="Khóa luận chưa quét", value=value, path="/scans"))
    if user.has_role(RoleName.ADMIN, RoleName.DEAN, RoleName.SECRETARY):
        value = counts.count_students(period)
        cards.append(Card(label="SV của đợt khóa luận", value=value))
    return cards


def steps_of(enrollment: Enrollment, session: Session) -> list[Step]:
    counts = HomeDB(session)
    registration = enrollment.registration
    outline = counts.outline_of(enrollment)
    thesis = counts.thesis_of(enrollment)
    ballot = counts.ballot_of(thesis) if thesis else None
    scanned = thesis.scan.result if thesis and thesis.scan else NOT_SCANNED
    defence = "Chưa có"
    if ballot and ballot.status == FormStatus.DONE:
        defence = f"{ballot.average} điểm".replace(".", ",")
    return [
        Step(
            name="Đăng ký đề tài",
            status=registration.status if registration else "Chưa đăng ký",
            path="/registration",
        ),
        Step(name="Đề cương", status=outline.status if outline else "Chưa nộp", path="/outline"),
        Step(name="Khóa luận", status=scanned if thesis else "Chưa nộp", path="/thesis"),
        Step(name="Bảo vệ", status=defence, path="/thesis"),
    ]


@router.get("/home")
def read_home(user: UserDep, session: SessionDep) -> Home:
    period = PeriodDB(session).find_current()
    if period is None:
        return Home()
    enrollment = EnrollmentDB(session).find_of(period, user)
    return Home(
        cards=cards_of(user, period, session),
        deadlines=[
            DeadlineBrief(
                name=item.name,
                round=item.round.number if item.round else None,
                due_at=item.due_at,
                locked=item.is_locked(),
            )
            for item in period.deadlines
        ],
        steps=steps_of(enrollment, session) if enrollment else [],
    )


@router.get("/departments", response_model=list[DepartmentOut])
def read_departments(user: UserDep, session: SessionDep) -> list[Department]:
    return list(DepartmentDB(session).read_list())
