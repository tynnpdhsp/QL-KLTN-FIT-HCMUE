from sqlalchemy import select
from sqlalchemy.orm import Session

from app.business.errors import Refused
from app.business.period import Deadline, Enrollment, Period, Round
from app.business.status import DeadlineName
from app.business.user import User


class PeriodDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def find_current(self) -> Period | None:
        query = select(Period).where(Period.ended_on.is_(None)).order_by(Period.year).limit(1)
        return self.session.scalars(query).one_or_none()

    def current(self) -> Period:
        period = self.find_current()
        if period is None:
            raise Refused("Chưa có đợt khóa luận đang mở.")
        return period


class RoundDB:
    def __init__(self, session: Session) -> None:
        self.session = session


class EnrollmentDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def find_of(self, period: Period, student: User) -> Enrollment | None:
        query = select(Enrollment).where(
            Enrollment.period_id == period.id, Enrollment.student_id == student.id
        )
        return self.session.scalars(query).one_or_none()

    def read_of(self, period: Period, student: User) -> Enrollment:
        enrollment = self.find_of(period, student)
        if enrollment is None:
            raise Refused("Bạn chưa có trong đợt khóa luận này.")
        return enrollment


class DeadlineDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def read_one(self, period: Period, name: DeadlineName, round_: Round | None = None) -> Deadline:
        query = select(Deadline).where(
            Deadline.period_id == period.id,
            Deadline.name == name,
            Deadline.round_id == (round_.id if round_ else None),
        )
        return self.session.scalars(query).one()
