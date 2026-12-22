from sqlalchemy.orm import Session

from app.business.log import ActivityLog, Email
from app.infrastructure import mailer


class EmailDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, email: Email) -> None:
        self.session.add(email)
        self.session.flush()
        mailer.queue(self.session, email.id)


class ActivityLogDB:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, log: ActivityLog) -> None:
        self.session.add(log)
        self.session.flush()
