from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Form, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, NaiveDatetime
from sqlalchemy.orm import Session

from app.api.deps import SessionDep, UserDep, require
from app.api.registrations import EnrollmentDep
from app.api.schemas import Out
from app.business.errors import Forbidden, Missing
from app.business.period import Deadline, Enrollment
from app.business.status import DeadlineName, RoleName
from app.business.thesis import Thesis
from app.business.user import User
from app.data.period import DeadlineDB, RoundDB
from app.data.thesis import ThesisDB
from app.infrastructure import storage

router = APIRouter(prefix="/theses", tags=["Khóa luận"])
AdminDep = Annotated[User, Depends(require(RoleName.ADMIN))]


class DueOut(BaseModel):
    due_at: datetime | None
    locked: bool


class ScanOut(Out):
    percent: int
    result: str


class ThesisOut(Out):
    id: int
    submitted_at: datetime
    has_council: bool = False
    scan: ScanOut | None


class StateOut(BaseModel):
    round: int | None
    deadline: DueOut | None = None
    max_file_mb: int
    thesis: ThesisOut | None = None
    earlier: list[ThesisOut] = []


class StudentOut(Out):
    code: str
    name: str


class RowOut(ThesisOut):
    student: StudentOut
    topic: str


def show(thesis: Thesis, has_council: bool) -> ThesisOut:
    return ThesisOut.model_validate(thesis).model_copy(update={"has_council": has_council})


def show_row(thesis: Thesis, has_council: bool) -> RowOut:
    return RowOut(
        id=thesis.id,
        submitted_at=thesis.submitted_at,
        has_council=has_council,
        scan=ScanOut.model_validate(thesis.scan) if thesis.scan else None,
        student=StudentOut.model_validate(thesis.enrollment.student),
        topic=thesis.enrollment.registration.topic.title,
    )


def read_deadline(enrollment: Enrollment, session: Session) -> Deadline:
    round_ = Thesis.round_of(enrollment)
    return DeadlineDB(session).read_one(enrollment.period, DeadlineName.THESIS, round_)


def show_state(enrollment: Enrollment, session: Session) -> StateOut:
    state = StateOut(round=None, max_file_mb=enrollment.period.max_file_mb or 20)
    if enrollment.round is None:
        return state
    theses, deadline = ThesisDB(session), read_deadline(enrollment, session)
    thesis = theses.read_of(enrollment, enrollment.round)
    state.round = enrollment.round.number
    state.deadline = DueOut(due_at=deadline.due_at, locked=deadline.is_locked())
    state.thesis = show(thesis, theses.has_council(thesis)) if thesis else None
    state.earlier = [
        show(item, theses.has_council(item)) for item in theses.read_earlier(enrollment)
    ]
    return state


@router.get("/mine")
def read_mine(enrollment: EnrollmentDep, session: SessionDep) -> StateOut:
    return show_state(enrollment, session)


@router.post("/mine")
def submit_mine(
    enrollment: EnrollmentDep,
    session: SessionDep,
    docx: UploadFile | None = None,
    pdf: UploadFile | None = None,
) -> StateOut:
    theses, deadline = ThesisDB(session), read_deadline(enrollment, session)
    theses.lock(enrollment)
    thesis = theses.read_of(enrollment, deadline.round)
    if thesis:
        thesis.resubmit(theses, deadline, docx, pdf)
    else:
        Thesis.submit(theses, deadline, enrollment, docx, pdf)
    return show_state(enrollment, session)


@router.get("")
def read_theses(
    round_id: int, user: AdminDep, session: SessionDep, result: str | None = None
) -> list[RowOut]:
    theses, round_ = ThesisDB(session), RoundDB(session).read(round_id)
    councils = theses.council_ids(round_)
    return [show_row(item, item.id in councils) for item in Thesis.search(theses, round_, result)]


@router.post("/{thesis_id}/scan")
def attach_scan(
    thesis_id: int,
    user: AdminDep,
    session: SessionDep,
    file: UploadFile | None = None,
    percent: Annotated[str | None, Form()] = None,
    submitted_at: Annotated[NaiveDatetime | None, Form()] = None,
) -> RowOut:
    theses = ThesisDB(session)
    thesis = theses.read(thesis_id)
    thesis.attach_scan(theses, user, file, percent, submitted_at)
    return show_row(thesis, theses.has_council(thesis))


@router.get("/{thesis_id}/files/{kind}")
def read_file(thesis_id: int, kind: str, user: UserDep, session: SessionDep) -> FileResponse:
    theses = ThesisDB(session)
    thesis = theses.read(thesis_id)
    if not thesis.visible_to(theses, user):
        raise Forbidden
    found = thesis.files().get(kind)
    if found is None:
        raise Missing("Không tìm thấy tệp.")
    return storage.send(*found)
