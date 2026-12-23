from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.business.errors import Missing
from app.business.form import Approval, ApprovalForm, Form, Signature
from app.business.period import Period
from app.business.status import WAITING_PREFIX
from app.business.user import User
from app.data.log import ActivityLogDB, EmailDB
from app.data.period import DeadlineDB
from app.data.supervisor import SupervisorDB
from app.data.topic import TopicDB
from app.data.user import UserDB


class FormDB:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.users = UserDB(session)
        self.topics = TopicDB(session)
        self.deadlines = DeadlineDB(session)
        self.supervisors = SupervisorDB(session)
        self.emails = EmailDB(session)
        self.logs = ActivityLogDB(session)

    def read(self, form_id: int) -> ApprovalForm:
        form = self.session.get(ApprovalForm, form_id)
        if form is None:
            raise Missing("Không tìm thấy mẫu.")
        return form

    def read_waiting(self, period: Period, viewer: User) -> list[ApprovalForm]:
        query = (
            select(ApprovalForm)
            .where(ApprovalForm.status.startswith(WAITING_PREFIX))
            .order_by(ApprovalForm.id)
        )
        return [
            form
            for form in self.session.scalars(query)
            if form.enrollment.period_id == period.id and form.waits_for(viewer, self.users)
        ]

    def lock(self, form: Form) -> None:
        self.session.execute(select(Form.id).where(Form.id == form.id).with_for_update())
        self.session.refresh(form)
        self.session.expire(form, ["signatures", "approvals"])

    def add(self, form: Form) -> bool:
        try:
            with self.session.begin_nested():
                self.session.add(form)
        except IntegrityError:
            return False
        return True

    def add_signature(self, form: Form, signature: Signature) -> None:
        form.signatures.append(signature)
        self.session.flush()

    def add_approval(self, form: ApprovalForm, approval: Approval) -> None:
        form.approvals.append(approval)
        self.session.flush()

    def update(self, form: Form) -> None:
        self.session.flush()
