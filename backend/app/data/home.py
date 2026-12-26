from collections.abc import Sequence

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, selectinload

from app.business.ballot import BallotMinutes
from app.business.council import GradingCouncil
from app.business.extension import ExtensionRequest
from app.business.form import Form
from app.business.outline import Outline, OutlineMinutes
from app.business.period import Enrollment, Period
from app.business.progress import Progress
from app.business.registration import Registration
from app.business.status import FormStatus, TopicStatus
from app.business.supervisor import Supervisor
from app.business.thesis import ScanResult, Thesis
from app.business.topic import Topic
from app.business.user import Department, User

OPEN = (FormStatus.DRAFT, FormStatus.REJECTED)


class HomeDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def count(self, query: Select[tuple[int]]) -> int:
        return self.session.scalar(select(func.count()).select_from(query.subquery())) or 0

    def topics(self, period: Period, *statuses: TopicStatus) -> Select[tuple[int]]:
        return select(Topic.id).where(Topic.period_id == period.id, Topic.status.in_(statuses))

    def count_topics(self, period: Period, lecturer: User | None = None) -> int:
        if lecturer is None:
            return self.count(self.topics(period, TopicStatus.APPROVED))
        kept = [status for status in TopicStatus if status != TopicStatus.WITHDRAWN]
        return self.count(self.topics(period, *kept).where(Topic.lecturer_id == lecturer.id))

    def count_taken_topics(self, period: Period, lecturer: User | None = None) -> int:
        query = (
            select(Topic.id)
            .join(Registration, Registration.topic_id == Topic.id)
            .where(Topic.period_id == period.id, Registration.status.not_in(OPEN))
        )
        return self.count(query.where(Topic.lecturer_id == lecturer.id) if lecturer else query)

    def count_waiting_topics(self, period: Period, department: Department) -> int:
        query = self.topics(period, TopicStatus.WAITING)
        return self.count(query.where(Topic.department_id == department.id))

    def count_theses(self, period: Period, unscanned: bool = False) -> int:
        query = (
            select(Thesis.id)
            .join(Thesis.enrollment)
            .outerjoin(ScanResult, ScanResult.thesis_id == Thesis.id)
            .where(Enrollment.period_id == period.id, Thesis.round_id == Enrollment.round_id)
        )
        return self.count(query.where(ScanResult.id.is_(None)) if unscanned else query)

    def count_unwritten(self, minutes: Sequence[Form | None]) -> int:
        return sum(form is None or form.is_editable() for form in minutes)

    def read_enrollments(
        self,
        period: Period,
        lecturer: User | None = None,
        department: Department | None = None,
    ) -> Sequence[Enrollment]:
        query = (
            select(Enrollment)
            .where(Enrollment.period_id == period.id)
            .options(
                selectinload(Enrollment.student),
                selectinload(Enrollment.registration).selectinload(Registration.topic),
            )
            .order_by(Enrollment.id)
        )
        if lecturer:
            query = query.where(Enrollment.supervisors.any(Supervisor.lecturer_id == lecturer.id))
        if department:
            query = query.join(Enrollment.registration).join(Registration.topic)
            query = query.where(Topic.department_id == department.id)
        return self.session.scalars(query).all()

    def read_progress(self, enrollments: Sequence[Enrollment]) -> list[Progress]:
        found = {item.id: Progress(item) for item in enrollments}
        outlined = {}
        for outline in self.session.scalars(
            select(Outline).where(Outline.enrollment_id.in_(found))
        ):
            found[outline.enrollment_id].outline = outline
            outlined[outline.id] = found[outline.enrollment_id]
        minutes = select(OutlineMinutes).where(OutlineMinutes.outline_id.in_(outlined))
        for form in self.session.scalars(minutes.order_by(OutlineMinutes.id)):
            outlined[form.outline_id].minutes = form
        requests = select(ExtensionRequest).where(ExtensionRequest.enrollment_id.in_(found))
        for request in self.session.scalars(requests):
            found[request.enrollment_id].extension = request
        theses = select(Thesis).join(Thesis.enrollment)
        theses = theses.where(
            Thesis.enrollment_id.in_(found), Thesis.round_id == Enrollment.round_id
        )
        for thesis in self.session.scalars(theses.options(selectinload(Thesis.scan))):
            found[thesis.enrollment_id].thesis = thesis
        judged = {item.thesis.id: item for item in found.values() if item.thesis}
        councils = select(GradingCouncil).where(GradingCouncil.thesis_id.in_(judged))
        for council in self.session.scalars(councils):
            judged[council.thesis_id].council = council
        graded = {item.council.id: item for item in judged.values() if item.council}
        ballots = select(BallotMinutes).where(BallotMinutes.council_id.in_(graded))
        for ballot in self.session.scalars(ballots):
            graded[ballot.council_id].ballot = ballot
        return list(found.values())

    def thesis_of(self, enrollment: Enrollment) -> Thesis | None:
        query = select(Thesis).where(
            Thesis.enrollment_id == enrollment.id, Thesis.round_id == enrollment.round_id
        )
        return self.session.scalars(query).one_or_none()
