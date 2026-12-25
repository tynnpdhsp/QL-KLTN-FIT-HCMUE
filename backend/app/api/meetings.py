from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.deps import SessionDep, require
from app.business.appointment import Appointment
from app.business.period import Enrollment
from app.business.status import RoleName
from app.business.user import User
from app.data.council import CouncilDB
from app.data.form import FormDB
from app.data.period import EnrollmentDB, PeriodDB
from app.data.supervisor import SupervisorDB

router = APIRouter(prefix="/meetings", tags=["Lịch họp hội đồng"])
ViewerDep = Annotated[User, Depends(require(RoleName.STUDENT, RoleName.LECTURER))]


class CaseOut(BaseModel):
    id: int
    student: str
    topic: str
    guided: bool


class MeetingOut(BaseModel):
    council: str
    at: datetime
    place: str
    over: bool
    duty: str | None
    cases: list[CaseOut]


def show_case(case: Enrollment, viewer_id: int) -> CaseOut:
    return CaseOut(
        id=case.id,
        student=case.student.name,
        topic=case.registration.topic.title,
        guided=viewer_id in [item.lecturer_id for item in case.supervisors],
    )


@router.get("")
def read_meetings(user: ViewerDep, session: SessionDep) -> list[MeetingOut]:
    period = PeriodDB(session).current()
    enrolled = EnrollmentDB(session).find_of(period, user)
    own = [enrolled] if enrolled else SupervisorDB(session).read_guided(user, period)
    found = Appointment.search(CouncilDB(session), FormDB(session), period, user, own)
    return [
        MeetingOut(
            council=item.council,
            at=item.at,
            place=item.place,
            over=item.is_over,
            duty=item.duty,
            cases=[show_case(case, user.id) for case in item.cases],
        )
        for item in found
    ]
