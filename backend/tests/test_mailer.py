import smtplib
from concurrent.futures import Future
from contextlib import contextmanager, suppress

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import DataError

from app.business.log import Email
from app.business.status import EmailStatus
from app.config import settings
from app.data.log import EmailDB
from app.data.user import UserDB
from app.infrastructure import mailer
from app.infrastructure.database import SessionLocal


class Server:
    def __init__(self, fail):
        self.fail, self.sent = fail, []

    def __enter__(self):
        return self

    def __exit__(self, *problem):
        return False

    def send_message(self, message):
        if error := self.fail.get(message["To"]):
            raise error
        self.sent.append(message["To"])


@pytest.fixture
def deliver(session, monkeypatch):
    class Sessions:
        @staticmethod
        @contextmanager
        def begin():
            yield session

    def run(**fail):
        server = Server({f"{name}@fit.test": error for name, error in fail.items()})
        monkeypatch.setattr(mailer, "SessionLocal", Sessions)
        monkeypatch.setattr(mailer, "connect", lambda: server)
        for name in ("sv01", "sv02", "sv03"):
            person = UserDB(session).read_by_email(f"{name}@fit.test")
            Email.send(EmailDB(session), person, "Thử", "Thử")
        emails = session.scalars(select(Email).order_by(Email.id)).all()
        mailer.deliver([email.id for email in emails])
        return server.sent, [email.status for email in emails]

    return run


@pytest.fixture
def started(monkeypatch):
    batches = []

    class Pool:
        @staticmethod
        def submit(action, email_ids):
            batches.append(email_ids)
            return Future()

    monkeypatch.setattr(settings, "smtp_host", "thu.test")
    monkeypatch.setattr(mailer, "pool", Pool)
    return batches


def test_emails_leave_after_the_whole_transaction(database, started):
    with SessionLocal() as session, session.begin():
        mailer.queue(session, 1)
        with session.begin_nested():
            session.execute(text("SELECT 1"))
        mailer.queue(session, 2)
        with suppress(DataError), session.begin_nested():
            session.execute(text("SELECT 1 / 0"))
        assert started == []
    assert started == [[1, 2]]


def test_cancelled_transaction_sends_nothing(database, started):
    with SessionLocal() as session:
        with suppress(DataError), session.begin():
            mailer.queue(session, 1)
            session.execute(text("SELECT 1 / 0"))
        with session.begin():
            session.execute(text("SELECT 1"))
    assert started == []


def test_every_email_is_sent(deliver):
    addresses, statuses = deliver()
    assert addresses == ["sv01@fit.test", "sv02@fit.test", "sv03@fit.test"]
    assert statuses == [EmailStatus.SENT] * 3


@pytest.mark.parametrize(
    "error",
    [
        smtplib.SMTPRecipientsRefused({"sv02@fit.test": (550, b"unknown")}),
        smtplib.SMTPDataError(554, b"rejected"),
    ],
)
def test_one_refused_address_does_not_stop_the_others(deliver, error):
    addresses, statuses = deliver(sv02=error)
    assert addresses == ["sv01@fit.test", "sv03@fit.test"]
    assert statuses == [EmailStatus.SENT, EmailStatus.FAILED, EmailStatus.SENT]


def test_lost_connection_fails_what_is_left(deliver):
    addresses, statuses = deliver(sv02=smtplib.SMTPServerDisconnected("closed"))
    assert addresses == ["sv01@fit.test"]
    assert statuses == [EmailStatus.SENT, EmailStatus.FAILED, EmailStatus.FAILED]
