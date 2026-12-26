from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING

from sqlalchemy import Column, ForeignKey, String, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import Base, TextMap
from app.business.clock import today
from app.business.errors import Forbidden, Invalid, Refused
from app.business.log import Email
from app.business.outline import Outline, PlannedTask
from app.business.period import Enrollment
from app.business.status import FormStatus, RoleName
from app.business.text import tidy
from app.business.user import Lecturer, User
from app.infrastructure import storage

if TYPE_CHECKING:
    from fastapi import UploadFile

    from app.data.report import ReportDB

FILE_KINDS = ("docx", "pdf", "pptx", "xlsx", "zip", "png", "jpg")
MAX_FILES = 5
MAX_TOTAL_MB = 100
MAX_NAME = 200


class Scope(StrEnum):
    GUIDED = "guided"
    DEPARTMENT = "department"
    FACULTY = "faculty"


def scopes_of(enrollment: Enrollment, viewer: User) -> list[Scope]:
    if not enrollment.has_topic():
        return []
    held = {
        Scope.GUIDED: viewer.id in enrollment.supervisor_ids(),
        Scope.DEPARTMENT: enrollment.registration.is_headed_by(viewer),
        Scope.FACULTY: viewer.has_role(RoleName.DEAN),
    }
    return [scope for scope, holds in held.items() if holds]


def plan_of(outline: Outline | None) -> Sequence[PlannedTask]:
    return outline.tasks if outline and outline.status == FormStatus.DONE else []


def percent_of(done: int, total: int) -> int | None:
    return (200 * done + total) // (2 * total) if total else None


def name_of(upload: UploadFile) -> str:
    """Tên người gửi đặt cho tệp, bỏ phần thư mục và ký tự không in được."""
    name = tidy(re.split(r"[\\/]", upload.filename or "")[-1])
    path = Path("".join(letter for letter in name if letter.isprintable()))
    return f"{path.stem[:MAX_NAME]}.{storage.extension_of(path.name)}"


completed_tasks = Table(
    "completed_tasks",
    Base.metadata,
    Column("report_id", ForeignKey("progress_reports.id"), primary_key=True),
    Column("task_id", ForeignKey(PlannedTask.id), primary_key=True),
)


class ProgressReport(Base):
    __tablename__ = "progress_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    sent_on: Mapped[date]
    work_done: Mapped[str]
    problems: Mapped[str | None]
    percent: Mapped[int | None]
    comment: Mapped[dict[str, str] | None] = mapped_column(TextMap)
    enrollment_id: Mapped[int] = mapped_column(ForeignKey(Enrollment.id))
    enrollment: Mapped[Enrollment] = relationship()
    tasks: Mapped[list[PlannedTask]] = relationship(
        secondary=completed_tasks, order_by=PlannedTask.id
    )
    files: Mapped[list[ReportFile]] = relationship(order_by="ReportFile.id")

    @staticmethod
    def send(
        reports: ReportDB,
        enrollment: Enrollment,
        outline: Outline | None,
        work_done: str,
        problems: str,
        task_ids: Iterable[int],
        uploads: Sequence[UploadFile] = (),
    ) -> ProgressReport:
        if not enrollment.has_topic():
            raise Refused("Bạn gửi báo cáo tiến độ sau khi phiếu đăng ký được BCN Khoa đồng ý.")
        if not work_done.strip():
            raise Invalid("Hãy nhập nội dung đã làm.")
        plan, chosen = plan_of(outline), set(task_ids)
        done = [task for task in plan if task.id in chosen]
        if len(done) < len(chosen):
            raise Invalid("Công việc này không có trong kế hoạch của bạn.")
        report = ProgressReport(
            sent_on=today(),
            work_done=work_done.strip(),
            problems=problems.strip() or None,
            percent=percent_of(len(done), len(plan)),
            enrollment=enrollment,
            tasks=done,
            files=ReportFile.receive(uploads, enrollment.period.file_limit),
        )
        reports.add(report)
        return report

    def visible_to(self, user: User) -> bool:
        return user.id == self.enrollment.student_id or bool(scopes_of(self.enrollment, user))

    def advise(self, reports: ReportDB, lecturer: Lecturer, comment: str) -> None:
        if lecturer.id not in self.enrollment.supervisor_ids():
            raise Forbidden
        self.enrollment.period.check_open()
        text, key = comment.strip(), str(lecturer.id)
        if not text:
            raise Invalid("Hãy nhập góp ý.")
        reports.lock(self)
        given = self.comment or {}
        if given.get(key) == text:
            return
        self.comment = {**given, key: text}
        reports.update(self)
        self.tell_student(reports, lecturer, text)

    def tell_student(self, reports: ReportDB, lecturer: Lecturer, text: str) -> None:
        name = f"báo cáo tiến độ ngày {self.sent_on:%d/%m/%Y}"
        news = f"{lecturer.name} góp ý {name} của bạn.\nGóp ý: {text}"
        Email.tell(reports.emails, self.enrollment.student, f"Góp ý {name}", news, "/my-progress")


class ReportFile(Base):
    __tablename__ = "report_files"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    file: Mapped[str] = mapped_column(String(500))
    report_id: Mapped[int] = mapped_column(ForeignKey(ProgressReport.id))

    @staticmethod
    def receive(uploads: Sequence[UploadFile], max_mb: int) -> list[ReportFile]:
        """Kiểm tra đủ mọi tệp rồi mới lưu, để một tệp sai thì không tệp nào được lưu."""
        if len(uploads) > MAX_FILES:
            raise Invalid(f"Mỗi báo cáo đính kèm tối đa {MAX_FILES} tệp.")
        for upload in uploads:
            try:
                storage.check(upload, FILE_KINDS, max_mb)
            except Invalid as error:
                raise Invalid(f"{upload.filename}: {error.message}") from error
        if sum(map(storage.size_of, uploads)) > MAX_TOTAL_MB * storage.MB:
            raise Invalid(f"Các tệp đính kèm cộng lại không quá {MAX_TOTAL_MB} MB.")
        return [
            ReportFile(name=name_of(upload), file=storage.save(upload, FILE_KINDS, max_mb))
            for upload in uploads
        ]
