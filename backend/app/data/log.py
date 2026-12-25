from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.business.log import ActivityLog, Email
from app.business.user import User
from app.infrastructure import mailer


class EmailDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, email: Email) -> None:
        self.session.add(email)
        self.session.flush()
        mailer.queue(self.session, email.id)

    def has_recent(self, recipient: User, subject: str, since: datetime) -> bool:
        query = select(Email.id).where(
            Email.recipient_id == recipient.id, Email.subject == subject, Email.sent_at > since
        )
        return self.session.scalar(select(query.exists())) or False


class ActivityLogDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, log: ActivityLog) -> None:
        self.session.add(log)
        self.session.flush()
