from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import Base
from app.business.council import OutlineCouncil
from app.business.form import ApprovalForm
from app.business.period import Enrollment
from app.business.status import Duty, Level, SupervisorRole
from app.business.user import User

if TYPE_CHECKING:
    from app.data.user import UserDB


class Outline(ApprovalForm):
    __tablename__ = "Đề cương"

    id: Mapped[int] = mapped_column("mã mẫu", ForeignKey(ApprovalForm.id), primary_key=True)
    docx: Mapped[str | None] = mapped_column("tệp .docx", String(500))
    pdf: Mapped[str | None] = mapped_column("tệp .pdf", String(500))
    revised_docx: Mapped[str | None] = mapped_column("tệp .docx đã chỉnh sửa", String(500))
    revised_pdf: Mapped[str | None] = mapped_column("tệp .pdf đã chỉnh sửa", String(500))
    weeks: Mapped[int | None] = mapped_column("số tuần thực hiện")
    enrollment_id: Mapped[int] = mapped_column("mã SV của đợt", ForeignKey(Enrollment.id))
    council_id: Mapped[int | None] = mapped_column("mã hội đồng", ForeignKey(OutlineCouncil.id))
    enrollment: Mapped[Enrollment] = relationship()
    council: Mapped[OutlineCouncil | None] = relationship()
    tasks: Mapped[list[PlannedTask]] = relationship(
        back_populates="outline", order_by="PlannedTask.id", cascade="all, delete-orphan"
    )

    __mapper_args__ = {"polymorphic_identity": "outline"}

    def levels(self) -> list[Level]:
        second = [Level.SECOND_SUPERVISOR] if self.supervisors(SupervisorRole.SECOND) else []
        return [Level.MAIN_SUPERVISOR, *second, Level.DEPARTMENT, Level.DEAN]

    def approvers(self, level: Level, users: UserDB) -> Sequence[User]:
        if level == Level.MAIN_SUPERVISOR:
            return self.supervisors(SupervisorRole.MAIN)
        if level == Level.SECOND_SUPERVISOR:
            return self.supervisors(SupervisorRole.SECOND)
        return super().approvers(level, users)

    def supervisors(self, role: SupervisorRole) -> list[User]:
        return [item.lecturer for item in self.enrollment.supervisors if item.role == role]


class PlannedTask(Base):
    __tablename__ = "Công việc dự kiến"

    id: Mapped[int] = mapped_column("mã công việc", primary_key=True)
    week: Mapped[str] = mapped_column("tuần", String(20))
    task: Mapped[str] = mapped_column("công việc")
    note: Mapped[str | None] = mapped_column("ghi chú")
    outline_id: Mapped[int] = mapped_column("mã đề cương", ForeignKey(Outline.id))
    outline: Mapped[Outline] = relationship(back_populates="tasks")


class OutlineMinutes(ApprovalForm):
    __tablename__ = "Biên bản thông qua đề cương"

    id: Mapped[int] = mapped_column("mã mẫu", ForeignKey(ApprovalForm.id), primary_key=True)
    progress: Mapped[str | None] = mapped_column("tiến trình họp")
    title_opinion: Mapped[str | None] = mapped_column("kết luận về tên đề tài")
    content_opinion: Mapped[str | None] = mapped_column("kết luận về nội dung")
    conclusion: Mapped[str | None] = mapped_column("kết luận", String(100))
    allow_resubmit: Mapped[bool | None] = mapped_column("cho nộp lại")
    outline_id: Mapped[int] = mapped_column("mã đề cương", ForeignKey(Outline.id))
    outline: Mapped[Outline] = relationship(foreign_keys=[outline_id])

    __mapper_args__ = {
        "polymorphic_identity": "outline_minutes",
        "inherit_condition": id == ApprovalForm.id,
    }

    @property
    def enrollment(self) -> Enrollment:
        return self.outline.enrollment

    def levels(self) -> list[Level]:
        return [Level.COUNCIL_CHAIR]

    def approvers(self, level: Level, users: UserDB) -> Sequence[User]:
        members = self.outline.council.members if self.outline.council else []
        return [member.lecturer for member in members if member.duty == Duty.CHAIR]
