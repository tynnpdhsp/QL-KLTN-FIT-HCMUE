from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, UploadFile
from pydantic import BaseModel, StringConstraints

from app.api.councils import OutlineRow, number_councils, show_row
from app.api.deps import AdminDep, LecturerDep, SessionDep, StudentDep
from app.api.forms import AssignedOut, FormOut, show_form
from app.api.registrations import EnrollmentDep, SignatureIn
from app.business.council import OutlineCouncil
from app.business.errors import Invalid
from app.business.outline import BOTH_FILES, Outline, OutlineMinutes, PlannedTask
from app.business.review import OutlineReview
from app.business.status import Conclusion
from app.data.council import CouncilDB
from app.data.form import FormDB
from app.data.period import PeriodDB
from app.infrastructure import storage

router = APIRouter(prefix="/outlines", tags=["Đề cương"])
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


class ReviewIn(BaseModel):
    remarks: list[str] = []
    other: str = ""
    title_opinion: str = ""
    conclusion: Conclusion | None = None


class SignedReviewIn(ReviewIn, SignatureIn):
    pass


class ReviewRow(BaseModel):
    id: int
    student: str
    topic: str
    hearing: int
    meets_at: datetime | None
    place: str | None
    stage: str
    review: str | None


def read_assigned_outline(outline_id: int, user: LecturerDep, session: SessionDep) -> Outline:
    outline = FormDB(session).read_outline(outline_id)
    outline.check_secretary(user)
    return outline


def read_reviewed_outline(outline_id: int, user: LecturerDep, session: SessionDep) -> Outline:
    outline = FormDB(session).read_outline(outline_id)
    outline.check_member(user)
    return outline


AssignedDep = Annotated[Outline, Depends(read_assigned_outline)]
ReviewedDep = Annotated[Outline, Depends(read_reviewed_outline)]


@router.get("")
def read_all(user: AdminDep, session: SessionDep) -> list[OutlineRow]:
    period = PeriodDB(session).current()
    numbers = number_councils(OutlineCouncil.search(CouncilDB(session), period))
    return [show_row(item, numbers) for item in FormDB(session).read_outlines(period)]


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


@router.put("/mine/revision")
def submit_revision(
    enrollment: EnrollmentDep,
    user: StudentDep,
    session: SessionDep,
    docx: UploadFile | None = None,
    pdf: UploadFile | None = None,
) -> FormOut:
    forms = FormDB(session)
    form = Outline.open(forms, enrollment)
    form.check_revisable(forms)
    if docx is None or pdf is None:
        raise Invalid(BOTH_FILES)
    limit = enrollment.period.max_file_mb or 20
    form.revise(forms, storage.save(docx, ["docx"], limit), storage.save(pdf, ["pdf"], limit))
    return show_form(form, user, forms)


@router.get("/assigned")
def read_assigned(user: LecturerDep, session: SessionDep) -> list[AssignedOut]:
    rows = []
    for outline in Outline.search(FormDB(session), PeriodDB(session).current(), user):
        hearing = outline.hearing
        minutes, meeting = hearing.minutes, hearing.meeting
        rows.append(
            AssignedOut(
                id=outline.id,
                student=outline.enrollment.student.name,
                topic=outline.chosen_topic.title,
                meets_at=meeting.at,
                place=meeting.place,
                minutes=minutes.status if minutes and not minutes.is_blank() else None,
            )
        )
    return rows


@router.get("/reviews")
def read_reviews(user: LecturerDep, session: SessionDep) -> list[ReviewRow]:
    rows = []
    for outline in FormDB(session).read_assigned(PeriodDB(session).current(), user):
        hearing = outline.hearing
        review, meeting = hearing.review_of(user), hearing.meeting
        rows.append(
            ReviewRow(
                id=outline.id,
                student=outline.enrollment.student.name,
                topic=outline.chosen_topic.title,
                hearing=hearing.number,
                meets_at=meeting.at,
                place=meeting.place,
                stage=outline.stage,
                review=review.status if review else None,
            )
        )
    return rows


@router.get("/{outline_id}/review")
def read_review(outline: ReviewedDep, user: LecturerDep, session: SessionDep) -> FormOut:
    form = outline.hearing.review_of(user) or OutlineReview.blank(outline, user)
    return show_form(form, user, FormDB(session))


@router.put("/{outline_id}/review")
def save_review(
    body: ReviewIn, outline: ReviewedDep, user: LecturerDep, session: SessionDep
) -> FormOut:
    forms = FormDB(session)
    form = OutlineReview.open(forms, outline, user)
    form.check_editable()
    form.write(**body.model_dump())
    forms.update(form)
    return show_form(form, user, forms)


@router.post("/{outline_id}/review/sign")
def sign_review(
    body: SignedReviewIn, outline: ReviewedDep, user: LecturerDep, session: SessionDep
) -> FormOut:
    forms = FormDB(session)
    form = OutlineReview.open(forms, outline, user)
    form.write(**body.model_dump(exclude={"signature"}))
    form.seal(forms, body.signature)
    return show_form(form, user, forms)


@router.get("/{outline_id}/minutes")
def read_minutes(outline: AssignedDep, user: LecturerDep, session: SessionDep) -> FormOut:
    form = outline.hearing.minutes
    if form is None or form.is_foreign_draft(user):
        form = OutlineMinutes.blank(outline, user)
    return show_form(form, user, FormDB(session))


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
