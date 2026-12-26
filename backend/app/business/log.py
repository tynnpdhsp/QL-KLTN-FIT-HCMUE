from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.business.base import Base
from app.business.clock import now
from app.business.status import EmailStatus
from app.config import settings

if TYPE_CHECKING:
    from app.business.user import User
    from app.data.log import ActivityLogDB, EmailDB

PERSON = "users.id"


class Email(Base):
    __tablename__ = "emails"

    id: Mapped[int] = mapped_column(primary_key=True)
    subject: Mapped[str] = mapped_column(String(255))
    body: Mapped[str]
    sent_at: Mapped[datetime]
    status: Mapped[str] = mapped_column(String(20))
    recipient_id: Mapped[int] = mapped_column(ForeignKey(PERSON))
    recipient: Mapped[User] = relationship("User")

    @staticmethod
    def send(emails: EmailDB, to: User, subject: str, body: str) -> None:
        emails.add(
            Email(
                subject=subject,
                body=body,
                sent_at=now(),
                status=EmailStatus.WAITING,
                recipient=to,
            )
        )

    @staticmethod
    def tell(emails: EmailDB, to: User, subject: str, text: str, page: str) -> None:
        body = f"Chào {to.name},\n\n{text}\n\nXem tại: {settings.site_url}{page}"
        Email.send(emails, to, subject, body)


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[datetime]
    action: Mapped[str] = mapped_column(String(50))
    content: Mapped[str]
    user_id: Mapped[int] = mapped_column(ForeignKey(PERSON))
    user: Mapped[User] = relationship("User")

    @staticmethod
    def write(logs: ActivityLogDB, user: User, action: str, content: str) -> None:
        logs.add(ActivityLog(at=now(), action=action, content=content, user=user))
