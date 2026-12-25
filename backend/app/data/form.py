from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.business.ballot import BallotMinutes
from app.business.council import CouncilMember, GradingCouncil, OutlineCouncil
from app.business.errors import Missing
from app.business.form import Approval, ApprovalForm, Form, Signature
from app.business.outline import Outline, OutlineMinutes
from app.business.period import Enrollment, Period
from app.business.status import WAITING_PREFIX, Duty
from app.business.user import User
from app.data.log import ActivityLogDB, EmailDB
from app.data.period import DeadlineDB
from app.data.supervisor import SupervisorDB
from app.data.topic import TopicDB
from app.data.user import UserDB

GONE = "Không tìm thấy mẫu."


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
            raise Missing(GONE)
        return form

    def read_waiting(self, period: Period, viewer: User) -> list[ApprovalForm]:
        query = select(ApprovalForm).where(ApprovalForm.status.startswith(WAITING_PREFIX))
        forms = [
            form
            for form in self.session.scalars(query)
            if form.enrollment.period_id == period.id and form.waits_for(viewer, self.users)
        ]
        return sorted(forms, key=lambda form: form.submitted_at)

    def read_sent(self, period: Period, author: User) -> list[ApprovalForm]:
        query = select(ApprovalForm).where(ApprovalForm.author_id == author.id)
        forms = self.session.scalars(query.order_by(ApprovalForm.id))
        return [
            form for form in forms if form.submitted_at and form.enrollment.period_id == period.id
        ]

    def read_outline(self, outline_id: int) -> Outline:
        outline = self.session.get(Outline, outline_id)
        if outline is None:
            raise Missing("Không tìm thấy đề cương.")
        return outline

    def read_assigned(self, period: Period, secretary: User) -> Sequence[Outline]:
        query = (
            select(Outline)
            .join(OutlineCouncil, OutlineCouncil.id == Outline.council_id)
            .join(CouncilMember, CouncilMember.council_id == OutlineCouncil.id)
            .where(
                OutlineCouncil.period_id == period.id,
                CouncilMember.lecturer_id == secretary.id,
                CouncilMember.duty == Duty.SECRETARY,
            )
            .order_by(OutlineCouncil.meets_at.desc(), Outline.id)
        )
        return self.session.scalars(query).all()

    def find_outline(self, enrollment: Enrollment) -> Outline | None:
        query = select(Outline).where(Outline.enrollment_id == enrollment.id)
        return self.session.scalars(query).one_or_none()

    def find_minutes(self, outline: Outline) -> OutlineMinutes | None:
        query = (
            select(OutlineMinutes)
            .where(OutlineMinutes.outline_id == outline.id)
            .order_by(OutlineMinutes.id.desc())
            .limit(1)
        )
        return self.session.scalars(query).one_or_none()

    def find_ballot_minutes(self, council: GradingCouncil) -> BallotMinutes | None:
        query = select(BallotMinutes).where(BallotMinutes.council_id == council.id)
        return self.session.scalars(query).one_or_none()

    def lock(self, form: Form) -> None:
        query = select(Form.id).where(Form.id == form.id).with_for_update()
        if self.session.scalar(query) is None:
            raise Missing(GONE)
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
