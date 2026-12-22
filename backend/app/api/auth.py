from fastapi import APIRouter, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import COOKIE, SessionDep, UserDep
from app.api.schemas import DepartmentOut, Out
from app.business.errors import TooMany, Unauthorized
from app.business.user import Lecturer, User
from app.config import settings
from app.data.council import CouncilDB
from app.data.period import PeriodDB
from app.data.user import UserDB
from app.infrastructure import security

router = APIRouter(prefix="/auth", tags=["Đăng nhập"])
guard = security.LoginGuard()


class Login(BaseModel):
    email: str
    password: str


class PeriodBrief(Out):
    id: int
    year: str


class Duties(BaseModel):
    outline_secretary: bool = False
    ballot_secretary: bool = False


class Me(BaseModel):
    id: int
    name: str
    email: str
    roles: list[str]
    department: DepartmentOut | None
    period: PeriodBrief | None
    duties: Duties


def describe(user: User, session: Session) -> Me:
    period = PeriodDB(session).find_current()
    duties = Duties()
    if period is not None and isinstance(user, Lecturer):
        councils = CouncilDB(session)
        duties = Duties(
            outline_secretary=councils.is_outline_secretary(period, user),
            ballot_secretary=councils.is_ballot_secretary(period, user),
        )
    department = user.department if isinstance(user, Lecturer) else None
    return Me(
        id=user.id,
        name=user.name,
        email=user.email,
        roles=[role.name for role in user.roles],
        department=DepartmentOut.model_validate(department) if department else None,
        period=PeriodBrief.model_validate(period) if period else None,
        duties=duties,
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


@router.get("/me")
def read_me(user: UserDep, session: SessionDep) -> Me:
    return describe(user, session)
