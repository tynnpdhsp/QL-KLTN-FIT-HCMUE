from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.business.period import Enrollment
from app.business.supervisor import Supervisor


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
