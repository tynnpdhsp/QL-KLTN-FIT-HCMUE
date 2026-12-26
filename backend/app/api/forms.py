from base64 import b64encode
from collections.abc import Mapping, Sequence
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import inspect

from app.api.deps import SessionDep, StudentDep, UserDep, require
from app.api.schemas import LecturerOut
from app.business.ballot import BallotMinutes
from app.business.change import TopicChange
from app.business.council import CouncilMember
from app.business.errors import Forbidden, Missing, Refused
from app.business.extension import ExtensionRequest
from app.business.form import ApprovalForm, Form, Opinion
from app.business.hearing import Hearing
from app.business.outline import Outline, OutlineMinutes
from app.business.period import Deadline
from app.business.printing import spell_score
from app.business.registration import GUIDING_LEVELS, Registration
from app.business.review import OutlineReview
from app.business.status import ApprovalResult, Conclusion, DeadlineName, RoleName
from app.business.supervisor import Load
from app.business.user import User
from app.data.form import FormDB
from app.data.period import PeriodDB
from app.data.remuneration import RegulationDB
from app.infrastructure import storage

router = APIRouter(prefix="/forms", tags=["Xác nhận biểu mẫu"])
ApproverDep = Annotated[
    User, Depends(require(RoleName.LECTURER, RoleName.DEPARTMENT, RoleName.DEAN))
]


class OpinionIn(BaseModel):
    agree: bool
    comment: str | None = None
    signature: str | None = None
    capable: bool = False
    invited_id: int | None = None


class WaitingOut(BaseModel):
    id: int
    name: str
    student: str
    code: str
    topic: str
    submitted_at: datetime | None
    level: str


class AnsweredOut(BaseModel):
    id: int
    name: str
    student: str
    code: str
    topic: str
    result: str
    person_id: int
    person: str
    answered_at: datetime
    status: str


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
    course: str | None = None
    class_name: str | None = None
    program: str | None = None


class TopicOut(BaseModel):
    id: int
    title: str
    description: str
    department: str


class GuideOut(BaseModel):
    name: str
    role: str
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
    note: str | None = None
    at: datetime | None = None
    signature: str | None = None


class SentOut(BaseModel):
    id: int
    code: str
    name: str
    status: str
    submitted_at: datetime
    waiting_since: datetime | None
    levels: list[LevelOut]
    page: str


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
    can_withdraw: bool


def read_form(form_id: int, user: UserDep, session: SessionDep) -> Form:
    form = FormDB(session).read(form_id)
    if form.visible_to(user):
        return form
    if isinstance(form, ApprovalForm) and form.is_withdrawn() and form.concerns(user):
        raise Forbidden("SV đã rút biểu mẫu này về để sửa.")
    raise Forbidden


FormDep = Annotated[Form, Depends(read_form)]


def read_approval_form(form: FormDep) -> ApprovalForm:
    if not isinstance(form, ApprovalForm):
        raise Refused("Biểu mẫu này không qua cấp xác nhận nào.")
    return form


ApprovalFormDep = Annotated[ApprovalForm, Depends(read_approval_form)]


def name_of(person: User, people: Mapping[str, str]) -> str:
    return people.get(str(person.id), person.name)


def read_signature(key: str) -> str | None:
    try:
        data = storage.path_of(key).read_bytes()
    except Missing:
        return None
    return storage.SIGNATURE_PREFIX + b64encode(data).decode()


def read_signatures(form: Form) -> list[str | None]:
    signed = [] if form.is_editable() else form.current_signatures()
    images = [read_signature(item.image) for item in signed]
    return images + [None] * (len(form.levels()) + 1 - len(images))


def show_levels(
    form: Form, signatures: Sequence[str | None], people: Mapping[str, str]
) -> list[LevelOut]:
    if not isinstance(form, ApprovalForm):
        return []
    levels = []
    approvals = form.current_approvals()
    for index, level in enumerate(form.levels()):
        if index < len(approvals):
            given = approvals[index]
            levels.append(
                LevelOut(
                    name=level,
                    state="agreed" if given.result == ApprovalResult.AGREED else "rejected",
                    person=name_of(given.person, people),
                    comment=given.comment,
                    note=form.note_of(level),
                    at=given.at,
                    signature=signatures[index],
                )
            )
        else:
            waits = level == form.waiting_level
            levels.append(LevelOut(name=level, state="waiting" if waits else "next"))
    return levels


def show_deadline(deadline: Deadline) -> dict[str, object]:
    return {"due_at": deadline.due_at, "locked": deadline.is_locked()}


def show_guiding(form: Registration, user: User, forms: FormDB) -> dict[str, object] | None:
    if form.waiting_level not in GUIDING_LEVELS or not form.waits_for(user, forms.users):
        return None
    period, regulations = form.enrollment.period, RegulationDB(forms.session)
    load = Load.with_one_more(forms.supervisors, regulations, user, period)
    invited, declined = form.invited_lecturer, form.declined()
    return {
        "quota": load.quota,
        "alone": load.alone,
        "shared": load.shared,
        "capable": bool(form.capable),
        "invited": LecturerOut.model_validate(invited) if invited else None,
        "declined": {"name": declined.person.name, "comment": declined.comment}
        if declined
        else None,
    }


def show_hearing(hearing: Hearing, user: User) -> dict[str, object]:
    meeting, minutes, reviews = hearing.meeting, hearing.minutes, hearing.reviews
    signed = [form.author_id for form in reviews]
    return {
        "number": hearing.number,
        "over": hearing.is_over,
        "meets_at": meeting.at,
        "place": meeting.place,
        "minutes": {
            "id": minutes.id,
            "status": minutes.status,
            "conclusion": minutes.conclusion,
            "allow_resubmit": minutes.allow_resubmit,
        }
        if minutes and minutes.visible_to(user) and not minutes.is_blank()
        else None,
        "reviews": [
            {
                "id": form.id,
                "name": meeting.seats[form.author_id][0],
                "duty": meeting.seats[form.author_id][1],
                "conclusion": form.conclusion,
            }
            for form in reviews
        ],
        "missing": [
            {"name": name, "duty": duty}
            for person, (name, duty) in meeting.seats.items()
            if person not in signed
        ],
    }


def show_hearings(outline: Outline, user: User) -> list[dict[str, object]]:
    return [show_hearing(item, user) for item in outline.hearings_for(user)]


def show_revision(form: Outline, forms: FormDB) -> dict[str, object] | None:
    hearing, period = form.hearing, form.enrollment.period
    again = hearing.can_resubmit or (hearing.number > 1 and not hearing.is_over)
    if not again and hearing.conclusion != Conclusion.PASSED_WITH_CHANGES:
        return None
    return {
        "again": again,
        "sent": not hearing.is_over or form.has_changes(),
        "refusal": form.revision_refusal(forms),
        "deadline": show_deadline(forms.deadlines.read_one(period, DeadlineName.REVISED_OUTLINE)),
    }


def show_outline(form: Outline, user: User, forms: FormDB) -> dict[str, object]:
    hearing = form.hearing
    return {
        "weeks": form.weeks,
        "tasks": [{"week": item.week, "task": item.task, "note": item.note} for item in form.tasks],
        "docx": form.docx is not None,
        "pdf": form.pdf is not None,
        "max_file_mb": form.enrollment.period.file_limit,
        "deadline": show_deadline(form.deadline(forms)),
        "hearing": hearing.number,
        "meets_at": hearing.meeting.at,
        "place": hearing.meeting.place,
        "conclusion": hearing.conclusion,
        "allow_resubmit": hearing.minutes.allow_resubmit if hearing.is_over else None,
        "revision": show_revision(form, forms),
        "hearings": show_hearings(form, user),
    }


def show_minutes(form: OutlineMinutes, user: User) -> dict[str, object]:
    hearing, meeting = form.hearing, form.hearing.meeting
    return {
        "outline_id": form.outline_id or form.outline.id,
        "hearing": hearing.number,
        "hearings": show_hearings(form.outline, user),
        "meets_at": meeting.at,
        "place": meeting.place,
        "members": [{"name": name, "duty": duty} for name, duty in meeting.seats.values()],
        "progress": form.progress,
        "title_opinion": form.title_opinion,
        "content_opinion": form.content_opinion,
        "conclusion": form.conclusion,
        "allow_resubmit": form.allow_resubmit,
    }


def show_review(form: OutlineReview, user: User, facts: Mapping[str, object]) -> dict[str, object]:
    hearing = form.hearing
    is_open = not hearing.is_over and not form.enrollment.period.is_ended()
    return {
        "outline_id": form.outline_id or form.outline.id,
        "hearing": hearing.number,
        "hearings": show_hearings(form.outline, user),
        "meets_at": hearing.meeting.at,
        "place": hearing.meeting.place,
        "open": is_open and user is form.author,
        "reviewer": facts["reviewer"],
        "remarks": form.remarks,
        "other": form.other,
        "title_opinion": form.title_opinion,
        "conclusion": form.conclusion,
    }


def show_extension(form: ExtensionRequest, user: User, forms: FormDB) -> dict[str, object]:
    months, until = form.term_for(user)
    return {
        "reason": form.reason,
        "months": months,
        "until": until,
        "deadline": show_deadline(form.deadline(forms)),
    }


def show_words(score: Decimal | None) -> str | None:
    return None if score is None else spell_score(score)


def show_ballots(form: BallotMinutes, facts: Mapping[str, object]) -> dict[str, object]:
    given, people = {item.member_id: item for item in form.ballots}, facts["people"]

    def show_ballot(member: CouncilMember) -> dict[str, object]:
        ballot = given.get(member.id)
        return {
            "member_id": member.id,
            "name": name_of(member.lecturer, people),
            "duty": member.duty,
            "ballot_duty": member.ballot_duty,
            "score": float(ballot.score) if ballot and ballot.score is not None else None,
            "words": show_words(ballot.score if ballot else None),
            "valid": ballot is None or ballot.valid,
        }

    return {
        "thesis_id": form.council.thesis_id,
        "meets_at": facts["meeting"]["at"],
        "place": facts["meeting"]["place"],
        "issued": form.issued,
        "unused": form.unused,
        "ballots": [show_ballot(member) for member in form.members()],
        "valid_count": form.valid_count or 0,
        "invalid_count": form.invalid_count or 0,
        "average": float(form.average) if form.average is not None else None,
        "average_words": show_words(form.average),
    }


def show_content(
    form: Form, user: User, forms: FormDB, facts: Mapping[str, object]
) -> dict[str, object]:
    if isinstance(form, Registration):
        return {
            "transcript": form.transcript is not None,
            "deadline": show_deadline(form.deadline(forms)),
            "guiding": show_guiding(form, user, forms),
        }
    if isinstance(form, TopicChange):
        return {"new_title": form.new_title, "new_description": form.new_description}
    if isinstance(form, ExtensionRequest):
        return show_extension(form, user, forms)
    if isinstance(form, Outline):
        return show_outline(form, user, forms)
    if isinstance(form, OutlineMinutes):
        return show_minutes(form, user)
    if isinstance(form, OutlineReview):
        return show_review(form, user, facts)
    return show_ballots(form, facts) if isinstance(form, BallotMinutes) else {}


def show_files(form: Form) -> list[FileOut]:
    return [
        FileOut(key=key, name=name + Path(stored).suffix)
        for key, (stored, name) in form.files().items()
    ]


def show_form(form: Form, user: User, forms: FormDB) -> FormOut:
    author, *approvers = read_signatures(form)
    passes = isinstance(form, ApprovalForm)
    facts = form.facts()
    people = facts["people"]
    return FormOut(
        id=form.id,
        kind=inspect(form).mapper.polymorphic_identity,
        code=form.CODE,
        title=form.TITLE,
        status=form.status,
        created_on=form.created_on,
        submitted_at=form.submitted_at,
        signature=author,
        student=StudentOut.model_validate(facts["student"]),
        topic=TopicOut.model_validate(facts["topic"]),
        supervisors=[GuideOut.model_validate(guide) for guide in facts["supervisors"]],
        levels=show_levels(form, approvers, people),
        files=show_files(form),
        content=show_content(form, user, forms, facts),
        can_approve=passes and form.waits_for(user, forms.users),
        can_withdraw=passes and user.id == form.author_id and form.withdraw_refusal(forms) is None,
    )


def show_sent(form: ApprovalForm) -> SentOut:
    return SentOut(
        id=form.id,
        code=form.CODE,
        name=form.NAME,
        status=form.status,
        submitted_at=form.submitted_at,
        waiting_since=form.waiting_since,
        levels=show_levels(form, [None] * len(form.levels()), form.facts()["people"]),
        page=form.page,
    )


@router.get("/waiting")
def read_waiting(user: ApproverDep, session: SessionDep) -> list[WaitingOut]:
    period = PeriodDB(session).current()
    return [
        WaitingOut(
            id=form.id,
            name=form.NAME,
            student=form.enrollment.student.name,
            code=form.enrollment.student.code,
            topic=form.chosen_topic.title,
            submitted_at=form.submitted_at,
            level=form.waiting_level,
        )
        for form in ApprovalForm.search(FormDB(session), period, user)
    ]


@router.get("/answered")
def read_answered(user: ApproverDep, session: SessionDep) -> list[AnsweredOut]:
    period = PeriodDB(session).current()
    return [
        AnsweredOut(
            id=form.id,
            name=form.NAME,
            student=form.enrollment.student.name,
            code=form.enrollment.student.code,
            topic=form.chosen_topic.title,
            result=given.result,
            person_id=given.person_id,
            person=given.person.name,
            answered_at=given.at,
            status=form.status,
        )
        for form, given in FormDB(session).read_answered(period, user)
    ]


@router.get("/mine")
def read_mine(user: StudentDep, session: SessionDep) -> list[SentOut]:
    period = PeriodDB(session).current()
    return [show_sent(form) for form in FormDB(session).read_sent(period, user)]


@router.get("/{form_id}")
def read_one(form: FormDep, user: UserDep, session: SessionDep) -> FormOut:
    return show_form(form, user, FormDB(session))


@router.post("/{form_id}/approvals")
def confirm_form(
    form: ApprovalFormDep, body: OpinionIn, user: UserDep, session: SessionDep
) -> FormOut:
    forms = FormDB(session)
    invited = forms.users.read_lecturer(body.invited_id) if body.invited_id else None
    opinion = Opinion(body.agree, body.comment, body.signature, body.capable, invited)
    form.confirm(forms, user, opinion)
    return show_form(form, user, forms)


@router.post("/{form_id}/withdraw")
def withdraw_form(form: ApprovalFormDep, user: UserDep, session: SessionDep) -> FormOut:
    if form.author_id != user.id:
        raise Forbidden
    forms = FormDB(session)
    form.withdraw(forms)
    return show_form(form, user, forms)


@router.get("/{form_id}/files/{key}")
def read_file(form: FormDep, key: str) -> FileResponse:
    found = form.files().get(key)
    if found is None:
        raise Missing("Không tìm thấy tệp.")
    return storage.send(*found)
