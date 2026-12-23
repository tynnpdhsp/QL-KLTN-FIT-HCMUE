from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, column_property, mapped_column, relationship

from app.business.base import Base, kind_of
from app.business.errors import Forbidden
from app.business.period import Period
from app.business.status import BallotDuty
from app.business.thesis import Thesis
from app.business.user import Lecturer, User

if TYPE_CHECKING:
    from app.data.council import CouncilDB

KINDS = {"Hội đồng thông qua đề cương": "outline", "Hội đồng chấm": "grading"}


class Council(Base):
    __tablename__ = "Hội đồng"

    id: Mapped[int] = mapped_column("mã hội đồng", primary_key=True)
    meets_at: Mapped[datetime | None] = mapped_column("thời gian họp")
    place: Mapped[str | None] = mapped_column("địa điểm họp", String(255))
    period_id: Mapped[int] = mapped_column("mã đợt khóa luận", ForeignKey(Period.id))
    kind = column_property(kind_of("mã hội đồng", id, KINDS, "council"))
    period: Mapped[Period] = relationship()
    members: Mapped[list[CouncilMember]] = relationship(
        back_populates="council", order_by="CouncilMember.id"
    )

    __mapper_args__ = {"polymorphic_on": "kind", "polymorphic_identity": "council"}


class OutlineCouncil(Council):
    __tablename__ = "Hội đồng thông qua đề cương"

    id: Mapped[int] = mapped_column("mã hội đồng", ForeignKey(Council.id), primary_key=True)

    __mapper_args__ = {"polymorphic_identity": "outline"}


class GradingCouncil(Council):
    __tablename__ = "Hội đồng chấm"

    id: Mapped[int] = mapped_column("mã hội đồng", ForeignKey(Council.id), primary_key=True)
    thesis_id: Mapped[int] = mapped_column("mã khóa luận", ForeignKey(Thesis.id))
    thesis: Mapped[Thesis] = relationship()

    __mapper_args__ = {"polymorphic_identity": "grading"}

    @staticmethod
    def search(councils: CouncilDB, period: Period, viewer: User) -> Sequence[GradingCouncil]:
        return councils.read_list(period, viewer)

    def committee(self, duty: BallotDuty) -> list[Lecturer]:
        return [item.lecturer for item in self.members if item.ballot_duty == duty]

    def check_secretary(self, user: User) -> None:
        if user not in self.committee(BallotDuty.SECRETARY):
            raise Forbidden


class CouncilMember(Base):
    __tablename__ = "Thành viên hội đồng"

    id: Mapped[int] = mapped_column("mã thành viên hội đồng", primary_key=True)
    duty: Mapped[str] = mapped_column("nhiệm vụ", String(30))
    ballot_duty: Mapped[str | None] = mapped_column("nhiệm vụ trong ban kiểm phiếu", String(30))
    council_id: Mapped[int] = mapped_column("mã hội đồng", ForeignKey(Council.id))
    lecturer_id: Mapped[int] = mapped_column("mã GV", ForeignKey(Lecturer.id))
    council: Mapped[Council] = relationship(back_populates="members")
    lecturer: Mapped[Lecturer] = relationship()
