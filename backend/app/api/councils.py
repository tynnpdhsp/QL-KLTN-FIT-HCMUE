from collections.abc import Iterable, Mapping
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, NaiveDatetime
from sqlalchemy.orm import Session

from app.api.deps import AdminDep, SessionDep
from app.api.forms import FileOut, show_files
from app.business.council import OutlineCouncil, Seat
from app.business.outline import Outline
from app.business.status import Duty, OutlineStage
from app.data.council import CouncilDB
from app.data.form import FormDB
from app.data.period import PeriodDB
from app.data.user import UserDB

router = APIRouter(prefix="/outline-councils", tags=["Hội đồng thông qua đề cương"])


class SeatIn(BaseModel):
    lecturer_id: int
    duty: Literal[Duty.CHAIR, Duty.SECRETARY, Duty.MEMBER]


class SeatsIn(BaseModel):
    members: list[SeatIn] = []


class MeetingIn(BaseModel):
    meets_at: NaiveDatetime | None = None
    place: str = ""


class OutlinesIn(BaseModel):
    outline_ids: list[int] = []


class SeatOut(BaseModel):
    lecturer_id: int
    name: str
    duty: str


class CouncilOut(BaseModel):
    id: int
    number: int
    meets_at: datetime | None
    place: str | None
    met: bool
    members: list[SeatOut]
    outlines: int
    unscheduled: int


class OutlineRow(BaseModel):
    id: int
    student: str
    code: str
    major: str
    topic: str
    guides: list[str]
    stage: str
    hearing: int
    council_id: int | None
    council: int | None
    meets_at: datetime | None
    place: str | None
    files: list[FileOut]
    assignable: bool
    releasable: bool


class CouncilDetail(CouncilOut):
    rows: list[OutlineRow]


def read_council(council_id: int, user: AdminDep, session: SessionDep) -> OutlineCouncil:
    return CouncilDB(session).read_outline_council(council_id)


CouncilDep = Annotated[OutlineCouncil, Depends(read_council)]


def number_councils(councils: Iterable[OutlineCouncil]) -> dict[int, int]:
    return {council.id: number for number, council in enumerate(councils, 1)}


def show_row(outline: Outline, numbers: Mapping[int, int]) -> OutlineRow:
    student, hearing, stage = outline.enrollment.student, outline.hearing, outline.stage
    return OutlineRow(
        id=outline.id,
        student=student.name,
        code=student.code,
        major=student.major.name,
        topic=outline.chosen_topic.title,
        guides=[guide.name for guide in outline.guides().values()],
        stage=stage,
        hearing=hearing.number,
        council_id=outline.council_id,
        council=numbers.get(outline.council_id),
        meets_at=hearing.meeting.at,
        place=hearing.meeting.place,
        files=show_files(outline),
        assignable=stage == OutlineStage.UNASSIGNED,
        releasable=outline.council_id is not None and not hearing.is_heard(),
    )


def show_council(council: OutlineCouncil, number: int, outlines: Iterable[Outline]) -> CouncilOut:
    own = [item for item in outlines if item.council_id == council.id]
    return CouncilOut(
        id=council.id,
        number=number,
        meets_at=council.meets_at,
        place=council.place,
        met=council.has_met(),
        members=[
            SeatOut(lecturer_id=item.lecturer_id, name=item.lecturer.name, duty=item.duty)
            for item in council.seated()
        ],
        outlines=len(own),
        unscheduled=sum(item.stage == OutlineStage.UNSCHEDULED for item in own),
    )


def show_detail(council: OutlineCouncil, session: Session) -> CouncilDetail:
    outlines = FormDB(session).read_outlines(council.period)
    number = CouncilDB(session).number_of(council)
    rows = [show_row(item, {council.id: number}) for item in outlines if item.council is council]
    return CouncilDetail(**show_council(council, number, outlines).model_dump(), rows=rows)


def read_seats(body: SeatsIn, session: Session) -> list[Seat]:
    users = UserDB(session)
    return [Seat(users.read_lecturer(item.lecturer_id), item.duty) for item in body.members]


@router.get("")
def read_councils(user: AdminDep, session: SessionDep) -> list[CouncilOut]:
    period = PeriodDB(session).current()
    councils = OutlineCouncil.search(CouncilDB(session), period)
    outlines = FormDB(session).read_outlines(period)
    return [show_council(item, number, outlines) for number, item in enumerate(councils, 1)]


@router.post("", status_code=201)
def create_council(body: SeatsIn, user: AdminDep, session: SessionDep) -> CouncilDetail:
    period = PeriodDB(session).current()
    council = OutlineCouncil.create(CouncilDB(session), period, read_seats(body, session))
    return show_detail(council, session)


@router.get("/{council_id}")
def read_one(council: CouncilDep, session: SessionDep) -> CouncilDetail:
    return show_detail(council, session)


@router.put("/{council_id}/members")
def arrange_members(
    body: SeatsIn, council: CouncilDep, user: AdminDep, session: SessionDep
) -> CouncilDetail:
    council.arrange(CouncilDB(session), user, read_seats(body, session))
    return show_detail(council, session)


@router.put("/{council_id}/meeting")
def schedule_meeting(body: MeetingIn, council: CouncilDep, session: SessionDep) -> CouncilDetail:
    council.schedule(CouncilDB(session), body.meets_at, body.place)
    return show_detail(council, session)


@router.post("/{council_id}/outlines")
def assign_outlines(body: OutlinesIn, council: CouncilDep, session: SessionDep) -> CouncilDetail:
    forms = FormDB(session)
    outlines = [forms.read_outline(outline_id) for outline_id in set(body.outline_ids)]
    council.assign(CouncilDB(session), forms, outlines)
    return show_detail(council, session)


@router.delete("/{council_id}/outlines/{outline_id}")
def release_outline(outline_id: int, council: CouncilDep, session: SessionDep) -> CouncilDetail:
    forms = FormDB(session)
    council.release(CouncilDB(session), forms, forms.read_outline(outline_id))
    return show_detail(council, session)
