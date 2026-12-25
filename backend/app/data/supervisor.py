from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.business.period import Enrollment, Period
from app.business.supervisor import Supervisor
from app.business.user import User


class SupervisorDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def read_list(self, enrollment: Enrollment) -> Sequence[Supervisor]:
        query = (
            select(Supervisor)
            .where(Supervisor.enrollment_id == enrollment.id)
            .order_by(Supervisor.role)
        )
        return self.session.scalars(query).all()

    def read_guided(self, lecturer: User, period: Period) -> Sequence[Enrollment]:
        query = (
            select(Enrollment)
            .join(Supervisor, Supervisor.enrollment_id == Enrollment.id)
            .where(Supervisor.lecturer_id == lecturer.id, Enrollment.period_id == period.id)
            .options(selectinload(Enrollment.registration))
        )
        return self.session.scalars(query).all()

    def add(self, supervisor: Supervisor) -> None:
        self.session.add(supervisor)
        self.session.flush()
        self.session.expire(supervisor.enrollment, ["supervisors"])

    def remove_all(self, enrollment: Enrollment) -> None:
        for supervisor in self.read_list(enrollment):
            self.session.delete(supervisor)
        self.session.flush()
        self.session.expire(enrollment, ["supervisors"])
