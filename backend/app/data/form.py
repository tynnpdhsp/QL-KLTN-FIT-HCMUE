from sqlalchemy import select
from sqlalchemy.orm import Session

from app.business.form import ApprovalForm
from app.business.period import Period
from app.business.status import WAITING_PREFIX
from app.business.user import User
from app.data.user import UserDB


class FormDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def read_waiting(self, period: Period, user: User) -> list[ApprovalForm]:
        users = UserDB(self.session)
        query = (
            select(ApprovalForm)
            .where(ApprovalForm.status.startswith(WAITING_PREFIX))
            .order_by(ApprovalForm.id)
        )
        return [
            form
            for form in self.session.scalars(query)
            if form.enrollment.period_id == period.id
            and user in form.approvers(form.waiting_level, users)
        ]
