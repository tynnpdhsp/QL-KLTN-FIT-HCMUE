from collections.abc import Sequence
from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import SessionDep, UserDep
from app.api.schemas import DepartmentOut, Out
from app.business.clock import today
from app.business.errors import Missing
from app.business.period import Deadline, Enrollment, Period
from app.business.progress import FINISHED, Progress, count_steps
from app.business.remuneration import Regulation
from app.business.status import RoleName
from app.business.supervisor import count_load
from app.business.user import Department, Lecturer, User
from app.data.form import FormDB
from app.data.home import HomeDB
from app.data.period import EnrollmentDB, PeriodDB
from app.data.remuneration import RegulationDB
from app.data.user import DepartmentDB

router = APIRouter(tags=["Trang chủ"])
STAFF = (RoleName.ADMIN, RoleName.DEAN, RoleName.SECRETARY)


class Card(BaseModel):
    label: str
    value: int
    note: str = ""
    path: str | None = None


class DeadlineBrief(BaseModel):
    name: str
    round: int | None
    due_at: datetime | None
    locked: bool


class StepOut(Out):
    name: str
    status: str
    state: str
    path: str


class TaskOut(Out):
    title: str
    note: str
    action: str
    path: str
    due_at: datetime | None


class GuideBrief(BaseModel):
    role: str
    name: str
    email: str


class MyThesisOut(BaseModel):
    topic: str
    department: str
    guides: list[GuideBrief]


class Bar(BaseModel):
    label: str
    value: int


class Chart(BaseModel):
    title: str
    unit: str
    bars: list[Bar]


class StudentRow(BaseModel):
    id: int
    name: str
    code: str
    topic: str
    step: str
    status: str


class Home(BaseModel):
    cards: list[Card] = []
    deadlines: list[DeadlineBrief] = []
    round: int | None = None
    steps: list[StepOut] = []
    task: TaskOut | None = None
    thesis: MyThesisOut | None = None
    charts: list[Chart] = []
    students: list[StudentRow] | None = None


def waiting_card(user: User, period: Period, session: Session) -> Card:
    waiting = FormDB(session).read_waiting(period, user)
    note = f"lâu nhất từ {waiting[0].submitted_at:%d/%m}" if waiting else "không còn mẫu nào"
    return Card(label="Mẫu chờ xác nhận", value=len(waiting), note=note, path="/approvals")


def guided_card(lecturer: Lecturer, guided: Sequence[Enrollment], session: Session) -> Card:
    note = "trong đợt này"
    try:
        quota = Regulation.search(RegulationDB(session), today()).quota_of(lecturer)
    except Missing:
        quota = None
    if quota:
        load = f"{count_load(guided):.1f}".replace(".", ",").removesuffix(",0")
        note = f"tính {load} trên mức tối đa {quota} SV"
    return Card(label="SV đang hướng dẫn", value=len(guided), note=note)


def cards_of(user: User, period: Period, session: Session) -> list[Card]:
    counts, cards = HomeDB(session), []
    if user.has_role(RoleName.LECTURER, RoleName.DEPARTMENT, RoleName.DEAN):
        cards.append(waiting_card(user, period, session))
    if user.has_role(RoleName.DEPARTMENT) and isinstance(user, Lecturer) and user.department:
        value = counts.count_waiting_topics(period, user.department)
        note = f"bộ môn {user.department.name}"
        cards.append(Card(label="Đề tài chờ duyệt", value=value, note=note, path="/topic-reviews"))
    if user.has_role(RoleName.LECTURER) and isinstance(user, Lecturer):
        guided = counts.read_enrollments(period, lecturer=user)
        cards.append(guided_card(user, guided, session))
        taken = counts.count_taken_topics(period, user)
        value = counts.count_topics(period, user)
        note = f"{taken} đề tài đã có SV"
        cards.append(Card(label="Đề tài của tôi", value=value, note=note, path="/my-topics"))
    if user.has_role(*STAFF):
        cards += staff_cards(user, period, counts)
    return cards


def staff_cards(user: User, period: Period, counts: HomeDB) -> list[Card]:
    students = counts.read_enrollments(period)
    without = sum(item.registration is None for item in students)
    topics = counts.count_topics(period)
    free = topics - counts.count_taken_topics(period)
    theses, unscanned = counts.count_theses(period), counts.count_theses(period, unscanned=True)
    scans = "/scans" if user.has_role(RoleName.ADMIN) else None
    return [
        Card(label="SV của đợt", value=len(students), note=f"{without} SV chưa đăng ký"),
        Card(label="Đề tài đã duyệt", value=topics, note=f"{free} đề tài còn trống"),
        Card(
            label="Khóa luận đã nộp",
            value=theses,
            note=f"{unscanned} khóa luận chưa quét",
            path=scans,
        ),
    ]


def charts_of(user: User, period: Period, session: Session) -> list[Chart]:
    counts = HomeDB(session)
    if user.has_role(*STAFF):
        progresses = counts.read_progress(counts.read_enrollments(period))
        return [step_chart("Số SV theo bước", progresses), department_chart(progresses)]
    if user.has_role(RoleName.DEPARTMENT) and isinstance(user, Lecturer) and user.department:
        enrollments = counts.read_enrollments(period, department=user.department)
        title = "Số SV theo bước, đề tài của bộ môn"
        return [step_chart(title, counts.read_progress(enrollments))]
    return []


def step_chart(title: str, progresses: Sequence[Progress]) -> Chart:
    bars = [Bar(label=name, value=value) for name, value in count_steps(progresses).items()]
    return Chart(title=title, unit="SV", bars=bars)


def department_chart(progresses: Sequence[Progress]) -> Chart:
    counts: dict[str, int] = {}
    for item in progresses:
        if item.enrollment.registration:
            name = item.enrollment.registration.topic.department.name
            counts[name] = counts.get(name, 0) + 1
    ranked = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))
    bars = [Bar(label=name, value=value) for name, value in ranked]
    return Chart(title="Số SV theo bộ môn phụ trách đề tài", unit="SV", bars=bars)


def students_of(user: User, period: Period, session: Session) -> list[StudentRow] | None:
    if not user.has_role(RoleName.LECTURER):
        return None
    counts = HomeDB(session)
    return [
        StudentRow(
            id=item.enrollment.id,
            name=item.enrollment.student.name,
            code=item.enrollment.student.code,
            topic=item.enrollment.registration.topic.title,
            step=item.current or FINISHED,
            status=item.status,
        )
        for item in counts.read_progress(counts.read_enrollments(period, lecturer=user))
    ]


def fill_student(home: Home, user: User, period: Period, session: Session) -> None:
    enrollment = EnrollmentDB(session).find_of(period, user)
    if enrollment is None:
        return
    [progress] = HomeDB(session).read_progress([enrollment])
    home.round = enrollment.round.number if enrollment.round else None
    home.steps = [StepOut.model_validate(step) for step in progress.steps()]
    deadlines = {item.name: item for item in period.deadlines if concerns(item, progress)}
    home.task = TaskOut.model_validate(progress.task(deadlines))
    if enrollment.registration:
        topic = enrollment.registration.topic
        guides = enrollment.registration.guides().items()
        home.thesis = MyThesisOut(
            topic=topic.title,
            department=topic.department.name,
            guides=[GuideBrief(role=role, name=it.name, email=it.email) for role, it in guides],
        )


def concerns(deadline: Deadline, progress: Progress) -> bool:
    return deadline.round_id in (None, progress.enrollment.round_id)


@router.get("/home")
def read_home(user: UserDep, session: SessionDep) -> Home:
    period = PeriodDB(session).find_current()
    if period is None:
        return Home()
    home = Home(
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
        charts=charts_of(user, period, session),
        students=students_of(user, period, session),
    )
    fill_student(home, user, period, session)
    return home


@router.get("/departments", response_model=list[DepartmentOut])
def read_departments(user: UserDep, session: SessionDep) -> list[Department]:
    return list(DepartmentDB(session).read_list())
