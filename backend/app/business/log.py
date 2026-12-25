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

PERSON = "Người dùng.mã người dùng"


class Email(Base):
    __tablename__ = "Email"

    id: Mapped[int] = mapped_column("mã email", primary_key=True)
    subject: Mapped[str] = mapped_column("tiêu đề", String(255))
    body: Mapped[str] = mapped_column("nội dung")
    sent_at: Mapped[datetime] = mapped_column("thời điểm gửi")
    status: Mapped[str] = mapped_column("trạng thái gửi", String(20))
    recipient_id: Mapped[int] = mapped_column("mã người nhận", ForeignKey(PERSON))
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
    __tablename__ = "Nhật ký hoạt động"

    id: Mapped[int] = mapped_column("mã nhật ký", primary_key=True)
    at: Mapped[datetime] = mapped_column("thời điểm")
    action: Mapped[str] = mapped_column("loại thao tác", String(50))
    content: Mapped[str] = mapped_column("nội dung")
    user_id: Mapped[int] = mapped_column("mã người thực hiện", ForeignKey(PERSON))
    user: Mapped[User] = relationship("User")

    @staticmethod
    def write(logs: ActivityLogDB, user: User, action: str, content: str) -> None:
        logs.add(ActivityLog(at=now(), action=action, content=content, user=user))
