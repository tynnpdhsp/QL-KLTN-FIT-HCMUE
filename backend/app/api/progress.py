from datetime import date
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, Form, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import LecturerDep, SessionDep, UserDep, require
from app.api.registrations import EnrollmentDep
from app.api.schemas import Out
from app.business.errors import Forbidden, Missing
from app.business.period import Enrollment
from app.business.progress import Progress, StepName
from app.business.report import ProgressReport, Scope, plan_of, scopes_of
from app.business.status import RoleName
from app.business.user import User
from app.data.form import FormDB
from app.data.home import HomeDB
from app.data.period import PeriodDB
from app.data.report import ReportDB
from app.infrastructure import storage

router = APIRouter(prefix="/progress", tags=["Tiến độ"])
FollowerDep = Annotated[
    User, Depends(require(RoleName.LECTURER, RoleName.DEPARTMENT, RoleName.DEAN))
]


class ReportIn(BaseModel):
    work_done: str = ""
    problems: str = ""
    task_ids: list[int] = []
    files: list[UploadFile] = []


class CommentIn(BaseModel):
    comment: str = ""


class RowOut(BaseModel):
    id: int
    name: str
    code: str
    topic: str
    step: str
    finished: bool
    scopes: list[Scope]
    percent: int | None
    done: int
    total: int
    sent_on: date | None
    commented: bool


class TaskOut(BaseModel):
    id: int
    week: str
    task: str
    note: str | None


class FileOut(Out):
    id: int
    name: str


class CommentOut(BaseModel):
    lecturer_id: int
    name: str
    text: str


class ReportOut(BaseModel):
    id: int
    sent_on: date
    work_done: str
    problems: str | None
    percent: int | None
    task_ids: list[int]
    files: list[FileOut]
    comments: list[CommentOut]


class GuideOut(BaseModel):
    role: str
    name: str


class ProgressOut(BaseModel):
    name: str
    code: str
    topic: str
    step: str
    guides: list[GuideOut]
    outline_id: int | None
    plan: list[TaskOut]
    reports: list[ReportOut]
    can_comment: bool
    max_file_mb: int


def show_report(report: ProgressReport) -> ReportOut:
    given = report.comment or {}
    return ReportOut(
        id=report.id,
        sent_on=report.sent_on,
        work_done=report.work_done,
        problems=report.problems,
        percent=report.percent,
        task_ids=[task.id for task in report.tasks],
        files=[FileOut.model_validate(item) for item in report.files],
        comments=[
            CommentOut(
                lecturer_id=item.lecturer_id,
                name=item.lecturer.name,
                text=given[str(item.lecturer_id)],
            )
            for item in report.enrollment.supervisors
            if str(item.lecturer_id) in given
        ],
    )


def show_progress(enrollment: Enrollment, viewer: User, session: Session) -> ProgressOut:
    [progress] = HomeDB(session).read_progress([enrollment])
    outline, is_guide = progress.outline, viewer.id in enrollment.supervisor_ids()
    return ProgressOut(
        name=enrollment.student.name,
        code=enrollment.student.code,
        topic=enrollment.registration.topic.title,
        step=progress.doing,
        guides=[GuideOut(role=it.role, name=it.lecturer.name) for it in enrollment.supervisors],
        outline_id=outline.id if outline and outline.visible_to(viewer) else None,
        plan=[
            TaskOut(id=item.id, week=item.week, task=item.task, note=item.note)
            for item in plan_of(outline)
        ],
        reports=[show_report(item) for item in ReportDB(session).read_list(enrollment)],
        can_comment=is_guide and not enrollment.period.is_ended(),
        max_file_mb=enrollment.period.file_limit,
    )


def show_row(progress: Progress, viewer: User, report: ProgressReport | None, total: int) -> RowOut:
    enrollment = progress.enrollment
    return RowOut(
        id=enrollment.id,
        name=enrollment.student.name,
        code=enrollment.student.code,
        topic=enrollment.registration.topic.title,
        step=progress.doing,
        finished=progress.current in (None, StepName.DEFENCE),
        scopes=scopes_of(enrollment, viewer),
        percent=report.percent if report else None,
        done=len(report.tasks) if report else 0,
        total=total,
        sent_on=report.sent_on if report else None,
        commented=bool(report and report.comment),
    )


@router.get("/mine")
def read_mine(enrollment: EnrollmentDep, session: SessionDep) -> ProgressOut | None:
    if not enrollment.has_topic():
        return None
    return show_progress(enrollment, enrollment.student, session)


@router.post("/mine", status_code=201)
def send_report(
    body: Annotated[ReportIn, Form(media_type="multipart/form-data")],
    enrollment: EnrollmentDep,
    session: SessionDep,
) -> ProgressOut:
    outline = FormDB(session).find_outline(enrollment)
    ProgressReport.send(
        ReportDB(session),
        enrollment,
        outline,
        body.work_done,
        body.problems,
        body.task_ids,
        body.files,
    )
    return show_progress(enrollment, enrollment.student, session)


@router.get("")
def read_followed(user: FollowerDep, session: SessionDep) -> list[RowOut]:
    reports = ReportDB(session)
    followed = reports.read_followed(PeriodDB(session).current(), user)
    latest, totals = reports.read_latest(followed), reports.count_tasks(followed)
    return [
        show_row(item, user, latest.get(item.enrollment.id), totals.get(item.enrollment.id, 0))
        for item in HomeDB(session).read_progress(followed)
    ]


@router.get("/{enrollment_id}")
def read_one(enrollment_id: int, user: FollowerDep, session: SessionDep) -> ProgressOut:
    enrollment = ReportDB(session).read_enrollment(enrollment_id)
    if not scopes_of(enrollment, user):
        raise Forbidden
    return show_progress(enrollment, user, session)


@router.put("/reports/{report_id}/comment")
def advise(report_id: int, body: CommentIn, user: LecturerDep, session: SessionDep) -> ProgressOut:
    reports = ReportDB(session)
    report = reports.read(report_id)
    report.advise(reports, user, body.comment)
    return show_progress(report.enrollment, user, session)


@router.get("/reports/{report_id}/files/{file_id}")
def read_file(report_id: int, file_id: int, user: UserDep, session: SessionDep) -> FileResponse:
    report = ReportDB(session).read(report_id)
    if not report.visible_to(user):
        raise Forbidden
    found = next((item for item in report.files if item.id == file_id), None)
    if found is None:
        raise Missing("Không tìm thấy tệp.")
    return storage.send(found.file, Path(found.name).stem)
