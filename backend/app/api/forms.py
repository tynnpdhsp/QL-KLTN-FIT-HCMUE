from base64 import b64encode
from collections.abc import Sequence
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import inspect

from app.api.deps import SessionDep, UserDep, require
from app.api.schemas import Out
from app.business.ballot import BallotMinutes
from app.business.council import CouncilMember
from app.business.errors import Forbidden, Missing
from app.business.form import ApprovalForm
from app.business.outline import Outline, OutlineMinutes
from app.business.printing import spell_score
from app.business.registration import Registration
from app.business.status import ApprovalResult, DeadlineName, FormStatus, RoleName
from app.business.user import User
from app.data.form import FormDB
from app.data.period import PeriodDB
from app.infrastructure import storage

router = APIRouter(prefix="/forms", tags=["Xác nhận mẫu"])
ApproverDep = Annotated[
    User, Depends(require(RoleName.LECTURER, RoleName.DEPARTMENT, RoleName.DEAN))
]


class OpinionIn(BaseModel):
    agree: bool
    comment: str | None = None
    signature: str | None = None


class WaitingOut(BaseModel):
    id: int
    name: str
    student: str
    topic: str
    submitted_at: datetime | None
    level: str


class AssignedOut(BaseModel):
    id: int
    student: str
    topic: str
    meets_at: datetime | None
    place: str | None
    minutes: str | None


class StudentOut(BaseModel):
    name: str
    code: str
    birthday: date | None
    birthplace: str | None
    major: str
    address: str | None
    phone: str | None
    email: str


class TopicOut(BaseModel):
    id: int
    title: str
    description: str
    department: str


class GuideOut(Out):
    name: str
    role: str = ""
    degree: str | None
    workplace: str | None
    address: str | None
    phone: str | None
    email: str


class LevelOut(BaseModel):
    name: str
    state: Literal["agreed", "rejected", "waiting", "next"]
    person: str | None = None
    comment: str | None = None
    at: datetime | None = None
    signature: str | None = None


class FileOut(BaseModel):
    key: str
    name: str


class FormOut(BaseModel):
    id: int | None
    kind: str
    code: str
    title: str
    status: str
    created_on: date
    submitted_at: datetime | None
    signature: str | None
    student: StudentOut
    topic: TopicOut
    supervisors: list[GuideOut]
    levels: list[LevelOut]
    files: list[FileOut]
    content: dict[str, object]
    can_approve: bool


def read_form(form_id: int, user: UserDep, session: SessionDep) -> ApprovalForm:
    form = FormDB(session).read(form_id)
    if not form.visible_to(user):
        raise Forbidden
    return form


FormDep = Annotated[ApprovalForm, Depends(read_form)]


def show_student(form: ApprovalForm) -> StudentOut:
    student = form.enrollment.student
    return StudentOut(
        name=student.name,
        code=student.code,
        birthday=student.birthday,
        birthplace=student.birthplace,
        major=student.major.name,
        address=student.address,
        phone=student.phone,
        email=student.email,
    )


def show_topic(form: ApprovalForm) -> TopicOut:
    topic = form.chosen_topic
    return TopicOut(
        id=topic.id,
        title=topic.title,
        description=topic.description,
        department=topic.department.name,
    )


def read_signature(key: str) -> str | None:
    try:
        data = storage.path_of(key).read_bytes()
    except Missing:
        return None
    return storage.SIGNATURE_PREFIX + b64encode(data).decode()


def read_signatures(form: ApprovalForm) -> list[str | None]:
    signed = [] if form.is_editable() else form.current_signatures()
    images = [read_signature(item.image) for item in signed]
    return images + [None] * (len(form.levels()) + 1 - len(images))


def show_levels(form: ApprovalForm, signatures: Sequence[str | None]) -> list[LevelOut]:
    levels = []
    approvals = form.current_approvals()
    for index, level in enumerate(form.levels()):
        if index < len(approvals):
            given = approvals[index]
            levels.append(
                LevelOut(
                    name=level,
                    state="agreed" if given.result == ApprovalResult.AGREED else "rejected",
                    person=given.person.name,
                    comment=given.comment,
                    at=given.at,
                    signature=signatures[index],
                )
            )
        else:
            waits = level == form.waiting_level
            levels.append(LevelOut(name=level, state="waiting" if waits else "next"))
    return levels


def show_deadline(form: ApprovalForm, name: DeadlineName, forms: FormDB) -> dict[str, object]:
    deadline = forms.deadlines.read_one(form.enrollment.period, name)
    return {"due_at": deadline.due_at, "locked": deadline.is_locked()}


def show_outline(form: Outline, forms: FormDB) -> dict[str, object]:
    minutes = forms.find_minutes(form) if form.id else None
    done = minutes is not None and minutes.status == FormStatus.DONE
    return {
        "weeks": form.weeks,
        "tasks": [{"week": item.week, "task": item.task, "note": item.note} for item in form.tasks],
        "docx": form.docx is not None,
        "pdf": form.pdf is not None,
        "max_file_mb": form.enrollment.period.max_file_mb or 20,
        "deadline": show_deadline(form, DeadlineName.OUTLINE, forms),
        "conclusion": minutes.conclusion if done else None,
        "allow_resubmit": minutes.allow_resubmit if done else None,
    }


def show_minutes(form: OutlineMinutes) -> dict[str, object]:
    council = form.outline.council
    return {
        "outline_id": form.outline_id or form.outline.id,
        "meets_at": council.meets_at if council else None,
        "place": council.place if council else None,
        "members": [{"name": item.lecturer.name, "duty": item.duty} for item in form.members()],
        "progress": form.progress,
        "title_opinion": form.title_opinion,
        "content_opinion": form.content_opinion,
        "conclusion": form.conclusion,
        "allow_resubmit": form.allow_resubmit,
    }


def show_words(score: Decimal | None) -> str | None:
    return None if score is None else spell_score(score)


def show_ballots(form: BallotMinutes) -> dict[str, object]:
    council, given = form.council, {item.member_id: item for item in form.ballots}

    def show_ballot(member: CouncilMember) -> dict[str, object]:
        ballot = given.get(member.id)
        return {
            "member_id": member.id,
            "name": member.lecturer.name,
            "duty": member.duty,
            "ballot_duty": member.ballot_duty,
            "score": float(ballot.score) if ballot and ballot.score is not None else None,
            "words": show_words(ballot.score if ballot else None),
            "valid": ballot is None or ballot.valid,
        }

    return {
        "thesis_id": council.thesis_id,
        "meets_at": council.meets_at,
        "place": council.place,
        "issued": form.issued,
        "unused": form.unused,
        "ballots": [show_ballot(member) for member in form.members()],
        "valid_count": form.valid_count or 0,
        "invalid_count": form.invalid_count or 0,
        "average": float(form.average) if form.average is not None else None,
        "average_words": show_words(form.average),
    }


def show_content(form: ApprovalForm, forms: FormDB) -> dict[str, object]:
    if isinstance(form, Registration):
        return {
            "transcript": form.transcript is not None,
            "deadline": show_deadline(form, DeadlineName.REGISTRATION, forms),
        }
    if isinstance(form, Outline):
        return show_outline(form, forms)
    if isinstance(form, OutlineMinutes):
        return show_minutes(form)
    return show_ballots(form) if isinstance(form, BallotMinutes) else {}


def show_form(form: ApprovalForm, user: User, forms: FormDB) -> FormOut:
    author, *approvers = read_signatures(form)
    return FormOut(
        id=form.id,
        kind=inspect(form).mapper.polymorphic_identity,
        code=form.CODE,
        title=form.TITLE,
        status=form.status,
        created_on=form.created_on,
        submitted_at=form.submitted_at,
        signature=author,
        student=show_student(form),
        topic=show_topic(form),
        supervisors=[
            GuideOut.model_validate(guide).model_copy(update={"role": role})
            for role, guide in form.guides().items()
        ],
        levels=show_levels(form, approvers),
        files=[
            FileOut(key=key, name=name + Path(stored).suffix)
            for key, (stored, name) in form.files().items()
        ],
        content=show_content(form, forms),
        can_approve=form.waits_for(user, forms.users),
    )


@router.get("/waiting")
def read_waiting(user: ApproverDep, session: SessionDep) -> list[WaitingOut]:
    period = PeriodDB(session).current()
    return [
        WaitingOut(
            id=form.id,
            name=form.NAME,
            student=form.enrollment.student.name,
            topic=form.chosen_topic.title,
            submitted_at=form.submitted_at,
            level=form.waiting_level,
        )
        for form in ApprovalForm.search(FormDB(session), period, user)
    ]


@router.get("/{form_id}")
def read_one(form: FormDep, user: UserDep, session: SessionDep) -> FormOut:
    return show_form(form, user, FormDB(session))


@router.post("/{form_id}/approvals")
def confirm_form(form: FormDep, body: OpinionIn, user: UserDep, session: SessionDep) -> FormOut:
    forms = FormDB(session)
    form.confirm(forms, user, body.agree, body.comment, body.signature)
    return show_form(form, user, forms)


@router.get("/{form_id}/files/{key}")
def read_file(form: FormDep, key: str) -> FileResponse:
    found = form.files().get(key)
    if found is None:
        raise Missing("Không tìm thấy tệp.")
    return storage.send(*found)
