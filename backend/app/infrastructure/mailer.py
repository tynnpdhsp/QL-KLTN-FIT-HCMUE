import logging
import smtplib
from collections.abc import Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from email.message import EmailMessage

from sqlalchemy import event, select
from sqlalchemy.orm import Session

from app.business.log import Email
from app.business.status import EmailStatus
from app.config import settings
from app.infrastructure.database import SessionLocal

QUEUE = "emails"
TIMEOUT = 10

logger = logging.getLogger(__name__)
pool = ThreadPoolExecutor(max_workers=1)


def queue(session: Session, email_id: int) -> None:
    session.info.setdefault(QUEUE, []).append(email_id)


# Hai sự kiện này cũng chạy khi một savepoint kết thúc, lúc đó email chưa được lưu hẳn.
@event.listens_for(Session, "after_commit")
def start_sending(session: Session) -> None:
    if session.in_nested_transaction():
        return
    email_ids = session.info.pop(QUEUE, [])
    if email_ids and settings.smtp_host:
        pool.submit(deliver, email_ids).add_done_callback(report)


@event.listens_for(Session, "after_rollback")
def forget(session: Session) -> None:
    if not session.in_nested_transaction():
        session.info.pop(QUEUE, None)


def report(sending: Future[None]) -> None:
    if error := sending.exception():
        logger.error("Không gửi được email: %r", error)


def connect() -> smtplib.SMTP:
    if settings.smtp_security == "tls":
        server: smtplib.SMTP = smtplib.SMTP_SSL(
            settings.smtp_host, settings.smtp_port, timeout=TIMEOUT
        )
    else:
        server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=TIMEOUT)
        if settings.smtp_security == "starttls":
            server.starttls()
    if settings.smtp_username:
        server.login(settings.smtp_username, settings.smtp_password)
    return server


def deliver(email_ids: Sequence[int]) -> None:
    with SessionLocal.begin() as session:
        emails = session.scalars(select(Email).where(Email.id.in_(email_ids)).order_by(Email.id))
        emails = emails.all()
        try:
            with connect() as server:
                for email in emails:
                    message = EmailMessage()
                    message["From"] = settings.smtp_from
                    message["To"] = email.recipient.email
                    message["Subject"] = email.subject
                    message.set_content(email.body)
                    try:
                        server.send_message(message)
                        email.status = EmailStatus.SENT
                    except (smtplib.SMTPRecipientsRefused, smtplib.SMTPDataError) as error:
                        logger.error("Máy chủ thư từ chối một email: %s", error)
                        email.status = EmailStatus.FAILED
        except (OSError, smtplib.SMTPException) as error:
            logger.error("Không gửi được email: %s", error)
            for email in emails:
                if email.status == EmailStatus.WAITING:
                    email.status = EmailStatus.FAILED
