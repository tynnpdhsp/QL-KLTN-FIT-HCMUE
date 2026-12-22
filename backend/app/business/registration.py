from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.form import ApprovalForm
from app.business.period import Enrollment
from app.business.status import Level
from app.business.topic import Topic
from app.business.user import Department, Lecturer, User

if TYPE_CHECKING:
    from app.data.user import UserDB


class Registration(ApprovalForm):
    __tablename__ = "Phiếu đăng ký đề tài"

    id: Mapped[int] = mapped_column("mã mẫu", ForeignKey(ApprovalForm.id), primary_key=True)
    transcript: Mapped[str | None] = mapped_column("tệp bảng điểm", String(500))
    capable: Mapped[bool | None] = mapped_column("xác nhận SV đủ năng lực")
    enrollment_id: Mapped[int] = mapped_column("mã SV của đợt", ForeignKey(Enrollment.id))
    topic_id: Mapped[int] = mapped_column("mã đề tài", ForeignKey(Topic.id))
    invited_lecturer_id: Mapped[int | None] = mapped_column(
        "mã GV được mời", ForeignKey(Lecturer.id)
    )
    enrollment: Mapped[Enrollment] = relationship()
    topic: Mapped[Topic] = relationship()
    invited_lecturer: Mapped[Lecturer | None] = relationship(foreign_keys=[invited_lecturer_id])

    __mapper_args__ = {
        "polymorphic_identity": "registration",
        "inherit_condition": id == ApprovalForm.id,
    }

    def levels(self) -> list[Level]:
        invited = [Level.SECOND_SUPERVISOR] if self.invited_lecturer else []
        return [Level.MAIN_SUPERVISOR, *invited, Level.DEPARTMENT, Level.DEAN]

    def approvers(self, level: Level, users: UserDB) -> Sequence[User]:
        if level == Level.MAIN_SUPERVISOR:
            return [self.topic.lecturer]
        if level == Level.SECOND_SUPERVISOR:
            return [self.invited_lecturer] if self.invited_lecturer else []
        return super().approvers(level, users)

    def topic_department(self) -> Department:
        return self.topic.department
