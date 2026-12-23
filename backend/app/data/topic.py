from collections.abc import Sequence

from sqlalchemy import ColumnElement, and_, or_, select
from sqlalchemy.orm import Session, selectinload

from app.business.errors import Missing
from app.business.period import Enrollment, Period
from app.business.registration import Registration
from app.business.status import WAITING_PREFIX, FormStatus, TopicStatus
from app.business.topic import Topic
from app.business.user import Department, Student, User


def holds_topic() -> ColumnElement[bool]:
    return or_(
        Registration.status.startswith(WAITING_PREFIX),
        Registration.status == FormStatus.DONE,
    )


def visible_to(viewer: User | Department) -> ColumnElement[bool]:
    if isinstance(viewer, Department):
        return Topic.department_id == viewer.id
    if isinstance(viewer, Student):
        return and_(
            Topic.status == TopicStatus.APPROVED,
            or_(Topic.student_id.is_(None), Topic.student_id == viewer.id),
        )
    return Topic.lecturer_id == viewer.id


class TopicDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def read(self, topic_id: int) -> Topic:
        topic = self.session.get(Topic, topic_id)
        if topic is None:
            raise Missing("Không tìm thấy đề tài.")
        return topic

    def read_list(
        self, period: Period, viewer: User | Department, status: TopicStatus | None = None
    ) -> Sequence[Topic]:
        query = (
            select(Topic)
            .where(
                Topic.period_id == period.id,
                Topic.status != TopicStatus.WITHDRAWN,
                visible_to(viewer),
            )
            .options(
                selectinload(Topic.department),
                selectinload(Topic.lecturer),
                selectinload(Topic.student),
            )
            .order_by(Topic.id.desc())
        )
        if status is not None:
            query = query.where(Topic.status == status)
        return self.session.scalars(query).all()

    def read_free_students(self, period: Period) -> Sequence[Student]:
        holding = select(Registration.enrollment_id).where(holds_topic())
        query = (
            select(Student)
            .join(Enrollment, Enrollment.student_id == Student.id)
            .where(Enrollment.period_id == period.id, Enrollment.id.not_in(holding))
            .order_by(Student.code)
        )
        return self.session.scalars(query).all()

    def add(self, topic: Topic) -> None:
        self.session.add(topic)
        self.session.flush()

    def update(self, topic: Topic) -> None:
        self.session.flush()

    def lock(self, topic: Topic) -> None:
        self.session.execute(select(Topic.id).where(Topic.id == topic.id).with_for_update())
        self.session.refresh(topic)

    def has_registration(self, topic: Topic, other_than: Registration | None = None) -> bool:
        query = select(Registration.id).where(Registration.topic_id == topic.id, holds_topic())
        if other_than is not None:
            query = query.where(Registration.id != other_than.id)
        return self.session.scalar(select(query.exists())) or False

    def registered_ids(self, period: Period) -> set[int]:
        query = (
            select(Registration.topic_id)
            .join(Registration.topic)
            .where(Topic.period_id == period.id, holds_topic())
        )
        return set(self.session.scalars(query))
