from collections.abc import Sequence

from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.orm.interfaces import LoaderOption

from app.business.council import Council, CouncilMember, GradingCouncil, OutlineCouncil
from app.business.errors import Missing
from app.business.period import Enrollment, Period
from app.business.status import BallotDuty, Duty
from app.business.supervisor import Supervisor
from app.business.thesis import Thesis
from app.business.user import User
from app.data.log import ActivityLogDB, EmailDB


def with_members() -> LoaderOption:
    return selectinload(Council.members).selectinload(CouncilMember.lecturer)


class CouncilDB:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.emails = EmailDB(session)
        self.logs = ActivityLogDB(session)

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

    def read_outline_council(self, council_id: int) -> OutlineCouncil:
        council = self.session.get(OutlineCouncil, council_id)
        if council is None:
            raise Missing("Không tìm thấy hội đồng thông qua đề cương.")
        return council

    def read_outline_councils(self, period: Period) -> Sequence[OutlineCouncil]:
        query = select(OutlineCouncil).where(OutlineCouncil.period_id == period.id)
        return self.session.scalars(query.options(with_members()).order_by(OutlineCouncil.id)).all()

    def read_seated(self, period: Period, lecturer: User) -> Sequence[OutlineCouncil]:
        is_member = OutlineCouncil.members.any(CouncilMember.lecturer_id == lecturer.id)
        query = select(OutlineCouncil).where(OutlineCouncil.period_id == period.id, is_member)
        return self.session.scalars(query.options(with_members()).order_by(OutlineCouncil.id)).all()

    def read_defences(self, period: Period, viewer: User) -> Sequence[GradingCouncil]:
        is_member = GradingCouncil.members.any(CouncilMember.lecturer_id == viewer.id)
        is_guide = Enrollment.supervisors.any(Supervisor.lecturer_id == viewer.id)
        query = (
            select(GradingCouncil)
            .join(Thesis, Thesis.id == GradingCouncil.thesis_id)
            .join(Enrollment, Enrollment.id == Thesis.enrollment_id)
            .where(
                GradingCouncil.period_id == period.id,
                GradingCouncil.meets_at.is_not(None),
                or_(is_member, is_guide, Enrollment.student_id == viewer.id),
            )
            .options(with_members())
            .order_by(GradingCouncil.id)
        )
        return self.session.scalars(query).all()

    def number_of(self, council: OutlineCouncil) -> int:
        query = select(func.count(OutlineCouncil.id)).where(
            OutlineCouncil.period_id == council.period_id, OutlineCouncil.id <= council.id
        )
        return self.session.scalar(query)

    def is_outline_member(self, period: Period, user: User) -> bool:
        return self.has_member(OutlineCouncil, period, user, CouncilMember.duty.in_(Duty))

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

    def lock(self, council: Council) -> None:
        query = select(Council.id).where(Council.id == council.id).with_for_update()
        self.session.execute(query)
        self.refresh(council)

    def refresh(self, council: Council) -> None:
        self.session.expire(council)

    def add(self, council: Council) -> None:
        self.session.add(council)
        self.session.flush()

    def update(self, council: Council) -> None:
        self.session.flush()
