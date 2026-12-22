from sqlalchemy import ColumnElement, or_, select
from sqlalchemy.orm import Session

from app.business.period import Period
from app.business.registration import Registration
from app.business.status import WAITING_PREFIX, FormStatus
from app.business.topic import Topic


def holds_topic() -> ColumnElement[bool]:
    return or_(
        Registration.status.startswith(WAITING_PREFIX),
        Registration.status == FormStatus.DONE,
    )


class TopicDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def lock(self, topic: Topic) -> None:
        self.session.execute(select(Topic.id).where(Topic.id == topic.id).with_for_update())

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
