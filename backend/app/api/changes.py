from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.deps import SessionDep, StudentDep
from app.api.forms import FormOut, show_form
from app.api.registrations import EnrollmentDep, SignatureIn
from app.business.change import TopicChange
from app.data.form import FormDB

router = APIRouter(prefix="/topic-changes", tags=["Thay đổi đề tài"])


class ChangeIn(BaseModel):
    title: str = ""
    description: str = ""


class EarlierOut(BaseModel):
    id: int
    old_title: str
    new_title: str
    completed_at: datetime


class StateOut(BaseModel):
    form: FormOut | None
    blank: FormOut | None
    earlier: list[EarlierOut]


def show_earlier(form: TopicChange) -> EarlierOut:
    return EarlierOut(
        id=form.id,
        old_title=form.facts()["topic"]["title"],
        new_title=form.new_title,
        completed_at=form.approvals[-1].at,
    )


@router.get("/mine")
def read_mine(enrollment: EnrollmentDep, user: StudentDep, session: SessionDep) -> StateOut | None:
    if not enrollment.has_topic():
        return None
    forms = FormDB(session)
    latest, *earlier = forms.read_changes(enrollment) or [None]
    is_free = latest is None or latest.is_done()
    return StateOut(
        form=show_form(latest, user, forms) if latest else None,
        blank=show_form(TopicChange.blank(enrollment), user, forms) if is_free else None,
        earlier=[show_earlier(form) for form in earlier],
    )


@router.put("/mine")
def save(
    body: ChangeIn, enrollment: EnrollmentDep, user: StudentDep, session: SessionDep
) -> FormOut:
    forms = FormDB(session)
    form = TopicChange.open(forms, enrollment)
    form.write(body.title, body.description)
    forms.update(form)
    return show_form(form, user, forms)


@router.post("/mine/submit")
def submit(
    body: SignatureIn, enrollment: EnrollmentDep, user: StudentDep, session: SessionDep
) -> FormOut:
    forms = FormDB(session)
    form = TopicChange.open(forms, enrollment)
    form.submit(forms, body.signature)
    return show_form(form, user, forms)
