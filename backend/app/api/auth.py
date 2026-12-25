from fastapi import APIRouter, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import COOKIE, SessionDep, UserDep
from app.api.schemas import CategoryOut, Out
from app.business.council import GradingCouncil
from app.business.errors import TooMany, Unauthorized
from app.business.outline import Outline
from app.business.period import Period
from app.business.status import RoleName
from app.business.user import Lecturer, User
from app.config import settings
from app.data.council import CouncilDB
from app.data.form import FormDB
from app.data.home import HomeDB
from app.data.log import EmailDB
from app.data.period import PeriodDB
from app.data.user import UserDB
from app.infrastructure import security

router = APIRouter(prefix="/auth", tags=["Đăng nhập"])
guard = security.LoginGuard()


class Login(BaseModel):
    email: str
    password: str


class ForgotIn(BaseModel):
    email: str


class LinkIn(BaseModel):
    token: str


class PasswordIn(BaseModel):
    password: str


class LinkPasswordIn(LinkIn, PasswordIn):
    pass


class OwnerOut(Out):
    name: str
    email: str


class PeriodBrief(Out):
    id: int
    year: str


class Duties(BaseModel):
    outline_member: bool = False
    outline_secretary: bool = False
    ballot_secretary: bool = False


class Me(BaseModel):
    id: int
    name: str
    email: str
    roles: list[str]
    department: CategoryOut | None
    period: PeriodBrief | None
    duties: Duties
    waiting: dict[str, int]


def count_waiting(user: User, period: Period, session: Session) -> dict[str, int]:
    forms, counts, waiting = FormDB(session), HomeDB(session), {}
    if user.has_role(RoleName.ADMIN):
        waiting["/scans"] = counts.count_theses(period, unscanned=True)
        waiting["/outline-councils"] = len(forms.read_unscheduled(period))
    if user.has_role(RoleName.LECTURER, RoleName.DEPARTMENT, RoleName.DEAN):
        waiting["/approvals"] = len(forms.read_waiting(period, user))
    if isinstance(user, Lecturer):
        outlines = Outline.search(forms, period, user)
        councils = GradingCouncil.search(CouncilDB(session), period, user)
        minutes = [item.hearing.minutes for item in outlines if item.hearing.is_heard()]
        ballots = [forms.find_ballot_minutes(item) for item in councils]
        waiting["/outline-reviews"] = len(forms.read_unreviewed(period, user))
        waiting["/outline-minutes"] = counts.count_unwritten(minutes)
        waiting["/ballots"] = counts.count_unwritten(ballots)
        if user.has_role(RoleName.DEPARTMENT) and user.department:
            waiting["/topic-reviews"] = counts.count_waiting_topics(period, user.department)
    return {path: count for path, count in waiting.items() if count}


def describe(user: User, session: Session) -> Me:
    period = PeriodDB(session).find_current()
    duties = Duties()
    if period is not None and isinstance(user, Lecturer):
        councils = CouncilDB(session)
        duties = Duties(
            outline_member=councils.is_outline_member(period, user),
            outline_secretary=councils.is_outline_secretary(period, user),
            ballot_secretary=councils.is_ballot_secretary(period, user),
        )
    department = user.department if isinstance(user, Lecturer) else None
    return Me(
        id=user.id,
        name=user.name,
        email=user.email,
        roles=[role.name for role in user.roles],
        department=CategoryOut.model_validate(department) if department else None,
        period=PeriodBrief.model_validate(period) if period else None,
        duties=duties,
        waiting=count_waiting(user, period, session) if period else {},
    )


@router.post("/login")
def login(body: Login, response: Response, session: SessionDep) -> Me:
    email = body.email.strip().lower()
    if guard.is_locked(email):
        raise TooMany("Bạn nhập sai 5 lần. Hãy thử lại sau 15 phút.")
    try:
        user = User.login(UserDB(session), email, body.password)
    except Unauthorized:
        guard.fail(email)
        raise
    guard.clear(email)
    response.set_cookie(
        COOKIE,
        security.make_token(user.id),
        max_age=security.SESSION_HOURS * 3600,
        httponly=True,
        samesite="lax",
        secure=settings.site_url.startswith("https://"),
    )
    return describe(user, session)


@router.post("/logout", status_code=204)
def logout(response: Response) -> None:
    response.delete_cookie(COOKIE)


@router.post("/forgot", status_code=204)
def forgot_password(body: ForgotIn, session: SessionDep) -> None:
    User.forgot(UserDB(session), EmailDB(session), body.email)


@router.post("/link")
def read_link(body: LinkIn, session: SessionDep) -> OwnerOut:
    return OwnerOut.model_validate(User.read_link(UserDB(session), body.token))


@router.post("/password", status_code=204)
def set_password(body: LinkPasswordIn, session: SessionDep) -> None:
    users = UserDB(session)
    user = User.read_link(users, body.token)
    user.set_password(users, body.password)
    guard.clear(user.email.lower())


@router.put("/password", status_code=204)
def change_password(body: PasswordIn, user: UserDep, session: SessionDep) -> None:
    user.set_password(UserDB(session), body.password)


@router.get("/me")
def read_me(user: UserDep, session: SessionDep) -> Me:
    return describe(user, session)
