from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.business.ballot import BallotMinutes
from app.business.council import GradingCouncil
from app.business.outline import Outline
from app.business.period import Enrollment, Period
from app.business.status import TopicStatus
from app.business.thesis import ScanResult, Thesis
from app.business.topic import Topic
from app.business.user import Department, User


class HomeDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def count(self, query: Select[tuple[int]]) -> int:
        return self.session.scalar(select(func.count()).select_from(query.subquery())) or 0

    def count_students(self, period: Period) -> int:
        return self.count(select(Enrollment.id).where(Enrollment.period_id == period.id))

    def count_topics(self, period: Period, lecturer: User) -> int:
        return self.count(
            select(Topic.id).where(
                Topic.period_id == period.id,
                Topic.lecturer_id == lecturer.id,
                Topic.status != TopicStatus.WITHDRAWN,
            )
        )

    def count_waiting_topics(self, period: Period, department: Department) -> int:
        return self.count(
            select(Topic.id).where(
                Topic.period_id == period.id,
                Topic.department_id == department.id,
                Topic.status == TopicStatus.WAITING,
            )
        )

    def count_unscanned(self, period: Period) -> int:
        return self.count(
            select(Thesis.id)
            .join(Thesis.enrollment)
            .outerjoin(ScanResult, ScanResult.thesis_id == Thesis.id)
            .where(Enrollment.period_id == period.id, ScanResult.id.is_(None))
        )

    def outline_of(self, enrollment: Enrollment) -> Outline | None:
        query = select(Outline).where(Outline.enrollment_id == enrollment.id)
        return self.session.scalars(query).one_or_none()

    def thesis_of(self, enrollment: Enrollment) -> Thesis | None:
        query = select(Thesis).where(
            Thesis.enrollment_id == enrollment.id, Thesis.round_id == enrollment.round_id
        )
        return self.session.scalars(query).one_or_none()

    def ballot_of(self, thesis: Thesis) -> BallotMinutes | None:
        query = (
            select(BallotMinutes)
            .join(GradingCouncil, GradingCouncil.id == BallotMinutes.council_id)
            .where(GradingCouncil.thesis_id == thesis.id)
        )
        return self.session.scalars(query).one_or_none()
