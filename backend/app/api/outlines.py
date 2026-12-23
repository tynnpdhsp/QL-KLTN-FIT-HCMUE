from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, UploadFile
from pydantic import BaseModel, StringConstraints

from app.api.deps import SessionDep, require
from app.api.forms import FormOut, show_form
from app.api.registrations import EnrollmentDep, SignatureIn, StudentDep
from app.business.outline import Outline, OutlineMinutes, PlannedTask
from app.business.status import Conclusion, RoleName
from app.business.user import Lecturer
from app.data.form import FormDB
from app.data.period import PeriodDB
from app.infrastructure import storage

router = APIRouter(prefix="/outlines", tags=["Đề cương"])
LecturerDep = Annotated[Lecturer, Depends(require(RoleName.LECTURER))]
Text = Annotated[str, StringConstraints(strip_whitespace=True)]
Week = Annotated[str, StringConstraints(strip_whitespace=True, max_length=20)]


class TaskIn(BaseModel):
    week: Week = ""
    task: Text = ""
    note: Text | None = None


class PlanIn(BaseModel):
    weeks: int | None = None
    tasks: list[TaskIn] = []


class MinutesIn(BaseModel):
    progress: str = ""
    title_opinion: str = ""
    content_opinion: str = ""
    conclusion: Conclusion | None = None
    allow_resubmit: bool | None = None


class AssignedOut(BaseModel):
    id: int
    student: str
    topic: str
    meets_at: datetime | None
    place: str | None
    minutes: str | None


def read_assigned_outline(outline_id: int, user: LecturerDep, session: SessionDep) -> Outline:
    outline = FormDB(session).read_outline(outline_id)
    outline.check_secretary(user)
    return outline


AssignedDep = Annotated[Outline, Depends(read_assigned_outline)]


@router.get("/mine")
def read_mine(enrollment: EnrollmentDep, user: StudentDep, session: SessionDep) -> FormOut | None:
    if not Outline.is_allowed(enrollment):
        return None
    forms = FormDB(session)
    return show_form(forms.find_outline(enrollment) or Outline.blank(enrollment), user, forms)


@router.put("/mine")
def save_plan(
    body: PlanIn, enrollment: EnrollmentDep, user: StudentDep, session: SessionDep
) -> FormOut:
    forms = FormDB(session)
    form = Outline.open(forms, enrollment)
    tasks = [PlannedTask(week=item.week, task=item.task, note=item.note) for item in body.tasks]
    form.plan(body.weeks, tasks)
    forms.update(form)
    return show_form(form, user, forms)


@router.put("/mine/files")
def attach_files(
    enrollment: EnrollmentDep,
    user: StudentDep,
    session: SessionDep,
    docx: UploadFile | None = None,
    pdf: UploadFile | None = None,
) -> FormOut:
    forms = FormDB(session)
    form = Outline.open(forms, enrollment)
    form.check_editable()
    limit = enrollment.period.max_file_mb or 20
    form.attach(
        storage.save(docx, ["docx"], limit) if docx else None,
        storage.save(pdf, ["pdf"], limit) if pdf else None,
    )
    forms.update(form)
    return show_form(form, user, forms)


@router.post("/mine/submit")
def submit(
    body: SignatureIn, enrollment: EnrollmentDep, user: StudentDep, session: SessionDep
) -> FormOut:
    forms = FormDB(session)
    form = Outline.open(forms, enrollment)
    form.submit(forms, body.signature)
    return show_form(form, user, forms)


@router.get("/assigned")
def read_assigned(user: LecturerDep, session: SessionDep) -> list[AssignedOut]:
    forms, rows = FormDB(session), []
    for outline in Outline.search(forms, PeriodDB(session).current(), user):
        minutes = forms.find_minutes(outline)
        rows.append(
            AssignedOut(
                id=outline.id,
                student=outline.enrollment.student.name,
                topic=outline.chosen_topic.title,
                meets_at=outline.council.meets_at,
                place=outline.council.place,
                minutes=minutes.status if minutes else None,
            )
        )
    return rows


@router.get("/{outline_id}/minutes")
def read_minutes(outline: AssignedDep, user: LecturerDep, session: SessionDep) -> FormOut:
    forms = FormDB(session)
    form = forms.find_minutes(outline) or OutlineMinutes.blank(outline, user)
    return show_form(form, user, forms)


@router.put("/{outline_id}/minutes")
def save_minutes(
    body: MinutesIn, outline: AssignedDep, user: LecturerDep, session: SessionDep
) -> FormOut:
    forms = FormDB(session)
    form = OutlineMinutes.open(forms, outline, user)
    form.write(user, **body.model_dump())
    forms.update(form)
    return show_form(form, user, forms)


@router.post("/{outline_id}/minutes/submit")
def submit_minutes(
    body: SignatureIn, outline: AssignedDep, user: LecturerDep, session: SessionDep
) -> FormOut:
    forms = FormDB(session)
    form = OutlineMinutes.open(forms, outline, user)
    form.submit(forms, body.signature)
    return show_form(form, user, forms)
