from collections.abc import Sequence

from sqlalchemy import ColumnElement, select
from sqlalchemy.orm import Session

from app.business.council import Council, CouncilMember, GradingCouncil, OutlineCouncil
from app.business.errors import Missing
from app.business.period import Period
from app.business.status import BallotDuty, Duty
from app.business.user import User


class CouncilDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def read(self, council_id: int) -> GradingCouncil:
        council = self.session.get(GradingCouncil, council_id)
        if council is None:
            raise Missing("Không tìm thấy hội đồng chấm.")
        return council

    def read_list(self, period: Period, viewer: User) -> Sequence[GradingCouncil]:
        query = (
            select(GradingCouncil)
            .join(CouncilMember, CouncilMember.council_id == GradingCouncil.id)
            .where(
                GradingCouncil.period_id == period.id,
                CouncilMember.lecturer_id == viewer.id,
                CouncilMember.ballot_duty == BallotDuty.SECRETARY,
            )
            .order_by(GradingCouncil.meets_at.desc(), GradingCouncil.id)
        )
        return self.session.scalars(query).all()

    def is_outline_secretary(self, period: Period, user: User) -> bool:
        return self.has_member(OutlineCouncil, period, user, CouncilMember.duty == Duty.SECRETARY)

    def is_ballot_secretary(self, period: Period, user: User) -> bool:
        return self.has_member(
            GradingCouncil, period, user, CouncilMember.ballot_duty == BallotDuty.SECRETARY
        )

    def has_member(
        self, kind: type[Council], period: Period, user: User, duty: ColumnElement[bool]
    ) -> bool:
        query = (
            select(CouncilMember.id)
            .join(kind, kind.id == CouncilMember.council_id)
            .where(kind.period_id == period.id, CouncilMember.lecturer_id == user.id, duty)
        )
        return self.session.scalar(select(query.exists())) or False
