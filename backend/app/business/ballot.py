from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import Base
from app.business.council import CouncilMember, GradingCouncil
from app.business.form import ApprovalForm, Minutes
from app.business.period import Enrollment
from app.business.status import BallotDuty, Level
from app.business.user import User

if TYPE_CHECKING:
    from app.data.user import UserDB


class BallotMinutes(Minutes, ApprovalForm):
    __tablename__ = "Biên bản kiểm phiếu"

    CODE = "Mẫu 7.1"
    NAME = "Biên bản kiểm phiếu"
    TITLE = "Biên bản kiểm phiếu hội đồng chấm khóa luận tốt nghiệp"

    id: Mapped[int] = mapped_column("mã mẫu", ForeignKey(ApprovalForm.id), primary_key=True)
    issued: Mapped[int | None] = mapped_column("số phiếu đã phát")
    unused: Mapped[int | None] = mapped_column("số phiếu không dùng")
    valid_count: Mapped[int | None] = mapped_column("số phiếu hợp lệ")
    invalid_count: Mapped[int | None] = mapped_column("số phiếu không hợp lệ")
    average: Mapped[Decimal | None] = mapped_column("điểm trung bình", Numeric(3, 1))
    council_id: Mapped[int] = mapped_column("mã hội đồng chấm", ForeignKey(GradingCouncil.id))
    council: Mapped[GradingCouncil] = relationship()
    ballots: Mapped[list[Ballot]] = relationship(
        back_populates="minutes", order_by="Ballot.id", cascade="all, delete-orphan"
    )

    __mapper_args__ = {"polymorphic_identity": "ballot_minutes"}

    @property
    def enrollment(self) -> Enrollment:
        return self.council.thesis.enrollment

    @property
    def page(self) -> str:
        return f"/ballots/{self.council_id}"

    def members(self) -> Sequence[CouncilMember]:
        return self.council.members

    def levels(self) -> list[Level]:
        return [Level.BALLOT_HEAD]

    def approvers(self, level: Level, users: UserDB) -> Sequence[User]:
        return [
            member.lecturer for member in self.members() if member.ballot_duty == BallotDuty.HEAD
        ]


class Ballot(Base):
    __tablename__ = "Phiếu chấm"

    id: Mapped[int] = mapped_column("mã phiếu chấm", primary_key=True)
    score: Mapped[Decimal | None] = mapped_column("điểm", Numeric(3, 1))
    valid: Mapped[bool] = mapped_column("tính hợp lệ")
    minutes_id: Mapped[int] = mapped_column("mã biên bản kiểm phiếu", ForeignKey(BallotMinutes.id))
    member_id: Mapped[int] = mapped_column("mã thành viên hội đồng", ForeignKey(CouncilMember.id))
    minutes: Mapped[BallotMinutes] = relationship(back_populates="ballots")
    member: Mapped[CouncilMember] = relationship()
