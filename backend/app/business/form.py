from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, column_property, mapped_column, relationship

from app.business.base import Base, kind_of
from app.business.status import WAITING_PREFIX, Level, RoleName
from app.business.user import Department, User

if TYPE_CHECKING:
    from app.business.period import Enrollment
    from app.data.user import UserDB

KINDS = {
    "Phiếu đăng ký đề tài": "registration",
    "Đề cương": "outline",
    "Biên bản thông qua đề cương": "outline_minutes",
    "Biên bản kiểm phiếu": "ballot_minutes",
}


class Form(Base):
    __tablename__ = "Mẫu"

    id: Mapped[int] = mapped_column("mã mẫu", primary_key=True)
    created_on: Mapped[date] = mapped_column("ngày lập")
    status: Mapped[str] = mapped_column("trạng thái", String(30))
    completed_file: Mapped[str | None] = mapped_column("tệp lúc hoàn thành", String(500))
    author_id: Mapped[int] = mapped_column("mã người lập", ForeignKey(User.id))
    kind = column_property(kind_of("mã mẫu", id, KINDS, "form"))
    author: Mapped[User] = relationship()
    signatures: Mapped[list[Signature]] = relationship(
        back_populates="form", order_by="Signature.signed_at"
    )

    __mapper_args__ = {"polymorphic_on": "kind", "polymorphic_identity": "form"}


class ApprovalForm(Form):
    __tablename__ = "Mẫu cần xác nhận"

    id: Mapped[int] = mapped_column("mã mẫu", ForeignKey(Form.id), primary_key=True)
    approval_kind = column_property(kind_of("mã mẫu", id, KINDS, "approval_form"))
    approvals: Mapped[list[Approval]] = relationship(back_populates="form", order_by="Approval.at")

    __mapper_args__ = {"polymorphic_on": "approval_kind", "polymorphic_identity": "approval_form"}

    if TYPE_CHECKING:
        enrollment: Enrollment

    @property
    def waiting_level(self) -> Level | None:
        if not self.status.startswith(WAITING_PREFIX):
            return None
        return Level(self.status.removeprefix(WAITING_PREFIX))

    def levels(self) -> list[Level]:
        raise NotImplementedError

    def approvers(self, level: Level, users: UserDB) -> Sequence[User]:
        if level == Level.DEPARTMENT:
            return users.read_heads(self.topic_department())
        if level == Level.DEAN:
            return users.read_by_role(RoleName.DEAN)
        raise NotImplementedError

    def topic_department(self) -> Department:
        return self.enrollment.registration.topic.department


class Approval(Base):
    __tablename__ = "Xác nhận"

    id: Mapped[int] = mapped_column("mã xác nhận", primary_key=True)
    level: Mapped[int] = mapped_column("cấp")
    result: Mapped[str] = mapped_column("kết quả", String(20))
    comment: Mapped[str | None] = mapped_column("ý kiến")
    at: Mapped[datetime] = mapped_column("thời điểm")
    form_id: Mapped[int] = mapped_column("mã mẫu", ForeignKey(ApprovalForm.id))
    person_id: Mapped[int] = mapped_column("mã người xác nhận", ForeignKey(User.id))
    form: Mapped[ApprovalForm] = relationship(back_populates="approvals")
    person: Mapped[User] = relationship()


class Signature(Base):
    __tablename__ = "Chữ ký"

    id: Mapped[int] = mapped_column("mã chữ ký", primary_key=True)
    image: Mapped[str] = mapped_column("ảnh chữ ký", String(500))
    signed_at: Mapped[datetime] = mapped_column("thời điểm ký")
    form_id: Mapped[int] = mapped_column("mã mẫu", ForeignKey(Form.id))
    person_id: Mapped[int] = mapped_column("mã người ký", ForeignKey(User.id))
    form: Mapped[Form] = relationship(back_populates="signatures")
    person: Mapped[User] = relationship()
