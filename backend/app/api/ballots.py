from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.deps import SessionDep
from app.api.forms import AssignedOut, FormOut, show_form
from app.api.outlines import LecturerDep
from app.api.registrations import SignatureIn
from app.business.ballot import Ballot, BallotMinutes
from app.business.council import GradingCouncil
from app.data.council import CouncilDB
from app.data.form import FormDB
from app.data.period import PeriodDB

router = APIRouter(prefix="/ballots", tags=["Kiểm phiếu"])


class BallotIn(BaseModel):
    member_id: int
    score: Decimal | None = None
    valid: bool = True


class MinutesIn(BaseModel):
    issued: int | None = None
    unused: int | None = None
    ballots: list[BallotIn] = []


def read_council(council_id: int, user: LecturerDep, session: SessionDep) -> GradingCouncil:
    council = CouncilDB(session).read(council_id)
    council.check_secretary(user)
    return council


CouncilDep = Annotated[GradingCouncil, Depends(read_council)]


@router.get("")
def read_councils(user: LecturerDep, session: SessionDep) -> list[AssignedOut]:
    forms, rows = FormDB(session), []
    period = PeriodDB(session).current()
    for council in GradingCouncil.search(CouncilDB(session), period, user):
        minutes = forms.find_ballot_minutes(council)
        enrollment = council.thesis.enrollment
        rows.append(
            AssignedOut(
                id=council.id,
                student=enrollment.student.name,
                topic=enrollment.registration.topic.title,
                meets_at=council.meets_at,
                place=council.place,
                minutes=minutes.status if minutes else None,
            )
        )
    return rows


@router.get("/{council_id}")
def read_minutes(council: CouncilDep, user: LecturerDep, session: SessionDep) -> FormOut:
    forms = FormDB(session)
    form = forms.find_ballot_minutes(council) or BallotMinutes.blank(council, user)
    return show_form(form, user, forms)


@router.put("/{council_id}")
def save_minutes(
    body: MinutesIn, council: CouncilDep, user: LecturerDep, session: SessionDep
) -> FormOut:
    forms = FormDB(session)
    form = BallotMinutes.open(forms, council, user)
    ballots = [Ballot(**item.model_dump()) for item in body.ballots]
    form.write(forms, user, body.issued, body.unused, ballots)
    forms.update(form)
    return show_form(form, user, forms)


@router.post("/{council_id}/submit")
def submit_minutes(
    body: SignatureIn, council: CouncilDep, user: LecturerDep, session: SessionDep
) -> FormOut:
    forms = FormDB(session)
    form = BallotMinutes.open(forms, council, user)
    form.submit(forms, body.signature)
    return show_form(form, user, forms)
