from collections.abc import Sequence

from sqlalchemy import Select, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.orm.interfaces import LoaderOption

from app.business.ballot import BallotMinutes
from app.business.council import CouncilMember, GradingCouncil, OutlineCouncil
from app.business.errors import Missing
from app.business.form import Approval, ApprovalForm, Form, Signature
from app.business.outline import Outline, OutlineMinutes
from app.business.period import Enrollment, Period
from app.business.registration import Registration
from app.business.review import OutlineReview
from app.business.status import WAITING_PREFIX, Duty, FormStatus, OutlineStage
from app.business.supervisor import Supervisor
from app.business.user import Student, User
from app.data.log import ActivityLogDB, EmailDB
from app.data.period import DeadlineDB
from app.data.supervisor import SupervisorDB
from app.data.topic import TopicDB
from app.data.user import UserDB

GONE = "Không tìm thấy mẫu."
RELATED = ("signatures", "approvals", "minutes", "reviews")


def with_people() -> list[LoaderOption]:
    enrollment = selectinload(Outline.enrollment)
    return [
        enrollment.selectinload(Enrollment.student).selectinload(Student.major),
        enrollment.selectinload(Enrollment.supervisors).selectinload(Supervisor.lecturer),
    ]


def with_hearings() -> list[LoaderOption]:
    enrollment = selectinload(Outline.enrollment)
    members = selectinload(Outline.council).selectinload(OutlineCouncil.members)
    minutes = selectinload(Outline.minutes)
    return [
        enrollment.selectinload(Enrollment.student),
        enrollment.selectinload(Enrollment.registration).selectinload(Registration.topic),
        enrollment.selectinload(Enrollment.supervisors),
        members.selectinload(CouncilMember.lecturer),
        minutes.selectinload(OutlineMinutes.approvals),
        minutes.selectinload(OutlineMinutes.signatures),
        selectinload(Outline.reviews),
    ]


class FormDB:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.users = UserDB(session)
        self.topics = TopicDB(session)
        self.deadlines = DeadlineDB(session)
        self.supervisors = SupervisorDB(session)
        self.emails = EmailDB(session)
        self.logs = ActivityLogDB(session)

    def read(self, form_id: int) -> Form:
        form = self.session.get(Form, form_id)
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

    def of_period(self, period: Period) -> Select[tuple[Outline]]:
        query = select(Outline).join(Enrollment, Enrollment.id == Outline.enrollment_id)
        return query.where(Enrollment.period_id == period.id).options(*with_hearings())

    def read_outlines(self, period: Period) -> Sequence[Outline]:
        query = self.of_period(period).where(Outline.status != FormStatus.DRAFT)
        return self.session.scalars(query.options(*with_people()).order_by(Outline.id)).all()

    def read_unscheduled(self, period: Period) -> list[Outline]:
        stages = (OutlineStage.UNASSIGNED, OutlineStage.UNSCHEDULED)
        query = self.of_period(period).where(
            Outline.status == FormStatus.DONE, Enrollment.round_id.is_(None)
        )
        return [item for item in self.session.scalars(query) if item.stage in stages]

    def read_assigned(self, period: Period, lecturer: User, *duties: Duty) -> Sequence[Outline]:
        query = (
            self.of_period(period)
            .join(OutlineCouncil, OutlineCouncil.id == Outline.council_id)
            .join(CouncilMember, CouncilMember.council_id == OutlineCouncil.id)
            .where(CouncilMember.lecturer_id == lecturer.id, CouncilMember.duty.in_(duties or Duty))
            .order_by(OutlineCouncil.meets_at.desc().nulls_first(), Outline.id)
        )
        return self.session.scalars(query).all()

    def read_unreviewed(self, period: Period, lecturer: User) -> list[Outline]:
        assigned = [
            item for item in self.read_assigned(period, lecturer) if not item.hearing.is_over
        ]
        reviews = [(item, item.hearing.review_of(lecturer)) for item in assigned]
        return [item for item, form in reviews if form is None or form.status != FormStatus.DONE]

    def read_guided(self, period: Period, enrollments: Sequence[Enrollment]) -> Sequence[Outline]:
        query = self.of_period(period).where(
            Outline.enrollment_id.in_([item.id for item in enrollments]),
            Outline.council_id.is_not(None),
        )
        return self.session.scalars(query.order_by(Outline.id)).all()

    def find_outline(self, enrollment: Enrollment) -> Outline | None:
        query = select(Outline).where(Outline.enrollment_id == enrollment.id)
        return self.session.scalars(query).one_or_none()

    def find_ballot_minutes(self, council: GradingCouncil) -> BallotMinutes | None:
        query = select(BallotMinutes).where(BallotMinutes.council_id == council.id)
        return self.session.scalars(query).one_or_none()

    def lock(self, form: Form) -> None:
        query = select(Form.id).where(Form.id == form.id).with_for_update()
        if self.session.scalar(query) is None:
            raise Missing(GONE)
        self.session.refresh(form)
        relations = inspect(form).mapper.relationships
        self.session.expire(form, [name for name in RELATED if name in relations])

    def lock_outline(self, outline: Outline) -> None:
        self.lock(outline)
        self.session.expire_all()

    def add(self, form: Form) -> bool:
        try:
            with self.session.begin_nested():
                self.session.add(form)
        except IntegrityError:
            return False
        return True

    def add_record(self, form: OutlineMinutes | OutlineReview) -> None:
        self.session.add(form)
        self.session.flush()
        self.session.expire(form.outline, ["minutes", "reviews"])

    def add_signature(self, form: Form, signature: Signature) -> None:
        form.signatures.append(signature)
        self.session.flush()

    def add_approval(self, form: ApprovalForm, approval: Approval) -> None:
        form.approvals.append(approval)
        self.session.flush()

    def update(self, form: Form) -> None:
        self.session.flush()
